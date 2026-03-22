from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
import json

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
    return render(request, 'landing.html')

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
        study_hours = request.POST.get('study_hours', '10')
        
        # JSON данные
        selected_subjects = json.loads(request.POST.get('selected_subjects', '[]'))
        target_scores = json.loads(request.POST.get('target_scores', '{}'))
        
        # Обновляем профиль
        from .models import UserProfile
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        profile.grade = int(grade)
        profile.study_hours = int(study_hours)
        profile.set_selected_subjects(selected_subjects)
        profile.set_target_scores(target_scores)
        profile.onboarding_completed = True
        profile.save()
        
        # Перенаправляем в кабинет
        return redirect('dashboard')
    
    return render(request, 'onboarding_v2.html')

@login_required
def dashboard(request):
    # Получаем профиль пользователя
    from .models import UserProfile
    from progress.models import SubjectProgress
    
    try:
        profile = UserProfile.objects.get(user=request.user)
        selected_subjects = profile.get_selected_subjects()
        target_scores = profile.get_target_scores()
    except UserProfile.DoesNotExist:
        selected_subjects = []
        target_scores = {}
    
    # Получаем прогресс по предметам
    try:
        progress_items = SubjectProgress.objects.filter(user=request.user)
    except:
        progress_items = []
    
    # Мотивационные цитаты
    quotes = [
        {"text": "Успех — это не конечная точка, а путешествие. Каждый день ты становишься лучше!", "author": "Мотивационная мудрость"},
        {"text": "Главное — начать. Остальное придет.", "author": ""},
        {"text": "Ты можешь больше, чем думаешь.", "author": ""},
        {"text": "Маленькие шаги каждый день приводят к большим результатам.", "author": ""},
    ]
    
    import random
    random_quote = random.choice(quotes)
    
    context = {
        'user': request.user,
        'profile': profile if 'profile' in locals() else None,
        'selected_subjects': selected_subjects,
        'target_scores': target_scores,
        'progress_items': progress_items,
        'quote': random_quote,
        'today': "Сегодня",
    }
    
    return render(request, 'dashboard.html', context)