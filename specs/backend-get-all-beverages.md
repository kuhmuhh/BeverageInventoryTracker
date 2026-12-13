# Spec: Backend – Beverage inventory full list retrieval endpoint (GET /api/beverages)

**Goal:** An authenticated user (any role: `consumer` or `beverage_manager`) retrieves all beverages currently in the inventory.

**Behaviour**

* Clients send a `GET` request with a valid authentication token in the request header (no request body required).
* On success, the response returns status code `200 OK` with a JSON body containing all beverages:

  {
    "beverages": [
      {
        "id": 1,
        "name": "Beverage name",
        "quantity": 9,
        "price": 150,
        "image": "path-to-image"
      },
      {
        "id": 2,
        "name": "Beverage name",
        "quantity": 5,
        "price": 165,
        "image": null
      }
    ]
  }

* If no beverages exist in the database yet, the endpoint returns `200 OK` with `{"beverages": []}`.
* If authentication fails (missing, malformed, or invalid/expired token), the response returns `401 Unauthorized`.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* If authentication fails (`401`), no response body is returned (and no inventory data is leaked).
* `price` is represented as an integer in cents (e.g., `150` = 1.50 EUR); `image` is a string path/URL or `null` if no image is set.
* Both `consumer` and `beverage_manager` roles are permitted to access this endpoint.

**Done when**

* `backend/tests/test_beverages_list.py` covers:
  * Authenticated request (`consumer` and `beverage_manager`) returns `200 OK` with the expected list of beverages (`id`, `name`, `quantity`, `price`, `image`).
  * Empty database returns `200 OK` with `{"beverages": []}`.
  * Unauthenticated request (missing or invalid token) returns `401 Unauthorized` with an empty body.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Filtering, sorting, or pagination of beverages.
* Hiding out-of-stock beverages (`quantity == 0` items are still returned; frontend handles display).
* Creating, updating, or deleting beverages (`POST`, `PATCH`, `DELETE` endpoints have their own specs).
* Serving or uploading the actual image files.

**Start from**

* `backend/beverages/models.py` (Beverage model with `name`, `quantity`, `price`, `image`)
* `backend/api/beverages.py` (Django Ninja router & Pydantic schemas)
* `backend/tests/test_beverages_list.py`