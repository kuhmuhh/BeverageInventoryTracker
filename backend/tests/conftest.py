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
