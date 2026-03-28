import os
from sqlalchemy import inspect
from app.db.session import engine
from app.db.base import Base
from app.models import user, friend, post, points_log, donation  # noqa: F401


def main():
    insp = inspect(engine)
    if insp.has_table("user"):
        print("Tables already exist. Skipping create_all().")
    else:
        print("Creating tables...")
        Base.metadata.create_all(bind=engine)
        print("Done")


if __name__ == "__main__":
    main()

