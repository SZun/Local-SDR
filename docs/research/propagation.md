# Self-hosted HF prediction for the first release

**Prototype VOACAP for sky wave and NTIA LFMF for local ground wave.** Only the ground-wave library has run locally. Sky-wave coverage, model calibration and end-to-end cold latency remain release risks. The [first-release prediction requirement](../backend.md#listening-reliability-171180) still applies even though individual searches can fall back.

## Model choices

| Candidate | Evidence and limits | Packaging decision |
|---|---|---|
| [VOACAP Linux port](https://github.com/jawatson/voacapl) | The [input](https://github.com/jawatson/voacapl/blob/master/tests/p2p/test01.dat) and [reference output](https://github.com/jawatson/voacapl/blob/master/tests/p2p/test01.out) exercise a 2–30 MHz antenna profile, monthly solar input and hourly signal and noise estimates. This fixture leaves 1.8 MHz unverified. | Build with gfortran and generate data at image build time. The [license](https://github.com/jawatson/voacapl/blob/master/LICENSE) describes US government work and Watson's CC0 changes. Exclude the two GPLv3 conversion utilities from the runtime. Preserve notices and check distribution rights for bundled data and dependencies before publishing an image. |
| [ITU-R P.533-14](https://www.itu.int/rec/R-REC-P.533/) | The [ITU study group C implementation](https://github.com/ITU-R-Study-Group-3/ITU-R-HF) documents 1.6–30 MHz, smoothed R12 sunspot numbers, analogue and digital paths, signal power, noise and reliability. This explicitly covers 160 m. | Strong alternative if VOACAP coverage fails. I found no repository-wide license in the [source tree](https://github.com/ITU-R-Study-Group-3/ITU-R-HF/tree/master). Verify code and coefficient permissions before adoption. Check revision parity because the [source comment](https://github.com/ITU-R-Study-Group-3/ITU-R-HF/blob/master/P533/Src/P533/P533.c) still refers to P.533-12. |
| [NTIA LFMF](https://github.com/NTIA/LFMF) | Smooth-earth model covering 0.01–30 MHz. Its [validator](https://github.com/NTIA/LFMF/blob/main/src/ValidateInputs.cpp) accepts 0.001–10,000 km and requires ground properties, refractivity, heights, power and polarization. Terrain and unknown soil limit local confidence. [ITU-R P.368-10](https://www.itu.int/rec/R-REC-P.368) is a ground-wave comparison standard over the same frequency range. | [Python bindings](https://github.com/NTIA/LFMF-python) wrap native code. The [NTIA release](https://github.com/NTIA/LFMF/blob/main/LICENSE.md) provides royalty-free distribution terms and requests credit and notices of changes. Version 1.1.0 of the [wheel](https://pypi.org/project/proplib-lfmf/1.1.0/) inspected locally contained an x86-64 Linux library. Verify the target architecture before choosing a host. |

## Solar and geomagnetic inputs

On 2026-12-13 anonymous reads succeeded for all three feeds below. Refresh shared public inputs outside the search path. Send no search coordinates or identifiers. Validate dates, units, numeric ranges and freshness before use.

- The [VOACAP settings guide](https://www.voacap.com/2023/voacap-windows-input.html) points to [WDC-SILSO's Kalman-filtered McNish–Lincoln file](https://www.sidc.be/SILSO/FORECASTS/KFprediML.txt). Match UTC year and month and read the [forecast column](https://www.sidc.be/SILSO/infoprediKFML) after the colon. Credit WDC-SILSO, Royal Observatory of Belgium, Brussels. [SILSO specifies CC BY-NC 4.0](https://www.sidc.be/SILSO/citations). Keep these data separate from open-source code and confirm noncommercial use before deployment.
- [NOAA's monthly forecast](https://services.swpc.noaa.gov/json/solar-cycle/predicted-solar-cycle.json) returned a different December value for predicted sunspots (80.9 versus SILSO's 64.8). Verify the scale, smoothing and effect on model outputs before substituting feeds. Never silently substitute daily sunspots or radio flux for smoothed sunspot numbers.
- [NOAA's planetary Kp feed](https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json) returned timestamped estimates. Use the [three-hour index](https://www.swpc.noaa.gov/products/planetary-k-index) for a disturbance warning at Kp 5 or above. Omit stale warnings. Keep Kp out of the score until a correction is validated.

## Local timing evidence

On Apple silicon macOS with Python 3.9.6 and proplib-lfmf 1.1.0, eight serial paths gave finite received powers. Each batch used 7.1 MHz, 10 W, 10 m antennas, vertical polarization, refractivity 301, relative permittivity 15, conductivity 0.005 S/m and distances of 1, 2, 5, 10, 20, 30, 50 and 100 km. These are synthetic test inputs.

| Wall time per batch | Median | 95th percentile |
|---|---:|---:|
| 40 fresh Python processes including launch, import and exit | 38.68 ms | 41.47 ms |
| 1,000 batches after import | 0.162 ms | 0.181 ms |

These measurements exclude installation, container startup, network calls, sky wave and scoring. The machine lacked gfortran. No hosted cold start or listening accuracy was measured.

## Validation before release

1. Run the upstream VOACAP fixture first. Test 1.8 MHz explicitly, all supported HF bands, midnight UTC, near-vertical sky wave, distant paths, collocated coordinates and imprecise grids. Reject unsupported inputs and invalid output. Use isolated, disposable in-memory working files and fixed labels because the reference output echoes path inputs.
2. For initial tests assume 10 W and zero additional antenna gain. Use the residential noise default from the [VOACAP setup guide](https://www.voacap.com/setup.html). Vary power, antenna patterns, soil and polarization in sensitivity tests. Compute both mechanisms where applicable. Compare received power only after aligning units, antenna assumptions and noise bandwidth. Validate a relative score against paired listening tests by band, mode, distance and time of day. Keep estimates hidden until validated.
3. Benchmark the full geographically diverse shortlist separately from the eight availability checks. Record warm and idle-start percentiles on the proposed free host, including the entire [five-second search](../requirements.md#first-successful-listen-14-5155). Bound computation by the remaining search deadline. Test malformed files, missing monthly data and worker timeouts. If comparable predictions are unavailable, use the [50/35/15 fallback](../requirements.md#selecting-a-receiver-1118) for the entire shortlist and explain the missing estimate.
