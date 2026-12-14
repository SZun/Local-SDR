from enum import IntEnum

class Polarization(IntEnum):
    Vertical = 1

class Result:
    P_rx__dbm: float

def LFMF(
    h_tx__meter: float,
    h_rx__meter: float,
    f__mhz: float,
    P_tx__watt: float,
    N_s: float,
    d__km: float,
    epsilon: float,
    sigma: float,
    pol: Polarization,
) -> Result: ...
