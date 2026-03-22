import socket
import subprocess
import sys
import webbrowser

def get_ip():
    """Получить IP адрес"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        return s.getsockname()[0]
    except:
        return '127.0.0.1'
    finally:
        s.close()

def check_firewall():
    """Проверить и настроить фаерволл"""
    try:
        # Разрешить порт 8000 в фаерволле Windows
        subprocess.run([
            'netsh', 'advfirewall', 'firewall', 'add', 'rule',
            'name="Django Development"',
            'dir=in',
            'action=allow',
            'protocol=TCP',
            'localport=8000'
        ], capture_output=True)
        print("✅ Фаерволл настроен")
    except:
        print("⚠️  Не удалось настроить фаерволл автоматически")

def main():
    print("=" * 50)
    print("🚀 НАСТРОЙКА ДОСТУПА С ТЕЛЕФОНА")
    print("=" * 50)
    
    # Получаем IP
    ip = get_ip()
    print(f"📱 Ваш IP адрес: {ip}")
    print(f"🌐 Ссылка для телефона: http://{ip}:8000")
    print()
    
    # Проверяем фаерволл
    print("🔧 Настраиваю фаерволл...")
    check_firewall()
    
    print("\n📋 ИНСТРУКЦИЯ:")
    print("1. Убедитесь, что телефон подключен к той же Wi-Fi сети")
    print("2. На телефоне откройте браузер")
    print(f"3. Введите адрес: http://{ip}:8000")
    print("4. Если не работает, попробуйте отключить антивирус")
    print()
    
    # Запускаем Django
    print("🚀 Запускаю Django сервер...")
    print("=" * 50)
    subprocess.run([sys.executable, "manage.py", "runserver", "0.0.0.0:8000"])

if __name__ == "__main__":
    main()