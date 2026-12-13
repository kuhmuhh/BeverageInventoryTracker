# Spec: Backend – Beverage deletion endpoint (DELETE /api/beverage/{id})

**Goal:** An authenticated `beverage_manager` deletes a beverage by its ID.

**Behaviour**

* A `beverage_manager` sends a `DELETE` request with a valid authentication token in the request header. The beverage ID is provided as a path parameter; no request body is required:

  `DELETE /api/beverage/1`

* If the beverage exists, the endpoint deletes its associated image file and image resource (if one is configured), then deletes the beverage database record and returns `204 No Content` with an empty response body.
* If no beverage exists with the requested ID, the endpoint returns `404 Not Found` with an empty response body.
* If authentication fails (missing, malformed, or invalid/expired token), the endpoint returns `401 Unauthorized` with an empty response body.
* If an authenticated `consumer` attempts to delete a beverage, the endpoint returns `403 Forbidden` with an empty response body.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* Only users with the `beverage_manager` role may delete beverages.
* The endpoint must not expose beverage data in delete, authentication, or authorization error responses.
* Deleting a beverage must remove the beverage's database record; it must not leave a soft-deleted or otherwise invalid inventory entry.
* The associated image file must be deleted before the beverage database record is deleted. Remove the image resource record as part of the same database transaction that deletes the beverage.
* If `image` is `null` or the referenced image file no longer exists, deletion of the database records may proceed normally.
* If deleting an existing image file fails, the endpoint must not delete the beverage database record and should return `500 Internal Server Error` with an empty response body.

**Done when**

* `backend/tests/test_delete_beverage.py` covers:
  * An authenticated `beverage_manager` can delete an existing beverage and receives `204 No Content` with an empty body.
  * The deleted beverage no longer exists in the database.
  * A beverage with an associated image file deletes that file, its `BeverageImage` record, and the beverage database record.
  * A beverage with no image (`image == null`) is deleted normally.
  * A beverage whose image file is already missing is deleted normally and does not leave an orphaned database record.
  * An image deletion failure prevents database deletion and returns `500 Internal Server Error` with an empty body.
  * Deleting an unknown beverage ID returns `404 Not Found` with an empty body.
  * Unauthenticated requests (missing, malformed, invalid, or expired token) return `401 Unauthorized` with an empty body.
  * An authenticated `consumer` receives `403 Forbidden` with an empty body and the beverage remains in the database.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Batch deletion or deleting beverages by name or any other field.
* Soft deletion, audit logs, and recovery/restore functionality.
* Serving or uploading image files.
* Creating, updating, or retrieving beverages (`POST`, `PATCH`, `GET` endpoints have their own specs).

**Start from**

* `backend/beverages/models.py` (Beverage model)
* `backend/api/beverages.py` (Django Ninja router)
* `backend/tests/test_delete_beverage.py`
