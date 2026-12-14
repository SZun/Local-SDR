def tune(hz: int, mode: str) -> str:
    mode = "nfm" if mode == "FM" else mode
    return f"#freq={hz},mod={mode.lower()}"
