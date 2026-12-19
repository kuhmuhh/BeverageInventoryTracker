"""Tests for POST /api/auth/login (specs/backend-auth-login.md).

Decisions beyond the spec text (agreed before writing these tests):
- The token is an HS256 JWT signed with settings.SECRET_KEY (decoded with PyJWT).
- Claims: "sub" = str(user.id), "role" = user.role, "exp" = future timestamp.
- Username lookup is case-insensitive, like email (matches the register
  endpoint's case-insensitive uniqueness).
- Malformed JSON, a JSON body that isn't an object, and wrong field types
  (e.g. identifier: 123) give "Invalid Body." on _root.
- A missing/empty body, {}, missing fields and an empty password give
  "Invalid login credentials." on _root (as the spec says).
- A password longer than register's 128-character maximum
  (specs/backend-auth-register.md) can never be correct, so login rejects it
  with "Invalid login credentials." even if it matches the stored hash.
"""

import json
import time

import jwt
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from .conftest import login, make_user, user_count

pytestmark = pytest.mark.django_db

INVALID_CREDENTIALS = {"errors": {"_root": ["Invalid login credentials."]}}
INVALID_BODY = {"errors": {"_root": ["Invalid Body."]}}

USERNAME = "alice"
EMAIL = "alice@example.com"
PASSWORD = "BrewMaster2026x"


def decode(token):
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])


@pytest.fixture
def user():
    return make_user(username=USERNAME, email=EMAIL, password=PASSWORD)


# --------------------------------------------------------------------------
# 200 OK
# --------------------------------------------------------------------------


def test_login_with_username_returns_200_with_token_and_user(client, user):
    response = login(client, {"identifier": USERNAME, "password": PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"token", "token_type", "user"}
    assert body["token_type"] == "bearer"
    assert isinstance(body["token"], str) and body["token"]
    assert body["user"] == {
        "id": user.pk,
        "username": USERNAME,
        "email": EMAIL,
        "role": "consumer",
    }


def test_login_with_email_returns_200(client, user):
    response = login(client, {"identifier": EMAIL, "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.pk


def test_login_email_is_case_insensitive(client, user):
    response = login(client, {"identifier": "Alice@Example.COM", "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.pk


def test_login_username_is_case_insensitive(client, user):
    response = login(client, {"identifier": "ALICE", "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.pk


@pytest.mark.parametrize("role", ["consumer", "beverage_manager"])
def test_login_works_for_every_role(client, role):
    user = make_user(role=role)

    response = login(client, {"identifier": USERNAME, "password": PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["user"]["role"] == role
    claims = decode(body["token"])
    assert claims["sub"] == str(user.pk)
    assert claims["role"] == role


def test_login_picks_the_matching_user_among_several(client, user):
    other = make_user(username="bob", email="bob@example.com", password="OtherPass2026x")

    response = login(client, {"identifier": "bob", "password": "OtherPass2026x"})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == other.pk
    assert decode(response.json()["token"])["sub"] == str(other.pk)


def test_login_with_password_of_max_length_returns_200(client):
    password = "Aa1" + "x" * 125  # exactly 128, register's maximum
    assert len(password) == 128
    user = make_user(password=password)

    response = login(client, {"identifier": USERNAME, "password": password})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.pk


# --------------------------------------------------------------------------
# Token
# --------------------------------------------------------------------------


def test_login_token_is_signed_jwt_with_identity_role_and_exp(client, user):
    response = login(client, {"identifier": USERNAME, "password": PASSWORD})

    claims = decode(response.json()["token"])
    assert claims["sub"] == str(user.pk)
    assert claims["role"] == "consumer"
    assert isinstance(claims["exp"], int)
    assert claims["exp"] > time.time()


def test_login_token_contains_no_password(client, user):
    response = login(client, {"identifier": USERNAME, "password": PASSWORD})

    claims = decode(response.json()["token"])
    assert "password" not in claims
    dumped = json.dumps(claims)
    assert PASSWORD not in dumped
    assert user.password not in dumped  # the stored hash


def test_login_token_with_tampered_signature_is_rejected(client, user):
    token = login(client, {"identifier": USERNAME, "password": PASSWORD}).json()["token"]
    header, payload, signature = token.split(".")
    flipped = ("A" if signature[0] != "A" else "B") + signature[1:]

    with pytest.raises(jwt.InvalidSignatureError):
        decode(f"{header}.{payload}.{flipped}")


def test_login_token_is_not_signed_with_another_key(client, user):
    token = login(client, {"identifier": USERNAME, "password": PASSWORD}).json()["token"]

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(token, "some-other-secret-key-of-enough-length", algorithms=["HS256"])


# --------------------------------------------------------------------------
# 422 Invalid login credentials
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "identifier",
    [
        pytest.param("bob", id="unknown-username"),
        pytest.param("bob@example.com", id="unknown-email"),
        pytest.param("not-an-email@", id="invalid-email"),
        pytest.param("alic", id="username-prefix"),
        pytest.param("alice@example", id="email-prefix"),
    ],
)
def test_login_unknown_identifier_returns_invalid_credentials(client, user, identifier):
    response = login(client, {"identifier": identifier, "password": PASSWORD})

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


@pytest.mark.parametrize(
    "password",
    [
        pytest.param("WrongPass2026x", id="wrong"),
        pytest.param("", id="empty"),
        pytest.param(PASSWORD.lower(), id="wrong-case"),
        pytest.param(PASSWORD + " ", id="trailing-space"),
    ],
)
@pytest.mark.parametrize("identifier", [USERNAME, EMAIL])
def test_login_bad_password_returns_invalid_credentials(client, user, identifier, password):
    response = login(client, {"identifier": identifier, "password": password})

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


def test_login_inactive_user_returns_invalid_credentials(client):
    make_user(is_active=False)

    response = login(client, {"identifier": USERNAME, "password": PASSWORD})

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


def test_login_password_of_another_user_returns_invalid_credentials(client, user):
    make_user(username="bob", email="bob@example.com", password="OtherPass2026x")

    response = login(client, {"identifier": USERNAME, "password": "OtherPass2026x"})

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


def test_login_password_over_max_length_returns_invalid_credentials(client):
    # make_user skips register's length check, so this stored password can't
    # come from the API; login must still refuse it.
    password = "Aa1" + "x" * 126  # 129, one over register's maximum
    assert len(password) == 129
    make_user(password=password)

    response = login(client, {"identifier": USERNAME, "password": password})

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


def test_login_failures_are_indistinguishable(client):
    make_user()
    make_user(username="carol", email="carol@example.com", is_active=False)

    responses = [
        login(client, {"identifier": "bob", "password": PASSWORD}),
        login(client, {"identifier": "bob@example.com", "password": PASSWORD}),
        login(client, {"identifier": USERNAME, "password": "WrongPass2026x"}),
        login(client, {"identifier": "carol", "password": PASSWORD}),
    ]

    assert {r.status_code for r in responses} == {422}
    assert {r.content for r in responses} == {responses[0].content}
    assert responses[0].json() == INVALID_CREDENTIALS


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param("", id="empty-body"),
        pytest.param({}, id="empty-object"),
        pytest.param({"password": PASSWORD}, id="missing-identifier"),
        pytest.param({"identifier": USERNAME}, id="missing-password"),
    ],
)
def test_login_missing_body_or_fields_returns_invalid_credentials(client, user, payload):
    response = login(client, payload)

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"identifier": "bob", "password": ""}, id="unknown-and-empty-password"),
        pytest.param({"password": ""}, id="missing-identifier-and-empty-password"),
        pytest.param({"identifier": "", "password": ""}, id="both-empty"),
        pytest.param({"identifier": "not-an-email@", "password": "x"}, id="invalid-and-wrong"),
    ],
)
def test_login_multiple_errors_collapse_into_one(client, user, payload):
    response = login(client, payload)

    assert response.status_code == 422
    assert response.json() == INVALID_CREDENTIALS


# --------------------------------------------------------------------------
# 422 Invalid Body.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param("{not json", id="malformed-json"),
        pytest.param([{"identifier": USERNAME, "password": PASSWORD}], id="json-list"),
        pytest.param({"identifier": 123, "password": PASSWORD}, id="identifier-int"),
        pytest.param({"identifier": USERNAME, "password": 12345}, id="password-int"),
        pytest.param({"identifier": [USERNAME], "password": PASSWORD}, id="identifier-list"),
    ],
)
def test_login_invalid_body_returns_invalid_body(client, user, payload):
    response = login(client, payload)

    assert response.status_code == 422
    assert response.json() == INVALID_BODY


# --------------------------------------------------------------------------
# Safety
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "password",
    [pytest.param(PASSWORD, id="success"), pytest.param("WrongPass2026x", id="failure")],
)
def test_login_response_never_contains_password(client, user, password):
    response = login(client, {"identifier": USERNAME, "password": password})

    text = response.content.decode()
    assert password not in text
    assert user.password not in text
    assert "password" not in json.dumps(response.json().get("user", {}))


def test_login_does_not_modify_user(client, user):
    stored_hash = user.password

    login(client, {"identifier": USERNAME, "password": PASSWORD})
    login(client, {"identifier": USERNAME, "password": "WrongPass2026x"})

    assert user_count() == 1
    refreshed = get_user_model().objects.get(pk=user.pk)
    assert refreshed.password == stored_hash
    assert refreshed.role == "consumer"
    assert refreshed.is_active is True
