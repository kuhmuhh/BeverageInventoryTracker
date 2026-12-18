from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    def create_user(self, username, email, password, **extra_fields):
        user = self.model(
            username=username,
            email=self.normalize_email(email),
            **extra_fields,
        )
        user.set_password(password)  # hashes via make_password
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    """Slim user: credentials and a role, without Django's groups/permissions."""

    class Role(models.TextChoices):
        CONSUMER = "consumer", "Consumer"
        BEVERAGE_MANAGER = "beverage_manager", "Beverage manager"

    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(max_length=254)
    role = models.CharField(
        max_length=32,
        choices=Role.choices,
        default=Role.CONSUMER,
    )
    # Read by ModelBackend.authenticate(); Therefore existence of this field is required for authentication to work.
    is_active = models.BooleanField(default=True)

    # Not needed for a JWT API; drops the column inherited from AbstractBaseUser.
    last_login = None

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["email"]

    objects = UserManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("username"), name="user_username_ci_unique"
            ),
            models.UniqueConstraint(Lower("email"), name="user_email_ci_unique"),
        ]

    def __str__(self):
        return self.username
