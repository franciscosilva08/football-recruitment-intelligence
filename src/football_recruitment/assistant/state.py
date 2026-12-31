"""Bounded, server-owned local sessions and transactional scenario changes."""

import json
from copy import deepcopy
from dataclasses import dataclass, field
from threading import RLock
from time import monotonic
from uuid import uuid4

from .contracts import Scenario, Settings

MAX_RECENT = 8
MAX_CHAT = 12


class LocalPreferences:
    """Persist only provider settings in the ignored local data directory."""

    def __init__(self, path, default):
        self.path = path
        self.default = default
        self.lock = RLock()

    def load(self):
        with self.lock:
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                settings = {
                    key: Settings.model_validate(value)
                    for key, value in data["providers"].items()
                }
                if any(key != value.provider for key, value in settings.items()):
                    raise ValueError("Invalid saved providers")
                return settings[data["selected"]], settings
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return self.default, {self.default.provider: self.default}

    def save(self, settings):
        with self.lock:
            _, previous = self.load()
            previous[settings.provider] = settings
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(
                    {
                        "selected": settings.provider,
                        "providers": {
                            key: value.model_dump() for key, value in previous.items()
                        },
                    }
                ),
                encoding="utf-8",
            )
            temporary.replace(self.path)


@dataclass
class Snapshot:
    id: str
    scenario: Scenario | None
    label: str

    def to_dict(self):
        return {
            "id": self.id,
            "scenario": self.scenario.model_dump() if self.scenario else None,
            "label": self.label,
        }


@dataclass
class Workspace:
    current: Snapshot
    original: Snapshot
    recent: list[Snapshot] = field(default_factory=list)
    undo_stack: list[Snapshot] = field(default_factory=list)
    messages: list[dict] = field(default_factory=list)
    narrative: dict | None = None
    revision: int = 0
    proposal: dict | None = None

    @classmethod
    def create(cls, scenario):
        snap = Snapshot(
            "scenario-0",
            scenario.model_copy(deep=True) if scenario else None,
            "Original demonstration" if scenario else "Empty workspace",
        )
        return cls(snap, snap, [snap])

    def fork(self):
        return deepcopy(self)

    def change(self, scenario, label):
        self.proposal = None
        self.narrative = None
        if scenario == self.current.scenario:
            return self.current
        self.undo_stack = (self.undo_stack + [self.current])[-MAX_RECENT:]
        self.revision += 1
        self.current = Snapshot(f"scenario-{self.revision}", scenario, label)
        if scenario is not None and self.original.scenario is None:
            self.original = self.current
        self.recent = (self.recent + [self.current])[-MAX_RECENT:]
        return self.current

    def undo(self):
        if not self.undo_stack:
            raise ValueError("No previous scenario is available")
        self.current = self.undo_stack.pop()
        self.proposal = None
        self.narrative = None
        return self.current

    def snapshots(self):
        snapshots = [self.original] + [
            s for s in self.recent if s.id != self.original.id
        ]
        return [s for s in snapshots if s.scenario is not None]

    def propose(self, scenario):
        self.proposal = {
            "id": uuid4().hex,
            "base_id": self.current.id,
            "scenario": scenario.model_copy(deep=True),
        }

    def decide(self, proposal_id, apply):
        proposal = self.proposal
        if (
            not proposal
            or proposal["id"] != proposal_id
            or proposal["base_id"] != self.current.id
        ):
            raise ValueError("Proposal expired or unavailable")
        self.proposal = None
        if apply:
            self.change(proposal["scenario"], "Confirmed assistant proposal")
        self.add_chat(
            "assistant",
            "Proposal applied."
            if apply
            else "Proposal rejected. Active scenario unchanged.",
        )

    def previous(self):
        return self.undo_stack[-1] if self.undo_stack else None

    def find(self, snapshot_id):
        if snapshot_id in ("original", self.original.id):
            return self.original
        if snapshot_id == "previous":
            previous = self.previous()
            if previous:
                return previous
        for snapshot in reversed(self.recent):
            if snapshot.id == snapshot_id:
                return snapshot
        raise ValueError("Requested recent scenario is unavailable")

    def restore(self, snapshot_id):
        return self.change(self.find(snapshot_id).scenario, "Restored scenario")

    def add_chat(self, role, content, **metadata):
        self.messages = (
            self.messages
            + [{"id": uuid4().hex, "role": role, "content": content, **metadata}]
        )[-MAX_CHAT:]


@dataclass
class Session:
    workspace: Workspace
    settings: Settings = field(default_factory=Settings)
    lock: RLock = field(default_factory=RLock)
    touched: float = field(default_factory=monotonic)
    turns: list[float] = field(default_factory=list)
    usage: dict = field(
        default_factory=lambda: {
            "provider_requests": 0,
            "input_tokens": 0,
            "estimated_cloud_input_tokens": 0,
            "output_tokens": 0,
            "estimated_cost_usd": 0.0,
            "provider_ms": 0.0,
        }
    )

    def check_turn_rate(self):
        now = monotonic()
        self.turns = [t for t in self.turns if now - t < 60]
        if len(self.turns) >= 12:
            raise ValueError(
                "Assistant request rate limit reached; wait before retrying"
            )
        self.turns.append(now)


class Sessions:
    def __init__(self, default, limit=32, ttl=7200):
        self.default = default
        self.limit, self.ttl = limit, ttl
        self.data = {}
        self.lock = RLock()

    def create(self):
        with self.lock:
            now = monotonic()
            expired = [
                key
                for key, session in self.data.items()
                if now - session.touched > self.ttl
            ]
            for key in expired:
                del self.data[key]
            if len(self.data) >= self.limit:
                raise ValueError(
                    "Local session capacity reached; close or expire an existing session"
                )
            key = uuid4().hex
            self.data[key] = Session(Workspace.create(self.default))
            return key, self.data[key]

    def get(self, key):
        with self.lock:
            session = self.data.get(key)
            if not session or monotonic() - session.touched > self.ttl:
                raise KeyError("Session expired or unavailable")
            session.touched = monotonic()
            return session
