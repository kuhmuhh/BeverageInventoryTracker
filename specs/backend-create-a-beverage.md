# Spec: Backend – Beverage creation endpoint (POST /api/beverage)

**Goal:** An authenticated `beverage_manager` creates a beverage and adds it to the inventory.

**Behaviour**

* A `beverage_manager` sends a `POST` request with a valid authentication token in the request header and a JSON body containing the beverage data:

  ```json
  {
    "name": "Beverage name",
    "description": "Lorem ipsum dolor sit amet",
    "quantity": 9,
    "price": 150
  }
  ```

* `name`, `quantity`, and `price` are required. `description` is optional.
* On success, the beverage is created in the database and the endpoint returns `201 Created` with the created beverage:

  ```json
  {
    "id": 1,
    "name": "Beverage name",
    "description": "Lorem ipsum dolor sit amet",
    "quantity": 9,
    "price": 150,
    "image": null
  }
  ```

* If authentication fails (missing, malformed, or invalid/expired token), the endpoint returns `401 Unauthorized` with an empty response body.
* If an authenticated `consumer` attempts to create a beverage, the endpoint returns `403 Forbidden` with an empty response body.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* Only users with the `beverage_manager` role may create beverages.
* `name` must be a non-empty string.
* `description`, if provided, must be a string.
* `quantity` must be an integer greater than or equal to `0`.
* `price` must be an integer greater than or equal to `0` and is represented in cents (for example, `150` = 1.50 EUR).
* Beverage creation does not accept an image path or image ID. A new beverage starts without an image; an image can be uploaded directly to the existing beverage through `backend-upload-a-beverage-image.md`.
* The response's `image` field is `null` for a newly created beverage.
* Validation errors return `422 Unprocessable Entity` with a consistent JSON structure mapping field names to lists of error messages:

  ```json
  {
    "errors": {
      "name": ["Name must not be empty."],
      "quantity": ["Quantity must be greater than or equal to 0."],
      "price": ["Price must be greater than or equal to 0."]
    }
  }
  ```

* Missing JSON body or missing required fields (`name`, `quantity`, `price`) returns `422` on `_root` with message `"Invalid Body."`.
* Multiple simultaneous validation errors must be collected and returned in a single `422` response.
* If the beverage cannot be created because of a server or database error, the endpoint returns `500 Internal Server Error` with an empty response body.

**Done when**

* `backend/tests/test_create_beverage.py` covers:
  * An authenticated `beverage_manager` can create a beverage with all fields and receives `201 Created` with the created beverage.
  * An authenticated `beverage_manager` can create a beverage with optional fields omitted; `description` and `image` are returned as `null` or appropriate defaults.
  * Missing JSON body or missing required fields returns `422` on `_root` with `"Invalid Body."`.
  * Empty/invalid `name`, invalid `description`, negative `quantity`, and negative `price` return `422` with field-specific errors.
  * Multiple validation errors are collected in one `422` response.
  * Unauthenticated requests (missing, malformed, invalid, or expired token) return `401 Unauthorized` with an empty body.
  * An authenticated `consumer` receives `403 Forbidden` with an empty body and no beverage is created.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Updating or deleting beverages (`PATCH` and `DELETE` endpoints have their own specs).
* Retrieving beverages (`GET` endpoints have their own specs).
* Uploading or removing a beverage image (those endpoints have their own specs).
* Serving image files.
* Duplicate-name handling unless a uniqueness constraint is added to the Beverage model in a separate specification.
* Inventory adjustments through a separate stock endpoint.

**Start from**

* `backend/beverages/models.py` (Beverage model)
* `backend/api/beverages.py` (Django Ninja router and schemas)
* `backend/tests/test_create_beverage.py`
