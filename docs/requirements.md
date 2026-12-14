# Local SDR

Product decisions through round 6. See [engineering decisions](engineering.md) and [feasibility notes](research/feasibility.md).

## First successful listen (1–4, 51–55)

The sole intended user is a listener who already hears a weak or distant station on a physical radio.
1. Enter the known frequency and call sign, review the suggested mode and select **Find receivers**.
2. Display an accessible progress bar with short status text as location, candidate selection, availability and ranking complete. Report real completed stages. Use an indeterminate bar when progress is unknown. Never delay results for animation. Stop progress on failure or when manual input is needed.
3. Review the recommendation and up to three alternatives. Allow manual selection. Neither search completion nor a live update opens a tab.
4. Select **Open SDR** to launch the chosen receiver tuned in a new tab. Preserve tuning details when choosing an alternative after launch.

Target five seconds from Find receivers to reviewable results under normal conditions. Exclude human review time. Measure Open SDR to handoff and external load time separately. Validate integrations before full interface design. Evaluate and support all compatible providers from the outset.

## Finding the station (5–10)

- Support worldwide ordinary call signs. Use the registered location at the best available Maidenhead precision. Measure from the grid center in miles. Prefer community-maintained data. On Find receivers, show the call sign, registered person or club, city and state or region, country where useful, grid, license class and source when available. Keep this separate from the receiving site. Omit street addresses, postal codes and contacts. Do not autocomplete personal data or cache lookups. When sources disagree, use the most trustworthy and allow a per-search grid correction. Actual transmission may be elsewhere.
- If lookup fails, offer inline grid entry immediately, with city or coordinates as alternatives. Keep tuning inputs intact. No standalone location search or special handling for portable or special call signs.

## Selecting a receiver (11–18)

- Include KiwiSDR, WebSDR and OpenWebRX plus other compatible public networks. Prefer HTTPS and label HTTP-only links. Offer receivers lacking automatic tuning as manual fallbacks. Exclude paid, password-protected, and registration-only receivers.
- Check availability on search and update results through GraphQL subscriptions where supported, independently of the daily directory. If a selection becomes unavailable, explain the change and require confirmation of any replacement.
- Automatically skip known full or unavailable receivers and explain the switch. After handoff, keep Try Next Receiver available and reuse the receiver tab where supported.
- Explain why the recommendation won, even when a farther receiver wins. Put technical details including distance, network, antenna, signal quality, capacity, coverage and status time in an expandable section when available.
- Provide inline favorite and exclude controls plus a discreet restore action. Store receiver preferences locally. Exclusions last until reversed. Favorites break ties between compatible receivers. No maximum distance.
- Start with 30% proximity, 30% predicted HF propagation, 30% receiver quality and 10% free capacity. Validate with listening tests. If prediction fails, fall back to the earlier 50% proximity, 35% quality and 15% capacity ranking. Show predicted reception in details only when validated. Prefer trustworthy band-specific measurements. Keep unknown availability eligible below comparable confirmed options.

## Tuning and listening (19–30)

- Require frequency. Accept MHz or kHz, including explicit units. Show the normalized value before launch and flag ambiguous inputs. For example, 14.250 and 14250 both mean 14.250 MHz. Cover all HF amateur bands and all receiver-supported modes. Suggest mode by frequency and allow manual changes.
- Start audio where permitted. Provide guidance when playback requires interaction. Try Next Receiver preserves frequency and mode during this search.
- After location resolution, show a full-color street map with a switchable Maidenhead grid visible by default, large zoom controls and station and overview buttons. Show a map with the target, highlighted recommendation, connecting line and up to three alternatives. Open centered on the station with the call sign and registered locality on its marker. Fit all shows every receiver on demand. Support pan and zoom and keep selection outside the map. No custom player, waterfall, signal meter, or automatic frequency discovery.

## Interface and scope (31–42)

- Design for a basic web user on Chrome and Edge on Windows and macOS. Combine a modern HF radio frequency display and tactile controls with minimalist monochrome Material Design 3 styling inspired by Vercel. Include dark mode, large text and controls, strong contrast, keyboard navigation, and accessible labels.
- Use the selected [C — Frequency first](prototypes/receiver-prototype.html) layout. Keep the main desktop workflow on one screen with a prominent frequency input followed by call sign and mode. Enter submits Find receivers from either text field. Open SDR requires a separate deliberate action. Follow the system theme by default with a small header toggle. Use one original minimalist radio-wave logo for the header, repository and favicon and use Local SDR as the display name and Local-SDR as the repository name. Include short inline help. No settings or diagnostics panels.
- No app accounts, saved tuning settings, search history, favorite operators, saved nets, share links, or physical radio integration.

## Delivery (43–50)

Public open-source website hosted on GitHub Pages. Strictly zero cost. Free provider registration is acceptable. The existing QRZ account is free. No analytics or server-side search retention by the app. No credit card or automatic billing. If a free quota runs out, explain the limitation and keep available fallbacks working.
