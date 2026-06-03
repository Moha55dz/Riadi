from django.utils import timezone
from .models import UserLevel, Badge, UserBadge, Streak
from django.db.models import F

class GamificationService:
    @staticmethod
    def award_xp(user, amount):
        """
        Award XP to a user and check for level up.
        """
        user_level, created = UserLevel.objects.get_or_create(user=user)
        user_level.xp += amount
        
        # Check for level up
        new_level = user_level.calculate_level()
        if new_level > user_level.level:
            user_level.level = new_level
            # potential notification logic here
            
        user_level.save()
        return user_level

    @staticmethod
    def update_streak(user):
        """
        Update user's daily streak.
        Should be called when a user completes a significant action (like a lesson or practice).
        """
        streak, created = Streak.objects.get_or_create(user=user)
        today = timezone.now().date()
        
        if streak.last_practice_date == today:
            # Already practiced today
            return streak
            
        if streak.last_practice_date == today - timezone.timedelta(days=1):
            # Consecutive day
            streak.current_streak += 1
        else:
            # Streak broken (or first time)
            streak.current_streak = 1
            
        if streak.current_streak > streak.longest_streak:
            streak.longest_streak = streak.current_streak
            
        streak.last_practice_date = today
        streak.save()
        
        # Streak Protection Logic (Simplified)
        # If user has 'streak_protector' badge, they can miss 1 day
        # For now, we'll just check if they are "protected"
        
        GamificationService.check_badges(user, 'streak_update')
        return streak

    @staticmethod
    def award_growth_mindset(user, action_context):
        """
        Special rewards for persistence and recovery.
        """
        if action_context == 'recovered_from_failure':
            GamificationService.award_xp(user, 20) # Bonus for persistence
            GamificationService.check_badges(user, 'growth_mindset')

    @staticmethod
    def check_badges(user, action_context=None):
        """
        Check and award badges based on user stats.
        """
        new_badges = []
        
        # 1. First Steps (First correct answer)
        if action_context == 'first_correct':
            badge_code = 'first_steps'
            if not UserBadge.objects.filter(user=user, badge__badge_type=badge_code).exists():
                badge = Badge.objects.filter(badge_type=badge_code).first()
                if badge:
                    UserBadge.objects.create(user=user, badge=badge)
                    new_badges.append(badge)

        # 2. Diagnostic Finisher
        if action_context == 'diagnostic_done':
            badge_code = 'diagnostic_done'
            if not UserBadge.objects.filter(user=user, badge__badge_type=badge_code).exists():
                badge = Badge.objects.filter(badge_type=badge_code).first()
                if badge:
                    UserBadge.objects.create(user=user, badge=badge)
                    new_badges.append(badge)

        # 3. Week Warrior (Streak >= 7)
        streak = getattr(user, 'streak', None)
        if streak and streak.current_streak >= 7:
            badge_code = 'week_warrior'
            if not UserBadge.objects.filter(user=user, badge__badge_type=badge_code).exists():
                 badge = Badge.objects.filter(badge_type=badge_code).first()
                 if badge:
                    UserBadge.objects.create(user=user, badge=badge)
                    new_badges.append(badge)

        # 4. Perfect Score (Awarded in diagnostic or practice with 100% accuracy)
        if action_context == 'perfect_session':
            badge_code = 'perfect_score'
            if not UserBadge.objects.filter(user=user, badge__badge_type=badge_code).exists():
                badge = Badge.objects.filter(badge_type=badge_code).first()
                if badge:
                    UserBadge.objects.create(user=user, badge=badge)
                    new_badges.append(badge)

        # 5. Growth Mindset (Recovered from repeated failures)
        if action_context == 'growth_mindset':
            badge_code = 'growth_mindset'
            if not UserBadge.objects.filter(user=user, badge__badge_type=badge_code).exists():
                badge = Badge.objects.filter(badge_type=badge_code).first()
                if badge:
                    UserBadge.objects.create(user=user, badge=badge)
                    new_badges.append(badge)

        return new_badges
