"""Validate the curated public HF directory without contacting any receiver."""

import argparse
import json
import re
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from urllib.parse import urlsplit

DIRECTORY = Path(__file__).resolve().parents[1] / "web/static/directory.json"


def validate_url(url: str) -> None:
    if not re.fullmatch(
        r"https?://(?:[a-z0-9-]+\.)+[a-z]{2,63}(?::[0-9]{1,5})?/[a-zA-Z0-9_./-]*", url
    ):
        raise ValueError("Expected a public HTTP(S) receiver address")
    parsed = urlsplit(url)
    if (
        parsed.port == 0
        or not parsed.hostname
        or parsed.hostname.endswith(
            (".localhost", ".internal", ".local", ".home", ".lan")
        )
    ):
        raise ValueError("Invalid receiver destination")


def validate_receiver(record: dict[str, Any], updated: datetime) -> None:
    base: str = record["baseUrl"]
    validate_url(base)
    if urlsplit(base).path not in ("/", "/index1a.html"):
        raise ValueError("Unsupported receiver path")
    validate_url(record["source"])
    if not re.fullmatch(r"[a-z0-9-]{1,80}", record["id"]):
        raise ValueError("Invalid receiver ID")
    if record["network"] not in ("KiwiSDR", "WebSDR", "OpenWebRX"):
        raise ValueError("Unknown network")
    if record["statusUrl"] is not None and (
        record["network"] != "KiwiSDR" or record["statusUrl"] != base + "status"
    ):
        raise ValueError("Unsupported status endpoint")
    for field in ("name", "antenna", "review"):
        if not isinstance(record[field], str) or not record[field].strip():
            raise ValueError(f"Missing {field}")
    if date.fromisoformat(record["reviewedOn"]) > updated.date():
        raise ValueError("Review date after publication")
    if (
        record.get("restricted", False) is not False
        or type(record["automatic"]) is not bool
    ):
        raise ValueError("Invalid receiver access")
    for field, bound in (("lat", 90), ("lon", 180)):
        value = record[field]
        if type(value) not in (float, int) or not -bound <= value <= bound:
            raise ValueError("Invalid receiver coordinates")
    low, high = record["minHz"], record["maxHz"]
    if (
        type(low) is not int
        or type(high) is not int
        or not 0 <= low < high <= 30_000_000
    ):
        raise ValueError("Invalid HF coverage")
    modes: list[str] = record["modes"]
    if (
        not isinstance(record["modes"], list)
        or not modes
        or len(set(modes)) != len(modes)
        or not set(modes) <= {"AM", "LSB", "USB", "FM", "CW"}
    ):
        raise ValueError("Invalid receiver modes")


def load_directory(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    updated = datetime.fromisoformat(data["updatedAt"])
    if updated.tzinfo != UTC or updated > datetime.now(UTC):
        raise ValueError("Invalid UTC publication date")
    receivers: list[dict[str, Any]] = data["receivers"]
    if not receivers or not isinstance(data["receivers"], list):
        raise ValueError("Missing receiver list")
    for receiver in receivers:
        validate_receiver(receiver, updated)
    for key in ("id", "baseUrl"):
        if len({receiver[key] for receiver in receivers}) != len(receivers):
            raise ValueError(f"Duplicate {key}")
    return data


def refresh(path: Path, candidate: Path | None = None) -> bool:
    """Publish only reviewed metadata for existing links. Leave age intact otherwise."""
    current = load_directory(path)
    if candidate is None:
        return False
    new = load_directory(candidate)
    if datetime.fromisoformat(new["updatedAt"]) <= datetime.fromisoformat(
        current["updatedAt"]
    ):
        raise ValueError("Candidate must be newer")
    editable = {"antenna", "minHz", "maxHz", "lat", "lon", "modes", "reviewedOn"}
    previous: dict[str, dict[str, Any]] = {r["id"]: r for r in current["receivers"]}
    for record in new["receivers"]:
        old = previous.pop(record["id"], None)
        if old is None or old | {key: record[key] for key in editable} != record:
            raise ValueError(
                "Changes to receiver identities or access require code review"
            )
        if record["reviewedOn"] < old["reviewedOn"]:
            raise ValueError("Receiver review cannot move backwards")
    if previous or set(new) != {"receivers", "updatedAt"}:
        raise ValueError("Incomplete or unexpected directory content")
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write((json.dumps(new, indent=2, ensure_ascii=False) + "\n").encode())
    try:
        temporary.chmod(path.stat().st_mode & 0o777)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--candidate", type=Path, help="Local, reviewed directory JSON")
    args = parser.parse_args()
    if args.candidate and not args.refresh:
        parser.error("--candidate requires --refresh")
    try:
        if args.refresh:
            if refresh(DIRECTORY, args.candidate):
                print("Published reviewed receiver metadata")
            else:
                print(
                    "No permitted feed or candidate available. Retaining current snapshot."
                )
        directory = load_directory(DIRECTORY)
        print(f"{len(directory['receivers'])} receivers validated")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
