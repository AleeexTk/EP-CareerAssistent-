"""
Базовый класс для работы с базой данных
"""
import sqlite3
import json
from datetime import datetime
from typing import Optional, Any, Dict, List
from pathlib import Path


class Database:
    """Управление подключением к базе данных SQLite"""
    
    def __init__(self, db_path: str = "data/career_intelligence.db"):
        self.db_path = db_path
        self._ensure_directories()
        self._connection = None
    
    def _ensure_directories(self):
        """Создает необходимые директории"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    def connect(self) -> sqlite3.Connection:
        """Устанавливает соединение с базой данных"""
        if self._connection is None:
            self._connection = sqlite3.connect(
                self.db_path, 
                check_same_thread=False
            )
            self._connection.row_factory = sqlite3.Row
            self._connection.execute("PRAGMA foreign_keys = ON")
        return self._connection
    
    def disconnect(self):
        """Закрывает соединение с базой данных"""
        if self._connection:
            self._connection.close()
            self._connection = None
    
    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """Выполняет SQL запрос"""
        conn = self.connect()
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor
    
    def executemany(self, sql: str, params_list: list) -> sqlite3.Cursor:
        """Выполняет SQL запрос с несколькими наборами параметров"""
        conn = self.connect()
        cursor = conn.executemany(sql, params_list)
        conn.commit()
        return cursor
    
    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[Dict]:
        """Выполняет запрос и возвращает одну строку"""
        cursor = self.execute(sql, params)
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None
    
    def fetch_all(self, sql: str, params: tuple = ()) -> List[Dict]:
        """Выполняет запрос и возвращает все строки"""
        cursor = self.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def table_exists(self, table_name: str) -> bool:
        """Проверяет существование таблицы"""
        sql = """
        SELECT COUNT(*) as count 
        FROM sqlite_master 
        WHERE type='table' AND name=?
        """
        result = self.fetch_one(sql, (table_name,))
        return result and result['count'] > 0
    
    def create_tables(self):
        """Создает все необходимые таблицы"""
        self._create_users_table()
        self._create_companies_table()
        self._create_vacancies_table()
        self._create_decisions_table()
        self._create_feedback_table()
    
    def _create_users_table(self):
        """Создает таблицу пользователей"""
        sql = """
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            experience_level TEXT NOT NULL,
            primary_tech_stack TEXT,
            secondary_tech_stack TEXT,
            min_salary INTEGER NOT NULL,
            locations TEXT,
            remote_only BOOLEAN DEFAULT 0,
            tech_stack_required TEXT,
            avoid_companies TEXT,
            employment_type TEXT DEFAULT '["full-time"]',
            career_goals TEXT,
            risk_tolerance REAL DEFAULT 0.5,
            company_size_preference TEXT,
            industry_preferences TEXT,
            work_life_balance_weight REAL DEFAULT 0.7,
            learning_opportunities_weight REAL DEFAULT 0.8,
            viewed_vacancies TEXT,
            applied_vacancies TEXT,
            liked_signals TEXT,
            disliked_signals TEXT,
            feedback_history TEXT,
            is_active BOOLEAN DEFAULT 1,
            subscription_tier TEXT DEFAULT 'free',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.execute(sql)
        
        # Индексы для быстрого поиска
        self.execute("CREATE INDEX IF NOT EXISTS idx_users_active ON users(is_active)")
    
    def _create_companies_table(self):
        """Создает таблицу компаний"""
        sql = """
        CREATE TABLE IF NOT EXISTS companies (
            company_id TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            company_domain TEXT,
            legal_entity_verification BOOLEAN DEFAULT 0,
            payment_history_score REAL DEFAULT 0.5,
            employee_churn_rate REAL,
            review_consistency_score REAL DEFAULT 0.5,
            hiring_process_score REAL DEFAULT 0.5,
            company_size TEXT DEFAULT 'small',
            founded_year INTEGER,
            industry TEXT,
            location TEXT,
            glassdoor_url TEXT,
            linkedin_url TEXT,
            career_page_url TEXT,
            total_reviews INTEGER DEFAULT 0,
            average_rating REAL,
            last_review_date TIMESTAMP,
            risk_flags TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.execute(sql)
        
        # Индексы
        self.execute("CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(company_name)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_companies_domain ON companies(company_domain)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_companies_trust ON companies(payment_history_score, review_consistency_score)")
    
    def _create_vacancies_table(self):
        """Создает таблицу вакансий"""
        sql = """
        CREATE TABLE IF NOT EXISTS vacancies (
            vacancy_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            source_id TEXT,
            title TEXT NOT NULL,
            company_id TEXT NOT NULL,
            company_name TEXT NOT NULL,
            company_domain TEXT,
            location TEXT NOT NULL,
            country TEXT,
            city TEXT,
            remote_possible BOOLEAN DEFAULT 0,
            remote_level TEXT,
            description TEXT NOT NULL,
            short_description TEXT,
            requirements TEXT,
            responsibilities TEXT,
            benefits TEXT,
            experience_level TEXT,
            employment_type TEXT DEFAULT 'full-time',
            industry TEXT,
            department TEXT,
            salary_min INTEGER,
            salary_max INTEGER,
            salary_currency TEXT DEFAULT 'USD',
            salary_period TEXT DEFAULT 'month',
            salary_disclosed BOOLEAN DEFAULT 0,
            posted_at TIMESTAMP NOT NULL,
            expires_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            application_url TEXT NOT NULL,
            internal_reference TEXT,
            tags TEXT,
            description_quality_score REAL DEFAULT 0.5,
            requirements_clarity_score REAL DEFAULT 0.5,
            scam_probability REAL DEFAULT 0.0,
            is_active BOOLEAN DEFAULT 1,
            is_verified BOOLEAN DEFAULT 0,
            raw_data TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
        self.execute(sql)
        
        # Индексы для быстрого поиска
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_company ON vacancies(company_name)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_location ON vacancies(location)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_remote ON vacancies(remote_possible)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_experience ON vacancies(experience_level)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_posted ON vacancies(posted_at)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_active ON vacancies(is_active)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_fresh ON vacancies(is_active, posted_at)")
    
    def _create_decisions_table(self):
        """Создает таблицу для логгирования решений"""
        sql = """
        CREATE TABLE IF NOT EXISTS decisions (
            decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            vacancy_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            overall_status TEXT NOT NULL,
            final_score REAL NOT NULL,
            recommended BOOLEAN NOT NULL,
            filter_results TEXT NOT NULL,
            positive_signals TEXT,
            negative_signals TEXT,
            decision_reasons TEXT,
            processing_time_total_ms REAL NOT NULL,
            system_version TEXT DEFAULT '1.0.0',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (vacancy_id) REFERENCES vacancies(vacancy_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        """
        self.execute(sql)
        
        # Индексы для аналитики
        self.execute("CREATE INDEX IF NOT EXISTS idx_decisions_user ON decisions(user_id, created_at)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_decisions_status ON decisions(overall_status)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_decisions_score ON decisions(final_score)")
    
    def _create_feedback_table(self):
        """Создает таблицу для обратной связи пользователей"""
        sql = """
        CREATE TABLE IF NOT EXISTS feedback (
            feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            vacancy_id TEXT NOT NULL,
            liked BOOLEAN NOT NULL,
            reasons TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (vacancy_id) REFERENCES vacancies(vacancy_id)
        )
        """
        self.execute(sql)
        
        # Индексы
        self.execute("CREATE INDEX IF NOT EXISTS idx_feedback_user ON feedback(user_id, created_at)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_feedback_vacancy ON feedback(vacancy_id)")
        self.execute("CREATE INDEX IF NOT EXISTS idx_feedback_liked ON feedback(liked)")

    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику базы данных"""
        stats = {}
        
        # Количество записей в каждой таблице
        tables = ['users', 'companies', 'vacancies', 'decisions', 'feedback']
        for table in tables:
            if self.table_exists(table):
                result = self.fetch_one(f"SELECT COUNT(*) as count FROM {table}")
                stats[f"{table}_count"] = result['count'] if result else 0
        
        # Размер базы данных
        db_file = Path(self.db_path)
        stats['db_size_mb'] = db_file.stat().st_size / (1024 * 1024) if db_file.exists() else 0
        
        return stats
