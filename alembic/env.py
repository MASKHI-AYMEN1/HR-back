from logging.config import fileConfig
import logging
import sys
import os
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging. If the alembic ini
# does not contain the expected logger sections (e.g. logger_sqlalchemy)
# fall back to a basic logging configuration to avoid KeyError.
try:
    if config.config_file_name and os.path.exists(config.config_file_name):
        fileConfig(config.config_file_name)
    else:
        logging.basicConfig()
except Exception:
    logging.basicConfig()

# add your model's MetaData object here
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.database import Base
from app.models import user
from app.models import profile
from app.models import permission
from app.config import settings

# ensure Alembic uses same DB URL as application
config.set_main_option('sqlalchemy.url', settings.DATABASE_URL)

# target_metadata for 'autogenerate'
target_metadata = Base.metadata


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(config.get_section(config.config_ini_section), prefix='sqlalchemy.', poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
