from datetime import timedelta
from django.utils import timezone
from typing import Dict, Any, List
from .models import WeeklyReport, QuestionResponse, StudentSkillMastery, StudentErrorProfile, DiagnosticSession, AssessmentSession, Streak, UserLevel, UserBadge
import json
from adaptive_engine.services import AdaptiveEngine
from cognitive_model.models import StudentCognitiveModel
from predictive_ai.services import PredictiveService
from encouragement_ai.services import EncouragementService
from django.utils.translation import gettext as _
from django.core.cache import cache

class ReportingService:
    @staticmethod
    def generate_weekly_report(user):
        """
        Gathers data from the last 7 days and creates a WeeklyReport object.
        """
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=7)
        
        # 1. Total usage metrics
        responses = QuestionResponse.objects.filter(
            session__user=user,
            created_at__date__range=[start_date, end_date]
        )
        
        q_answered = responses.count()
        q_correct = responses.filter(is_correct=True).count()
        total_time = sum(r.time_taken_seconds for r in responses)
        
        # 2. Skill Improvement (Skills that went up in mastery this week)
        # This is simplified: just looking for skills with mastery > 0
        skills = StudentSkillMastery.objects.filter(user=user)
        improved_count = skills.filter(last_practiced__date__range=[start_date, end_date]).count()
        
        # 3. Identify Strengths and Weaknesses
        strong = list(skills.filter(mastery_level__gte=80).values_list('skill__name', flat=True))
        weak = list(skills.filter(mastery_level__lt=50).values_list('skill__name', flat=True))
        
        # Create the report
        report = WeeklyReport.objects.create(
            user=user,
            start_date=start_date,
            end_date=end_date,
            questions_answered=q_answered,
            questions_correct=q_correct,
            time_spent_minutes=total_time // 60,
            skills_improved_count=improved_count,
            weak_areas=json.dumps(weak),
            strong_areas=json.dumps(strong)
        )
        
        return report

class AnalyticsService:
    """
    Main service for dashboard and high-level student analytics.
    """
    @staticmethod
    def get_dashboard_data(user) -> Dict[str, Any]:
        """
        Gathers all data for the student dashboard.
        Results are cached for 5 minutes to ensure high performance.
        """
        cache_key = f"student_dashboard_{user.id}"
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data

        # Optimized fetching
        masteries = StudentSkillMastery.objects.filter(user=user).select_related('skill')
        recent_sessions = DiagnosticSession.objects.filter(user=user, is_completed=True).order_by('-completed_at')[:5]
        streak, created = Streak.objects.get_or_create(user=user)
        level, created = UserLevel.objects.get_or_create(user=user)
        badges = UserBadge.objects.filter(user=user).select_related('badge')
        error_profiles = StudentErrorProfile.objects.filter(user=user).select_related('error_pattern').order_by('-frequency')[:3]
        weekly_reports = WeeklyReport.objects.filter(user=user).order_by('-end_date')[:3]
        
        from cognitive_model.services import CognitiveModelService
        cog_model = CognitiveModelService.get_or_create_model(user)
        
        # External Services
        study_plan = AdaptiveEngine.generate_study_plan(user)
        exam_prob = PredictiveService.calculate_exam_success(user)
        encouragement_msg = EncouragementService.get_message(user)
        
        # Chart Formatting
        mastery_chart = [
            {'name': _(m.skill.name), 'level': m.mastery_level}
            for m in masteries
        ]
        
        cognitive_chart = [
            {'name': 'الإتقان', 'level': cog_model.mastery_score},
            {'name': 'الثقة', 'level': cog_model.confidence_score},
            {'name': 'الاستمرارية', 'level': cog_model.consistency_score},
            {'name': 'سرعة التعلم', 'level': min(100, cog_model.learning_velocity * 10)},
            {'name': 'الاحتفاظ', 'level': cog_model.retention_strength},
        ]

        # Formatted metrics for UI progress bars
        cognitive_metrics = [
            (_('سرعة التعلم'), round(cog_model.learning_velocity * 10, 1), _('سرعتك في التكيف مع المفاهيم الجديدة.'), 'indigo'),
            (_('الاستمرارية'), round(cog_model.consistency_score, 0), _('استقرار الأداء خلال آخر 10 جلسات.'), 'purple'),
            (_('الاحتفاظ'), round(cog_model.retention_strength, 0), _('قوة الذاكرة طويلة المدى المتوقعة.'), 'emerald'),
            (_('الثقة'), round(cog_model.confidence_score, 0), _('مستوى ثقتك المبلغ عنه والمكتشف بواسطة الذكاء الاصطناعي.'), 'amber'),
        ]
        
        total_diagnostics = DiagnosticSession.objects.filter(user=user, is_completed=True).count() + \
                           AssessmentSession.objects.filter(user=user, is_completed=True).count()
        
        result = {
            'total_diagnostics': total_diagnostics,
            'masteries': masteries,
            'mastery_data_json': json.dumps(mastery_chart),
            'cognitive_map_json': json.dumps(cognitive_chart),
            'cognitive_metrics': cognitive_metrics,
            'cog_model': cog_model,
            'exam_prob': exam_prob,
            'encouragement_msg': encouragement_msg,
            'recent_sessions': recent_sessions,
            'study_plan': study_plan,
            'streak': streak,
            'profile': {
                'level': level.level,
                'xp': level.xp,
                'xp_progress': level.xp % 100,
            },
            'badges': badges,
            'error_profiles': error_profiles,
            'weekly_reports': weekly_reports,
        }
        
        cache.set(cache_key, result, 300) # Cache for 5 minutes
        return result
