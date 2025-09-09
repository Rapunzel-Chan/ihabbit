# I-habits  — приложение-трекер привычек в Телеграме 

## Описание:

**I-habits** — это приложение для отслеживания привычек с напоминаниями в Telegram.

## Функционал:

- Регистрация и авторизация пользователей через токен (DRF TokenAuthentication + Djoser).
- CRUD для привычек.
- Приятные привычки и вознаграждения.
- Публичные привычки (доступны всем).
- Привязка Telegram-аккаунта через `/start=<token>`.
- Напоминания через Celery + Redis + Telegram Bot API.
- Тесты (API + Celery).
- Swagger-документация (drf-spectacular).
- flake8 (100% кода, миграции исключены).

## Установка:

1. Клонируйте репозиторий:

```
git clone https://github.com/Rapunzel-Chan/ihabbit.git
```

2. Установите зависимости:

```
pip install -r requirements.txt
```

## Использование:

1. Переключитесь на проект:

```
cd I-habbits
```

2. Создайте виртуальное окружение:

```
python -m venv venv
```

3. Активируйте виртуальное окружение:

- Windows:

```
.\venv\Scripts\activate
```

- Linux/macOS:

```
source venv/bin/activate
```

4. Примените миграции:

```
python manage.py migrate
```

5. Создайте суперпользователя:

```
python manage.py superuser

```

6. Запустите сервер:

```
python manage.py runserver
```

7. Запустите Celery:

```
celery -A config beat --loglevel=info
celery -A config worker --loglevel=info
```

## Тестирование:

Для запуска тестов напишите:

```
python manage.py test habits.tests.test_habits
```

## Администирирование:

Перейдите по адресу http://localhost:8000/admin и войдите с учётной записью суперпользователя.

## Сокрытие чувствительных данных

Список переменных окружений находится в .env.example. Заполните данные для правильной работы приложения.

## Создатель

В случае возникновения вопросов, нахождения багов или предложений по улучшению кода, можно обратиться к разработчику
по e-mail: rapuncel.chan24@gmail.com.