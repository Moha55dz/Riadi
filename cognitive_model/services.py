from .models import StudentCognitiveModel
from analytics.models import QuestionResponse
from django.db.models import Avg, StdDev
import math

class CognitiveModelService:
    @staticmethod
    def get_or_create_model(user):
        model, created = StudentCognitiveModel.objects.get_or_create(user=user)
        return model

    @staticmethod
    def update_after_response(user, response: QuestionResponse):
        """
        Updates the cognitive model after every interaction.
        """
        model = CognitiveModelService.get_or_create_model(user)
        model.total_interactions += 1
        
        # 1. Update Mastery Score (Weighted Moving Average)
        # Slower movement than simple analytics for stability
        alpha = 0.15 
        success = 100.0 if response.is_correct else 0.0
        # Difficulty weight (1.0 for Medium, 0.8 for Easy, 1.2 for Hard)
        diff_weight = {1: 0.8, 2: 0.9, 3: 1.0, 4: 1.2, 5: 1.4}.get(response.question.difficulty, 1.0)
        
        new_mastery = (model.mastery_score * (1 - alpha)) + (success * diff_weight * alpha)
        model.mastery_score = min(100.0, max(0.0, new_mastery))
        
        # 2. Update Confidence Score
        # Decreases if hints are used, increases with speed and correctness
        # (Assuming we track hint usage in response later, for now based on correct/wrong)
        if response.is_correct:
            model.confidence_score = min(100.0, model.confidence_score + 2.0)
            model.consecutive_failures = 0
        else:
            model.confidence_score = max(0.0, model.confidence_score - 5.0)
            model.consecutive_failures += 1
            
        # 3. Learning Velocity (Rate of change in mastery)
        model.learning_velocity = new_mastery - model.mastery_score # Simplistic diff
        
        # 4. Consistency Score (Inverse of variance in recent results)
        recent_responses = QuestionResponse.objects.filter(session__user=user).order_by('-created_at')[:10]
        if recent_responses.count() > 5:
            correct_list = [1 if r.is_correct else 0 for r in recent_responses]
            avg = sum(correct_list) / len(correct_list)
            variance = sum((x - avg) ** 2 for x in correct_list) / len(correct_list)
            model.consistency_score = max(0, 100 - (variance * 100))
            
        # 5. Frustration Risk
        # High if consecutive failures > 3 or many errors on easy questions
        fail_factor = (model.consecutive_failures / 5) # 5 failures = 1.0
        ease_penalty = 1.5 if response.question.difficulty <= 2 and not response.is_correct else 1.0
        model.frustration_risk = min(1.0, fail_factor * ease_penalty)
        
        # 6. Retention Strength
        # For now, reset to 100 on correctness, decays later via background task
        if response.is_correct:
            model.retention_strength = min(100.0, model.retention_strength + 5.0)
            
        model.save()
        return model
