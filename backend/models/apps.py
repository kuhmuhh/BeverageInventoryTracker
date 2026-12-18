from django.apps import AppConfig


class ModelsConfig(AppConfig):
    """Holds the project's domain models.

    The package is called `models`, but the app label is `users`, so tables
    are named `users_*` and the user model is referenced as `users.User`.
    """

    name = "models"
    label = "users"
    default_auto_field = "django.db.models.BigAutoField"
