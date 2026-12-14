# Local SDR

Approved design • December 13, 2026

## Listening experience

The listener hears a weak station and already knows its frequency. The selected [C — Frequency first prototype](../../prototypes/receiver-prototype.html) gives the radio dial reading the largest type on the page. Keep the compact monochrome header, waveform logo, theme toggle and help. Remove layout comparison controls and sample data in production.

1. Show the frequency field first in both visual and keyboard order. Display units alongside the value. Normalize 14250 kHz and 14.250 MHz to the same tuning frequency without discarding sub-kHz precision. Reject ambiguous inputs with an inline correction. Suggest a mode until the listener chooses one.
2. Put call sign and mode below the dial. Enter in either text field submits **Find receivers**. Validate both fields first. Only a deliberate search sends the call sign to the location service.
3. Show an accessible progress bar and announce real search stages. Use indeterminate progress during work of unknown duration. Retain all entries if a provider fails. Offer a grid, city or coordinates inline when location fails. Show the matching registered operator or club and locality for the current search only. Label manual locations separately.
4. Compact the tuning controls above a map on the left and a selectable list on the right. Present the recommendation with its reason and up to three alternatives. Include distances in miles, expandable technical details, inline favorites, exclusions and restore. Use the approved Option C map layout. Open the larger color map on the station area, with its call sign and locality labeled and Maidenhead squares visible. Support pan, zoom and a Fit all button for the receiver overview. All actions remain available without it.
5. Keep the selected receiver and tuning summary beside **Open SDR**. Only this action opens the external receiver. If availability changes, preserve the listener’s choice, explain any conflict and require confirmation before opening another receiver. Try Next Receiver preserves the tuning and reuses the tab when supported. Explain playback gestures if needed.

## Data flow and failure behavior

Use the [engineering decisions](../../engineering.md) and [backend contracts](../../backend.md). Static SvelteKit on Pages uses Apollo Client through a Svelte 5 integration. Strawberry exposes one search query and live receiver availability subscriptions. A FastAPI gateway coordinates typed location, receiver and ranking services. Keep searches in transient state, redact logs and disable search caching. Cancel obsolete requests and subscriptions when inputs change. Ignore late results from prior searches.

Resolve the target grid, filter unsupported or restricted receivers, check a bounded shortlist and rank viable candidates. Start with 30% proximity, 30% propagation, 30% quality and 10% capacity. If comparable propagation estimates fail, use 50% proximity, 35% quality and 15% capacity across the entire shortlist. Clearly label unknown status and manual tuning. A missing status update cannot justify switching the selected receiver.

Coordinate the first daily refresh in America/Chicago through PostgreSQL and GitHub Actions. Keep the last validated, authorized directory available with its age. Isolate RabbitMQ failures from searches and refreshes. If the backend fails, use manual location and a static directory where available. If no permitted candidates exist, explain the limitation and allow retry.

## Release checks

- Test keyboard-only entry, manual mode preservation, normalization, validation, accessible progress and explicit handoff. Verify Chrome and Edge on Windows and macOS at normal and enlarged text sizes. Target WCAG 2.2 AA.
- Measure warm and idle-start search time against five seconds to reviewable results. Exclude the listener's decision time and third-party page loading.
- Exercise stale updates, busy receivers, blocked popups, failed lookups, missing propagation, quota exhaustion and broker loss. Verify no query history or personal profiles persist.
- Follow the [feasibility report](../../research/feasibility.md) before release. Require authorized directory access, tested free hosting, calibrated model coverage and live listening checks. The prototype demonstrates the interaction with simulated results only.
