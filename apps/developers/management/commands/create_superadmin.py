from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from apps.developers.models import Developer


class Command(BaseCommand):
    help = "Create a super admin account."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--name", default="Super Admin")

    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        name = options["name"]

        if Developer.objects.filter(email=email).exists():
            raise CommandError("An account with this email already exists.")

        try:
            validate_email(email)
            # Ask for the password so it stays out of the shell history.
            password = getpass("Password: ")
            if password != getpass("Confirm password: "):
                raise CommandError("Passwords do not match.")
            validate_password(password, user=Developer(email=email, full_name=name))
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        Developer.objects.create_superuser(
            email=email, password=password, full_name=name
        )
        self.stdout.write(self.style.SUCCESS(f"Super admin created: {email}"))
