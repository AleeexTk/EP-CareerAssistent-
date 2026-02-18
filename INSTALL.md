# Установка и запуск Career Intelligence Assistant

## Предварительные требования

- Python 3.11 или выше
- Git
- Telegram аккаунт
- Аккаунт в @BotFather (для создания бота)

## Быстрый старт

### 1. Клонирование репозитория
```bash
git clone <repository-url>
cd career_intelligence_assistant
```

### 2. Создание виртуального окружения

```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка Telegram бота

1. Откройте Telegram и найдите @BotFather
2. Отправьте /newbot и следуйте инструкциям
3. Получите токен бота
4. Создайте файл .env в корне проекта:

```env
TELEGRAM_BOT_TOKEN=ваш_токен_бота_здесь
```

### 5. Запуск системы

```bash
python src/main.py
```

## Альтернативный запуск через Docker

### 1. Сборка и запуск

```bash
# Создайте .env файл с токеном
echo "TELEGRAM_BOT_TOKEN=ваш_токен" > .env

# Запустите через Docker Compose
docker-compose up -d
```

### 2. Просмотр логов

```bash
docker-compose logs -f career-bot
```

## Настройка профиля

После запуска бота:

1. Откройте Telegram и найдите вашего бота
2. Отправьте /start
3. Пройдите onboarding (2-3 минуты):
   · Укажите уровень опыта
   · Выберите технологии
   · Установите зарплатные ожидания
   · Выберите локации
   · Укажите карьерные цели
4. Получите первые рекомендации командой /recommend

## Тестовые данные

Система автоматически создаёт:

· 50 тестовых вакансий (Украина/Европа/США)
· 20 тестовых компаний с trust scoring
· Реалистичные профили компаний

## Структура базы данных

```
data/
├── career_intelligence.db     # SQLite база данных
├── mock_vacancies.json       # Тестовые вакансии
└── mock_companies.json       # Тестовые компании
```

## Мониторинг и логи

```
logs/
├── career_assistant.log      # Логи системы
├── decisions.log            # Логи решений
└── feedback.log             # Логи фидбека
```
