## 🚀 Установка и запуск
cd warehouse_project

python -m venv venv

Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

venv\Scripts\activate

pip install Django python-dotenv openpyxl reportlab whitenoise gunicorn

python manage.py migrate

python manage.py runserver

👨 **Администратор** | `admin` | `Veronika2007!` | Полный доступ ко всем операциям |
👤 **Обычный пользователь** | `nessore` | `pass123` | Просмотр товаров, отчётов (без операций) |