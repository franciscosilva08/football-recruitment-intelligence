"""Provider-independent turns with bounded local and opt-in cloud adapters."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from threading import RLock
from time import perf_counter
from urllib.parse import urlsplit

import httpx


class ProviderError(RuntimeError):
    pass


RESULT_TOOLS = {
    "set_recruitment_scenario",
    "simulate_recruitment_strategy",
    "find_similar_players",
    "compare_players",
    "explain_similarity",
    "explain_rank_difference",
    "compare_recruitment_scenarios",
    "get_data_quality_information",
    "screen_position",
    "generate_scouting_report",
}


@dataclass
class Call:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    calls: list[Call] = field(default_factory=list)
    final: dict | None = None


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def strict_schema(value):
    if isinstance(value, list):
        return [strict_schema(v) for v in value]
    if not isinstance(value, dict):
        return value
    result = {
        k: strict_schema(v) for k, v in value.items() if k not in ("title", "default")
    }
    if result.get("type") == "object":
        result["additionalProperties"] = False
        result["required"] = list(result.get("properties", {}))
    return result


def compact_schema(value):
    if isinstance(value, list):
        return [compact_schema(v) for v in value]
    if isinstance(value, dict):
        return {k: compact_schema(v) for k, v in value.items() if k != "title"}
    return value


def local_url(value):
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in ("localhost", "127.0.0.1", "::1")
            or parsed.port is None
            or parsed.username
            or parsed.password
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError
    except ValueError:
        raise ProviderError(
            "Use an explicit HTTP loopback Ollama endpoint, such as http://127.0.0.1:11434"
        ) from None
    return value.rstrip("/")


def env_number(name, default, minimum, maximum, kind=float):
    try:
        value = kind(os.getenv(name, str(default)))
        if minimum <= value <= maximum:
            return value
    except ValueError:
        pass
    raise ProviderError("Invalid local provider limit configuration")


def cloud_config(settings):
    model = settings.model or os.getenv("FRI_OPENAI_MODEL", "")
    if os.getenv("FRI_ENABLE_OPENAI", "").lower() != "true":
        raise ProviderError(
            "OpenAI calls are disabled. Explicit operator enablement is required."
        )
    if not os.getenv("OPENAI_API_KEY"):
        raise ProviderError("OpenAI API key is missing")
    if not model or model != os.getenv("FRI_OPENAI_MODEL"):
        raise ProviderError(
            "Configure and approve the OpenAI model in the local environment"
        )
    provider_limits = os.getenv("FRI_OPENAI_LIMIT_MODE") == "provider"
    return {
        "model": model,
        "input_price": env_number("FRI_OPENAI_INPUT_USD_PER_MILLION", -1, 0, 1000),
        "output_price": env_number("FRI_OPENAI_OUTPUT_USD_PER_MILLION", -1, 0, 1000),
        "budget": None
        if provider_limits
        else env_number("FRI_OPENAI_BUDGET_USD", 0, 0.000001, 100),
        "requests": None
        if provider_limits
        else env_number("FRI_OPENAI_MAX_REQUESTS", 12, 1, 100, int),
        "max_input": env_number(
            "FRI_OPENAI_MAX_INPUT_TOKENS", 48000, 1000, 100000, int
        ),
        "max_output": env_number("FRI_OPENAI_MAX_OUTPUT_TOKENS", 600, 100, 4000, int),
        "timeout": env_number("FRI_OPENAI_TIMEOUT_SECONDS", 30, 2, 120),
    }


@dataclass
class Budget:
    requests: int = 0
    reserved: float = 0.0
    lock: RLock = field(default_factory=RLock)

    def reserve(self, config, estimate, usage):
        with self.lock:
            if config["requests"] is not None and (
                self.requests >= config["requests"]
                or usage["provider_requests"] >= config["requests"]
            ):
                raise ProviderError("Application OpenAI request allowance exhausted")
            if (
                config["budget"] is not None
                and self.reserved + estimate > config["budget"]
            ):
                raise ProviderError(
                    "Application estimated OpenAI spending allowance exhausted"
                )
            self.requests += 1
            self.reserved += estimate

    def reconcile(self, estimate, actual):
        with self.lock:
            self.reserved += actual - estimate


class PersistentBudget:
    """Reserve before sending. Ambiguous failures and crashes retain the charge estimate."""

    def __init__(self, path):
        self.path = Path(path)

    def totals(self):
        if not self.path.is_file():
            return {"requests": 0, "estimated_cost_usd": 0.0}
        try:
            with closing(
                sqlite3.connect(
                    self.path.resolve().as_uri() + "?mode=ro", uri=True, timeout=1
                )
            ) as db:
                row = db.execute(
                    "SELECT requests, usd FROM budget WHERE id=1"
                ).fetchone()
            return {"requests": row[0], "estimated_cost_usd": row[1]} if row else None
        except sqlite3.Error:
            return None

    @contextmanager
    def transaction(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                db.execute(
                    "CREATE TABLE IF NOT EXISTS budget (id INTEGER PRIMARY KEY, requests INTEGER NOT NULL, usd REAL NOT NULL)"
                )
                db.execute("INSERT OR IGNORE INTO budget VALUES (1, 0, 0)")
                yield db
        except (OSError, sqlite3.Error):
            raise ProviderError("OpenAI budget ledger unavailable") from None

    def reserve(self, config, estimate, usage):
        with self.transaction() as db:
            requests, spent = db.execute(
                "SELECT requests, usd FROM budget WHERE id=1"
            ).fetchone()
            if config["requests"] is not None and requests >= config["requests"]:
                raise ProviderError("Application OpenAI request allowance exhausted")
            if config["budget"] is not None and spent + estimate > config["budget"]:
                raise ProviderError(
                    "Application estimated OpenAI spending allowance exhausted"
                )
            db.execute(
                "UPDATE budget SET requests=requests+1, usd=usd+? WHERE id=1",
                (estimate,),
            )

    def reconcile(self, estimate, actual):
        with self.transaction() as db:
            db.execute(
                "UPDATE budget SET usd=max(0, usd+?) WHERE id=1", (actual - estimate,)
            )


CLOUD_BUDGET = PersistentBudget(
    Path(__file__).resolve().parents[3] / "data/openai-budget.sqlite3"
)


class OpenAITurn:
    def __init__(
        self, settings, usage, messages, tools, final_schema, client=None, budget=None
    ):
        self.config = cloud_config(settings)
        self.usage = usage
        self.items = list(messages)
        self.call_ids = set()
        self.evidence_ids = []
        self.tools = [
            {
                "type": "function",
                **t,
                "parameters": strict_schema(t["parameters"]),
                "strict": True,
            }
            for t in tools
        ]
        self.format = {
            "type": "json_schema",
            "name": "recruitment_reply",
            "schema": strict_schema(final_schema),
            "strict": True,
        }
        self.budget = budget or CLOUD_BUDGET
        if client is None:
            from openai import OpenAI

            client = OpenAI(
                api_key=os.environ["OPENAI_API_KEY"],
                base_url="https://api.openai.com/v1",
                max_retries=0,
                timeout=self.config["timeout"],
            )
        self.client = client

    def step(self, feedback=()):
        self.evidence_ids.extend(result["evidence_id"] for _, result in feedback)
        self.items.extend(
            {
                "type": "function_call_output",
                "call_id": call.id,
                "output": json_text(result),
            }
            for call, result in feedback
        )
        config = self.config
        response_format = deepcopy(self.format)
        citations = response_format["schema"].get("properties", {}).get("evidence_ids")
        if citations is not None:
            if self.evidence_ids:
                citations["items"]["enum"] = self.evidence_ids.copy()
            else:
                citations["maxItems"] = 0
        payload = {
            "model": config["model"],
            "input": self.items,
            "tools": self.tools,
            "text": {"format": response_format},
            "store": False,
            "include": ["reasoning.encrypted_content"],
            "parallel_tool_calls": False,
            "max_output_tokens": config["max_output"],
        }
        # UTF-8 bytes plus fixed overhead are a conservative application estimate, not the provider tokenizer.
        serializable = json.dumps(
            payload, default=lambda item: item.model_dump(), ensure_ascii=False, separators=(",", ":")
        )
        upper = len(serializable.encode("utf-8")) + 512
        if upper > config["max_input"]:
            raise ProviderError(
                "Estimated input limit reached; start a smaller request"
            )
        price = lambda i, o: (
            (i * config["input_price"] + o * config["output_price"]) / 1_000_000
        )
        estimate = price(upper, config["max_output"])
        self.budget.reserve(config, estimate, self.usage)
        self.usage["provider_requests"] += 1
        self.usage["estimated_cloud_input_tokens"] = (
            self.usage.get("estimated_cloud_input_tokens", 0) + upper
        )
        self.usage["estimated_cost_usd"] += estimate
        started = perf_counter()
        try:
            response = self.client.responses.create(**payload)
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            code = getattr(exc, "code", None)
            if status == 429:
                reason = (
                    "OpenAI credits/quota exhausted"
                    if code == "insufficient_quota"
                    else "OpenAI rate limit reached"
                )
            elif status == 402:
                reason = "OpenAI credits/quota exhausted"
            elif status in (401, 403):
                reason = "OpenAI authentication or permission failed"
            elif status in (400, 404):
                reason = "OpenAI model or request configuration unavailable"
            else:
                reason = "OpenAI connection or timeout failure"
            if status == 402 or (status == 429 and code == "insufficient_quota"):
                # This request was rejected before generation.
                self.budget.reconcile(estimate, 0)
                self.usage["estimated_cost_usd"] -= estimate
                reason += ". OpenAI rejected this request because the API credit or quota is unavailable. Switch to Ollama or Standard Analytics in Settings, or check your OpenAI API billing."
            raise ProviderError(reason) from None
        finally:
            self.usage["provider_ms"] += (perf_counter() - started) * 1000
        if response.usage:
            i, o = response.usage.input_tokens, response.usage.output_tokens
            actual = price(i, o)
            self.budget.reconcile(estimate, actual)
            self.usage["estimated_cost_usd"] += actual - estimate
            self.usage["input_tokens"] += i
            self.usage["output_tokens"] += o
        if response.status != "completed":
            raise ProviderError("OpenAI response incomplete")
        if any(
            part.type == "refusal"
            for item in response.output
            if item.type == "message"
            for part in item.content
        ):
            raise ProviderError("OpenAI declined the request")
        self.items.extend(response.output)
        calls = [
            Call(item.call_id, item.name, json.loads(item.arguments))
            for item in response.output
            if item.type == "function_call"
        ]
        ids = {call.id for call in calls}
        if len(ids) != len(calls) or ids & self.call_ids:
            raise ProviderError("OpenAI returned duplicate tool call IDs")
        self.call_ids.update(ids)
        return (
            Reply(calls=calls)
            if calls
            else Reply(final=json.loads(response.output_text))
        )

    def correct(self, instruction):
        self.items.append({"role": "developer", "content": instruction})

    def close(self):
        self.client.close()


def ollama_health(settings):
    endpoint = local_url(settings.ollama_url)
    model = settings.model or "qwen3:4b-instruct"
    try:
        with httpx.Client(timeout=5, trust_env=False, follow_redirects=False) as client:
            tags = client.get(endpoint + "/api/tags")
            tags.raise_for_status()
            models = [
                m["name"]
                for m in tags.json().get("models", [])
                if m.get("size", 0) > 0
                and not m.get("remote_model")
                and not m["name"].endswith((":cloud", "-cloud"))
            ]
            if model not in models:
                return {
                    "ready": False,
                    "message": "Selected model is not installed",
                    "models": models,
                }
            result = client.post(endpoint + "/api/show", json={"model": model})
            result.raise_for_status()
            metadata = result.json()
            if metadata.get("remote_model") or metadata.get("remote_host"):
                return {
                    "ready": False,
                    "message": "Remote Ollama models are disabled",
                    "models": models,
                }
            caps = metadata.get("capabilities", [])
            return {
                "ready": "tools" in caps,
                "message": "Tool capability advertised; structured output requires a real turn"
                if "tools" in caps
                else "Selected model does not advertise tool calling",
                "models": models,
                "capabilities": caps,
            }
    except (httpx.HTTPError, ValueError, KeyError):
        return {
            "ready": False,
            "message": "Ollama is unavailable at the local endpoint",
            "models": [],
        }


class OllamaTurn:
    def __init__(self, settings, usage, messages, tools, final_schema, client=None):
        self.endpoint = local_url(settings.ollama_url)
        self.model = settings.model or "qwen3:4b-instruct"
        health = ollama_health(settings)
        if not health["ready"]:
            raise ProviderError(health["message"])
        self.thinking = (
            {"think": False} if "thinking" in health.get("capabilities", []) else {}
        )
        self.usage = usage
        self.messages = [dict(message) for message in messages]
        self.user_message = self.messages[-1]["content"]
        self.evidence = []
        self.messages[0]["content"] += (
            "\nTool phase protocol: call the necessary tool with valid arguments. "
            "When sufficient evidence exists, or clarification is needed, reply with only READY. "
            "Do not repeat a successful tool call. A separate structured-output phase follows."
        )
        self.tools = [
            {
                "type": "function",
                "function": {**t, "parameters": compact_schema(t["parameters"])},
            }
            for t in tools
        ]
        self.schema = final_schema
        self.requests = 0
        self.client = client or httpx.Client(
            timeout=env_number("FRI_OLLAMA_TIMEOUT_SECONDS", 90, 5, 180),
            trust_env=False,
            follow_redirects=False,
        )

    def request(self, messages, num_predict=280, tool_phase=False, **option):
        if self.requests >= 7:
            raise ProviderError("Local provider request allowance exhausted")
        self.requests += 1
        self.usage["provider_requests"] += 1
        started = perf_counter()
        try:
            response = self.client.post(
                self.endpoint + "/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    **self.thinking,
                    "options": {
                        "num_ctx": 8192,
                        "num_predict": num_predict,
                        "temperature": 0,
                    },
                    **option,
                },
            )
            response.raise_for_status()
            result = response.json()
            # Intermediate free text is discarded. Only parsed tool calls and
            # a complete, validated final JSON response are authoritative.
            if not result.get("done") or (
                result.get("done_reason") == "length" and not tool_phase
            ):
                raise ProviderError("Local model response incomplete")
            self.usage["input_tokens"] += result.get("prompt_eval_count", 0)
            self.usage["output_tokens"] += result.get("eval_count", 0)
            return result["message"]
        except (httpx.HTTPError, ValueError, KeyError):
            raise ProviderError(
                "Local model connection, capability or timeout failure"
            ) from None
        finally:
            self.usage["provider_ms"] += (perf_counter() - started) * 1000

    def step(self, feedback=()):
        self.messages.extend(
            {"role": "tool", "tool_name": call.name, "content": json_text(result)}
            for call, result in feedback
        )
        for call, result in feedback:
            data = result["data"] or {}
            self.evidence.append(
                {
                    "id": result["evidence_id"],
                    "tool": call.name,
                    "status": data.get("status", "completed"),
                    "mutation": call.name
                    in ("set_recruitment_scenario", "simulate_recruitment_strategy"),
                }
            )
        # These tools return the complete requested analytical result. The
        # local adapter can proceed to evidence selection without another
        # free-text planning step; identity/metric lookups may need follow-up.
        if not any(call.name in RESULT_TOOLS for call, _ in feedback):
            message = self.request(self.messages, tool_phase=True, tools=self.tools)
            self.messages.append(message)
            calls = [
                Call(
                    c.get("id", str(index)),
                    c["function"]["name"],
                    c["function"]["arguments"],
                )
                for index, c in enumerate(message.get("tool_calls", []))
            ]
            if calls:
                return Reply(calls=calls)
        # A fresh, short structured-output prompt avoids conflicting tool-stage
        # instructions and prevents carrying untrusted intermediate prose forward.
        schema = deepcopy(self.schema)
        props = schema["properties"]
        ids = [record["id"] for record in self.evidence]
        if ids:
            ambiguous = all(
                record["tool"] == "resolve_player_identity"
                and record["status"] in ("missing", "ambiguous")
                for record in self.evidence
            )
            kind, reason = (
                ("clarification", "identity") if ambiguous else ("answer", None)
            )
            props["kind"] = {"type": "string", "enum": [kind]}
            props["reason"] = (
                {"type": "null"}
                if reason is None
                else {"type": "string", "enum": [reason]}
            )
            props["evidence_ids"] = {
                "type": "array",
                "items": {"type": "string", "enum": ids},
                "minItems": 1,
                "maxItems": len(ids),
            }
            required = [
                record["id"]
                for record in self.evidence
                if record["tool"] in RESULT_TOOLS
            ]
            instruction = f"Return kind {kind}, relevant actual evidence IDs and reason {json_text(reason)}. Required evidence IDs: {json_text(required)}."
        else:
            props["kind"] = {"type": "string", "enum": ["clarification", "unsupported"]}
            props["evidence_ids"] = {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 0,
            }
            props["reason"] = {
                "type": "string",
                "enum": [
                    "identity",
                    "weight",
                    "criteria",
                    "historical_scope",
                    "unavailable",
                ],
            }
            instruction = (
                "No analytical evidence exists. For transfer value, contract, current ability, availability or potential, "
                "select unsupported with reason historical_scope. Otherwise select clarification with the relevant reason."
            )
        final_messages = [
            {"role": "system", "content": "Return only a JSON object. " + instruction},
            {
                "role": "user",
                "content": json_text(
                    {"request": self.user_message, "executed_tools": self.evidence}
                ),
            },
        ]
        final = self.request(final_messages, num_predict=140, format=schema)
        return Reply(final=json.loads(final["content"]))

    def correct(self, instruction):
        self.messages[0]["content"] += "\n" + instruction

    def close(self):
        self.client.close()


def provider_status(settings):
    if settings.provider == "ollama":
        try:
            return ollama_health(settings)
        except ProviderError as exc:
            return {"ready": False, "message": str(exc)}
    if settings.provider == "openai":
        try:
            cloud_config(settings)
            return {
                "ready": True,
                "message": "Configured and enabled. Credits and quota are checked when you send a request.",
            }
        except ProviderError as exc:
            return {"ready": False, "message": str(exc)}
    return {
        "ready": True,
        "message": "Scripted mock demonstration"
        if settings.provider == "mock"
        else "Deterministic analytics available",
    }
