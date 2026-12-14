# Local SDR

[Open the listening site](https://szun.github.io/Local-SDR/)

Hear a weak station through a public receiver near the station's estimated location.

1. Enter the frequency shown on your radio. For example, 14.250 MHz and 14250 kHz mean the same thing.
2. Enter the station's call sign. Check the mode and choose **Find receivers**.
3. Check the map and choose a receiver. **Open SDR** sends you to its site. Press Play or Start there if needed. If a site refuses the connection, return to this tab and choose **Couldn’t connect? Skip this receiver**. Confirm with **Open SDR** to keep the frequency and mode. The skip lasts for this search only.

Try W1AW and 14.250 MHz USB to test the controls. This example makes no claim that W1AW is on that frequency. Use a station you can hear now to test actual reception. A registered grid may differ from the station's current location. Correct it with a grid such as FN31pr, decimal latitude and longitude, or a unique city and two-letter country code.

The station summary shows the registered person or club and locality when available. A marker estimates the station location from the center of its grid. The map opens on the station area with Maidenhead squares visible. Choose **Station** to zoom in, **Fit all** for the receiver overview, or **Grid** to hide or show the squares. Registration details disappear when you edit the search.

## What runs where

- The static website works without backend credentials. It makes direct HTTPS requests to Callook and HamDB for station location. It ranks compatible entries from a small independently reviewed [directory](web/static/directory.json) by distance. Live occupancy, quality and propagation require the backend. The city index and fallback country outlines are bundled. The color street map uses Leaflet and [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Map requests disclose the visible area, your IP address and the site origin to the tile server. They omit the name and call sign.
- The full local stack runs four FastAPI services, PostGIS and RabbitMQ. GraphQL provides ranking and live status where supported. The [propagation model](services/ranking/MODEL.md) is experimental. Predictions can differ substantially from what you hear.
- No accounts, analytics, search history or transmission. Provider requests disclose the queried call sign to those services. Opening a receiver discloses your connection and tuning information to its operator. HTTP-only receivers use unencrypted links. Favorites and exclusions are stored only in your browser. Backend searches send their receiver IDs transiently to apply those preferences.

## Run locally

Install Docker Desktop with Compose. If you have an existing installation, stop the previous stack before starting Local SDR. To reuse its database, find the volume with `docker volume ls --filter label=com.docker.compose.volume=stations` and set `STATIONS_VOLUME` to its name in the repository’s local `.env` file. New installations use `local-sdr_stations`.

Run from the repository root.

```sh
docker compose up --build -d --wait
```

Open [the local app](http://127.0.0.1:5173/). Stop it with `docker compose down`. The named database volume survives. The PostGIS image uses amd64 emulation on Apple silicon. Loopback-only development ports are 5173, 8000, 55439 and 55679. Use the same shared Python image for all four services. Without the internal service URL variables the gateway calls the same modules in process.

## Development checks

Use Python 3.12 with uv, Node 24 and pnpm 12.23.0. From the repository root run the following once for a new local test database.

```sh
docker compose up -d --wait db queue
docker compose exec -T db createdb -U postgres radio_test
uv sync --locked
pnpm --dir web install --frozen-lockfile
pnpm --dir web exec playwright install chromium
node web/node_modules/husky/bin.js .husky
```

Run the checks with the disposable database. Never point integration tests at real application storage.

```sh
export DATABASE_URL=postgresql://postgres:local-only@127.0.0.1:55439/radio_test
export AMQP_URL=amqp://radio:local-only@127.0.0.1:55679/
uv run alembic upgrade head
uv run pytest -q
uv run pyright
uv run ruff check
uv run ruff format --check
pnpm --dir web exec graphql-codegen --config codegen.ts
pnpm --dir web check
pnpm --dir web lint
pnpm --dir web exec vitest run --coverage
pnpm --dir web e2e
PUBLIC_BASE_PATH=/Local-SDR pnpm --dir web build
```

## Website checks

The public site filters receivers before ranking. GitHub Actions checks the reviewed landing pages every 15 minutes and at publication. The schedule can be delayed. Only receiver IDs and timestamps are published on the receiver-health branch. The browser requests that report on each directory search and uses the newest matching report available, including one bundled with the site. A warning appears after 45 minutes. The full backend checks up to eight shortlisted websites at search time. Run `uv run python -m scripts.websites` to inspect the report locally.

Checks request the landing page without connecting to audio. A successful HTML response does not guarantee a free slot, audio, or a connection from another network. The app cannot read another site's connection error in the receiver tab. The skip control lets you recover without changing your saved preferences.

## Operations

GitHub Actions builds Pages on passing main pushes. The site uses directory mode unless the repository variable PUBLIC_API_URL points to an HTTPS gateway ending in /graphql. Use the same URL at build time locally to enable the full transport. Set ALLOWED_ORIGINS on the gateway to the exact browser origins, including https://szun.github.io for Pages. Do not put secrets in public variables.

Optional hosting uses the root Dockerfile. Set DATABASE_URL to a TLS PostgreSQL service with PostGIS and AMQP_URL to the private broker URL. Only set the RAILWAY_SERVICE variable and RAILWAY_TOKEN secret on a verified free project. The backend workflow builds and scans the image before optional deployment. See [hosting limits](docs/research/hosting.md). No provider account is provisioned by these commands.

With a database and a server-only SDR_DISPATCH_TOKEN scoped to Actions write for this repository, the first visit each Chicago day can dispatch the directory workflow. A failed dispatch can retry after 15 minutes. The workflow validates the last reviewed snapshot. No bulk feed is currently authorized. For new metadata, prepare a newer reviewed file and run `uv run python scripts/catalog.py --refresh --candidate reviewed.json`, review the diff and publish through main. Changes to receiver identities or links require editing and rechecking the curated entries. Never distribute scraped data without permission.

## Sources

Original software is MIT licensed. External data retain their own terms. [GeoNames](https://www.geonames.org/) city names and coordinates under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) were selected and rounded from geonamescache by scripts/cities.py. Geography uses [Natural Earth](https://www.naturalearthdata.com/) via world-atlas. The ranking service uses [NTIA LFMF](https://github.com/NTIA/LFMF) and PyIRI reference outputs. See the [model notes](services/ranking/MODEL.md) and [research report](docs/research/feasibility.md) for assumptions and limitations.
