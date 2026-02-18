# Career Intelligence Assistant v1.0

Персональный карьерный ассистент с системой оценки доверия к компаниям и многоуровневой фильтрацией вакансий.

## 📋 Функции

- **Персонализированные рекомендации** на основе профиля пользователя
- **4 уровня фильтрации** (TRINITY, Контекст, Trust, Качество)
- **Trust & Risk Engine** - оценка доверия к компаниям
- **Объяснимость** - понятные причины рекомендаций
- **Telegram бот** - удобный интерфейс
- **Mock данные** для тестирования

## 🏗️ Архитектура

```
career_intelligence_assistant/
├── src/
│   ├── core/           # Ядро системы
│   ├── models/         # Модели данных (Pydantic)
│   ├── filters/        # 4 уровня фильтрации
│   ├── bots/           # Telegram бот
│   ├── ingestion/      # Сбор данных
│   └── storage/        # Хранилища данных
```

## 🚀 Быстрый старт

1. **Клонирование и настройка:**
```bash
git clone <repository>
cd career_intelligence_assistant
python -m venv venv
source venv/bin/activate  # или venv\Scripts\activate на Windows
pip install -r requirements.txt
```

2. **Настройка Telegram бота:**
   - Создайте бота через @BotFather
   - Получите токен
   - Создайте файл `.env`:
   ```env
   TELEGRAM_BOT_TOKEN=ваш_токен_бота
   ```

3. **Запуск:**
```bash
python src/main.py
```

## 🧪 Тестирование

```bash
# Запуск тестов
pytest tests/
```

## 📊 Модели данных

**UserProfile**
- HardRequirements (жесткие требования)
- SoftPreferences (гибкие предпочтения)
- ContextHistory (история взаимодействий)

**CompanyTrustProfile**
- Trust scoring (0-1)
- Risk flags (красные флаги)
- Legal entity verification

**Vacancy**
- Многоуровневая валидация
- Quality scoring
- Scam probability detection

## 🔧 Конфигурация

Редактируйте `config.yaml`:
```yaml
engine:
  max_recommendations: 3
  min_confidence_threshold: 0.6
  enable_explainability: true
```

## 🤝 Принципы системы

1. **Filter, not generator** - отбор, а не генерация
2. **Truth > engagement** - правда важнее вовлеченности
3. **Explainability** - каждое решение можно объяснить
4. **Context > query** - контекст важнее запроса
