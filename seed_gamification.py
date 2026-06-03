import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'riadi_project.settings')
django.setup()

from analytics.models import Badge

def seed_badges():
    badges = [
        {
            'name': 'First Steps',
            'badge_type': 'first_steps',
            'description': 'Awarded for your first correct answer!',
            'icon': 'fa-solid fa-seedling text-green-500'
        },
        {
            'name': 'Diagnostic Finisher',
            'badge_type': 'diagnostic_done',
            'description': 'Awarded for completing your first diagnostic test.',
            'icon': 'fa-solid fa-bullseye text-red-500'
        },
        {
            'name': 'Week Warrior',
            'badge_type': 'week_warrior',
            'description': 'Maintain a 7-day practice streak.',
            'icon': 'fa-solid fa-fire text-orange-500'
        },
        {
            'name': 'Skill Master',
            'badge_type': 'skill_master',
            'description': 'Master an entire skill with 100% accuracy.',
            'icon': 'fa-solid fa-crown text-yellow-500'
        },
        {
            'name': 'Perfect Score',
            'badge_type': 'perfect_score',
            'description': 'Get every question right in a 20-question session.',
            'icon': 'fa-solid fa-star text-yellow-400'
        }
    ]

    for b_data in badges:
        badge, created = Badge.objects.get_or_create(
            badge_type=b_data['badge_type'],
            defaults={
                'name': b_data['name'],
                'description': b_data['description'],
                'icon': b_data['icon']
            }
        )
        if not created:
            badge.icon = b_data['icon']
            badge.save()
        if created:
            print(f"Created badge: {badge.name}")
        else:
            print(f"Badge already exists: {badge.name}")

if __name__ == "__main__":
    seed_badges()
