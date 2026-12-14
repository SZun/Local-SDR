"""Public registration fields for a single receiver search."""

import re

from pydantic import BaseModel


class StationInfo(BaseModel):
    name: str
    locality: str
    license_class: str
    source: str


def clean(value: object) -> str:
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return (
        text
        if len(text) <= 120
        and text.lower() not in {"unknown", "not_found", "n/a", "null"}
        else ""
    )


def city(value: object) -> str:
    name = clean(value)
    if re.search(r"[\d@]", name):
        return ""
    return name.title() if name.isupper() else name


def us_class(value: object) -> str:
    code = clean(value).upper()
    for label in ("Extra", "Advanced", "General", "Technician", "Novice"):
        if code in {label[0], label.upper()}:
            return label
    return ""


def callook(name: object, line: object, license_code: object) -> StationInfo:
    match = re.fullmatch(
        r"([^,]+),\s*([A-Za-z]{2})(?:\s+\d{5}(?:-\d{4})?)?", clean(line)
    )
    town = city(match[1]) if match else ""
    return StationInfo(
        name=clean(name),
        locality=f"{town}, {match[2].upper()}" if town and match else "",
        license_class=us_class(license_code),
        source="Callook",
    )


def hamdb(
    first: object,
    last: object,
    town: object,
    region: object,
    country: object,
    license_code: object,
) -> StationInfo:
    given, place, state, nation = (
        clean(first),
        city(town),
        clean(region),
        clean(country),
    )
    us = nation.upper() in {"US", "USA", "UNITED STATES", "UNITED STATES OF AMERICA"}
    if not all(c.isalpha() or c in " .'-" for c in state):
        state = ""
    return StationInfo(
        name=f"{given} {clean(last)}".strip()
        if given or place or " " in clean(last)
        else "",
        locality=", ".join(
            filter(None, [place, state, "" if us and place else nation])
        ),
        license_class=us_class(license_code) if us else clean(license_code).upper(),
        source="HamDB",
    )
