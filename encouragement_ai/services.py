from django.utils.translation import gettext_lazy as _
from cognitive_model.models import StudentCognitiveModel
import random

class EncouragementService:
    @staticmethod
    def get_message(user):
        """
        Returns a support message based on cognitive profile.
        """
        model = StudentCognitiveModel.objects.get(user=user)
        
        # 1. High Frustration
        if model.frustration_risk > 0.7:
            messages = [
                _("أنت تظهر إصراراً عظيماً! الرياضيات كالعضلة، وأنت تدربها بقوة."),
                _("لا تقلق بشأن الأخطاء. إنها خطوات نحو النجاح!"),
                _("أنت تستطيع فعل ذلك! ربما تأخذ نفساً عميقاً وتحاول من زاوية مختلفة؟")
            ]
            return random.choice(messages)
            
        # 2. High Velocity / Mastery Gain
        if model.learning_velocity > 5.0:
            return _("رائع! أنت متألق! سرعة تعلمك تفوق التوقعات اليوم. 🚀")
            
        # 3. Confidence Boost
        if model.confidence_score < 40 and model.mastery_score > 60:
            return _("أنت تعرف أكثر مما تعتقد! ثق بمنطقك، أداؤك أفضل من الأمس.")
            
        # 4. Mastery Milestone
        if model.mastery_score > 90:
            return _("أسطوري! أنت تقترب من الإتقان. ركز على التفاصيل للوصول إلى 100%!")
            
        # 5. Default Encouragement
        return _("الاستمرارية هي مفتاح الإتقان. واصل تقدمك!")
