"""A small, safe schema upgrader.

``create_all`` only creates tables that are missing; it never changes a table
that already exists. This module closes that gap for the common case of a new
release adding things:

* missing tables are created,
* missing columns are added (they must be nullable, so old rows stay valid),
* missing indexes are created.

It never drops, renames or rewrites anything. For bigger changes (renaming a
column, changing a type) use a full migration tool such as Alembic.
"""

import logging

from sqlalchemy import inspect, text
from sqlmodel import SQLModel

logger = logging.getLogger(__name__)


def upgrade_schema(engine) -> None:
    SQLModel.metadata.create_all(engine)

    preparer = engine.dialect.identifier_preparer
    inspector = inspect(engine)

    with engine.begin() as connection:
        for table in SQLModel.metadata.sorted_tables:
            existing = {column["name"] for column in inspector.get_columns(table.name)}

            for column in table.columns:
                if column.name in existing:
                    continue

                if not column.nullable:
                    raise RuntimeError(
                        f"Cannot add required column {table.name}.{column.name} "
                        "to an existing table. Make it nullable or migrate "
                        "the database by hand."
                    )

                column_type = column.type.compile(dialect=engine.dialect)

                connection.execute(
                    text(
                        f"ALTER TABLE {preparer.quote(table.name)} "
                        f"ADD COLUMN {preparer.quote(column.name)} {column_type}"
                    )
                )

                logger.info("Added column %s.%s", table.name, column.name)

    # Indexes on the columns we may just have added.
    inspector = inspect(engine)

    for table in SQLModel.metadata.sorted_tables:
        existing_indexes = {index["name"] for index in inspector.get_indexes(table.name)}

        for index in table.indexes:
            if index.name not in existing_indexes:
                index.create(engine)
