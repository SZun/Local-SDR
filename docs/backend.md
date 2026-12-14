# Backend decisions through round 6

Round 6 resolves the earlier ambiguities. The search prepares a recommendation. The listener controls the external handoff.

## Workspace and services (142–153)

- One monorepo using pnpm workspaces and uv. Independent Dockerfiles and a single local startup command using Docker Compose for frontend, services, PostgreSQL and migrations.
- FastAPI GraphQL gateway orchestrates listening. A stateless station location service resolves grids. A receiver service owns discovery, compatibility, availability and tuning links. A fourth, independently deployable ranking service evaluates propagation and scores candidates. Use typed internal REST contracts with Pydantic. Use separate schemas for persistent services in one PostgreSQL instance.
- If separate deployments cannot meet free hosting constraints, co-deploy while retaining service boundaries.
- Use asynchronous Python HTTP and database I/O. Keep time-sensitive service calls request-response. Use RabbitMQ for background tasks without blocking searches on queued work.

## GraphQL (154–162)

- Strawberry code-first gateway without federation. Commit schema and generate TypeScript operations using GraphQL Code Generator. Use a third-party Svelte integration.
- One Find receivers query accepts call sign, frequency, mode, optional grid and receiver preference IDs. Include a transient registration summary for the matching call sign. Return the chosen receiver, up to three alternatives, tuning links, map data and warnings. Cache only stable nonpersonal configuration.
- Stream receiver availability changes through GraphQL subscriptions. Release subscriptions when results are replaced or dismissed. Degrade to timestamped observations if streaming fails.
- Allowlist generated operations and enforce request size and rate limits.

## Persistence (163–170)

- Evaluate Neon first and enable PostGIS if supported. Use SQLAlchemy, Psycopg 3 and Alembic from the first revision.
- Persist receiver identities, network metadata, coordinates, bands, modes, quality, availability and synchronization state. Retain permitted receiver health observations for up to 30 days with automatic cleanup and size limits.
- Keep searches, operator information, listening history, preferences and accounts out of PostgreSQL.
- Validate updates before publication. Keep the last good directory on failure. Deactivate repeatedly missing receivers only after successful refreshes, preserving their IDs.

## Listening reliability (171–180)

- Normalize provider capabilities and deduplicate using reliable identifiers and addresses. Retrieve worldwide directories daily on use only where permitted. Respect access limits.
- Check up to eight top candidates with bounded concurrency, stopping once enough suitable receivers are confirmed. Use per-provider timeouts within the five-second search target. Fall through eligible location providers to manual grid input.
- When the backend fails, offer manual grid entry and the last static directory where feasible. Use a neutral estimate for missing receiver quality and indicate uncertainty.
- Include HF propagation prediction in the first release. Evaluate a recognized model running on our backend against coverage, licensing and latency requirements. Consider both local ground wave and longer ionospheric paths. Use current free solar and geomagnetic data where appropriate to the model. Document conservative assumptions for unknown power and antennas. Score a geographically diverse compatible shortlist, then apply the [ranking weights and fallback](requirements.md#selecting-a-receiver-1118). A prediction is an estimate, never a reception guarantee.

## Security and verification (181–193)

- Only accept known receiver IDs for receiver selection. Validate inputs and directory destinations. Apply quotas and timeouts. Redact search variables from structured logs. No third-party error tracking.
- Scan dependencies and containers. Use a narrowly scoped GitHub App for dispatch if feasible. Keep development documentation local.
- Strongly type Python across all services. Require strict Pyright in CI, explicit function signatures, precise domain and provider types, validated Pydantic boundaries and typed SQLAlchemy mappings. Keep untyped external values out of domain logic. Use Ruff for linting and formatting.
- Use pytest, pytest-asyncio, HTTPX, disposable PostgreSQL with production extensions, provider fixtures and malformed-response tests. Use Hypothesis for geographic math, grid conversion, frequency normalization, ranking and validation.

## Operations (194–200)

- New free accounts are acceptable. Use GitHub Actions for backend deployments regardless of hosting provider. Preserve zero cost and no payment card as mandatory constraints.
- Local and production environments plus temporary free previews where available. Automate verified, safe migrations and internal health checks. No public diagnostics panel.
- Keep privacy and security mandatory. Prioritize zero cost, reliable listening, low maintenance, launch speed, preferred stack and additional features in that order.
