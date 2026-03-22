# schedule/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta, date, time

class WeeklySchedule(models.Model):
    """Недельное расписание пользователя"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='weekly_schedules')
    week_start = models.DateField('Начало недели')
    week_end = models.DateField('Конец недели')
    total_hours = models.FloatField('Общее количество часов', default=0)
    generated_at = models.DateTimeField('Создано', auto_now_add=True)
    is_active = models.BooleanField('Активно', default=True)
    
    class Meta:
        ordering = ['-week_start']
        unique_together = ['user', 'week_start']
    
    def __str__(self):
        return f"{self.user.username} - {self.week_start} ({self.total_hours} ч)"
    
    @property
    def completion_rate(self):
        """Процент выполнения задач"""
        tasks = self.daily_tasks.all()
        if not tasks:
            return 0
        completed = tasks.filter(is_completed=True).count()
        return (completed / tasks.count()) * 100

class DailyTask(models.Model):
    """Ежедневная задача в расписании"""
    PRIORITY_CHOICES = [
        (1, 'Низкий'),
        (2, 'Средний'),
        (3, 'Высокий'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_tasks')
    weekly_schedule = models.ForeignKey(WeeklySchedule, on_delete=models.CASCADE, 
                                       related_name='daily_tasks', null=True, blank=True)
    subject = models.CharField('Предмет', max_length=100)
    title = models.CharField('Название задания', max_length=200)
    description = models.TextField('Описание', blank=True)
    date = models.DateField('Дата')
    start_time = models.TimeField('Время начала', null=True, blank=True)
    end_time = models.TimeField('Время окончания', null=True, blank=True)
    duration = models.IntegerField('Длительность (минуты)', default=90)
    priority = models.IntegerField('Приоритет', choices=PRIORITY_CHOICES, default=2)
    is_completed = models.BooleanField('Выполнено', default=False)
    completed_at = models.DateTimeField('Завершено в', null=True, blank=True)
    pomodoro_count = models.IntegerField('Счетчик помидоров', default=0)
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        ordering = ['date', 'start_time']
    
    def __str__(self):
        return f"{self.date} - {self.subject}: {self.title}"
    
    def save(self, *args, **kwargs):
        # Автоматически рассчитываем время окончания
        if self.start_time and not self.end_time:
            start_dt = datetime.combine(self.date, self.start_time)
            end_dt = start_dt + timedelta(minutes=self.duration)
            self.end_time = end_dt.time()
        
        # Если задача отмечена как выполненная, устанавливаем время выполнения
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        
        super().save(*args, **kwargs)

class PomodoroSession(models.Model):
    """Сессия техники Помодоро"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pomodoro_sessions')
    task = models.ForeignKey(DailyTask, on_delete=models.SET_NULL, 
                            null=True, blank=True, related_name='pomodoro_sessions')
    start_time = models.DateTimeField('Начало сессии', default=timezone.now)
    work_duration = models.IntegerField('Время работы (минуты)', default=25)
    break_duration = models.IntegerField('Время перерыва (минуты)', default=5)
    is_active = models.BooleanField('Активна', default=True)
    completed_cycles = models.IntegerField('Завершенные циклы', default=0)
    total_focus_minutes = models.IntegerField('Всего минут в фокусе', default=0)
    notes = models.TextField('Заметки', blank=True)
    
    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"Помодоро {self.user.username} - {self.start_time.strftime('%d.%m.%Y %H:%M')}"
    
    @property
    def end_time(self):
        """Расчетное время окончания"""
        total_minutes = (self.work_duration + self.break_duration) * self.completed_cycles
        return self.start_time + timedelta(minutes=total_minutes)
    
    @property
    def is_break_time(self):
        """Сейчас перерыв или работа?"""
        if not self.is_active:
            return False
        
        # Простая логика: нечетные циклы - работа, четные - перерыв
        return self.completed_cycles % 2 == 0
    
    def complete_cycle(self):
        """Завершить один цикл"""
        self.completed_cycles += 1
        
        # Если нечетный цикл (работа), добавляем к общему времени
        if self.completed_cycles % 2 == 1:
            self.total_focus_minutes += self.work_duration
        
        self.save()
        
        # Если есть связанная задача, увеличиваем счетчик помидоров
        if self.task:
            self.task.pomodoro_count += 1
            
            # Если набрано 4 помидора, отмечаем задачу как выполненную
            if self.task.pomodoro_count >= 4 and not self.task.is_completed:
                self.task.is_completed = True
                self.task.completed_at = timezone.now()
            
            self.task.save()

# Модель для настроек расписания (опционально)
class ScheduleSettings(models.Model):
    """Настройки генерации расписания"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='schedule_settings')
    preferred_start_time = models.TimeField('Предпочтительное время начала', default=time(9, 0))
    preferred_end_time = models.TimeField('Предпочтительное время окончания', default=time(21, 0))
    max_study_hours_per_day = models.IntegerField('Максимум часов в день', default=4)
    include_weekends = models.BooleanField('Включать выходные', default=False)
    break_duration = models.IntegerField('Длительность перерыва (минуты)', default=15)
    notification_before_minutes = models.IntegerField('Уведомление за (минут)', default=15)
    
    def __str__(self):
        return f"Настройки {self.user.username}"
# schedule/models.py - ДОБАВЬТЕ В КОНЕЦ ФАЙЛА:

class StudyGoal(models.Model):
    """Цель изучения предмета"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_goals')
    subject = models.CharField('Предмет', max_length=100)
    target_hours = models.IntegerField('Целевое количество часов', default=0)
    completed_hours = models.IntegerField('Выполнено часов', default=0)
    deadline = models.DateField('Дедлайн', null=True, blank=True)
    is_completed = models.BooleanField('Завершена', default=False)
    
    class Meta:
        ordering = ['deadline']
    
    def __str__(self):
        return f"{self.user.username} - {self.subject}: {self.completed_hours}/{self.target_hours}ч"
    
    @property
    def completion_percentage(self):
        if self.target_hours == 0:
            return 0
        return (self.completed_hours / self.target_hours) * 100

class FreeTimeSlot(models.Model):
    """Свободное время пользователя"""
    DAY_CHOICES = [
        (0, 'Понедельник'),
        (1, 'Вторник'),
        (2, 'Среда'),
        (3, 'Четверг'),
        (4, 'Пятница'),
        (5, 'Суббота'),
        (6, 'Воскресенье'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='free_time_slots')
    day_of_week = models.IntegerField('День недели', choices=DAY_CHOICES)
    start_time = models.TimeField('Начало')
    end_time = models.TimeField('Конец')
    is_recurring = models.BooleanField('Повторяется еженедельно', default=True)
    
    class Meta:
        ordering = ['day_of_week', 'start_time']
    
    def __str__(self):
        days = dict(self.DAY_CHOICES)
        return f"{self.user.username}: {days[self.day_of_week]} {self.start_time}-{self.end_time}"
    
    @property
    def duration_hours(self):
        """Длительность в часах"""
        start = datetime.combine(date.today(), self.start_time)
        end = datetime.combine(date.today(), self.end_time)
        return (end - start).seconds / 3600

class StudySession(models.Model):
    """Учебная сессия (альтернатива DailyTask)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_sessions')
    goal = models.ForeignKey(StudyGoal, on_delete=models.SET_NULL, null=True, blank=True, 
                            related_name='sessions')
    subject = models.CharField('Предмет', max_length=100)
    start_time = models.DateTimeField('Начало')
    end_time = models.DateTimeField('Конец')
    duration_minutes = models.IntegerField('Длительность (минуты)')
    notes = models.TextField('Заметки', blank=True)
    rating = models.IntegerField('Оценка продуктивности', choices=[
        (1, 'Низкая'),
        (2, 'Средняя'),
        (3, 'Высокая'),
    ], null=True, blank=True)
    
    class Meta:
        ordering = ['-start_time']
    
    def __str__(self):
        return f"{self.user.username} - {self.subject} ({self.start_time.strftime('%d.%m %H:%M')})"