"""Tests for POST /api/auth/register (specs/backend-auth-register.md).

Decisions beyond the spec text (agreed with the team before writing these tests):
- 422 validation errors take precedence over 409 conflicts.
- If username AND email are taken, a single 409 lists both fields.
- Username and email uniqueness are checked case-insensitively.
- A client-supplied "role" is ignored; new accounts are always "consumer".
- Malformed JSON, non-object bodies, wrong field types, and empty or
  whitespace-only required fields are treated as "Invalid Body." on _root.
- A missing field yields only the _root error (no per-field errors).
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import identify_hasher

from .conftest import register, user_count

pytestmark = pytest.mark.django_db

INVALID_BODY = {"errors": {"_root": ["Invalid Body."]}}
EMAIL_INVALID = "Email invalid."
PASSWORD_INSECURE = "Password is not secure."
EMAIL_TAKEN = "Email already registered."
USERNAME_TAKEN = "Username already taken."


# --------------------------------------------------------------------------
# 201 Created
# --------------------------------------------------------------------------


def test_register_success_returns_201_with_user_without_password(client, valid_payload):
    response = register(client, valid_payload)

    assert response.status_code == 201
    body = response.json()
    assert set(body.keys()) == {"id", "username", "email", "role"} # Should not include password
    assert body["username"] == valid_payload["username"]
    assert body["email"] == valid_payload["email"]
    assert body["role"] == "consumer"
    assert isinstance(body["id"], int) # Should be an integer


def test_register_success_persists_consumer_with_hashed_password(client, valid_payload):
    response = register(client, valid_payload)

    assert response.status_code == 201
    assert user_count() == 1
    user = get_user_model().objects.get(username=valid_payload["username"])
    assert response.json()["id"] == user.pk
    assert user.email == valid_payload["email"]
    assert user.role == "consumer"
    assert user.password != valid_payload["password"]
    identify_hasher(user.password)  # raises ValueError if not a Django hash
    assert user.check_password(valid_payload["password"])


def test_register_password_with_exactly_12_chars_is_accepted(client, valid_payload):
    valid_payload["password"] = "Abcdefghij12"

    response = register(client, valid_payload)

    assert response.status_code == 201
    assert user_count() == 1


def test_register_ignores_client_supplied_role(client, valid_payload):
    valid_payload["role"] = "beverage_manager"

    response = register(client, valid_payload)

    assert response.status_code == 201
    assert response.json()["role"] == "consumer"
    user = get_user_model().objects.get(username=valid_payload["username"])
    assert user.role == "consumer"


# --------------------------------------------------------------------------
# 422 Unprocessable Entity - field validation
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "email",
    ["not-an-email", "alice@", "@example.com", "alice example.com"],
)
def test_register_invalid_email_returns_422(client, valid_payload, email):
    valid_payload["email"] = email

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == {"errors": {"email": [EMAIL_INVALID]}}
    assert user_count() == 0


@pytest.mark.parametrize(
    "password",
    [
        pytest.param("Abcdefghi12", id="11-chars"),
        pytest.param("brewmaster2026x", id="no-uppercase"),
        pytest.param("BREWMASTER2026X", id="no-lowercase"),
        pytest.param("BrewMasterNoDigit", id="no-digit"),
    ],
)
def test_register_insecure_password_returns_422(client, valid_payload, password):
    valid_payload["password"] = password

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == {"errors": {"password": [PASSWORD_INSECURE]}}
    assert user_count() == 0


def test_register_multiple_validation_errors_are_collected(client, valid_payload):
    valid_payload["email"] = "not-an-email"
    valid_payload["password"] = "short"

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == {
        "errors": {
            "email": [EMAIL_INVALID],
            "password": [PASSWORD_INSECURE],
        }
    }
    assert user_count() == 0


# --------------------------------------------------------------------------
# 422 Unprocessable Entity - invalid body (_root)
# --------------------------------------------------------------------------


def test_register_empty_body_returns_invalid_body(client):
    response = register(client, "")

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


def test_register_empty_json_object_returns_invalid_body(client):
    response = register(client, {})

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


@pytest.mark.parametrize("field", ["username", "email", "password"])
def test_register_missing_field_returns_invalid_body(client, valid_payload, field):
    del valid_payload[field]

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


def test_register_missing_field_with_invalid_email_returns_only_root_error(
    client, valid_payload
):
    del valid_payload["username"]
    valid_payload["email"] = "not-an-email"

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


@pytest.mark.parametrize("field", ["username", "email", "password"])
@pytest.mark.parametrize("value", ["", "   "], ids=["empty", "whitespace"])
def test_register_blank_field_returns_invalid_body(client, valid_payload, field, value):
    valid_payload[field] = value

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


def test_register_malformed_json_returns_invalid_body(client):
    response = register(client, "{not json")

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


def test_register_json_list_body_returns_invalid_body(client, valid_payload):
    response = register(client, [valid_payload])

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


def test_register_non_string_username_returns_invalid_body(client, valid_payload):
    valid_payload["username"] = 123

    response = register(client, valid_payload)

    assert response.status_code == 422
    assert response.json() == INVALID_BODY
    assert user_count() == 0


# --------------------------------------------------------------------------
# 409 Conflict
# --------------------------------------------------------------------------


@pytest.fixture
def existing_user(client, valid_payload):
    """Register `valid_payload` once via the endpoint and return a copy of it."""
    response = register(client, valid_payload)
    assert response.status_code == 201
    return dict(valid_payload)


def test_register_duplicate_username_returns_409(client, existing_user):
    payload = {**existing_user, "email": "other@example.com"}

    response = register(client, payload)

    assert response.status_code == 409
    assert response.json() == {"errors": {"username": [USERNAME_TAKEN]}}
    assert user_count() == 1


def test_register_duplicate_email_returns_409(client, existing_user):
    payload = {**existing_user, "username": "bob"}

    response = register(client, payload)

    assert response.status_code == 409
    assert response.json() == {"errors": {"email": [EMAIL_TAKEN]}}
    assert user_count() == 1


def test_register_duplicate_username_is_case_insensitive(client, existing_user):
    payload = {
        **existing_user,
        "username": existing_user["username"].upper(),
        "email": "other@example.com",
    }

    response = register(client, payload)

    assert response.status_code == 409
    assert response.json() == {"errors": {"username": [USERNAME_TAKEN]}}
    assert user_count() == 1


def test_register_duplicate_email_is_case_insensitive(client, existing_user):
    payload = {**existing_user, "username": "bob", "email": "Alice@Example.COM"}

    response = register(client, payload)

    assert response.status_code == 409
    assert response.json() == {"errors": {"email": [EMAIL_TAKEN]}}
    assert user_count() == 1


def test_register_duplicate_username_and_email_returns_single_409(client, existing_user):
    response = register(client, existing_user)

    assert response.status_code == 409
    assert response.json() == {
        "errors": {
            "username": [USERNAME_TAKEN],
            "email": [EMAIL_TAKEN],
        }
    }
    assert user_count() == 1


def test_register_validation_error_takes_precedence_over_conflict(client, existing_user):
    payload = {**existing_user, "email": "other@example.com", "password": "short"}

    response = register(client, payload)

    assert response.status_code == 422
    assert response.json() == {"errors": {"password": [PASSWORD_INSECURE]}}
    assert user_count() == 1
