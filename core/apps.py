# core/apps.py - ИСПРАВЛЕННЫЙ ВАРИАНТ
from django.apps import AppConfig

class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    
    # Важно: ready() должен быть пустым или почти пустым
    def ready(self):
        # Не импортируйте здесь модели!
        pass
