from django.http import HttpResponse
from ninja import NinjaAPI
from ninja.errors import AuthenticationError

from api.auth import JWTAuth
from api.auth import router as auth_router

api = NinjaAPI()
api.add_router("/auth", auth_router)


@api.exception_handler(AuthenticationError)
def unauthorized(request, exc):
    # Protected endpoints answer a missing, malformed, invalid or expired
    # token with an empty 401 so nothing leaks (see the beverage specs).
    return HttpResponse(status=401)


@api.get("/ping")
def ping(request):
    return {"status": "ok"}


@api.get("/protectedping", auth=JWTAuth(), summary="Check the API is reachable and the token is valid")
def protected_ping(request):
    return {"status": "ok"}
