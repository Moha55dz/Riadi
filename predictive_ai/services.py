import math
from cognitive_model.models import StudentCognitiveModel
from analytics.models import StudentSkillMastery
from django.db.models import Avg

class PredictiveService:
    @staticmethod
    def predict_mastery_time(user, skill):
        """
        Estimate sessions needed to reach 90% mastery.
        """
        cog_model = StudentCognitiveModel.objects.get(user=user)
        mastery_stats = StudentSkillMastery.objects.filter(user=user, skill=skill).first()
        
        if not mastery_stats:
            return "Unknown (Start practicing first)"
            
        current = mastery_stats.mastery_level
        velocity = max(0.5, cog_model.learning_velocity) # Min velocity for prediction
        
        if current >= 90:
            return "Mastered!"
            
        remaining = 90 - current
        sessions = math.ceil(remaining / velocity) if velocity > 0 else 10
        
        return f"{sessions} sessions"

    @staticmethod
    def calculate_exam_success(user):
        """
        Predict probability of passing an exam now.
        Uses Mastery, Confidence, and Consistency.
        """
        cog_model = StudentCognitiveModel.objects.get(user=user)
        
        # Weighted formula
        prob = (cog_model.mastery_score * 0.5) + \
               (cog_model.confidence_score * 0.3) + \
               (cog_model.consistency_score * 0.2)
               
        return round(prob, 1)
