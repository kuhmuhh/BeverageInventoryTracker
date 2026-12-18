"""Auth endpoints (specs/backend-auth-register.md)."""

import json

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from ninja import Router, Schema, Status

router = Router(tags=["auth"])

REGISTER_FIELDS = ("username", "email", "password")
MIN_PASSWORD_LENGTH = 12

INVALID_BODY = "Invalid Body."
EMAIL_INVALID = "Email invalid."
PASSWORD_INSECURE = "Password is not secure."
EMAIL_TAKEN = "Email already registered."
USERNAME_TAKEN = "Username already taken."


class UserOut(Schema):
    id: int
    username: str
    email: str
    role: str


class ErrorOut(Schema):
    errors: dict[str, list[str]]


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
    """Collect all field errors at once ({} when valid)."""
    errors = {}
    try:
        validate_email(fields["email"])
    except ValidationError:
        errors["email"] = [EMAIL_INVALID]
    if not is_secure_password(fields["password"]):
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
