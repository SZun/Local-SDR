# Propagation estimates

The ranking uses a relative score. It has no calibration against listening reports. We hide the component scores from listeners. A missing or invalid estimate on any path disables propagation for the whole comparison.

* Ground wave up to 100 km uses the [NTIA LFMF model](https://github.com/NTIA/LFMF), unmodified via proplib-lfmf 1.1.0. We assume a 10 W transmitter, vertical polarization, antennas 10 m above ground, refractivity 301, relative permittivity 15 and conductivity 0.005 S/m. Received power maps linearly from −130 to −60 dBm with clipping.
* Sky wave uses the F2 critical frequency from [PyIRI](https://pyiri.readthedocs.io/en/stable/api.html) 0.1.7 (MIT, copyright 2023 victoriyaforsythe, [Forsythe et al.](https://doi.org/10.1029/2025SW004853)). We use monthly CCIR climatology for reference year 2026, midway between IG12 0 and 100. The table stores 0.1 MHz units for each UTC hour on a 10° grid. These are model outputs. No station or listener data enter this calculation.
* For each equal great-circle hop at most 3500 km long, estimate maximum usable frequency at its midpoint using the [secant law](https://www.ursi.org/files/CommissionWebsites/INAG/web-70/2009/optimum_antenna_height.pdf) for a spherical 300 km layer. Use the weakest hop. Give frequencies up to 85% of MUF full support, fading linearly to zero at 110%. Use 10 W isotropic free-space loss along the two legs, plus an assumed 10 dB loss per hop. Use the same clipped power scale and take the stronger supported path. These margins and losses are heuristics. Solar disturbances, current solar flux, noise, antenna patterns, terrain, D-layer absorption and sporadic E are unmodeled. Expect particular uncertainty below 3 MHz, on long multihop paths and during storms.

## Regenerate the F2 table

Run the following from the repository root. PyIRI and its scientific dependencies are only needed for regeneration.

```sh
uv run --with pyiri==0.1.7 python - <<'PY'
from pathlib import Path
import numpy as np
import PyIRI

lon, lat = np.meshgrid(np.arange(-180., 180., 10.), np.arange(-90., 91., 10.))
table = bytearray()
for month in range(1, 13):
    f2 = PyIRI.main_library.IRI_monthly_mean_par(
        2026, month, np.arange(24.), lon.ravel(), lat.ravel(), PyIRI.coeff_dir
    )[0]
    values = np.rint(f2["fo"].mean(axis=2) * 10)
    assert np.all((values > 0) & (values < 256))
    table.extend(values.astype("uint8").tobytes())
assert len(table) == 12 * 24 * 19 * 36
Path("services/ranking/fof2.bin").write_bytes(table)
PY
```

## Receiver quality

[KiwiSDR's interface](https://github.com/jks-prv/Beagle_SDR_GPS/blob/master/web/kiwi/kiwi.js) presents SNR as overall and HF readings. The ranking uses the HF reading as a relative quality indicator where available. A provisional 30 dB ceiling maps positive readings to a fraction. Missing or implausible measurements use neutral quality. This measures the receiver environment, not the selected operator's signal strength.
