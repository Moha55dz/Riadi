from django.utils import timezone
from .models import Question, AnswerOption
from analytics.models import DiagnosticSession, QuestionResponse, AssessmentSession, AssessmentResponse
from curriculum.models import Skill
from adaptive_engine.services import AdaptiveEngine
from analytics.gamification import GamificationService
import random
from typing import Dict, Any, List, Optional

class QuestionService:
    """
    Service layer for managing questions, diagnostic sessions, and practice interactions.
    """
    
    @staticmethod
    def get_or_create_diagnostic_session(user) -> DiagnosticSession:
        session = DiagnosticSession.objects.filter(user=user, is_completed=False).first()
        if not session:
            session = DiagnosticSession.objects.create(user=user)
        return session

    @staticmethod
    def get_next_diagnostic_question(session: DiagnosticSession) -> Optional[Question]:
        """
        Logic to pick the next question for a diagnostic test.
        Ensures 20 unique questions per session.
        """
        total_required = 20
        answered_ids = session.responses.values_list('question_id', flat=True)
        completed_count = len(answered_ids)
        
        if completed_count >= total_required:
            return None
            
        # exclude previously answered questions across ALL diagnostic sessions for this user
        all_time_answered = QuestionResponse.objects.filter(
            session__user=session.user
        ).values_list('question_id', flat=True)

        question = Question.objects.exclude(id__in=all_time_answered).order_by('?').first()
        
        # If no fresh questions left, generate new ones
        if not question:
            AdaptiveEngine.generate_diagnostic_questions(20)
            question = Question.objects.exclude(id__in=all_time_answered).order_by('?').first()
            
        return question

    @staticmethod
    def process_diagnostic_answer(session: DiagnosticSession, question: Question, option_id: int, time_taken: int) -> Dict[str, Any]:
        """
        Processes a diagnostic answer, updates session score, and triggers analysis if finished.
        """
        option = AnswerOption.objects.get(id=option_id, question=question)
        is_correct = option.is_correct
        
        # Save response
        QuestionResponse.objects.create(
            session=session,
            question=question,
            selected_option=option,
            is_correct=is_correct,
            time_taken_seconds=time_taken
        )
        
        if is_correct:
            session.score += 1
            session.save()
            GamificationService.award_xp(session.user, 5)
            GamificationService.update_streak(session.user)
        elif option.error_pattern:
            AdaptiveEngine.record_student_error(session.user, option.error_pattern)
            
        # Check if session is now complete
        total_required = 20
        if session.responses.count() >= total_required:
            session.is_completed = True
            session.completed_at = timezone.now()
            session.save()
            
            # Post-session intelligence tasks
            AdaptiveEngine.analyze_preventive_diagnostic(session)
            GamificationService.award_xp(session.user, 50)
            GamificationService.check_badges(session.user, 'diagnostic_done')
            
            return {'status': 'completed'}
            
        return {'status': 'ongoing'}

    @staticmethod
    def get_diagnostic_stats(session: DiagnosticSession) -> Dict[str, Any]:
        """
        Calculates and formats results for a finished diagnostic session.
        """
        responses = session.responses.all().select_related('question', 'selected_option__error_pattern')
        total = responses.count()
        correct = responses.filter(is_correct=True).count()
        
        accuracy = (correct / total * 100) if total > 0 else 0
        total_time = sum(r.time_taken_seconds for r in responses)
        
        errors = {}
        for r in responses:
            if not r.is_correct and r.selected_option and r.selected_option.error_pattern:
                pattern_name = r.selected_option.error_pattern.name
                errors[pattern_name] = errors.get(pattern_name, 0) + 1
        
        sorted_errors = [{'name': name, 'count': count} for name, count in sorted(errors.items(), key=lambda x: x[1], reverse=True)]
        
        return {
            'accuracy': accuracy,
            'avg_time': round(total_time / total, 1) if total > 0 else 0,
            'total_time': total_time,
            'errors': sorted_errors,
            'total_questions': total,
            'correct_count': correct
        }

    @staticmethod
    def select_practice_question(user) -> Optional[Question]:
        """
        Uses the adaptive engine to select the best question for a practice session.
        """
        question = AdaptiveEngine.select_adaptive_question(user)
        if question == "BREAK_SUGGESTED":
            return "BREAK_SUGGESTED"
        return question

    @staticmethod
    def process_practice_answer(user, question: Question, option_id: int) -> Dict[str, Any]:
        """
        Processes a practice answer, updates mastery, and triggers gamification.
        """
        option = AnswerOption.objects.get(id=option_id, question=question)
        is_correct = option.is_correct
        
        # Mastery update
        mastery = AdaptiveEngine.update_mastery_after_practice(user, question, is_correct)
        
        if is_correct:
            GamificationService.award_xp(user, 10)
            GamificationService.update_streak(user)
            GamificationService.check_badges(user, 'first_correct')
        elif option.error_pattern:
            AdaptiveEngine.record_student_error(user, option.error_pattern)
            
        return {
            'is_correct': is_correct,
            'selected_option': option,
            'new_mastery_level': mastery.mastery_level
        }

    @staticmethod
    def get_or_create_assessment_session(user) -> AssessmentSession:
        session = AssessmentSession.objects.filter(user=user, is_completed=False).first()
        if not session:
            session = AssessmentSession.objects.create(user=user)
        return session

    @staticmethod
    def get_next_assessment_question(session: AssessmentSession) -> Optional[Question]:
        """
        Logic to pick the next question for an independent assessment test.
        Ensures 20 unique questions per session.
        """
        total_required = 20
        answered_ids = session.responses.values_list('question_id', flat=True)
        completed_count = len(answered_ids)
        
        if completed_count >= total_required:
            return None
            
        # exclude previously answered questions across ALL assessment sessions for this user
        all_time_answered = AssessmentResponse.objects.filter(
            session__user=session.user
        ).values_list('question_id', flat=True)

        question = Question.objects.exclude(id__in=all_time_answered).order_by('?').first()
        
        # If no fresh questions left, fetch any available questions
        if not question:
            question = Question.objects.order_by('?').first()
            
        return question

    @staticmethod
    def process_assessment_answer(session: AssessmentSession, question: Question, option_id: int, time_taken: int) -> Dict[str, Any]:
        """
        Processes an assessment answer, updates student mastery and XP.
        """
        option = AnswerOption.objects.get(id=option_id, question=question)
        is_correct = option.is_correct
        
        # Save response
        AssessmentResponse.objects.create(
            session=session,
            question=question,
            selected_option=option,
            is_correct=is_correct,
            time_taken_seconds=time_taken
        )
        
        # Update Mastery & XP
        AdaptiveEngine.update_mastery_after_practice(session.user, question, is_correct)
        
        if is_correct:
            session.score += 1
            session.save()
            GamificationService.award_xp(session.user, 10)
            GamificationService.update_streak(session.user)
        elif option.error_pattern:
            AdaptiveEngine.record_student_error(session.user, option.error_pattern)
            
        # Check if session is now complete
        total_required = 20
        if session.responses.count() >= total_required:
            session.is_completed = True
            session.completed_at = timezone.now()
            session.save()
            
            GamificationService.award_xp(session.user, 50) # Bonus for completing the assessment
            GamificationService.check_badges(session.user, 'diagnostic_done') # We can reuse this trigger
            
            return {'status': 'completed'}
            
        return {'status': 'ongoing'}

    @staticmethod
    def get_assessment_stats(session: AssessmentSession) -> Dict[str, Any]:
        """
        Calculates and formats results for a finished assessment session.
        """
        responses = session.responses.all().select_related('question', 'selected_option__error_pattern')
        total = responses.count()
        correct = responses.filter(is_correct=True).count()
        
        accuracy = (correct / total * 100) if total > 0 else 0
        total_time = sum(r.time_taken_seconds for r in responses)
        
        errors = {}
        for r in responses:
            if not r.is_correct and r.selected_option and r.selected_option.error_pattern:
                pattern_name = r.selected_option.error_pattern.name
                errors[pattern_name] = errors.get(pattern_name, 0) + 1
        
        sorted_errors = [{'name': name, 'count': count} for name, count in sorted(errors.items(), key=lambda x: x[1], reverse=True)]
        
        return {
            'accuracy': accuracy,
            'avg_time': round(total_time / total, 1) if total > 0 else 0,
            'total_time': total_time,
            'errors': sorted_errors,
            'total_questions': total,
            'correct_count': correct
        }
