# Spec: Backend – Beverage update endpoint (PATCH /api/beverage/{id})

**Goal:** An authenticated `beverage_manager` updates one or more fields of an existing beverage.

**Behaviour**

* A `beverage_manager` sends a `PATCH` request with a valid authentication token in the request header. The beverage ID is provided as a path parameter, and the JSON body contains only the fields to change:

  ```http
  PATCH /api/beverage/1
  Content-Type: application/json
  ```

  ```json
  {
    "price": 175,
    "quantity": 12
  }
  ```

* Supported fields are `name`, `description`, `quantity`, and `price`. The `id` is immutable and cannot be changed.
* Fields omitted from the request remain unchanged. At least one supported field must be provided.
* On success, the endpoint updates the beverage and returns `200 OK` with the complete updated beverage:

  ```json
  {
    "id": 1,
    "name": "Beverage name",
    "description": "Lorem ipsum dolor sit amet",
    "quantity": 12,
    "price": 175,
    "image": "/media/beverages/d2719fc0-3e45-4dd1-9c0a-f6edca6737fb.webp"
  }
  ```

* If no beverage exists with the requested ID, the endpoint returns `404 Not Found` with an empty response body.
* If authentication fails (missing, malformed, or invalid/expired token), the endpoint returns `401 Unauthorized` with an empty response body.
* If an authenticated `consumer` attempts to update a beverage, the endpoint returns `403 Forbidden` with an empty response body.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* Only users with the `beverage_manager` role may update beverages.
* `name`, if provided, must be a non-empty string after trimming whitespace.
* `description`, if provided, must be a string; an empty string may be used to clear it.
* `quantity`, if provided, must be an integer greater than or equal to `0`.
* `price`, if provided, must be an integer greater than or equal to `0` and is represented in cents (for example, `175` = 1.75 EUR).
* Image assignment and removal are not supported by this JSON endpoint. Use `backend-upload-a-beverage-image.md` to attach or replace the image and `backend-delete-a-beverage-image.md` to remove it.
* Invalid fields return `422 Unprocessable Entity` with a consistent JSON structure mapping field names to lists of error messages:

  ```json
  {
    "errors": {
      "name": ["Name must not be empty."],
      "quantity": ["Quantity must be greater than or equal to 0."]
    }
  }
  ```

* A missing or malformed JSON body, an empty patch, or an unsupported field such as `id` returns `422 Unprocessable Entity`. No beverage fields are changed when validation fails.
* Multiple simultaneous validation errors must be collected in a single `422` response.
* If the beverage cannot be updated because of a server or database error, the endpoint returns `500 Internal Server Error` with an empty response body and does not leave a partially updated beverage.

**Done when**

* `backend/tests/test_update_beverage.py` covers:
  * An authenticated `beverage_manager` can update each supported field and receives `200 OK` with the complete updated beverage.
  * A partial update changes only the supplied fields; omitted fields remain unchanged.
  * An empty patch, missing or malformed body, and attempts to change `id` return `422`.
  * Empty/whitespace-only `name`, invalid `description`, negative `quantity`, and negative `price` return `422` with field-specific errors.
  * Multiple validation errors are collected in a single `422` response, and the beverage remains unchanged.
  * Attempts to set the image through this JSON endpoint return `422`, and the beverage's current image remains unchanged.
  * An unknown beverage ID returns `404 Not Found` with an empty body.
  * Unauthenticated requests (missing, malformed, invalid, or expired token) return `401 Unauthorized` with an empty body.
  * An authenticated `consumer` receives `403 Forbidden` with an empty body and the beverage remains unchanged.
  * A database failure does not leave a partially updated beverage and returns `500 Internal Server Error` with an empty body.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Creating or deleting beverages (`POST` and `DELETE` endpoints have their own specs).
* Uploading or removing a beverage image (those endpoints have their own specs).

**Start from**

* `backend/beverages/models.py` (`Beverage` model and its image field)
* `backend/api/beverages.py` (Django Ninja router and schemas)
* `backend/tests/test_update_beverage.py`
