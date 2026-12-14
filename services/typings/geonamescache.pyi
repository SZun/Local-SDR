from typing import TypedDict

class City(TypedDict):
    name: str
    countrycode: str
    latitude: float
    longitude: float

class GeonamesCache:
    def get_cities(self) -> dict[str, City]: ...
