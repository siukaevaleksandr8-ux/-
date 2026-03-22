from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Sum, Avg, Count
from django.contrib.auth.models import User
import json
from datetime import datetime, date, timedelta
import random

# Словарь предметов
subjects = {
    'math': {'name': 'Математика', 'icon': '∫'},
    'russian': {'name': 'Русский язык', 'icon': 'А'},
    'physics': {'name': 'Физика', 'icon': '⚛'},
    'informatics': {'name': 'Информатика', 'icon': '💻'},
    'history': {'name': 'История', 'icon': '📜'},
    'social': {'name': 'Обществознание', 'icon': '👥'},
    'biology': {'name': 'Биология', 'icon': '🧬'},
    'chemistry': {'name': 'Химия', 'icon': '⚗'},
    'english': {'name': 'Английский', 'icon': '🇬🇧'},
    'literature': {'name': 'Литература', 'icon': '📖'},
    'geography': {'name': 'География', 'icon': '🌍'}
}

def home(request):
    """Главная страница с реальной статистикой"""
    from .models import UserProfile
    
    total_users = User.objects.count()
    total_hours = UserProfile.objects.aggregate(total=Sum('total_study_hours'))['total'] or 0
    avg_streak = UserProfile.objects.aggregate(avg=Avg('current_streak'))['avg'] or 0
    active_users = UserProfile.objects.filter(onboarding_completed=True).count()
    
    if total_users >= 1000:
        formatted_users = f"{total_users/1000:.1f}K"
    else:
        formatted_users = str(total_users)
    
    if total_hours >= 1000:
        formatted_hours = f"{total_hours/1000:.1f}K"
    else:
        formatted_hours = str(int(total_hours))
    
    context = {
        'total_users': total_users,
        'total_users_formatted': formatted_users,
        'total_hours': int(total_hours),
        'total_hours_formatted': formatted_hours,
        'avg_streak': int(avg_streak),
        'active_users': active_users,
        'completion_rate': int((active_users / total_users * 100)) if total_users > 0 else 0,
    }
    
    return render(request, 'landing.html', context)

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('onboarding')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def onboarding(request):
    if request.method == 'POST':
        # Получаем данные
        grade = request.POST.get('grade', '11')
        
        # JSON данные
        selected_subjects = json.loads(request.POST.get('selected_subjects', '[]'))
        target_scores = json.loads(request.POST.get('target_scores', '{}'))
        
        # Получаем данные о подготовке
        ready_months = int(request.POST.get('ready_months', '2'))
        exam_year = int(request.POST.get('exam_year', '2026'))
        
        # Обновляем профиль
        from .models import UserProfile
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        profile.grade = int(grade)
        profile.study_hours = 0
        profile.set_selected_subjects(selected_subjects)
        profile.set_target_scores(target_scores)
        profile.onboarding_completed = True
        profile.save()
        
        # Сохраняем информацию об экзаменах
        from topics.models import UserExam
        from core.models import Subject
        UserExam.objects.filter(user=request.user).delete()
        
        # Для каждого предмета создаём запись
        for subject_id in selected_subjects:
            # Пытаемся найти предмет по коду
            try:
                subject = Subject.objects.get(code=subject_id)
            except Subject.DoesNotExist:
                subject = None
            
            # Создаем дату экзамена (1 июня указанного года)
            exam_date = datetime(exam_year, 6, 1).date()
            
            UserExam.objects.create(
                user=request.user,
                subject=subject,
                exam_date=exam_date,
                target_score=target_scores.get(subject_id, 80),
                ready_months=ready_months
            )
        
        # Сохраняем расписание (школа, кружки, сон)
        from topics.models import UserTimeBlock
        UserTimeBlock.objects.filter(user=request.user).delete()
        
        # Сохраняем школу
        i = 0
        while f'school_day_{i}' in request.POST:
            UserTimeBlock.objects.create(
                user=request.user,
                day=int(request.POST.get(f'school_day_{i}')),
                start=request.POST.get(f'school_start_{i}'),
                end=request.POST.get(f'school_end_{i}'),
                type='school'
            )
            i += 1
        
        # Сохраняем кружки
        i = 0
        while f'club_day_{i}' in request.POST:
            UserTimeBlock.objects.create(
                user=request.user,
                day=int(request.POST.get(f'club_day_{i}')),
                start=request.POST.get(f'club_start_{i}'),
                end=request.POST.get(f'club_end_{i}'),
                type='club',
                description=request.POST.get(f'club_name_{i}', '')
            )
            i += 1
        
        # Сохраняем сон
        sleep_from = request.POST.get('sleep_from', '23:00')
        sleep_to = request.POST.get('sleep_to', '07:00')
        for day in range(7):
            UserTimeBlock.objects.create(
                user=request.user,
                day=day,
                start=sleep_from,
                end=sleep_to,
                type='sleep'
            )
        
        messages.success(request, 'Профиль успешно настроен!')
        return redirect('dashboard')
    
    return render(request, 'onboarding_v2.html')

@login_required
def dashboard(request):
    """Главная страница пользователя после входа"""
    from .models import UserProfile
    from topics.models import UserExam, Section, Subtopic, TopicStudySession
    
    # Получаем профиль пользователя
    try:
        profile = UserProfile.objects.get(user=request.user)
        selected_subjects = profile.get_selected_subjects()
    except UserProfile.DoesNotExist:
        profile = None
        selected_subjects = []
    
    # Получаем экзамены пользователя
    exams = UserExam.objects.filter(user=request.user).select_related('subject')
    
    # Получаем прогресс по темам
    topics_progress = []
    total_topics = 0
    total_completed = 0
    
    for exam in exams:
        if exam.subject:
            sections = Section.objects.filter(subject=exam.subject)
            total = Subtopic.objects.filter(section__in=sections).count()
            completed = TopicStudySession.objects.filter(
                user=request.user,
                subtopic__section__in=sections,
                completed=True
            ).count()
            
            total_topics += total
            total_completed += completed
            
            # Рассчитываем дни до экзамена
            days_left = (exam.exam_date - date.today()).days
            
            topics_progress.append({
                'subject': exam.subject,
                'total': total,
                'completed': completed,
                'percent': int((completed / total * 100)) if total > 0 else 0,
                'exam_date': exam.exam_date,
                'days_left': days_left,
                'is_urgent': days_left < 30,  # меньше месяца — срочно
                'is_critical': days_left < 7    # меньше недели — критично
            })
    
    # Фильтруем только срочные экзамены (меньше 60 дней)
    urgent_exams = []
    for exam in exams:
        if exam.subject:
            days_left = (exam.exam_date - date.today()).days
            if days_left < 60:  # показываем только ближайшие
                urgent_exams.append({
                    'subject': exam.subject,
                    'exam_date': exam.exam_date,
                    'days_left': days_left,
                    'is_critical': days_left < 7,
                    'is_urgent': days_left < 30
                })
    
    # Только предметы с темами
    active_topics = [t for t in topics_progress if t['total'] > 0]
    
    # Мотивационная цитата
    quotes = [
        {"text": "Маленькие шаги каждый день приводят к большим результатам", "author": ""},
        {"text": "Ты можешь больше, чем думаешь", "author": ""},
        {"text": "Главное — начать", "author": ""},
        {"text": "Каждый день ты становишься лучше", "author": ""},
    ]
    random_quote = random.choice(quotes)
    
    context = {
        'user': request.user,
        'profile': profile,
        'selected_subjects': selected_subjects,
        'exams': exams,
        'topics_progress': topics_progress,
        'urgent_exams': urgent_exams,
        'active_topics': active_topics,
        'total_topics': total_topics,
        'total_completed': total_completed,
        'total_percent': int((total_completed / total_topics * 100)) if total_topics > 0 else 0,
        'quote': random_quote,
        'today': date.today(),
    }
    
    return render(request, 'dashboard.html', context)

@login_required
def profile_view(request):
    """Страница профиля пользователя"""
    from .models import UserProfile
    
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    context = {
        'profile': profile,
        'selected_subjects': profile.get_selected_subjects(),
        'target_scores': profile.get_target_scores(),
        'mood_choices': [
            (1, '😢'), (2, '😔'), (3, '😐'), (4, '🙂'), (5, '😄')
        ],
        'energy_choices': [
            (1, '😴'), (2, '😪'), (3, '😐'), (4, '😊'), (5, '🔥')
        ],
        'all_subjects': ['Математика', 'Русский язык', 'Физика', 'Информатика', 
                        'История', 'Обществознание', 'Биология', 'Химия', 
                        'Английский', 'Литература', 'География'],
        'subjects_dict': subjects,
    }
    
    if request.method == 'POST':
        if 'mood' in request.POST:
            mood = request.POST.get('mood', 3)
            energy = request.POST.get('energy', 3)
            try:
                profile.update_mood(int(mood), int(energy))
                messages.success(request, 'Настроение обновлено!')
            except Exception as e:
                messages.error(request, f'Ошибка: {str(e)}')
        
        elif 'grade' in request.POST:
            profile.grade = request.POST.get('grade', 11)
            profile.dark_mode = request.POST.get('dark_mode') == 'on'
            profile.notifications_enabled = request.POST.get('notifications') == 'on'
            
            reminder_time = request.POST.get('reminder_time')
            if reminder_time:
                from datetime import time
                hour, minute = map(int, reminder_time.split(':'))
                profile.daily_reminder_time = time(hour, minute)
            
            profile.save()
            messages.success(request, 'Настройки сохранены!')
    
    return render(request, 'core/profile.html', context)

@login_required
def update_mood(request):
    """Обновление настроения и энергии (для AJAX)"""
    if request.method == 'POST':
        try:
            mood = int(request.POST.get('mood', 3))
            energy = int(request.POST.get('energy', 3))
            
            profile = request.user.userprofile
            profile.update_mood(mood, energy)
            
            return JsonResponse({
                'success': True,
                'mood_emoji': profile.get_mood_emoji(),
                'energy_emoji': profile.get_energy_emoji(),
                'message': 'Настроение обновлено!'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Неверный метод запроса'})

@login_required
def update_settings(request):
    """Обновление настроек профиля (для AJAX)"""
    if request.method == 'POST':
        try:
            profile = request.user.userprofile
            profile.notifications_enabled = request.POST.get('notifications') == 'on'
            profile.dark_mode = request.POST.get('dark_mode') == 'on'
            
            reminder_time = request.POST.get('reminder_time')
            if reminder_time:
                from datetime import time
                hour, minute = map(int, reminder_time.split(':'))
                profile.daily_reminder_time = time(hour, minute)
            
            profile.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Настройки сохранены!'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Неверный метод запроса'})

@login_required
def update_subjects(request):
    """Обновление выбранных предметов"""
    if request.method == 'POST':
        try:
            subjects = request.POST.getlist('subjects')
            profile = request.user.userprofile
            profile.set_selected_subjects(subjects)
            messages.success(request, 'Предметы обновлены!')
        except Exception as e:
            messages.error(request, f'Ошибка: {str(e)}')
    
    return redirect('profile')

@login_required
def update_target_scores(request):
    """Обновление целевых баллов"""
    if request.method == 'POST':
        try:
            scores = {}
            profile = request.user.userprofile
            
            for key, value in request.POST.items():
                if key.startswith('score_'):
                    subject = key.replace('score_', '').replace('_', ' ').title()
                    try:
                        scores[subject] = int(value)
                    except ValueError:
                        scores[subject] = 80
            
            profile.set_target_scores(scores)
            messages.success(request, 'Целевые баллы обновлены!')
        except Exception as e:
            messages.error(request, f'Ошибка: {str(e)}')
    
    return redirect('profile')

@login_required
def profile_stats(request):
    """Детальная статистика"""
    from .models import UserProfile
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    context = {
        'profile': profile,
        'selected_subjects': profile.get_selected_subjects(),
        'target_scores': profile.get_target_scores(),
    }
    
    return render(request, 'core/profile_stats.html', context)