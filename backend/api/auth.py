"""Auth endpoints (specs/backend-auth-register.md, specs/backend-auth-login.md)."""

import json
import time

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Q
from ninja import Router, Schema, Status
from ninja.security import HttpBearer

router = Router(tags=["auth"])

REGISTER_FIELDS = ("username", "email", "password")
MIN_PASSWORD_LENGTH = 12

INVALID_BODY = "Invalid Body."
EMAIL_INVALID = "Email invalid."
PASSWORD_INSECURE = "Password is not secure."
EMAIL_TAKEN = "Email already registered."
USERNAME_TAKEN = "Username already taken."
INVALID_CREDENTIALS = "Invalid login credentials."

LOGIN_FIELDS = ("identifier", "password")
JWT_ALGORITHM = "HS256"
TOKEN_LIFETIME_SECONDS = 24 * 60 * 60

# Max length in characters as sent (no trimming), and the error for exceeding it.
# username/email match the DB columns; 254 is the RFC 5321 address limit.
MAX_LENGTHS = {
    "username": (150, "Username too long."),
    "email": (254, "Email too long."),
    "password": (128, "Password too long."),
}


class UserOut(Schema):
    id: int
    username: str
    email: str
    role: str


class ErrorOut(Schema):
    errors: dict[str, list[str]]


class LoginOut(Schema):
    token: str
    token_type: str
    user: UserOut


def _error_response(status_code, errors):
    return Status(status_code, {"errors": errors})


def parse_register_body(raw):
    """Return the register fields as a dict, or None if the body is invalid.

    The body is invalid if it isn't a JSON object, or if a required field
    is missing, isn't a string, or is blank. Extra keys, like "role", are
    dropped.
    """
    try:
        data = json.loads(raw)
    except ValueError:  # also covers JSONDecodeError and bad UTF-8
        return None
    if not isinstance(data, dict):
        return None
    fields = {}
    for name in REGISTER_FIELDS:
        value = data.get(name)
        if not isinstance(value, str) or not value.strip():
            return None
        fields[name] = value
    return fields


def is_secure_password(password):
    return (
        len(password) >= MIN_PASSWORD_LENGTH
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c.isdigit() for c in password)
    )


def validate_register_fields(fields):
    """Collect all field errors at once ({} when valid).

    A too-long field reports only its "too long" message; its other
    checks are skipped, while the remaining fields are still validated.
    """
    errors = {}
    for name, (max_length, message) in MAX_LENGTHS.items():
        if len(fields[name]) > max_length:
            errors[name] = [message]

    if "email" not in errors:
        try:
            validate_email(fields["email"])
        except ValidationError:
            errors["email"] = [EMAIL_INVALID]
    if "password" not in errors and not is_secure_password(fields["password"]):
        errors["password"] = [PASSWORD_INSECURE]
    return errors


def find_conflicts(username, email):
    """Case-insensitive uniqueness check ({} when both are free)."""
    users = get_user_model().objects
    errors = {}
    if users.filter(username__iexact=username).exists():
        errors["username"] = [USERNAME_TAKEN]
    if users.filter(email__iexact=email).exists():
        errors["email"] = [EMAIL_TAKEN]
    return errors


@router.post(
    "/register",
    response={201: UserOut, 409: ErrorOut, 422: ErrorOut},
    summary="Create a consumer account",
)
def register(request):
    # The body is parsed by hand so that every error uses the
    # {"errors": {field: [message]}} format from the spec.
    fields = parse_register_body(request.body)
    if fields is None:
        return _error_response(422, {"_root": [INVALID_BODY]})

    errors = validate_register_fields(fields)
    if errors:
        return _error_response(422, errors)

    conflicts = find_conflicts(fields["username"], fields["email"])
    if conflicts:
        return _error_response(409, conflicts)

    try:
        with transaction.atomic():
            # The role is never taken from the request; the model default is "consumer".
            user = get_user_model().objects.create_user(**fields)
    except IntegrityError:
        # A concurrent request registered the same username/email first.
        return _error_response(409, find_conflicts(fields["username"], fields["email"]))
    return Status(201, user)


class InvalidBody(Exception):
    """The login body isn't a JSON object, or a field has the wrong type."""


def parse_login_body(raw):
    """Return the login fields as a dict, or None if a field is missing.

    An empty body counts as missing fields. Raises InvalidBody for
    malformed JSON, a non-object body, or a present non-string field.
    Extra keys are ignored.
    """
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:  # also covers JSONDecodeError and bad UTF-8
        raise InvalidBody from None
    if not isinstance(data, dict):
        raise InvalidBody
    if any(name in data and not isinstance(data[name], str) for name in LOGIN_FIELDS):
        raise InvalidBody
    if any(name not in data for name in LOGIN_FIELDS):
        return None
    return {name: data[name] for name in LOGIN_FIELDS}


def authenticate_identifier(identifier, password):
    """Return the active user whose username or email matches, or None.

    Both lookups are case-insensitive. A username and another user's
    email can collide (usernames may contain "@"), so every match (at
    most two) is checked against the password.

    Register never accepts a password longer than its max length, so a
    longer one can't be right; it's rejected before any hashing.
    """
    if len(password) > MAX_LENGTHS["password"][0]:
        return None
    User = get_user_model()
    users = list(
        User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier))
    )
    if not users:
        # Hash anyway so unknown identifiers take as long as wrong
        # passwords (same trick as Django's ModelBackend).
        User().set_password(password)
        return None
    for user in users:
        if user.check_password(password) and user.is_active:
            return user
    return None


def create_token(user):
    """Sign an HS256 JWT with the user's id and role; no sensitive data."""
    claims = {
        "sub": str(user.pk),
        "role": user.role,
        "exp": int(time.time()) + TOKEN_LIFETIME_SECONDS,
    }
    return jwt.encode(claims, settings.SECRET_KEY, algorithm=JWT_ALGORITHM) # pragma: no mutate


def user_from_token(token):
    """Return the active user a token belongs to, or None.

    The token must be an HS256 JWT signed with SECRET_KEY, carry `exp`
    and `sub`, and not be expired. Users who were deactivated or deleted
    after login are rejected even while their token hasn't expired.
    """
    try:
        claims = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:  # bad signature, malformed, expired, missing claims
        return None
    try:
        user_id = int(claims["sub"])
    except (TypeError, ValueError):
        return None
    return get_user_model().objects.filter(pk=user_id, is_active=True).first()


class JWTAuth(HttpBearer):
    """Token auth dependency: `Authorization: Bearer <jwt>` from /auth/login.

    On success the user is available as `request.auth`. On failure Ninja
    raises AuthenticationError, which api.py turns into an empty 401.
    """

    def authenticate(self, request, token):
        return user_from_token(token)


@router.post(
    "/login",
    response={200: LoginOut, 422: ErrorOut},
    summary="Log in with username or email and get a JWT",
)
def login(request):
    # Every failure that could reveal whether an account exists gives the
    # same message; only an unreadable body gets "Invalid Body.".
    try:
        fields = parse_login_body(request.body)
    except InvalidBody:
        return _error_response(422, {"_root": [INVALID_BODY]})

    user = None
    if fields is not None:
        user = authenticate_identifier(fields["identifier"], fields["password"])
    if user is None:
        return _error_response(422, {"_root": [INVALID_CREDENTIALS]})

    return {"token": create_token(user), "token_type": "bearer", "user": user}
