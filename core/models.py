from django.db import models
from django.contrib.auth.models import User
import json
from django.utils import timezone

class Subject(models.Model):
    """Модель предмета"""
    name = models.CharField('Название', max_length=100)
    code = models.CharField('Код', max_length=20, unique=True)
    icon = models.CharField('Иконка', max_length=10, default='📚')
    
    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    
    # Основные поля профиля
    grade = models.IntegerField('Класс', choices=[(9, '9 класс'), (11, '11 класс')], default=11)
    study_hours = models.IntegerField('Часов в неделю', default=10)
    target_score = models.TextField('Целевые баллы', default='{}')  # JSON как текст
    selected_subjects = models.TextField('Выбранные предметы', default='[]')  # JSON как текст
    onboarding_completed = models.BooleanField('Онбординг пройден', default=False)
    
    # Поля для настроения и энергии
    daily_mood = models.IntegerField(
        'Настроение сегодня', 
        choices=[
            (1, '😢 Плохо'), 
            (2, '😔 Не очень'), 
            (3, '😐 Нормально'), 
            (4, '🙂 Хорошо'), 
            (5, '😄 Отлично')
        ], 
        null=True, 
        blank=True
    )
    
    daily_energy = models.IntegerField(
        'Энергия сегодня', 
        choices=[
            (1, '😴 Низкая'), 
            (2, '😪 Ниже среднего'), 
            (3, '😐 Средняя'), 
            (4, '😊 Высокая'), 
            (5, '🔥 Очень высокая')
        ], 
        null=True, 
        blank=True
    )
    
    mood_updated = models.DateTimeField('Настроение обновлено', null=True, blank=True)
    
    # Настройки профиля
    notifications_enabled = models.BooleanField('Уведомления', default=True)
    dark_mode = models.BooleanField('Темная тема', default=False)
    daily_reminder_time = models.TimeField('Время напоминаний', default='19:00')
    
    # Статистика
    total_study_hours = models.FloatField('Всего часов занятий', default=0)
    current_streak = models.IntegerField('Дней подряд', default=0)
    best_streak = models.IntegerField('Лучшая серия', default=0)
    last_active = models.DateField('Последняя активность', auto_now=True)
    
    # Дополнительные поля для будущего расширения
    bio = models.TextField('О себе', max_length=500, blank=True, default='')
    avatar = models.ImageField('Аватар', upload_to='avatars/', null=True, blank=True)
    
    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'
        ordering = ['user__username']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_grade_display()}"
    
    # Методы для работы с JSON полями
    def get_target_scores(self):
        """Получить целевые баллы как словарь"""
        try:
            return json.loads(self.target_score)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def get_selected_subjects(self):
        """Получить выбранные предметы как список"""
        try:
            return json.loads(self.selected_subjects)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_target_scores(self, scores_dict):
        """Установить целевые баллы"""
        if not isinstance(scores_dict, dict):
            raise ValueError("scores_dict должен быть словарем")
        self.target_score = json.dumps(scores_dict, ensure_ascii=False)
    
    def set_selected_subjects(self, subjects_list):
        """Установить выбранные предметы"""
        if not isinstance(subjects_list, list):
            raise ValueError("subjects_list должен быть списком")
        self.selected_subjects = json.dumps(subjects_list, ensure_ascii=False)
    
    # Методы для работы с настроением и энергией
    def get_mood_emoji(self):
        """Получить эмодзи для настроения"""
        mood_map = {1: '😢', 2: '😔', 3: '😐', 4: '🙂', 5: '😄'}
        return mood_map.get(self.daily_mood, '😐')
    
    def get_energy_emoji(self):
        """Получить эмодзи для энергии"""
        energy_map = {1: '😴', 2: '😪', 3: '😐', 4: '😊', 5: '🔥'}
        return energy_map.get(self.daily_energy, '😐')
    
    def get_mood_text(self):
        """Получить текстовое описание настроения"""
        mood_texts = {
            1: 'Плохо',
            2: 'Не очень', 
            3: 'Нормально',
            4: 'Хорошо',
            5: 'Отлично'
        }
        return mood_texts.get(self.daily_mood, 'Не указано')
    
    def get_energy_text(self):
        """Получить текстовое описание энергии"""
        energy_texts = {
            1: 'Низкая',
            2: 'Ниже среднего',
            3: 'Средняя',
            4: 'Высокая',
            5: 'Очень высокая'
        }
        return energy_texts.get(self.daily_energy, 'Не указано')
    
    def update_mood(self, mood_value, energy_value=None):
        """Обновить настроение и энергию"""
        if mood_value not in [1, 2, 3, 4, 5]:
            raise ValueError("Некорректное значение настроения")
        
        self.daily_mood = mood_value
        self.mood_updated = timezone.now()
        
        if energy_value:
            if energy_value not in [1, 2, 3, 4, 5]:
                raise ValueError("Некорректное значение энергии")
            self.daily_energy = energy_value
        
        self.save()
    
    def update_streak(self):
        """Обновить счетчик дней подряд"""
        today = timezone.now().date()
        
        if self.last_active and self.last_active == today - timezone.timedelta(days=1):
            # Пользователь активен второй день подряд
            self.current_streak += 1
            if self.current_streak > self.best_streak:
                self.best_streak = self.current_streak
        elif self.last_active and self.last_active == today:
            # Уже обновляли сегодня
            pass
        else:
            # Сброс серии
            self.current_streak = 1
        
        self.last_active = today
        self.save()
    
    def add_study_hours(self, hours):
        """Добавить часы занятий"""
        if hours < 0:
            raise ValueError("Часы не могут быть отрицательными")
        self.total_study_hours += hours
        self.update_streak()
        self.save()
    
    def get_study_statistics(self):
        """Получить статистику по занятиям"""
        selected_count = len(self.get_selected_subjects())
        target_scores = self.get_target_scores()
        avg_target = sum(target_scores.values()) / len(target_scores) if target_scores else 0
        
        return {
            'selected_subjects_count': selected_count,
            'total_study_hours': round(self.total_study_hours, 1),
            'current_streak': self.current_streak,
            'best_streak': self.best_streak,
            'average_target_score': round(avg_target, 1),
            'hours_per_week': self.study_hours
        }
    
    def reset_daily_mood(self):
        """Сбросить ежедневное настроение (вызывать в начале дня)"""
        self.daily_mood = None
        self.daily_energy = None
        self.mood_updated = None
        self.save()
    
    def is_profile_complete(self):
        """Проверить, заполнен ли профиль"""
        required_fields = [
            self.grade is not None,
            self.study_hours is not None,
            len(self.get_selected_subjects()) > 0,
            len(self.get_target_scores()) > 0
        ]
        return all(required_fields)
    
    def get_subject_progress(self):
        """Получить прогресс по предметам (заглушка для будущей реализации)"""
        subjects = self.get_selected_subjects()
        return {subject: 0 for subject in subjects}
    
    def to_dict(self):
        """Представить профиль как словарь для API"""
        return {
            'username': self.user.username,
            'email': self.user.email,
            'grade': self.grade,
            'grade_display': self.get_grade_display(),
            'study_hours': self.study_hours,
            'selected_subjects': self.get_selected_subjects(),
            'target_scores': self.get_target_scores(),
            'onboarding_completed': self.onboarding_completed,
            'daily_mood': {
                'value': self.daily_mood,
                'emoji': self.get_mood_emoji(),
                'text': self.get_mood_text(),
                'updated': self.mood_updated.isoformat() if self.mood_updated else None
            },
            'daily_energy': {
                'value': self.daily_energy,
                'emoji': self.get_energy_emoji(),
                'text': self.get_energy_text()
            },
            'settings': {
                'notifications_enabled': self.notifications_enabled,
                'dark_mode': self.dark_mode,
                'daily_reminder_time': self.daily_reminder_time.strftime('%H:%M') if self.daily_reminder_time else '19:00'
            },
            'statistics': self.get_study_statistics(),
            'last_active': self.last_active.isoformat() if self.last_active else None,
            'is_complete': self.is_profile_complete()
        }


# Сигналы для автоматического создания профиля при создании пользователя
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Создать профиль пользователя при создании нового пользователя"""
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Сохранить профиль при сохранении пользователя"""
    if hasattr(instance, 'userprofile'):
        instance.userprofile.save()
    else:
        # Если профиль не существует, создаем его
        UserProfile.objects.create(user=instance)