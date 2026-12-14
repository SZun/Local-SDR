# Receiver discovery and handoff

On December 13, 2026, isolated Chrome sessions opened individual receivers through agent-browser, waited three seconds after navigation, inspected rendered controls and closed the tab. The evidence covers the listed versions and sites only. No listener identity was submitted. Audio, intelligibility, station identity, cross-tab reuse, Edge and Windows remain unverified.

| Network and example | Observation | Consequence |
|---|---|---|
| [KiwiSDR Hasenberg](https://hasenberg01.kiwisdr.ch/?f=14250usb) | Frequency input showed 14250.000 kHz. USB selection was not independently confirmed. [Status](https://hasenberg01.kiwisdr.ch/status) reported active, 0–30 MHz, 1/8 users, a grid and SNR. | Band coverage alone is insufficient. The antenna description emphasized 25.5–30 MHz. The status mode field describes channels, not demodulation. |
| [WebSDR Finland](https://websdr.fi/?tune=14250usb) and [Twente](http://websdr.ewi.utwente.nl:8901/?tune=14250usb) | Both showed 14250.00 kHz and reported USB. Twente offered a separate audio start control and a name prompt. | [WebSDR FAQ](https://www.websdr.org/faq.html) documents kHz and mode links. Label HTTP destinations, explain playback gestures and verify admission requirements before considering a site eligible. |
| [OpenWebRX+ RepublicaOA6](https://sdr.republicaoa6.com/#freq=7100000,mod=lsb) | Version 1.2.118 displayed 7.100 MHz with a 40 m profile and retained LSB in its updated fragment. Audio stream was 0 kbps with a Start control. | The [original URL convention](https://github.com/ha7ilm/openwebrx/issues/21) uses Hz. Test each profile and variant. Do not infer actual playback from a fragment. |
| [OpenWebRX+ Hasenberg](https://hasenberg01.openwebrx.ch/#freq=14250000,mod=usb) | Version 1.2.133 opened a WebSocket, then reported too many clients. | Reachability alone cannot confirm availability. A receiver can fill between review and opening. Keep alternatives accessible. |

## Directory permissions

- The [WebSDR feed](http://websdr.ewi.utwente.nl/~~websdrlistk?v=1&fmt=2&chseq=0) starts with a prior-permission requirement for website and automated use. Exclude this feed pending permission. Linking to individual receivers and republishing a directory are separate issues.
- [Receiverbook](https://www.receiverbook.de/map) returned 1,222 map locations with 714 KiwiSDR, 429 OpenWebRX and 98 WebSDR entries in this snapshot. These counts include receivers of unknown suitability. The map gives locations and URLs. I found no explicit permission for daily extraction and public snapshot redistribution in the [site notice](https://www.receiverbook.de/impressum). A permissive robots file cannot establish these rights.
- [KiwiSDR's landing page](http://kiwisdr.com/public/) required interaction. The [Linkfanel map](http://rx.linkfanel.net/) had an HTTP-only script snapshot of 838 entries in this check. Only two URLs in that snapshot used HTTPS. Read as inert text. Do not execute remote scripts or trust unsigned HTTP data for automatic navigation. The [map code](https://github.com/priyom/dyatlov) license does not by itself establish upstream data rights.
- [Dyatlov static data](https://github.com/priyom/dyatlov/blob/master/static_rx.js) lists three WebSDRs under GPLv3+. Keep the data separate, preserve its license and source, and recheck endpoints before use. Twente was reachable. This dataset cannot establish worldwide coverage.

## Recommended integration criteria

Start with operator-approved entries or separately licensed datasets. Record provenance, permitted status polling, attribution and redistribution rights per source. Obtain authorization for broader feeds before enabling daily ingestion or publishing a static fallback. No permission requests have been sent.

Use verified network-specific URL builders and validated receiver IDs. Restrict server requests to approved public destinations, including after resolution and redirects. Never probe audio connections to estimate load. Distinguish confirmed slots, last observation with age, and unknown capacity. Send only receiver status via subscriptions. Do not auto-open a replacement after confirmation. [Browser cross-origin rules](https://developer.mozilla.org/en-US/docs/Web/API/Window/open) limit detection after handoff.
