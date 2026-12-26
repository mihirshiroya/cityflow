from decimal import Decimal
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PositiveInt,
    field_validator,
    model_validator,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "config/settings.yml"
State = Literal["available", "assigned", "busy"]


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Revenue(Config):
    positive: set[str] = Field(min_length=1)
    negative: set[str] = Field(min_length=1)
    excluded: set[str] = Field(min_length=1)

    @model_validator(mode="after")
    def disjoint(self):
        if self.positive & self.negative or self.excluded & (
            self.positive | self.negative
        ):
            raise ValueError("Revenue categories must be disjoint")
        return self


class Rejection(Config):
    outcome: Literal["failed", "cancelled"]
    reason: str = Field(min_length=1)


class Settings(Config):
    city: str = Field(min_length=1)
    timezone: str
    currency: str = Field(pattern="^[A-Z]{3}$")
    busy_states: set[State] = Field(min_length=1)
    online_states: set[State] = Field(min_length=1)
    review_rejection: Rejection
    revenue: Revenue
    min_customers: PositiveInt
    price_cap_multiplier: Decimal = Field(ge=1)
    replay_hours: PositiveInt
    stale_hours: PositiveInt
    target_utilization: Decimal = Field(gt=0, le=1)
    terminal_policy: Literal["keep_first_published_and_queue_conflicts"]
    power_bi_capacity: str | None

    @field_validator("timezone")
    @classmethod
    def known_zone(cls, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as error:
            raise ValueError("Unknown time zone") from error
        return value

    @model_validator(mode="after")
    def check_states(self):
        if not self.busy_states <= self.online_states:
            raise ValueError("Busy states must be online")
        return self


def load_settings(path=DEFAULT_PATH):
    return Settings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
