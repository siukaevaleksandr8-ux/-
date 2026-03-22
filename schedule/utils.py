# schedule/utils.py
from core.models import UserProfile
from .models import StudyGoal
import json

def create_goals_from_profile(user):
    """Автоматически создает цели из профиля пользователя"""
    try:
        profile = user.userprofile
        subjects = profile.get_selected_subjects()
        target_scores = profile.get_target_scores()
        
        goals = []
        
        for subject in subjects:
            # Определяем тип экзамена по классу
            exam_type = 'ЕГЭ' if profile.grade == 11 else 'ОГЭ'
            
            # Получаем целевой балл
            target_score = target_scores.get(subject, 80 if exam_type == 'ЕГЭ' else 30)
            
            # Создаем или обновляем цель
            goal, created = StudyGoal.objects.update_or_create(
                user=user,
                subject=subject,
                defaults={
                    'exam_type': exam_type,
                    'target_score': target_score,
                    'current_score': 0,  # начальное значение
                    'priority': 2,  # средний приоритет по умолчанию
                }
            )
            
            # Рассчитываем часы
            goal.hours_per_week = goal.calculate_hours_needed()
            goal.save()
            
            goals.append(goal)
        
        return goals
    
    except UserProfile.DoesNotExist:
        # Создаем профиль, если его нет
        profile = UserProfile.objects.create(user=user)
        return []