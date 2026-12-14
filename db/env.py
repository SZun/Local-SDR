import os

from alembic import context
from sqlalchemy import create_engine

from services.store import db_url

with create_engine(db_url(os.environ["DATABASE_URL"])).begin() as connection:
    context.configure(connection=connection)
    context.run_migrations()
