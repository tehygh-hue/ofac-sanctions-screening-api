"""Request models (Pydantic v2) for the US Sanctions & OFAC SDN Screening API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .screening import ENTITY_TYPES, MAX_BATCH_SIZE


def _clean_name(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        raise ValueError("`name` must not be blank.")
    if len(text) > 300:
        raise ValueError("`name` is too long (max 300 characters).")
    return text


def _clean_entity_type(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    if text not in ENTITY_TYPES:
        raise ValueError("`entity_type` must be one of: individual, entity, vessel, aircraft.")
    return text


def _clean_program(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip().upper()
    return text or None


class ScreenRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "examples": [
                {
                    "summary": "Screen an individual against the OFAC SDN list",
                    "value": {"name": "Vladimir Putin"},
                },
                {
                    "summary": "Screen a company name with fuzzy matching, top 10 matches",
                    "value": {"name": "Gazprombank", "limit": 10},
                },
                {
                    "summary": "Screen only against Russia-related programs, entities only",
                    "value": {"name": "Sberbank of Russia PJSC", "entity_type": "entity", "program": "RUSSIA-EO14024"},
                },
                {
                    "summary": "Screen a crypto wallet address (digital currency address)",
                    "value": {"name": "TNiq9AXBp9EjUqhDhrwrfvAA8U3GUQZH81"},
                },
                {
                    "summary": "Screen a vessel by IMO number",
                    "value": {"name": "7406784", "entity_type": "vessel"},
                },
            ]
        },
    )

    name: str = Field(
        ...,
        max_length=300,
        description=(
            "Name to screen: individual, company, vessel, aircraft, alias, digital currency "
            "(crypto wallet) address, vessel IMO number (7 digits) or call sign. Fuzzy "
            "matching is applied automatically."
        ),
    )
    entity_type: str | None = Field(
        None,
        description="Optional SDN type filter: `individual`, `entity`, `vessel` or `aircraft`.",
    )
    program: str | None = Field(
        None,
        max_length=80,
        description=(
            "Optional OFAC program filter (exact code or prefix, e.g. `RUSSIA-EO14024`, "
            "`SDGT`, `DPRK`, `IRAN` matches IRAN-* programs). See GET /v1/programs."
        ),
    )
    min_score: int = Field(
        60,
        ge=0,
        le=100,
        description="Minimum `match_score` (0–100) for a hit to be returned (default 60).",
    )
    limit: int = Field(
        5,
        ge=1,
        le=25,
        description="Maximum matches to return (default 5, max 25). `match_count` still reports the total.",
    )
    include_aliases: bool = Field(
        True,
        description="Match against SDN aliases (aka/fka/nka from alt.csv) as well as the primary name (default true).",
    )

    @field_validator("name", mode="before")
    @classmethod
    def _name(cls, v: Any) -> Any:
        return _clean_name(v)

    @field_validator("entity_type", mode="before")
    @classmethod
    def _entity_type(cls, v: Any) -> Any:
        return _clean_entity_type(v)

    @field_validator("program", mode="before")
    @classmethod
    def _program(cls, v: Any) -> Any:
        return _clean_program(v)


class BatchScreenRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "examples": [
                {
                    "summary": "Batch-screen three counterparties (max 50 names per call)",
                    "value": {"names": ["Vladimir Putin", "Gazprombank", "Acme Trading LLC"]},
                },
                {
                    "summary": "Batch-screen a supplier list, entities only, top 5 each",
                    "value": {
                        "names": ["Sberbank", "Rosneft", "Huawei"],
                        "entity_type": "entity",
                        "limit": 5,
                    },
                },
                {
                    "summary": "Batch-screen against Iran-related programs only",
                    "value": {
                        "names": ["Bank Markazi", "National Iranian Oil Company"],
                        "program": "IRAN",
                    },
                },
            ]
        },
    )

    names: list[str] = Field(
        ...,
        min_length=1,
        max_length=MAX_BATCH_SIZE,
        description=f"List of 1–{MAX_BATCH_SIZE} names/addresses to screen (each max 300 characters).",
    )
    entity_type: str | None = Field(
        None,
        description="Optional SDN type filter applied to every name: `individual`, `entity`, `vessel` or `aircraft`.",
    )
    program: str | None = Field(
        None,
        max_length=80,
        description="Optional OFAC program filter (exact code or prefix) applied to every name.",
    )
    min_score: int = Field(
        60,
        ge=0,
        le=100,
        description="Minimum `match_score` (0–100) for a hit to be returned (default 60).",
    )
    limit: int = Field(
        3,
        ge=1,
        le=25,
        description="Maximum matches returned per name (default 3, max 25).",
    )
    include_aliases: bool = Field(
        True,
        description="Match against SDN aliases (aka/fka/nka) as well as the primary name (default true).",
    )

    @field_validator("names", mode="before")
    @classmethod
    def _names(cls, v: Any) -> Any:
        if v is None:
            return v
        if isinstance(v, str):
            raise ValueError("`names` must be a JSON array of strings.")
        if not isinstance(v, (list, tuple)):
            raise ValueError("`names` must be a JSON array of strings.")
        out: list[str] = []
        for item in v:
            text = str(item).strip() if item is not None else ""
            if not text:
                raise ValueError("`names` must not contain blank entries.")
            if len(text) > 300:
                raise ValueError("Each name in `names` must be at most 300 characters.")
            out.append(text)
        return out

    @field_validator("entity_type", mode="before")
    @classmethod
    def _entity_type(cls, v: Any) -> Any:
        return _clean_entity_type(v)

    @field_validator("program", mode="before")
    @classmethod
    def _program(cls, v: Any) -> Any:
        return _clean_program(v)
