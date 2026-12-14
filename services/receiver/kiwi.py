from datetime import UTC, datetime

from .status import Observation


def tune(hz: int, mode: str) -> str:
    mode = "nbfm" if mode == "FM" else mode
    return f"?f={hz / 1000:.3f}".rstrip("0").rstrip(".") + mode.lower()


def hf_quality(pair: str) -> float | None:
    """Kiwi advertises overall and HF SNR, in dB. Ignore uninitialized readings."""
    try:
        _, hf = pair.split(",")
        db = int(hf)
    except ValueError:
        return None
    return min(1.0, db / 30) if 0 < db <= 100 else None


def parse_status(id: str, body: str) -> Observation:
    fields = {k: v for line in body.splitlines() for k, _, v in [line.partition("=")]}
    now = datetime.now(UTC).isoformat()
    if fields.get("status") in ("offline", "down", "private"):
        return Observation(id=id, availability="offline", checked_at=now)
    try:
        total, used = int(fields["users_max"]), int(fields["users"])
        if (
            fields.get("status") == "active"
            and 0 <= used <= total
            and 1 <= total <= 1024
        ):
            return Observation(
                id=id,
                availability="available" if used < total else "full",
                free_slots=total - used,
                quality=hf_quality(fields.get("snr", "")),
                capacity=(total - used) / total,
                checked_at=now,
            )
    except (KeyError, ValueError):
        pass
    return Observation(id=id)
