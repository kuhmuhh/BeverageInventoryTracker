# Spec: Backend – Beverage image removal endpoint (DELETE /api/beverage/{id}/image)

**Goal:** An authenticated `beverage_manager` removes the image assigned to a beverage and deletes the stored file.

**Behaviour**

* A `beverage_manager` sends a `DELETE` request with a valid authentication token in the request header. The beverage ID is provided as a path parameter; no request body is required:

  `DELETE /api/beverage/1/image`

* If the beverage exists and has an image, the endpoint deletes the stored file, clears the beverage's image field, and returns `204 No Content` with an empty response body.
* If the beverage exists but has no image, the endpoint returns `204 No Content` with an empty response body.
* If the beverage does not exist, the endpoint returns `404 Not Found` with an empty response body.
* If authentication fails (missing, malformed, or invalid/expired token), the endpoint returns `401 Unauthorized` with an empty response body.
* If an authenticated `consumer` attempts to delete an image, the endpoint returns `403 Forbidden` with an empty response body.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* Only users with the `beverage_manager` role may remove beverage images.
* The endpoint accepts only the beverage ID; never accept an arbitrary storage path or filename from the client for deletion.
* A beverage image is stored directly on the `Beverage` model; there is no standalone image resource or unattached image state.
* If the stored file no longer exists, clear the beverage's image field and return `204 No Content`.
* If deleting an existing stored file fails, retain the beverage's image field and return `500 Internal Server Error` with an empty response body.
* Removing an image through this endpoint deletes the file; it must not leave the image stored as an unattached resource.
* Deleting the beverage itself, including its assigned image, is handled by `backend-delete-a-beverage.md`.

**Done when**

* `backend/tests/test_delete_beverage_image.py` covers:
  * An authenticated `beverage_manager` can remove an assigned image; the endpoint returns `204 No Content`, the stored file is deleted, and the beverage image field is empty.
  * Removing an image from a beverage that has no image returns `204 No Content`.
  * Removing an image from an unknown beverage returns `404 Not Found` with an empty body.
  * A missing stored file does not prevent clearing the beverage image field.
  * A storage deletion failure leaves the beverage image field unchanged and returns `500 Internal Server Error` with an empty body.
  * Unauthenticated requests (missing, malformed, invalid, or expired token) return `401 Unauthorized` with an empty body.
  * An authenticated `consumer` receives `403 Forbidden` with an empty body and the beverage image remains unchanged.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Deleting beverage records (the beverage deletion endpoint has its own spec).
* Storage lifecycle policies, CDN invalidation, and physical file serving.

**Start from**

* `backend/beverages/models.py` (`Beverage` model and its image field)
* `backend/api/beverages.py` (Django Ninja router)
* `backend/tests/test_delete_beverage_image.py`
