# schedule/forms.py
from django import forms
from .models import DailyTask

class TaskForm(forms.ModelForm):
    class Meta:
        model = DailyTask
        fields = ['subject', 'title', 'description', 'duration', 'start_time']
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
        labels = {
            'subject': 'Предмет',
            'title': 'Название задания',
            'description': 'Описание',
            'duration': 'Длительность (минуты)',
            'start_time': 'Время начала',
        }

class PomodoroSettingsForm(forms.Form):
    work_time = forms.IntegerField(
        label='Время работы (минуты)',
        min_value=5,
        max_value=60,
        initial=25,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    break_time = forms.IntegerField(
        label='Время перерыва (минуты)',
        min_value=1,
        max_value=30,
        initial=5,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    cycles = forms.IntegerField(
        label='Количество циклов',
        min_value=1,
        max_value=10,
        initial=4,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )