# backend/tests/conftest.py
import os
import sys
import pytest
from dotenv import load_dotenv

# Add the backend directory to the Python path so both `pytest` and `python3 -m pytest` find app.py
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Read the real DATABASE_URL from backend/.env, then point it at the TEST database,
# so no password is written in this file and campusfix_db is never touched.
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
os.environ["DATABASE_URL"] = os.environ["DATABASE_URL"].rsplit("/", 1)[0] + "/campusfix_test"

# ---------- CONFIG (matches seed.py) ----------
USERS = {
    "student":     ("student@usiu.ac.ke", "password123"),
    "maintenance": ("maintenance@usiu.ac.ke", "password123"),
    "admin":       ("admin@usiu.ac.ke", "password123"),
}
# seed.py has no Staff user, so the fixture below creates one for the RBAC test.
STAFF = ("staff@usiu.ac.ke", "password123")
STAFF_NAME = "Test Staff Member"
STAFF_ROLE = "Staff"
TOKEN_KEY = "token"
# ----------------------------------------------

from app import app
from models import db
from models.user import User
from werkzeug.security import generate_password_hash
from flask_jwt_extended import create_access_token
import seed


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.app_context():
        assert db.engine.url.database == "campusfix_test", "Refusing to run on a non-test database"
        db.drop_all()
        db.create_all()
        seed.seed_database()
        db.session.add(
            User(
                name=STAFF_NAME,
                email=STAFF[0],
                password_hash=generate_password_hash(STAFF[1]),
                role=STAFF_ROLE,
            )
        )
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture
def auth_headers(client):
    # Keeps older tests that inject `auth_headers` working
    with app.app_context():
        access_token = create_access_token(
            identity={"email": USERS["student"][0], "role": "Student"}
        )
        return {"Authorization": f"Bearer {access_token}"}


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def headers(client, role):
    email, pw = USERS.get(role) or STAFF
    token = login(client, email, pw).get_json()[TOKEN_KEY]
    return {"Authorization": f"Bearer {token}"}


def make_ticket(client, role="student", **extra):
    body = {
        "title": "Broken light",
        "location": "Block A",
        "priority": "High Priority",
        "description": "Flickering",
    }
    body.update(extra)
    r = client.post("/api/tickets", json=body, headers=headers(client, role))
    assert r.status_code == 201, r.get_data(as_text=True)
    data = r.get_json()
    if isinstance(data, dict) and "id" not in data:
        data = next((v for v in data.values() if isinstance(v, dict) and "id" in v), data)
    if not isinstance(data, dict) or "id" not in data:
        tickets = client.get("/api/tickets", headers=headers(client, "admin")).get_json()
        if isinstance(tickets, dict):
            tickets = next((v for v in tickets.values() if isinstance(v, list)), [])
        data = max(tickets, key=lambda t: t["id"])
    return data