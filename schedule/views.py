from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.utils import timezone
from datetime import datetime, timedelta, date, time
import json
import random

from .models import WeeklySchedule, DailyTask, PomodoroSession
from progress.models import SubjectProgress
from core.models import UserProfile

# ====================== РЕДИРЕКТЫ НА НОВЫЕ СТРАНИЦЫ ======================

def schedule_dashboard(request):
    """Редирект на новое расписание из topics"""
    return redirect('topics:schedule')

def schedule_generator_redirect(request):
    """Редирект на генератор расписания"""
    return redirect('topics:generate_schedule')

# ====================== ГЕНЕРАТОР РАСПИСАНИЯ (ОСТАВЛЯЕМ ДЛЯ СОВМЕСТИМОСТИ) ======================

@login_required
def generate_schedule_api(request):
    """API для генерации расписания"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Метод не разрешен'}, status=405)
    
    try:
        # Получаем профиль пользователя
        profile = UserProfile.objects.get(user=request.user)
        selected_subjects = profile.get_selected_subjects()
        weekly_hours = profile.study_hours
        
        if not selected_subjects:
            return JsonResponse({
                'success': False,
                'error': 'Сначала выберите предметы в онбординге',
                'redirect': '/onboarding/'
            }, status=400)
        
        # Определяем даты недели
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        # Создаем или обновляем недельное расписание
        weekly_schedule, created = WeeklySchedule.objects.update_or_create(
            user=request.user,
            week_start=week_start,
            defaults={
                'week_end': week_end,
                'total_hours': weekly_hours,
                'generated_at': timezone.now()
            }
        )
        
        # Удаляем старые задачи этой недели
        DailyTask.objects.filter(
            user=request.user,
            date__range=[week_start, week_end]
        ).delete()
        
        # Получаем прогресс по предметам
        subject_progress = {}
        for subj in SubjectProgress.objects.filter(user=request.user):
            subject_progress[subj.subject_name] = subj.confidence
        
        # Генерация расписания
        generated_tasks = generate_weekly_schedule(
            user=request.user,
            weekly_schedule=weekly_schedule,
            subjects=selected_subjects,
            weekly_hours=weekly_hours,
            subject_progress=subject_progress
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Создано {generated_tasks} задач на неделю',
            'week_start': week_start.strftime('%d.%m.%Y'),
            'week_end': week_end.strftime('%d.%m.%Y'),
            'tasks_count': generated_tasks,
            'redirect': '/schedule/'
        })
    
    except UserProfile.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Сначала заполните профиль',
            'redirect': '/onboarding/'
        }, status=400)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Ошибка при генерации: {str(e)}'
        }, status=500)

def generate_weekly_schedule(user, weekly_schedule, subjects, weekly_hours, subject_progress):
    """Алгоритм генерации расписания"""
    tasks_created = 0
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
    
    # Распределение часов по дням (больше в будни, меньше в выходные)
    daily_hours = {
        0: 2.5,  # Пн
        1: 2.5,  # Вт
        2: 2.5,  # Ср
        3: 2.5,  # Чт
        4: 2.5,  # Пт
        5: 1.5,  # Сб
        6: 1.0,  # Вс
    }
    
    # Нормализуем распределение под общее количество часов
    total_distributed = sum(daily_hours.values())
    for day in daily_hours:
        daily_hours[day] = (daily_hours[day] / total_distributed) * weekly_hours
    
    # Приоритет слабым предметам
    weak_subjects = [s for s in subjects if subject_progress.get(s, 5) <= 2]
    strong_subjects = [s for s in subjects if subject_progress.get(s, 5) > 2]
    
    # Генерация задач для каждого дня
    for day_offset in range(7):
        current_date = weekly_schedule.week_start + timedelta(days=day_offset)
        day_hours = daily_hours[day_offset]
        
        if day_hours <= 0:
            continue
        
        # Определяем предметы для дня
        day_subjects = []
        if day_offset % 2 == 0 and weak_subjects:  # Четные дни - слабые предметы
            day_subjects = weak_subjects[:2]
        else:  # Нечетные дни - все предметы
            day_subjects = subjects[:min(3, len(subjects))]
        
        if not day_subjects:
            continue
        
        # Распределяем время по предметам
        hours_per_subject = day_hours / len(day_subjects)
        
        for i, subject in enumerate(day_subjects):
            # Определяем время начала
            start_time = get_start_time(day_offset, i)
            
            # Создаем задачу
            task = DailyTask.objects.create(
                user=user,
                weekly_schedule=weekly_schedule,
                date=current_date,
                subject=subject,
                title=get_task_title(subject, i),
                description=get_task_description(subject),
                duration=int(hours_per_subject * 60),  # Переводим в минуты
                priority=3 if subject in weak_subjects else 2,
                start_time=start_time,
                end_time=calculate_end_time(start_time, hours_per_subject)
            )
            tasks_created += 1
    
    return tasks_created

def calculate_end_time(start_time, duration_hours):
    """Рассчитать время окончания занятия"""
    if not start_time:
        return None
    
    # Преобразуем время в datetime для вычислений
    start_datetime = datetime.combine(date.today(), start_time)
    end_datetime = start_datetime + timedelta(hours=duration_hours)
    
    # Проверяем, не слишком ли поздно
    if end_datetime.hour >= 22:  # Не позже 22:00
        end_datetime = datetime.combine(date.today(), time(21, 30))
    
    return end_datetime.time()

# ====================== УПРАВЛЕНИЕ ЗАДАЧАМИ ======================

@login_required
def complete_task(request, task_id):
    """Отметить задачу как выполненную"""
    task = get_object_or_404(DailyTask, id=task_id, user=request.user)
    
    task.is_completed = True
    task.completed_at = timezone.now()
    task.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'task_id': task.id})
    
    messages.success(request, f'Задача "{task.title}" отмечена как выполненная!')
    return redirect('schedule_dashboard')

@login_required
def edit_task(request, task_id):
    """Редактировать задачу"""
    task = get_object_or_404(DailyTask, id=task_id, user=request.user)
    
    if request.method == 'POST':
        task.subject = request.POST.get('subject', task.subject)
        task.title = request.POST.get('title', task.title)
        task.description = request.POST.get('description', task.description)
        task.duration = int(request.POST.get('duration', task.duration))
        
        # Время начала
        time_str = request.POST.get('start_time')
        if time_str:
            try:
                task.start_time = datetime.strptime(time_str, '%H:%M').time()
            except:
                pass
        
        task.save()
        
        messages.success(request, 'Задача обновлена!')
        return redirect('schedule_dashboard')
    
    return render(request, 'schedule/edit_task.html', {'task': task})

@login_required
def delete_task(request, task_id):
    """Удалить задачу"""
    task = get_object_or_404(DailyTask, id=task_id, user=request.user)
    
    if request.method == 'POST':
        task.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True})
        
        messages.success(request, 'Задача удалена!')
    
    return redirect('schedule_dashboard')

# ====================== ПОМОДОРО ТАЙМЕР ======================

@login_required
def pomodoro_timer(request):
    """Страница таймера Помодоро"""
    # Получаем активные задачи на сегодня
    today = date.today()
    today_tasks = DailyTask.objects.filter(
        user=request.user, 
        date=today,
        is_completed=False
    ).order_by('priority', 'start_time')
    
    # Активная сессия Помодоро
    active_session = PomodoroSession.objects.filter(
        user=request.user,
        is_active=True
    ).last()
    
    # История сессий за сегодня
    today_sessions = PomodoroSession.objects.filter(
        user=request.user,
        start_time__date=today
    ).order_by('-start_time')[:10]
    
    context = {
        'today_tasks': today_tasks,
        'active_session': active_session,
        'today_sessions': today_sessions,
        'today': today,
        'default_work_time': 25,  # 25 минут работы
        'default_break_time': 5,  # 5 минут перерыва
    }
    return render(request, 'schedule/pomodoro.html', context)

@login_required
def start_pomodoro(request):
    """Начать сессию Помодоро"""
    if request.method == 'POST':
        task_id = request.POST.get('task_id')
        work_duration = int(request.POST.get('work_time', 25))
        break_duration = int(request.POST.get('break_time', 5))
        
        task = None
        if task_id and task_id != 'none':
            task = DailyTask.objects.filter(id=task_id, user=request.user).first()
        
        # Завершаем предыдущую активную сессию
        PomodoroSession.objects.filter(
            user=request.user,
            is_active=True
        ).update(is_active=False)
        
        # Создаем новую сессию
        session = PomodoroSession.objects.create(
            user=request.user,
            task=task,
            work_duration=work_duration,
            break_duration=break_duration,
            is_active=True,
            start_time=timezone.now()
        )
        
        return JsonResponse({
            'success': True,
            'session_id': session.id,
            'work_time': work_duration,
            'break_time': break_duration,
            'start_time': session.start_time.isoformat(),
            'task_name': task.title if task else 'Общая сессия'
        })
    
    return JsonResponse({'success': False, 'error': 'Неверный запрос'}, status=400)

@login_required
def complete_pomodoro_cycle(request, session_id):
    """Завершить цикл Помодоро"""
    try:
        session = PomodoroSession.objects.get(id=session_id, user=request.user)
        session.completed_cycles += 1
        session.save()
        
        # Если есть связанная задача, увеличиваем счетчик помидоров
        if session.task:
            session.task.pomodoro_count += 1
            
            # Если набрано 4 помидора, отмечаем как выполненное
            if session.task.pomodoro_count >= 4:
                session.task.is_completed = True
                session.task.completed_at = timezone.now()
            
            session.task.save()
        
        return JsonResponse({
            'success': True,
            'completed_cycles': session.completed_cycles,
            'task_completed': session.task.is_completed if session.task else False
        })
        
    except PomodoroSession.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Сессия не найдена'}, status=404)

@login_required
def stop_pomodoro(request, session_id):
    """Остановить сессию Помодоро"""
    try:
        session = PomodoroSession.objects.get(id=session_id, user=request.user)
        session.is_active = False
        session.save()
        
        return JsonResponse({'success': True})
        
    except PomodoroSession.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Сессия не найдена'}, status=404)

# ====================== API ДЛЯ ФРОНТЕНДА ======================

@login_required
def get_todays_schedule(request):
    """API: Получить расписание на сегодня"""
    today = date.today()
    tasks = DailyTask.objects.filter(
        user=request.user,
        date=today
    ).order_by('start_time')
    
    tasks_data = []
    for task in tasks:
        tasks_data.append({
            'id': task.id,
            'subject': task.subject,
            'title': task.title,
            'start_time': task.start_time.strftime('%H:%M') if task.start_time else '',
            'end_time': task.end_time.strftime('%H:%M') if task.end_time else '',
            'duration': task.duration,
            'priority': task.get_priority_display(),
            'is_completed': task.is_completed,
            'pomodoro_count': task.pomodoro_count,
            'description': task.description,
        })
    
    return JsonResponse({
        'success': True,
        'tasks': tasks_data,
        'date': today.strftime('%d.%m.%Y'),
        'day_name': today.strftime('%A')
    })

@login_required
def get_weekly_schedule(request):
    """API: Получить расписание на неделю"""
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    tasks = DailyTask.objects.filter(
        user=request.user,
        date__range=[week_start, week_end]
    ).order_by('date', 'start_time')
    
    # Группируем по дням
    schedule_data = {}
    for day_offset in range(7):
        day_date = week_start + timedelta(days=day_offset)
        day_tasks = tasks.filter(date=day_date)
        
        schedule_data[day_date.strftime('%Y-%m-%d')] = [
            {
                'id': t.id,
                'subject': t.subject,
                'title': t.title,
                'start_time': t.start_time.strftime('%H:%M') if t.start_time else '',
                'duration': t.duration,
                'is_completed': t.is_completed
            }
            for t in day_tasks
        ]
    
    return JsonResponse({
        'success': True,
        'schedule': schedule_data,
        'week_start': week_start.strftime('%d.%m.%Y'),
        'week_end': week_end.strftime('%d.%m.%Y')
    })

@login_required
def get_pomodoro_stats(request):
    """API: Статистика по технике Помодоро"""
    today = date.today()
    
    # Сессии за сегодня
    today_sessions = PomodoroSession.objects.filter(
        user=request.user,
        start_time__date=today
    )
    
    # Всего сессий
    total_sessions = PomodoroSession.objects.filter(user=request.user).count()
    
    # Общее время в фокусе
    total_focus_minutes = sum(
        s.work_duration * s.completed_cycles 
        for s in PomodoroSession.objects.filter(user=request.user)
    )
    
    return JsonResponse({
        'success': True,
        'today': {
            'sessions_count': today_sessions.count(),
            'completed_cycles': sum(s.completed_cycles for s in today_sessions),
            'focus_minutes': sum(s.work_duration * s.completed_cycles for s in today_sessions),
        },
        'total': {
            'sessions_count': total_sessions,
            'focus_hours': total_focus_minutes // 60,
            'focus_minutes': total_focus_minutes % 60,
        }
    })

# ====================== НАПОМИНАНИЯ ======================

@login_required
def set_reminder(request, task_id):
    """Установить напоминание для задачи"""
    task = get_object_or_404(DailyTask, id=task_id, user=request.user)
    
    if request.method == 'POST':
        reminder_minutes = int(request.POST.get('reminder_minutes', 15))
        
        # Рассчитываем время напоминания
        if task.start_time:
            task_datetime = datetime.combine(task.date, task.start_time)
            reminder_time = task_datetime - timedelta(minutes=reminder_minutes)
            
            # Здесь можно добавить логику отправки уведомлений
            # Например, через Celery или встроенные уведомления Django
            
            return JsonResponse({
                'success': True,
                'message': f'Напоминание установлено за {reminder_minutes} минут',
                'reminder_time': reminder_time.strftime('%H:%M')
            })
    
    return JsonResponse({'success': False, 'error': 'Неверный запрос'}, status=400)

# ====================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ======================

def get_task_title(subject, index):
    """Генератор названий задач"""
    templates = {
        'математика': ['Решение задач', 'Теория вероятности', 'Геометрические задачи', 'Алгебраические выражения'],
        'русский язык': ['Сочинение', 'Грамматика', 'Анализ текста', 'Орфография и пунктуация'],
        'физика': ['Решение задач', 'Лабораторная работа', 'Конспект теории', 'Эксперименты'],
        'информатика': ['Программирование', 'Алгоритмы', 'Базы данных', 'Сети и интернет'],
        'обществознание': ['Эссе', 'Терминология', 'Анализ документов', 'Подготовка к дискуссии'],
        'биология': ['Конспект', 'Лабораторная', 'Решение задач по генетике', 'Подготовка к тесту'],
        'химия': ['Решение задач', 'Лабораторная работа', 'Органическая химия', 'Неорганическая химия'],
        'история': ['Конспект', 'Анализ источников', 'Подготовка к эссе', 'Хронология событий'],
        'английский': ['Грамматика', 'Аудирование', 'Чтение', 'Письмо', 'Говорение'],
    }
    
    default_templates = ['Изучение теории', 'Практика', 'Повторение', 'Тестирование', 'Решение задач']
    
    subject_lower = subject.lower()
    for key in templates:
        if key in subject_lower:
            return templates[key][index % len(templates[key])]
    
    return default_templates[index % len(default_templates)]

def get_task_description(subject):
    """Генератор описаний задач"""
    descriptions = {
        'математика': 'Решение задач повышенной сложности для подготовки к ЕГЭ',
        'русский язык': 'Подготовка к сочинению и тестовой части экзамена',
        'физика': 'Решение задач по механике, электродинамике и квантовой физике',
        'информатика': 'Разработка и отладка программ, изучение алгоритмов',
        'обществознание': 'Анализ социальных процессов и подготовка к эссе',
        'биология': 'Изучение биологических процессов и решение генетических задач',
        'химия': 'Решение расчетных задач и подготовка к лабораторным работам',
        'история': 'Анализ исторических документов и подготовка к эссе',
        'английский': 'Совершенствование языковых навыков для успешной сдачи экзамена',
    }
    
    subject_lower = subject.lower()
    for key in descriptions:
        if key in subject_lower:
            return descriptions[key]
    
    return 'Подготовка к экзамену по выбранному предмету'

def get_start_time(day_offset, task_index):
    """Определение времени начала задачи"""
    # Базовое время для разных дней
    if day_offset < 5:  # Будни
        base_times = [
            time(9, 0),   # 9:00
            time(11, 30), # 11:30
            time(14, 0),  # 14:00
            time(16, 30), # 16:30
            time(19, 0),  # 19:00
        ]
    else:  # Выходные
        base_times = [
            time(10, 0),  # 10:00
            time(13, 0),  # 13:00
            time(15, 30), # 15:30
            time(18, 0),  # 18:00
        ]
    
    if task_index < len(base_times):
        return base_times[task_index]
    
    # Если индекс больше массива, равномерно распределяем
    hour = 10 + (task_index * 2)
    if hour >= 22:  # Не позже 22:00
        hour = 20
    return time(hour, 0)