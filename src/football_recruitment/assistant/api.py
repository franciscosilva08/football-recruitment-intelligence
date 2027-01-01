"""Local FastAPI service; the built React client shares the loopback origin."""

import os
from pathlib import Path
from time import perf_counter
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from ..multileague import DEFAULT_CATALOG

from .contracts import (
    AssistantRequest,
    ProposalDecision,
    ReportRequest,
    ScenarioPatch,
    Settings,
)
from .engine import ClubScopeConflict, RecruitmentEngine, SelectionError
from .orchestration import check_local_capabilities, create_turn, run_turn
from .providers import CLOUD_BUDGET, ProviderError, local_url, provider_status
from .reports import csv_report, pdf_report, report_data
from .state import LocalPreferences, Sessions
from .tools import SnapshotRequest

ROOT = Path(__file__).resolve().parents[3]


def create_app(engine=None, factory=create_turn, testing=False, preferences=None):
    catalog = Path(os.environ["FRI_MULTI_LEAGUE_CATALOG"]) if "FRI_MULTI_LEAGUE_CATALOG" in os.environ else None
    engine = engine or RecruitmentEngine(catalog=catalog)
    version = "1.3.1" if engine.catalog_run else "1.2.1"
    sessions = Sessions(None)
    app = FastAPI(
        title=f"Football Recruitment Intelligence V{version}",
        version=version,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        started = perf_counter()
        host = request.url.hostname
        allowed = {"127.0.0.1", "localhost", "::1"} | (
            {"testserver"} if testing else set()
        )
        origin = request.headers.get("origin")
        if host not in allowed or (
            origin and origin != str(request.base_url).rstrip("/")
        ):
            return JSONResponse(
                {"detail": "Only the local application origin is allowed"}, 403
            )
        length = request.headers.get("content-length")
        if request.method in ("POST", "PATCH", "PUT"):
            if length is None or not length.isdecimal() or int(length) > 65536:
                return JSONResponse(
                    {"detail": "A bounded request body is required"}, 413
                )
            if (
                request.url.path.startswith("/api/")
                and int(length)
                and "application/json" not in request.headers.get("content-type", "")
            ):
                return JSONResponse({"detail": "JSON request required"}, 415)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Server-Timing"] = (
            f"backend;dur={(perf_counter() - started) * 1000:.2f}"
        )
        if request.url.path != "/api/docs":
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"
            )
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        return JSONResponse(
            {
                "detail": "Invalid request fields",
                "fields": [
                    {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
                    for e in exc.errors()
                ],
            },
            422,
        )

    @app.exception_handler(ValueError)
    async def invalid_value(request, exc):
        return JSONResponse(
            {
                "detail": "Invalid scenario or request"
                if isinstance(exc, ValidationError)
                else str(exc)
            },
            422,
        )

    @app.exception_handler(ClubScopeConflict)
    async def incompatible_clubs(request, exc):
        return JSONResponse(
            {"detail": str(exc), "code": "club_scope_conflict", "compatible_club_ids": exc.compatible_ids},
            409,
        )

    @app.exception_handler(SelectionError)
    async def unavailable_profile(request, exc):
        return JSONResponse({"detail": str(exc), "code": exc.status}, 422)

    @app.exception_handler(ProviderError)
    async def provider_failure(request, exc):
        return JSONResponse({"detail": str(exc)}, 503)

    def session(token):
        try:
            return sessions.get(token)
        except KeyError:
            raise HTTPException(
                401, "Local session expired; reload the workspace"
            ) from None

    Token = Annotated[str, Header(alias="X-Session-Id", min_length=32, max_length=32)]

    def state(s):
        w = s.workspace
        current = w.current
        previous = w.previous()
        return {
            "current": current.to_dict(),
            "previous": previous.to_dict() if previous else None,
            "original": w.original.to_dict(),
            "recent": [item.to_dict() for item in w.snapshots()],
            "proposal": {
                "id": w.proposal["id"],
                "base_id": w.proposal["base_id"],
                "comparison": engine.compare_scenarios(
                    current.scenario, w.proposal["scenario"]
                )
                if current.scenario
                else None,
                "scenario": w.proposal["scenario"].model_dump(),
                "peer": (
                    engine.identity(w.proposal["scenario"].peer_id)
                    if w.proposal["scenario"].peer_id
                    else None
                ),
                "results": engine.results(w.proposal["scenario"]),
            }
            if w.proposal
            else None,
            "messages": w.messages,
            "results": engine.results(current.scenario) if current.scenario else None,
            "comparison": engine.compare(current.scenario)
            if current.scenario
            else None,
            "sensitivity": engine.compare_scenarios(previous.scenario, current.scenario)
            if previous and previous.scenario and current.scenario
            else None,
            "settings": s.settings.model_dump(),
            "usage": dict(s.usage),
            **(
                {
                    "provider_preferences": {
                        key: value.model_dump()
                        for key, value in preferences.load()[1].items()
                    },
                    "openai_totals": CLOUD_BUDGET.totals(),
                }
                if preferences
                else {}
            ),
        }

    @app.get("/api/catalog")
    def catalog():
        return engine.catalog()

    @app.get("/api/players")
    def players(
        query: Annotated[str, Query(max_length=100)] = "",
        position: Annotated[str | None, Query(pattern="^(MID|DEF|FWD|GKP)$")] = None,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
        limit: Annotated[int, Query(ge=1, le=25)] = 20,
        scope: Annotated[str | None, Query(pattern=r"^[a-z0-9-]{1,48}$")] = None,
        season_id: Annotated[int | None, Query(gt=0)] = None,
        selection: Literal["reference", "peer"] | None = None,
        include_unavailable: bool = False,
        x_session_id: Annotated[str | None, Header(min_length=32, max_length=32)] = None,
    ):
        args = (query, position, offset, limit, scope, season_id)
        if selection is None:
            return engine.search(*args)
        s = session(x_session_id)
        with s.lock:
            snapshot = s.workspace.current
        return engine.search(*args, selection=selection, scenario=snapshot.scenario,
                             include_unavailable=include_unavailable) | {"base_id": snapshot.id}

    @app.post("/api/sessions")
    def new_session():
        key, s = sessions.create()
        if preferences:
            s.settings = preferences.load()[0]
        return {"session_id": key, "state": state(s)}

    @app.get("/api/state")
    def get_state(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            return state(s)

    @app.patch("/api/scenario")
    def modify(
        patch: ScenarioPatch,
        x_session_id: Token,
        x_scenario_base: Annotated[str | None, Header()] = None,
    ):
        s = session(x_session_id)
        with s.lock:
            if (
                x_scenario_base is not None
                and x_scenario_base != s.workspace.current.id
            ):
                raise HTTPException(
                    409, "The active scenario changed. Refresh the options before trying again."
                )
            previous = s.workspace.current.scenario
            scenario = engine.patch(previous, patch)
            name = engine.identity(scenario.reference_id)["player_name"]
            label = (
                name
                if previous is None or previous.reference_id != scenario.reference_id
                else f"{name} · updated criteria"
            )
            s.workspace.change(scenario, label)
            return state(s)

    @app.post("/api/scenario/preview")
    def preview(patch: ScenarioPatch, x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            current = s.workspace.current
            proposed = engine.patch(current.scenario, patch)
            return {
                "base_id": current.id,
                "comparison": engine.compare_scenarios(current.scenario, proposed),
            }

    @app.post("/api/undo")
    def undo(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            s.workspace.undo()
            return state(s)

    @app.post("/api/reset")
    def reset(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            s.workspace.change(None, "Empty workspace")
            s.workspace.messages.clear()
            return state(s)

    @app.post("/api/demo")
    def demo(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            s.workspace.change(engine.default, "Dani Parejo demonstration")
            s.workspace.messages.clear()
            return state(s)

    @app.post("/api/conversation/new")
    def new_conversation(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            s.workspace.messages.clear()
            s.workspace.proposal = None
            s.workspace.narrative = None
            return state(s)

    @app.post("/api/restore")
    def restore(body: SnapshotRequest, x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            restored = s.workspace.find(body.snapshot_id).scenario
            if restored is not None:
                engine.validate(restored)
            s.workspace.restore(body.snapshot_id)
            return state(s)

    @app.post("/api/compare-scenarios")
    def compare_scenarios(body: SnapshotRequest, x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            return engine.compare_scenarios(
                s.workspace.find(body.snapshot_id).scenario,
                s.workspace.current.scenario,
            )

    @app.get("/api/profile")
    def profile(x_session_id: Token, spell_id: Annotated[str, Query(max_length=80)]):
        s = session(x_session_id)
        with s.lock:
            return engine.player_profile(
                spell_id,
                s.workspace.current.scenario.cohort_minimum
                if s.workspace.current.scenario
                else 900,
            )

    @app.post("/api/settings")
    def settings(body: Settings, x_session_id: Token):
        s = session(x_session_id)
        if body.provider == "ollama":
            local_url(body.ollama_url)
        if body.provider == "openai" and not body.model:
            body = body.model_copy(update={"model": os.getenv("FRI_OPENAI_MODEL", "")})
        with s.lock:
            if preferences:
                try:
                    preferences.save(body)
                except OSError:
                    raise HTTPException(
                        503, "Unable to save local provider preferences"
                    ) from None
            if body != s.settings:
                s.workspace.proposal = None
                s.workspace.narrative = None
            s.settings = body
            return {"state": state(s), "status": provider_status(body)}

    @app.get("/api/provider-status")
    def status(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            return provider_status(s.settings)

    @app.post("/api/provider-check")
    def check_provider(x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            s.check_turn_rate()
            return {
                "status": check_local_capabilities(s.settings, s.usage),
                "state": state(s),
            }

    @app.post("/api/assistant")
    def assistant(body: AssistantRequest, x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            reply = run_turn(
                engine,
                s,
                body.message,
                factory,
                read_only=body.read_only,
                view=body.view,
            )
            return {"reply": reply, "state": state(s)}

    @app.post("/api/proposal/decision")
    def proposal_decision(body: ProposalDecision, x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            s.workspace.decide(body.proposal_id, body.apply)
            return state(s)

    @app.post("/api/reports/{format}")
    def reports(format: str, body: ReportRequest, x_session_id: Token):
        s = session(x_session_id)
        with s.lock:
            data = report_data(engine, s.workspace, body.objective, body.count)
            if format == "pdf":
                content, kind = pdf_report(data), "application/pdf"
            elif format == "csv":
                content, kind = csv_report(data), "text/csv; charset=utf-8"
            else:
                raise HTTPException(404, "Unknown report format")
            return Response(
                content,
                media_type=kind,
                headers={
                    "Content-Disposition": f'attachment; filename="scouting-report.{format}"'
                },
            )

    static = ROOT / "web/dist"
    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="web")
    return app


def main():
    import uvicorn
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
    preferences = None
    if os.getenv("FRI_PERSIST_PROVIDER_PREFERENCES") == "true":
        default = Settings()
        if os.getenv("FRI_ENABLE_OPENAI", "").lower() == "true":
            default = Settings(
                provider="openai", model=os.getenv("FRI_OPENAI_MODEL", "")
            )
        preferences = LocalPreferences(ROOT / "data/provider-preferences.json", default)
    catalog = DEFAULT_CATALOG if (DEFAULT_CATALOG / "catalog_manifest.json").is_file() else None
    engine = None if "FRI_MULTI_LEAGUE_CATALOG" in os.environ else RecruitmentEngine(catalog=catalog)
    uvicorn.run(
        create_app(engine=engine, preferences=preferences),
        host="127.0.0.1",
        port=8000,
        access_log=False,
    )


if __name__ == "__main__":
    main()
