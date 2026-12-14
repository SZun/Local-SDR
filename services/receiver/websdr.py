def tune(hz: int, mode: str) -> str:
    return f"?tune={hz / 1000:.3f}".rstrip("0").rstrip(".") + mode.lower()
