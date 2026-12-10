# Spec: Backend – Account creation endpoint (POST /api/auth/register)

**Goal:** A new user creates a standard user account (`consumer` role) via the registration endpoint.

**Behaviour**
* Clients send a JSON body containing `username`, `email`, and `password`.

* On success the response contains a `201 Created` status code.

* On success (`201 Created`), the user is created with the default role `consumer` and the response returns the created user object (`id`, `username`, `email`, `role`) — excluding the password.

* All error responses (`409`, `422`) follow a consistent JSON structure mapping field names (or `_root` for body-level errors) to a list of error messages:

    {
      "errors": {
        "email": ["Email invalid"],
        "password": ["Password is not secure."]
      }
    }

* If multiple validation errors occur simultaneously (e.g., invalid email and insecure password), all of them are collected and returned in a single `422 Unprocessable Entity` response.

* Validation & conflict rules:

  * Missing JSON body or missing required fields (`username`, `email`, `password`): `422` on `_root` with message `"Invalid Body."`.

  * Invalid email format: `422` on `email` with message `"Email invalid."`.

  * Password does not meet security criteria: `422` on `password` with message `"Password is not secure."`.

  * Email already exists in the database: `409 Conflict` on `email` with message `"Email already registered."`.

  * Username already exists in the database: `409 Conflict` on `username` with message `"Username already taken."`.
 

**Constraints**
* Built with Django Ninja using Django's authentication/user model (extended with a `role` field supporting `consumer` and `beverage_manager`, defaulting to `consumer`).

* `username` and `email` must be unique in the database (case-insensitive check recommended for email).

* `email` must pass basic syntax/plausibility validation (e.g., Pydantic `EmailStr` or Django `validate_email`).

* `password` must be at least 12 characters long and contain at least one uppercase letter, one lowercase letter, and one digit.

* Passwords must be securely hashed using Django's built-in password hashers (`make_password`) and must never be stored in plaintext or returned in API responses.

* No new third-party dependencies beyond Django and Django Ninja.

**Done when:**

* `tests/test_auth_register.py` covers:

  * Successful registration (`201`) creates user with `consumer` role, hashed password in DB, and returns expected JSON without password.

  * Duplicate username (`409`) and duplicate email (`409`).

  * Invalid email (`422`), password < 12 chars / missing uppercase / missing lowercase / missing digit (`422`), and missing body/fields (`422`).

  * Multiple simultaneous validation errors are all included in a single `422` response.

* `pytest` passes with >= 85% coverage on the new auth/user modules.

* `mutmut` runs cleanly on the registration/validation logic without surviving trivial mutants.

**Out of scope:** 

* Login / JWT or session token generation (`POST /api/auth/login`) (upon receiving a `201` response, the frontend is responsible for initiating an auto-login using the user credentials it still holds).

* Promoting users to `beverage_manager` (handled via a separate admin endpoint or Django management command).

* Frontend registration UI components (frontend components have their own specs).

* Invite-code-only registration and email verification (deferred for production hardening).

**Start from:** 

* `backend/users/models.py` (custom user model with `role` field)

* `backend/api/auth.py` (Django Ninja router & Pydantic schemas)

* `backend/tests/test_auth_register.py`

**Notes (Future Production Hardening):**

* Once deployed to production, consider restricting public registration via invite codes so only intended members can join.

* Email verification can be added later when moving to a production environment.