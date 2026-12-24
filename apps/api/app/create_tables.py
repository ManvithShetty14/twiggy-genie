from sqlmodel import SQLModel, inspect

from app import models  # noqa: F401  (registers the tables)
from app.db import engine

SQLModel.metadata.create_all(engine)
print(sorted(inspect(engine).get_table_names()))