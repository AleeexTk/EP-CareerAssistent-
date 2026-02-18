"""
Точка входа в Career Intelligence Assistant
"""
import os
import yaml
from pathlib import Path

from dotenv import load_dotenv

from core.engine import CareerIntelligenceEngine
from bots.telegram_bot import CareerTelegramBot, BotConfig
from storage.user_repository import UserRepository
from storage.vacancy_repository import VacancyRepository
from storage.company_repository import CompanyRepository
from core.decision_logger import DecisionLogger
from ingestion.mock_ingestor import MockIngestor


def load_config() -> dict:
    """Загружает конфигурацию из файла"""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    # Конфигурация по умолчанию
    return {
        'database': {
            'path': 'data/career_intelligence.db'
        },
        'bot': {
            'token': os.getenv('TELEGRAM_BOT_TOKEN', ''),
            'admin_ids': [],
            'log_channel_id': None
        },
        'engine': {
            'max_recommendations': 3,
            'min_confidence_threshold': 0.6
        }
    }


def initialize_data(repositories):
    """Инициализирует тестовые данные"""
    print("Initializing test data...")
    
    # Создаем mock ингестор
    mock_ingestor = MockIngestor()
    
    # Генерируем тестовые данные
    vacancies = mock_ingestor.generate_mock_vacancies(50)
    companies = mock_ingestor.generate_mock_companies(20)
    
    # Сохраняем данные
    for vacancy in vacancies:
        repositories['vacancy_repo'].save_vacancy(vacancy)
    
    for company in companies:
        repositories['company_repo'].save_company(company)
    
    print(f"Created {len(vacancies)} vacancies and {len(companies)} companies")


def main():
    """Основная функция запуска"""
    print("Starting Career Intelligence Assistant v1.0")
    print("=" * 50)
    
    # Загружаем переменные окружения
    load_dotenv()
    
    # Загружаем конфигурацию
    config = load_config()
    
    # Проверяем токен бота
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN') or config['bot']['token']
    if not bot_token:
        print("Error: TELEGRAM_BOT_TOKEN not set")
        print("Set token in .env or config.yaml")
        return
    
    # Инициализируем хранилища
    # Инициализируем хранилища
    print("Initializing repositories...")
    
    db_path = config['database']['path']
    user_repo = UserRepository(db_path)
    vacancy_repo = VacancyRepository(db_path)
    company_repo = CompanyRepository(db_path)

    print(f"DEBUG: company_repo type: {type(company_repo)}")
    print(f"DEBUG: company_repo dir: {dir(company_repo)}")
    
    decision_logger = DecisionLogger(db_path)
    
    # Инициализируем данные (только если база пустая)
    if vacancy_repo.get_vacancy_count() == 0:
        initialize_data({
            'vacancy_repo': vacancy_repo,
            'company_repo': company_repo
        })
    
    # Создаем движок
    print("Initializing engine...")
    engine = CareerIntelligenceEngine(
        user_repo=user_repo,
        vacancy_repo=vacancy_repo,
        company_repo=company_repo,
        decision_logger=decision_logger,
        config=config['engine']
    )
    
    # Обновляем конфигурацию движка
    # engine.update_config(**config['engine']) # passed in constructor
    
    # Создаем конфигурацию бота
    bot_config = BotConfig(
        token=bot_token,
        admin_ids=config['bot']['admin_ids'],
        log_channel_id=config['bot'].get('log_channel_id'),
        support_username=config['bot'].get('support_username')
    )
    
    # Создаем и запускаем бота
    print("Initializing Telegram Bot...")
    bot = CareerTelegramBot(
        config=bot_config,
        engine=engine,
        user_repository=user_repo
    )
    
    print("=" * 50)
    print("System ready!")
    print(f"Users: {user_repo.get_user_count()}")
    print(f"Vacancies: {vacancy_repo.get_vacancy_count()}")
    print(f"Companies: {company_repo.get_company_count()}")
    print("=" * 50)
    print("Bot started. Press Ctrl+C to stop.")
    
    try:
        bot.run()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
        # raise


if __name__ == "__main__":
    main()
