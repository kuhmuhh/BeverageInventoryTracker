# Spec: Backend – Single beverage retrieval endpoint (GET /api/beverage/{id})

**Goal:** An authenticated user (either `consumer` or `beverage_manager`) retrieves a beverage by its ID.

**Behaviour**

* Clients send a `GET` request with a valid authentication token in the request header. The beverage ID is provided as a path parameter; no request body is required:

  `GET /api/beverage/1`

* On success, the response returns status code `200 OK` with a JSON body containing the requested beverage:

  ```json
  {
    "id": 1,
    "name": "Beverage name",
    "description": "Lorem ipsum dolor sit amet, consetetur sadipscing elitr, sed diam nonumy eirmod tempor invidunt",
    "quantity": 9,
    "price": 150,
    "image": "path-to-image"
  }
  ```

* If no beverage exists with the requested ID, the endpoint returns `404 Not Found`.
* If authentication fails (missing, malformed, or invalid/expired token), the endpoint returns `401 Unauthorized`.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* If authentication fails (`401`), no response body is returned (and no inventory data is leaked).
* `price` is represented as an integer in cents (e.g., `150` = 1.50 EUR); `image` is a string path/URL or `null` if no image is set.
* Both `consumer` and `beverage_manager` roles are permitted to access this endpoint.

**Done when**

* `backend/tests/test_get_beverage.py` covers:
  * Authenticated requests (`consumer` and `beverage_manager`) return `200 OK` with the requested beverage (`id`, `name`, `description`, `quantity`, `price`, `image`).
  * If the requested ID doesn't exist, the endpoint returns `404 Not Found`.
  * Unauthenticated requests (missing, malformed, invalid, or expired token) return `401 Unauthorized` with an empty body.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Hiding out-of-stock beverages (`quantity == 0` items are still returned; frontend handles display).
* Creating, updating, or deleting beverages (`POST`, `PATCH`, `DELETE` endpoints have their own specs).
* Serving or uploading the actual image files.

**Start from**

* `backend/beverages/models.py` (Beverage model)
* `backend/api/beverages.py` (Django Ninja router and schemas)
* `backend/tests/test_get_beverage.py`

