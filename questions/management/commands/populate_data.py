from django.core.management.base import BaseCommand
from curriculum.models import Subject, Unit, Topic, Skill, SubSkill
from questions.models import Question, AnswerOption
from django.utils.translation import activate

class Command(BaseCommand):
    help = 'Populates the database with sample math content'

    def handle(self, *args, **kwargs):
        activate('en') # Set default language for creation
        
        self.stdout.write('Creating curriculum...')
        
        # 1. Subject
        math, _ = Subject.objects.update_or_create(
            slug='math', 
            defaults={'name': 'الرياضيات', 'description': 'رياضيات المرحلة المتوسطة'}
        )
        
        # 2. Unit
        # Units don't have slugs, using name as lookup (but name changed...)
        # Better to lookup by name or stick to get_or_create if we don't care about updating exactly?
        # Let's try to update by order/subject if name changed.
        algebra, _ = Unit.objects.update_or_create(
            subject=math,
            order=1,
            defaults={'name': 'مقدمة في الجبر'}
        )
        
        # 3. Topic
        linear_eq, _ = Topic.objects.update_or_create(
            unit=algebra,
            order=1,
            defaults={'name': 'المعادلات الخطية'}
        )
        
        # 4. Skills
        # Skill 1: Solving One-Step Equations
        one_step, _ = Skill.objects.update_or_create(
            slug='one-step-equations',
            defaults={
                'topic': linear_eq,
                'name': 'حل المعادلات ذات الخطوة الواحدة',
                'description': 'حل معادلات مثل x + 5 = 12'
            }
        )
        
        # Skill 2: Solving Two-Step Equations
        two_step, _ = Skill.objects.update_or_create(
            slug='two-step-equations',
            defaults={
                'topic': linear_eq,
                'name': 'حل المعادلات ذات الخطوتين',
                'description': 'حل معادلات مثل 2x + 3 = 11'
            }
        )
        
        self.stdout.write('Creating questions...')
        
        # Questions for One-Step Equations
        self.create_question(
            one_step, 
            "أوجد قيمة x: x + 7 = 15", 
            [
                ("8", True, "none"),
                ("22", False, "calculation"), # Added instead of subtracted
                ("7", False, "other"), 
                ("-8", False, "calculation")
            ],
            Question.Difficulty.EASY
        )
        
        self.create_question(
            one_step, 
            "أوجد قيمة y: y - 4 = 9", 
            [
                ("13", True, "none"),
                ("5", False, "calculation"), # Subtracted instead of added
                ("-5", False, "calculation"), 
                ("36", False, "conceptual") # Multiplied?
            ],
            Question.Difficulty.EASY
        )
        
        self.create_question(
            one_step,
            "أوجد قيمة k: 3k = 12",
            [
                ("4", True, "none"),
                ("9", False, "calculation"), # Subtracted
                ("15", False, "calculation"), # Added
                ("36", False, "conceptual") # Multiplied
            ],
            Question.Difficulty.MEDIUM
        )

        # Questions for Two-Step Equations
        self.create_question(
            two_step,
            "أوجد قيمة x: 2x + 5 = 13",
            [
                ("4", True, "none"),
                ("9", False, "calculation"), 
                ("6.5", False, "conceptual"), # Divided first
                ("3", False, "calculation")
            ],
            Question.Difficulty.MEDIUM
        )
        
        self.create_question(
            two_step,
            "أوجد قيمة m: 3m - 7 = 8",
            [
                ("5", True, "none"),
                ("1/3", False, "calculation"), 
                ("15", False, "conceptual"), # Forgot to divide
                ("-5", False, "calculation")
            ],
            Question.Difficulty.HARD
        )
        
        self.stdout.write(self.style.SUCCESS('Successfully populated database'))

    def create_question(self, skill, text, options, difficulty):
        q, created = Question.objects.get_or_create(
            skill=skill,
            text=text,
            defaults={
                'difficulty': difficulty,
                'question_type': Question.QuestionType.MCQ
            }
        )
        
        if created:
            for opt_text, is_correct, error_type in options:
                AnswerOption.objects.create(
                    question=q,
                    text=opt_text,
                    is_correct=is_correct,
                    error_type=error_type
                )
