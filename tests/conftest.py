import os
import tempfile
import pytest

from app import create_app
from models import db


@pytest.fixture(scope="session")
def test_db_path():
    fd, path = tempfile.mkstemp(prefix="landlord_test_", suffix=".db")
    os.close(fd)
    # Deletion handled in app fixture after engine disposal
    yield path


@pytest.fixture(scope="session")
def app(test_db_path):
    flask_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{test_db_path}",
    })

    with flask_app.app_context():
        # Ensure models are imported so metadata is registered
        from models.tenant import Tenant  # noqa: F401
        from models.payment import Payment  # noqa: F401
        from models.reminder import Reminder  # noqa: F401
        db.drop_all()
        db.create_all()
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()
        # Ensure SQLite file is not locked on Windows
        try:
            engine = getattr(db, "engine", None)
            if engine is None:
                engine = db.get_engine()
        except Exception:
            engine = getattr(db, "engine", None)
        if engine is not None:
            try:
                engine.dispose()
            except Exception:
                pass
    # Remove temp DB file now that engine is disposed
    try:
        os.remove(test_db_path)
    except Exception:
        pass


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield


