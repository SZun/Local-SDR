import re

GRID = r"^[A-R]{2}[0-9]{2}(?:[A-X]{2}(?:[0-9]{2}(?:[A-X]{2})?)?)?$"


def center(grid: str) -> tuple[float, float]:
    grid = grid.upper()
    if not re.fullmatch(GRID, grid):
        raise ValueError("Invalid Maidenhead locator")
    lat, lon, size = -90.0, -180.0, 180.0
    for offset, base in zip(range(0, len(grid), 2), [18, 10, 24, 10, 24], strict=False):
        size /= base
        start = ord("0" if base == 10 else "A")
        lon += 2 * size * (ord(grid[offset]) - start)
        lat += size * (ord(grid[offset + 1]) - start)
    return lat + size / 2, lon + size
