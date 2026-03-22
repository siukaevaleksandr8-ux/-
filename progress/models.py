from django.db import models
from django.contrib.auth.models import User

# Экзамены пользователя
class UserExam(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exams')
    name = models.CharField('Название экзамена', max_length=200)
    exam_type = models.CharField('Тип', max_length=10, choices=[
        ('oge', 'ОГЭ'), 
        ('ege', 'ЕГЭ')
    ])
    exam_date = models.DateField('Дата экзамена')
    priority = models.IntegerField('Приоритет', default=1)
    
    def days_left(self):
        from datetime import date
        return (self.exam_date - date.today()).days
    
    def __str__(self):
        return f"{self.user.username} - {self.name}"

# Прогресс по предметам - ДОБАВЬ ЭТУ МОДЕЛЬ!
class SubjectProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subjects')
    subject_name = models.CharField('Предмет', max_length=100)
    confidence = models.IntegerField('Уверенность', default=3)  # 1-5
    hours_studied = models.IntegerField('Часов изучено', default=0)
    goal_hours = models.IntegerField('Цель часов', default=100)
    
    def progress_percent(self):
        if self.goal_hours > 0:
            return min(100, int((self.hours_studied / self.goal_hours) * 100))
        return 0
    
    def __str__(self):
        return f"{self.user.username} - {self.subject_name}"
