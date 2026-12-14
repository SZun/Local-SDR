from alembic import op

revision = "001"
down_revision = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE SCHEMA receiver")
    op.execute("""CREATE TABLE receiver.station (
      id text PRIMARY KEY, record jsonb NOT NULL,
      position geography(Point,4326) NOT NULL, published text NOT NULL,
      missed int NOT NULL DEFAULT 0)""")
    op.execute("CREATE INDEX station_position ON receiver.station USING gist(position)")
    op.execute("""CREATE TABLE receiver.observation (
      id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      station text REFERENCES receiver.station(id), availability text NOT NULL,
      slots integer, observed_at timestamptz NOT NULL DEFAULT now())""")
    op.execute("CREATE INDEX observations_expiry ON receiver.observation(observed_at)")
    op.execute("""CREATE TABLE receiver.refresh (
      day date PRIMARY KEY, lease_until timestamptz NOT NULL, done boolean NOT NULL DEFAULT false)""")
