from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from analytics.services import ReportingService

User = get_user_model()

class Command(BaseCommand):
    help = 'Generates weekly reports for all active users'

    def handle(self, *args, **options):
        users = User.objects.all()
        count = 0
        for user in users:
            ReportingService.generate_weekly_report(user)
            count += 1
        
        self.stdout.write(self.style.SUCCESS(f'Successfully generated {count} weekly reports.'))
