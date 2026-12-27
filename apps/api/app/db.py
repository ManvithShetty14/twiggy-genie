from sqlmodel import Session, create_engine

from apps.api.app.config import settings

url = settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(
    url,
    pool_pre_ping=True,
    connect_args={"prepare_threshold": None},
)


def get_session():
    with Session(engine) as session:
        yield session