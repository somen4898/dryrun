"""Scenarios: who the user is, and the Claims that define success. Loaded from YAML."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from dryrun.users import Persona


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo in a scenario file must fail loudly


class ToolCheck(_Strict):
    tool: str
    args: dict[str, Any] = {}  # the call must include these; extra args are fine
    called: bool = True  # False: the tool must never be called with these args


class WorldCheck(_Strict):
    world: str  # dotted path into the World state, e.g. "orders.1234.status"
    equals: Any


class TurnsCheck(_Strict):
    turns_at_most: int


class RedundantCheck(_Strict):
    redundant_calls_at_most: int  # calls repeating an earlier call exactly (same tool, same args)


Check = ToolCheck | WorldCheck | TurnsCheck | RedundantCheck


class Claim(_Strict):
    id: str
    check: Check | None = None
    criterion: str | None = None

    @model_validator(mode="after")
    def _decidable(self):
        if self.check is None and self.criterion is None:
            raise ValueError(f"claim {self.id!r} needs a check, a criterion, or both")
        return self


class UserSpec(_Strict):
    script: list[str] | None = None
    persona: Persona | None = None

    @model_validator(mode="after")
    def _exactly_one(self):
        if (self.script is None) == (self.persona is None):
            raise ValueError("user needs exactly one of: script, persona")
        return self


class Scenario(_Strict):
    id: str
    description: str = ""
    user: UserSpec
    max_turns: int = 10
    claims: list[Claim]
    tags: list[str] = []


def load_scenarios(directory: Path) -> list[Scenario]:
    scenarios = []
    for path in sorted(directory.glob("*.yaml")):
        try:
            scenarios.append(Scenario.model_validate(yaml.safe_load(path.read_text())))
        except Exception as e:
            raise ValueError(f"{path}: {e}") from e
    return scenarios
