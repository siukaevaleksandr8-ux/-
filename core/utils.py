from django.contrib.auth.models import User
from progress.models import UserExam, SubjectProgress
from schedule.models import DailyTask

def get_platform_stats():
    """Получает реальную статистику платформы"""
    return {
        'total_users': User.objects.count(),
        'total_exams': UserExam.objects.count(),
        'total_study_hours': SubjectProgress.objects.aggregate(
            total=models.Sum('hours_studied')
        )['total'] or 0,
        'completed_tasks': DailyTask.objects.filter(is_completed=True).count(),
    }