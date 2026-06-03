import math
from django.utils import timezone
from questions.models import Question, ErrorPattern
from analytics.models import StudentSkillMastery, DiagnosticSession, QuestionResponse, StudentErrorProfile
from curriculum.models import Skill, Topic
from django.db.models import Avg, F
from cognitive_model.services import CognitiveModelService
from django.contrib.auth.models import User
from typing import Dict, Any, Optional, Union
from django.utils.translation import gettext as _

class AdaptiveEngine:
    @staticmethod
    def analyze_preventive_diagnostic(session: DiagnosticSession) -> None:
        """
        Analyzes a completed diagnostic session and updates student mastery profiles.
        Groups responses by skill and calculates baseline mastery.
        """
        user = session.user
        responses = session.responses.all().select_related('question__skill')
        
        # Group responses by skill
        skill_performance = {} # {skill_id: [is_correct, ...]}
        
        for r in responses:
            skill_id = r.question.skill.id
            if skill_id not in skill_performance:
                skill_performance[skill_id] = []
            skill_performance[skill_id].append(r.is_correct)
            
        # Update Mastery
        for skill_id, results in skill_performance.items():
            success_rate = sum(results) / len(results)
            mastery, _ = StudentSkillMastery.objects.get_or_create(
                user=user,
                skill_id=skill_id
            )
            mastery.mastery_level = min(100.0, success_rate * 100)
            mastery.save()



    @staticmethod
    def analyze_error_persistency(user: User) -> Dict[str, Any]:
        """
        Analyzes the student's error history to identify ingrained misconceptions.
        """
        from analytics.models import StudentErrorProfile
        persistent_errors = StudentErrorProfile.objects.filter(user=user, frequency__gt=5).select_related('error_pattern')
        return {
            'count': persistent_errors.count(),
            'errors': persistent_errors
        }
    
    @staticmethod
    def generate_study_plan(user: User) -> Dict[str, Any]:
        """
        Generates a personalized weekly study plan.
        Considers weak skills, retention risk, and student velocity.
        """
        from cognitive_model.models import StudentCognitiveModel
        cog_model = CognitiveModelService.get_or_create_model(user)
        
        weak_skills = StudentSkillMastery.objects.filter(
            user=user, 
            mastery_level__lt=70
        ).select_related('skill').order_by('mastery_level')[:3]
        
        review_skills = []
        if cog_model.retention_strength < 60:
            review_skills = StudentSkillMastery.objects.filter(
                user=user,
                mastery_level__gt=70
            ).select_related('skill').order_by('last_practiced')[:2]
            
        return {
            'weak_skills': weak_skills,
            'review_skills': review_skills,
            'velocity': cog_model.learning_velocity,
            'estimated_mastery': f"{math.ceil(10 / max(0.1, cog_model.learning_velocity))} {_('sessions')}"
        }
    
    @staticmethod
    def calculate_next_review_date(mastery_level, is_correct):
        """
        Calculate next review interval using simplified SM-2 algorithm.
        Returns days until next review.
        """
        from datetime import timedelta
        
        if is_correct:
            # Increase interval based on mastery
            if mastery_level >= 80:
                return timedelta(days=7)  # Weekly for strong skills
            elif mastery_level >= 60:
                return timedelta(days=3)  # Every 3 days for moderate
            else:
                return timedelta(days=1)  # Daily for weak skills
        else:
            # Review again soon if incorrect
            return timedelta(hours=4)
    
    @staticmethod
    def select_adaptive_question(user: User) -> Optional['Question']:
        """
        Selects an appropriate question for the user's current mastery and state.
        Ensures a smooth difficulty curve (no jumps greater than 1).
        """
        from questions.models import Question
        from cognitive_model.models import StudentCognitiveModel
        from analytics.models import QuestionResponse
        
        cog_model = CognitiveModelService.get_or_create_model(user)
        
        # 1. Fatigue/Frustration Detection
        if cog_model.frustration_risk > 0.8:
            return "BREAK_SUGGESTED"

        # 2. Get difficulty of last question
        last_resp = QuestionResponse.objects.filter(session__user=user).order_by('-created_at').first()
        last_diff = last_resp.question.difficulty if last_resp else Question.Difficulty.MEDIUM
            
        # 3. Determine target difficulty
        # Flow State target: Mastery + Confidence influence
        # Convert mastery_score (0-100) to a difficulty scale (1-5)
        # Example: 0-20 -> 1, 21-40 -> 2, 41-60 -> 3, 61-80 -> 4, 81-100 -> 5
        mastery_score = cog_model.mastery_score
        if mastery_score <= 20:
            target_diff = Question.Difficulty.VERY_EASY
        elif mastery_score <= 40:
            target_diff = Question.Difficulty.EASY
        elif mastery_score <= 60:
            target_diff = Question.Difficulty.MEDIUM
        elif mastery_score <= 80:
            target_diff = Question.Difficulty.HARD
        else:
            target_diff = Question.Difficulty.VERY_HARD
        
        base_difficulty = target_diff
        
        # Adjust based on Confidence
        if cog_model.confidence_score > 80: 
            base_difficulty = min(5, base_difficulty + 1)
        elif cog_model.confidence_score < 30:
            base_difficulty = max(1, base_difficulty - 1)
            
        # 4. Difficulty Smoothing
        if last_resp:
            last_diff = last_resp.question.difficulty
            if abs(base_difficulty - last_diff) > 1:
                base_difficulty = last_diff + (1 if base_difficulty > last_diff else -1)

        # 5. Define target skill (weakest skill or first available)
        target_skill_mastery = StudentSkillMastery.objects.filter(user=user, mastery_level__lt=100).order_by('mastery_level').first()
        if target_skill_mastery:
            target_skill = target_skill_mastery.skill
        else:
            target_skill = Skill.objects.first()

        return AdaptiveEngine.create_algebra_question(target_skill, base_difficulty)
    
    
    @staticmethod
    def record_student_error(user: User, error_pattern: ErrorPattern) -> StudentErrorProfile:
        """
        Updates the frequency of a specific error pattern for a student.
        """
        if not error_pattern:
            return None

        profile, created = StudentErrorProfile.objects.get_or_create(
            user=user,
            error_pattern=error_pattern,
            defaults={'frequency': 0}
        )
        profile.frequency = F('frequency') + 1
        profile.save()
        
        # Trigger persistence logic if frequency is high
        # We can add more logic here later
        
        return profile

    @staticmethod
    def update_mastery_after_practice(user: User, question: Question, is_correct: bool, time_taken=0) -> StudentSkillMastery:
        """
        Update skill mastery using a weighted moving average approach.
        Also triggers Advanced Cognitive Model update.
        """
        mastery, created = StudentSkillMastery.objects.get_or_create(
            user=user,
            skill=question.skill,
            defaults={'mastery_level': 50.0}
        )
        
        # 1. Standard Mastery Logic (Legacy/Simplified)
        diff_weight = {1: 0.8, 2: 0.9, 3: 1.0, 4: 1.2, 5: 1.5}.get(question.difficulty, 1.0)
        current = mastery.mastery_level
        
        if is_correct:
            gain = 10 * diff_weight * ((100 - current) / 100)
            gain = max(gain, 1.0)
            mastery.mastery_level = min(100, current + gain)
        else:
            loss = 5 * (1 / diff_weight)
            mastery.mastery_level = max(0, current - loss)
        mastery.save()

        # 2. Advanced Cognitive Model Update
        # Find/create a "General Practice" session for the user if needed.
        # For MVP, we update the model directly or via a transient response.
        
        practice_session, _ = DiagnosticSession.objects.get_or_create(
            user=user, 
            is_completed=False, 
            defaults={'started_at': timezone.now()}
        )
        
        # Mocking a response for the update service
        response = QuestionResponse(
            question=question,
            is_correct=is_correct,
            time_taken_seconds=time_taken,
            session=practice_session
        )
        
        CognitiveModelService.update_after_response(user, response)

        # Clear dashboard cache
        from django.core.cache import cache
        cache.delete(f"student_dashboard_{user.id}")

        return mastery
    @staticmethod
    def generate_diagnostic_questions(count=20):
        """
        Dynamically generates unique algebraic equations for the diagnostic test.
        Balanced across difficulty levels.
        """
        from questions.models import Question
        from curriculum.models import Skill

        skill = Skill.objects.filter(name__icontains="Equation").first() or Skill.objects.first()
        if not skill:
            return []
            
        generated_questions = []
        # Target distribution: 30% Easy, 40% Medium, 30% Hard
        difficulties = [Question.Difficulty.EASY] * int(count * 0.3) + \
                      [Question.Difficulty.MEDIUM] * int(count * 0.4) + \
                      [Question.Difficulty.HARD] * (count - int(count * 0.3) - int(count * 0.4))
        
        for diff in difficulties:
            q = AdaptiveEngine.create_algebra_question(skill, difficulty=diff)
            if q:
                generated_questions.append(q)
                
        return generated_questions

    @staticmethod
    def create_algebra_question(skill, difficulty=None):
        """
        Generates a single algebra question with options, distractors, and hints.
        Supports Easy, Medium, and Hard difficulty levels.
        """
        from questions.models import Question, AnswerOption, ErrorPattern, QuestionHint
        import random

        if not difficulty:
            difficulty = random.choice([Question.Difficulty.EASY, Question.Difficulty.MEDIUM, Question.Difficulty.HARD])

        # Define question types based on difficulty
        if difficulty <= Question.Difficulty.EASY:
            types = ['x + a = b', 'x - a = b', 'ax = b']
        elif difficulty == Question.Difficulty.MEDIUM:
            types = ['ax + b = c', 'ax - b = c', 'x/a + b = c', 'a(x + b) = c']
        else: # HARD
            types = ['ax + b = cx + d', 'ax - b = cx + d', 'a(x + b) = cx + d']

        # Ensure we have common error patterns
        sign_error, _ = ErrorPattern.objects.get_or_create(name='خطأ في الإشارة', defaults={'description': 'خلط بين + و - عند نقل الحدود', 'remediation_statagy': 'تذكر: عند نقل حد إلى الطرف الآخر، تتغير إشارته!'})
        calc_error, _ = ErrorPattern.objects.get_or_create(name='خطأ في الحساب', defaults={'description': 'خطأ حسابي بسيط', 'remediation_statagy': 'تأكد من عمليات الجمع والطرح!'})
        inv_op_error, _ = ErrorPattern.objects.get_or_create(name='خطأ في العملية العكسية', defaults={'description': 'استخدام العملية الخاطئة لعزل x', 'remediation_statagy': 'لإلغاء الجمع، استخدم الطرح. لإلغاء الضرب، استخدم القسمة.'})

        for _ in range(10): # Try multiple times to find a unique, clean question
            eq_type = random.choice(types)
            x = random.randint(1, 15)
            question_text = ""
            hints = []
            distractors = [] # List of {'val': int, 'pattern': ErrorPattern}

            if eq_type == 'x + a = b':
                a = random.randint(1, 20)
                b = x + a
                question_text = f"أوجد قيمة x: x + {a} = {b}"
                hints = ["اعزل x عن طريق التخلص من الثابت.", f"اطرح {a} من الطرفين.", f"x = {b} - {a}"]
                distractors = [{'val': b + a, 'pattern': inv_op_error}, {'val': x + random.randint(1, 3), 'pattern': calc_error}]
            
            elif eq_type == 'ax = b':
                a = random.randint(2, 6)
                b = a * x
                question_text = f"أوجد قيمة x: {a}x = {b}"
                hints = ["اعزل x عن طريق عكس عملية الضرب.", f"اقسم الطرفين على {a}.", f"x = {b} / {a}"]
                distractors = [{'val': b + a, 'pattern': inv_op_error}, {'val': b - a, 'pattern': calc_error}]

            elif eq_type == 'ax + b = c':
                a = random.randint(2, 5)
                b = random.randint(1, 15)
                c = a * x + b
                question_text = f"أوجد قيمة x: {a}x + {b} = {c}"
                hints = [f"أولاً، اطرح {b} من الطرفين.", f"ثم، اقسم على {a} لإيجاد x."]
                distractors = [
                    {'val': (c + b) // a, 'pattern': sign_error}, # Forgot to flip sign
                    {'val': (c - b), 'pattern': inv_op_error} # Forgot to divide
                ]

            elif eq_type == 'a(x + b) = c':
                a = random.randint(2, 4)
                b = random.randint(1, 5)
                c = a * (x + b)
                question_text = f"أوجد قيمة x: {a}(x + {b}) = {c}"
                hints = [f"اقسم الطرفين على {a} أولاً.", f"ثم اطرح {b} من الطرفين."]
                distractors = [
                    {'val': (c // a) + b, 'pattern': sign_error},
                    {'val': c - (a * b), 'pattern': inv_op_error}
                ]

            elif eq_type == 'ax + b = cx + d':
                # ax - cx = d - b
                # (a - c)x = d - b
                # ensure (a-c) is non-zero and divides (d-b)
                a = random.randint(5, 10)
                c = random.randint(2, 4)
                b = random.randint(1, 10)
                d = (a - c) * x + b
                question_text = f"أوجد قيمة x: {a}x + {b} = {c}x + {d}"
                hints = ["انقل جميع حدود x إلى جانب واحد والثوابت إلى الجانب الآخر.", f"اطرح {c}x من الطرفين.", f"اطرح {b} من الطرفين، ثم اقسم."]
                distractors = [
                    {'val': (d + b) // (a - c), 'pattern': sign_error},
                    {'val': (d - b) // (a + c), 'pattern': inv_op_error}
                ]

            if not question_text or Question.objects.filter(text=question_text).exists():
                continue

            # Create the question
            question = Question.objects.create(
                text=question_text,
                skill=skill,
                difficulty=difficulty
            )

            # Create Hints
            for idx, h_text in enumerate(hints, 1):
                QuestionHint.objects.create(question=question, order=idx, text=h_text)

            # Create Correct Answer
            AnswerOption.objects.create(question=question, text=str(x), is_correct=True)

            # Ensure we have 3 distractors
            while len(distractors) < 3:
                offset = random.choice([-2, -1, 1, 2, 3])
                val = x + offset
                if val >= 0 and val != x and not any(d['val'] == val for d in distractors):
                    distractors.append({'val': val, 'pattern': calc_error})
            
            for d in distractors[:3]:
                AnswerOption.objects.create(
                    question=question,
                    text=str(d['val']),
                    is_correct=False,
                    error_pattern=d['pattern']
                )

            return question
        
        return None
