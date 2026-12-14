# Search and handoff

The SvelteKit page validates frequency in integer Hz, call sign and mode. The page owns cancellation and results. The receiver review owns selection and the external tab. Map loading is optional and deferred. Preferences contain station IDs, never search terms.

The API client uses generated GraphQL operations, cache-free search and a disposable availability subscription. With no gateway or on transport failure, the static client consults HTTPS callbooks or parses a manual grid and ranks compatible snapshot entries by distance. Production uses operator URLs and the signed-off directory, never prototype results.

The gateway orchestrates the stateless location service, receiver capabilities and status checks, and independent ranking. Internal REST and colocated calls share typed contracts. PostgreSQL holds versioned receiver records, positions, observation history and refresh leases. RabbitMQ carries maintenance work independently of the synchronous search. Read the [model notes](../services/ranking/MODEL.md) before interpreting scores.

[Operations and test commands](../README.md) · [Decisions](adr/) · [Public data investigation](research/receivers.md)
