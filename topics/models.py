from django.db import models
from django.contrib.auth.models import User
from core.models import Subject

class Section(models.Model):
    """Раздел предмета (например: 'Кинематика')"""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='sections')
    name = models.CharField('Название раздела', max_length=200)
    order = models.PositiveIntegerField('Порядок', default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.subject.name} — {self.name}'


class Subtopic(models.Model):
    """Подтема (конкретный урок)"""
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='subtopics')
    title = models.CharField('Название подтемы', max_length=300)
    theory_hours = models.FloatField('Часов на теорию', default=1.0)
    practice_hours = models.FloatField('Часов на практику', default=1.0)
    order = models.PositiveIntegerField('Порядок', default=0)
    dependencies = models.ManyToManyField('self', symmetrical=False, blank=True, verbose_name='Зависимости')

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title


class UserTimeBlock(models.Model):
    """Занятое время пользователя (школа, кружки, сон)"""
    BLOCK_TYPES = [
        ('school', '🏫 Школа'),
        ('club', '🎯 Кружок'),
        ('sleep', '😴 Сон'),
        ('personal', '📌 Личные дела'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='time_blocks')
    day = models.IntegerField('День недели', choices=[
        (0, 'Пн'), (1, 'Вт'), (2, 'Ср'), (3, 'Чт'), (4, 'Пт'), (5, 'Сб'), (6, 'Вс')
    ])
    start = models.TimeField('Начало')
    end = models.TimeField('Конец')
    type = models.CharField('Тип', max_length=20, choices=BLOCK_TYPES)
    description = models.CharField('Описание', max_length=255, blank=True)

    def __str__(self):
        return f'{self.user.username} — {self.get_day_display()} {self.start}-{self.end}'


class TopicStudySession(models.Model):
    """Сгенерированное занятие"""
    SESSION_TYPES = [
        ('theory', '📘 Изучаем тему'),
        ('practice', '✍️ Закрепляем'),
        ('review', '🔄 Освежаем'),
        ('self_check', '🧪 Проверяем себя'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='topic_study_sessions')
    subtopic = models.ForeignKey(Subtopic, on_delete=models.CASCADE, null=True, blank=True)
    date = models.DateField('Дата')
    start = models.TimeField('Начало')
    end = models.TimeField('Конец')
    type = models.CharField('Тип', max_length=20, choices=SESSION_TYPES)
    completed = models.BooleanField('Выполнено', default=False)

    def __str__(self):
        return f'{self.date} {self.start}-{self.end} — {self.get_type_display()}'


class UserExam(models.Model):
    """Информация об экзамене пользователя"""
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='topic_exams'
    )
    subject = models.ForeignKey(
        Subject, 
        on_delete=models.CASCADE, 
        related_name='user_exams',
        null=True, 
        blank=True
    )
    
    exam_date = models.DateField('Дата экзамена')
    target_score = models.IntegerField('Целевой балл', default=80)
    ready_months = models.IntegerField('За сколько месяцев завершить теорию', default=2)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        verbose_name = 'Экзамен пользователя'
        verbose_name_plural = 'Экзамены пользователей'
        ordering = ['exam_date']
        db_table = 'topics_user_exam'

    def __str__(self):
        return f'{self.user.username} — {self.subject.name if self.subject else "Предмет"} ({self.exam_date})'
    
    def days_until_exam(self):
        from datetime import date
        return (self.exam_date - date.today()).days
    
    def theory_deadline(self):
        from datetime import timedelta
        return self.exam_date - timedelta(days=30 * self.ready_months)