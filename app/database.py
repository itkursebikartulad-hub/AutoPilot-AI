
from sqlmodel import SQLModel, create_engine, Session

from app.config import settings
from app import models


# SQLite-ისთვის საჭიროა სპეციალური პარამეტრი
connect_args = {}

if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {
        "check_same_thread": False
    }


# მონაცემთა ბაზასთან კავშირი
engine = create_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args=connect_args
)


# ყველა მოდელის ცხრილის შექმნა
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


# მონაცემთა ბაზის სესია
def get_session():
    with Session(engine) as session:
        yield session
