from django.core.management.base import BaseCommand, CommandError

from api.models import Company


class Command(BaseCommand):
    help = "Give an existing user's company the platform ADMIN role."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, username, **options):
        updated = Company.objects.filter(user__username=username).update(role=Company.Role.ADMIN)
        if not updated:
            raise CommandError(f"No company found for user '{username}'.")
        self.stdout.write(self.style.SUCCESS(f"'{username}' is now a platform admin."))
