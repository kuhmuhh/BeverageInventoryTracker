import json

import pytest
from django.contrib.auth import get_user_model

REGISTER_URL = "/api/auth/register"


@pytest.fixture
def valid_payload():
    return {
        "username": "alice",
        "email": "alice@example.com",
        "password": "BrewMaster2026x",
    }


def register(client, payload):
    """POST a payload to the register endpoint.

    dict/list payloads are JSON-encoded; str payloads are sent raw (for
    malformed-JSON and empty-body cases).
    """
    body = payload if isinstance(payload, str) else json.dumps(payload)
    return client.post(REGISTER_URL, data=body, content_type="application/json")


def user_count():
    return get_user_model().objects.count()


LOGIN_URL = "/api/auth/login"


def login(client, payload):
    """POST a payload to the login endpoint (same encoding rules as `register`)."""
    body = payload if isinstance(payload, str) else json.dumps(payload)
    return client.post(LOGIN_URL, data=body, content_type="application/json")


def make_user(
    username="alice",
    email="alice@example.com",
    password="BrewMaster2026x",
    role=None,
    is_active=True,
):
    """Create a user directly in the DB (bypasses the register endpoint)."""
    user = get_user_model().objects.create_user(
        username=username, email=email, password=password
    )
    changed = []
    if role is not None:
        user.role = role
        changed.append("role")
    if not is_active:
        user.is_active = False
        changed.append("is_active")
    if changed:
        user.save(update_fields=changed)
    return user
