# Django imports `<app>.models` to register an app's models. The models live in
# their own modules, so re-export them here.
from .users import User

__all__ = ["User"]
