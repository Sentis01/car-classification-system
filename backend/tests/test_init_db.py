from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.init_db import init_db
from app.db.session import Base
from app.models import ProbabilityClass


def test_seed_does_not_overwrite_existing_knowledge_base() -> None:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with session_factory() as db:
        init_db(db)
        db.add(ProbabilityClass(name="Экспертный класс"))
        db.commit()

        init_db(db)

        class_names = {item.name for item in db.query(ProbabilityClass).all()}
        assert "Экспертный класс" in class_names
