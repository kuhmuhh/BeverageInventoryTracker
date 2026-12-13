# Spec: Backend – Beverage image deletion endpoint (DELETE /api/beverage/images/{image_id})

**Goal:** An authenticated `beverage_manager` deletes an uploaded beverage image that is not associated with a beverage.

**Behaviour**

* A `beverage_manager` sends a `DELETE` request with a valid authentication token in the request header. The image UUID is provided as a path parameter; no request body is required:

  `DELETE /api/beverage/images/d2719fc0-3e45-4dd1-9c0a-f6edca6737fb`

* If the image resource exists and is not attached to a beverage, the endpoint deletes the stored image file and its database record, then returns `204 No Content` with an empty response body.
* If the image UUID does not exist, the endpoint returns `404 Not Found` with an empty response body.
* If the image resource is attached to a beverage, the endpoint returns `409 Conflict` with an empty response body and leaves both the image and beverage unchanged.
* If authentication fails (missing, malformed, or invalid/expired token), the endpoint returns `401 Unauthorized` with an empty response body.
* If an authenticated `consumer` attempts to delete an image, the endpoint returns `403 Forbidden` with an empty response body.

**Constraints**

* Built with Django Ninja using the project's existing token authentication dependency.
* Only users with the `beverage_manager` role may delete image resources.
* Accept only the image UUID; never accept an arbitrary storage path or filename from the client for deletion.
* The stored file must be deleted before its image database record is deleted.
* If the stored file no longer exists, the image database record may still be deleted.
* If deleting an existing stored file fails, retain the image database record and return `500 Internal Server Error` with an empty response body.
* Deleting a beverage and its attached image is handled by `backend-delete-a-beverage.md`; deleting an attached image through this endpoint must not bypass that lifecycle.

**Done when**

* `backend/tests/test_delete_beverage_image.py` covers:
  * An authenticated `beverage_manager` can delete an unattached image; the endpoint returns `204 No Content`, and both the stored file and database record are gone.
  * Deleting an unknown image UUID returns `404 Not Found` with an empty body.
  * Attempting to delete an image attached to a beverage returns `409 Conflict` with an empty body; the file, image record, and beverage remain unchanged.
  * A missing stored file does not prevent deletion of the unattached image resource.
  * A storage deletion failure prevents deletion of the image database record and returns `500 Internal Server Error` with an empty body.
  * Unauthenticated requests (missing, malformed, invalid, or expired token) return `401 Unauthorized` with an empty body.
  * An authenticated `consumer` receives `403 Forbidden` with an empty body and the image remains unchanged.
* `pytest` passes with >= 85% coverage on the beverage modules.
* `mutmut` runs cleanly on the endpoint logic without surviving trivial mutants.

**Out of scope**

* Deleting images attached to beverages directly through this endpoint.
* Deleting beverage records (the beverage deletion endpoint has its own spec).
* Storage lifecycle policies, CDN invalidation, and physical file serving.

**Start from**

* `backend/beverages/models.py` (`BeverageImage` model and beverage relationship)
* `backend/api/beverages.py` (Django Ninja router)
* `backend/tests/test_delete_beverage_image.py`
