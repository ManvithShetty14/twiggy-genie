from sqlmodel import SQLModel, inspect

from apps.api.app import models  # noqa: F401
from apps.api.app.db import engine

SQLModel.metadata.create_all(engine)
print(sorted(inspect(engine).get_table_names()))