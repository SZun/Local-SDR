# Call sign to Maidenhead lookup

**Decision recommendation, 2026-12-13.** Begin with Callook for US calls and HamDB for its listed countries, including US fallback. Both returned a usable grid over HTTPS without credentials. **Automatic worldwide resolution remains unverified.** Keep manual input available everywhere. A registered mailing address or profile may differ from the transmitter location. See [station requirements](../requirements.md#finding-the-station-510) and [backend constraints](../backend.md).

## Provider comparison

| Source | Coverage and location evidence | Access and proposed use |
| --- | --- | --- |
| [Callook API and usage terms](https://callook.info/api_reference.php) | US only. Daily FCC snapshots. Callook derives the grid from the mailing address, so even six characters may be approximate. | Explicitly free for public API use. Prefer for US registration estimates because the source and geocoding method are documented. Skip during the daily update (`UPDATING`). Check the current call because former calls can resolve to a different call. |
| [HamDB coverage](https://hamdb.org/about) and [API](https://hamdb.org/api) | Lists Australia, Canada and US daily updates, Germany and Czech Republic monthly. The API guide does not guarantee location precision or explain how grids are derived. | Free without login or stated lookup limits. Identify the project in each request. Use on demand. The guide does not establish a bulk redistribution license. |
| [HamQTH developer guide](https://www.hamqth.com/developers) and [privacy notice](https://www.hamqth.com/privacy) | Community profiles and imported records including US and Czech sources. International candidate with `location.grid`. Coverage and agreement with registered locations need testing. Anonymous DXCC results describe an entity and cannot establish a station grid. | Free authenticated callbook. The guide describes user-owned credentials and requests visible credit plus an invitation to register and update profiles. The privacy notice describes registered users. Confirm that one server account may serve anonymous listeners before enabling it. Protect credentials on the backend. |
| [QRZ XML specification](https://docs.qrz.com/development/xml-spec/) | Supports grid data with varying provenance. | QRZ limits nonsubscriber fields and describes free access as primarily for testing. Exclude from production under the free-account constraint. |

## Read-only checks

The links below use the current Local SDR application ID. Measurements predate the rename.

One HTTPS GET per row, using a sample GitHub Pages Origin header. Times include connection and JSON reading for the first four rows. These are single observations, insufficient for latency guarantees. No accounts were used or profiles saved.

| Request | HTTP | Observed response | Elapsed |
| --- | --- | --- | --- |
| [Callook W1AW](https://callook.info/W1AW/json) | 200 | VALID, current call W1AW, FN31pr | 0.14 s |
| [Callook invalid](https://callook.info/INVALID00000/json) | 200 | INVALID, no grid | 0.21 s |
| [HamDB W1AW](https://api.hamdb.org/W1AW/json/local-sdr) | 200 | OK, matching call, FN31pr | 1.02 s |
| [HamDB invalid](https://api.hamdb.org/INVALID00000/json/local-sdr) | 200 | NOT_FOUND in status, call and grid | 0.40 s |
| [HamQTH W1AW](https://www.hamqth.com/api/v2/callbook/W1AW) | 401 | Anonymous request rejected | — |

Both public JSON APIs returned `Access-Control-Allow-Origin: *` for both probes. Browser execution was not tested. Route through the stateless location service to keep raw profile fields away from the browser. The US checks establish response shape and agreement for one club station only. Verify other countries separately with public club calls and known reference grids.

## Follow-up HTTPS checks

The unversioned HamDB endpoint redirected a VE3OSC request to plain HTTP. The original timings above do not establish end-to-end TLS. Use the [versioned HTTPS endpoint](https://api.hamdb.org/v1/w1aw/json/local-sdr) directly with lowercase calls and reject transport downgrades. Six follow-up requests with redirects disabled returned HTTP 200 and wildcard CORS. W1AW, VE3OSC and DL0DL returned matching calls and grids. VK2WI, OK1KPI and INVALID00000 returned NOT_FOUND. These misses do not establish whether a call is active or a country is supported.

For manual city input, prefer a local city index or separately verified geocoder. The [public Nominatim policy](https://operations.osmfoundation.org/policies/nominatim/) restricts traffic to one request per second and prohibits autocomplete. Keep manual grid and coordinate entry independent of online geocoding.

## Acceptance checks for implementation

1. A valid manual correction takes precedence and skips external lookup. Otherwise query only on **Find receivers**. Send only the normalized call and required application identification to the eligible provider. Suppress request URLs, variables and response bodies in logs and traces, disable caching and discard profiles immediately. Providers see the query and their lookup retention is unverified.
2. Require successful HTTP and JSON responses. For Callook require `status == VALID` and matching `current.callsign` before reading `location.gridsquare`. For HamDB require `hamdb.messages.status == OK` and matching `hamdb.callsign.call` before reading `hamdb.callsign.grid`. Reject missing, placeholder and malformed values. Preserve supported Maidenhead precision and calculate miles from the cell center.
3. Stop at the first trustworthy match. Favor documented registration provenance over additional digits when sources disagree. Allow a correction for this search. Bound total lookup time within the five-second search goal. On misses, timeouts, invalid responses or provider failures, try the next eligible source while time remains. Respect rate limits and explain quota exhaustion.
4. When unresolved, stop progress and immediately offer inline grid entry, city or coordinates with frequency and mode intact. Test fallback with synthetic responses for stale aliases, update windows, invalid grids, quotas, unavailable services and mismatched calls. Verify that no lookup persists.
