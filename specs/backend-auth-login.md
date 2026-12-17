# Spec: Backend – User login endpoint (POST /api/auth/login)

**Goal:** An existing user authenticates with their credentials (`username` or `email` plus `password`) and receives an authentication token for subsequent API requests.

**Behaviour**

* Clients send a `POST` request with a JSON body containing `identifier` (either a `username` or an `email` address) and `password`:

  ```json
  {
    "identifier": "jane_doe",
    "password": "SecurePassword123"
  }
  ```

* On success, the response returns status code `200 OK` with a JSON body containing the generated JWT session token and the authenticated user object (`id`, `username`, `email`, `role`) — excluding the password:

  ```json
  {
    "token": "<jwt-token>",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "username": "jane_doe",
      "email": "jane@example.com",
      "role": "consumer"
    }
  }
  ```

* All error responses (`422`) follow the same consistent JSON structure used by the registration endpoint, mapping field names (or `_root` for body-/credential-level errors) to a list of error messages:

  ```json
  {
    "errors": {
      "_root": ["Invalid login credentials."]
    }
  }
  ```

* Validation & authentication rules:
  * Missing JSON body or missing required fields (`identifier`, `password`): `422 Unprocessable Entity` on `_root` with message `"Invalid login credentials."` (or `"Invalid Body."` if malformed JSON).
  * Unknown or invalid `email` address: `422 Unprocessable Entity` on `_root` with message `"Invalid login credentials."`.
  * Unknown or invalid `username`: `422 Unprocessable Entity` on `_root` with message `"Invalid login credentials."`.
  * Incorrect or empty `password`: `422 Unprocessable Entity` on `_root` with message `"Invalid login credentials."`.
  * If multiple validation errors occur simultaneously, they are collapsed into a single `422 Unprocessable Entity` response with `"Invalid login credentials."` on `_root` (never revealing which specific field failed).

**Constraints**

* Built with Django Ninja using Django's custom user model (`backend/users/models.py`) and built-in password verification (`check_password` / `authenticate`).
* `identifier` must match an existing user's `username` or `email` (case-insensitive lookup for `email`), and the `password` must match that user's stored password hash.
* Returns a signed JWT token compatible with the project's request-header token authentication dependency (used by protected endpoints such as `GET /api/beverages`).
* Tokens must include an expiration timestamp (`exp`) and user identity/role claims, and must never contain passwords or other sensitive data.
* Error messages must remain identical across unknown usernames, unknown emails, inactive accounts, and wrong passwords to prevent user enumeration.
* Passwords must never be logged or returned in API responses.
* Both `consumer` and `beverage_manager` roles can log in through this endpoint.

**Done when**

* `backend/tests/test_auth_login.py` covers:
  * Successful login with `username` + valid password returns `200 OK` with a valid token and user object (`id`, `username`, `email`, `role`, no password).
  * Successful login with `email` (including different casing) + valid password returns `200 OK`.
  * Returned token is valid and accepted by the project's token authentication dependency.
  * Unknown/invalid email (`422`), unknown/invalid username (`422`), incorrect or empty password (`422`), and inactive user (`422`) all return the same generic `"Invalid login credentials."` error.
  * Missing or malformed JSON body / missing required fields returns `422`.
  * Multiple simultaneous validation errors collapse into a single `422` response.
* `pytest` passes with >= 85% coverage on the login/auth modules.
* `mutmut` runs cleanly on the login/authentication logic without surviving trivial mutants.

**Out of scope**

* Account registration (`POST /api/auth/register` has its own spec).
* Automatic login and redirecting to the dashboard when a valid token/cookie is already present in the browser (frontend routing and session-persistence concern; belongs in frontend specs).
* Frontend login UI components and client-side token storage.
* Logout, token revocation/blacklisting, and refresh token rotation.
* Password reset ("Forgot password") flow and brute-force rate limiting (deferred for production hardening).

**Start from**

* `backend/models/users.py` (custom user model with `role` field)
* `backend/api/auth.py` (Django Ninja router, Pydantic schemas, & token generation/auth dependency)
* `backend/tests/test_auth_login.py`
