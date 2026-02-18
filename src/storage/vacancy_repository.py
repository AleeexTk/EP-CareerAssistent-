"""
Репозиторий для работы с вакансиями
"""
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from models.vacancy import Vacancy, SalaryRange, ExperienceLevel, EmploymentType
from storage.database import Database


class VacancyRepository:
    """Репозиторий для управления вакансиями"""
    
    def __init__(self, db_path: str = "data/career_intelligence.db"):
        self.db = Database(db_path)
        self._ensure_tables()
    
    def _ensure_tables(self):
        """Убеждается, что таблицы существуют"""
        if not self.db.table_exists("vacancies"):
            self.db.create_tables()
    
    def save_vacancy(self, vacancy: Vacancy) -> bool:
        """Сохраняет или обновляет вакансию"""
        try:
            # Преобразуем объекты в JSON строки
            requirements = json.dumps(vacancy.requirements) if vacancy.requirements else None
            responsibilities = json.dumps(vacancy.responsibilities) if vacancy.responsibilities else None
            benefits = json.dumps(vacancy.benefits) if vacancy.benefits else None
            tags = json.dumps(vacancy.tags) if vacancy.tags else None
            raw_data = json.dumps(vacancy.raw_data) if vacancy.raw_data else None
            
            # Salary range
            salary_min = vacancy.salary_range.min if vacancy.salary_range else None
            salary_max = vacancy.salary_range.max if vacancy.salary_range else None
            salary_currency = vacancy.salary_range.currency if vacancy.salary_range else "USD"
            salary_period = vacancy.salary_range.period if vacancy.salary_range else "month"
            
            # Experience level
            experience_level = vacancy.experience_level.value if vacancy.experience_level else None
            
            # Employment type
            employment_type = vacancy.employment_type.value if vacancy.employment_type else "full-time"
            
            # Проверяем, существует ли вакансия
            existing = self.get_vacancy(vacancy.vacancy_id)
            
            if existing:
                # Обновляем существующую вакансию
                sql = """
                UPDATE vacancies SET
                    source = ?,
                    source_id = ?,
                    title = ?,
                    company_id = ?,
                    company_name = ?,
                    company_domain = ?,
                    location = ?,
                    country = ?,
                    city = ?,
                    remote_possible = ?,
                    remote_level = ?,
                    description = ?,
                    short_description = ?,
                    requirements = ?,
                    responsibilities = ?,
                    benefits = ?,
                    experience_level = ?,
                    employment_type = ?,
                    industry = ?,
                    department = ?,
                    salary_min = ?,
                    salary_max = ?,
                    salary_currency = ?,
                    salary_period = ?,
                    salary_disclosed = ?,
                    posted_at = ?,
                    expires_at = ?,
                    application_url = ?,
                    internal_reference = ?,
                    tags = ?,
                    description_quality_score = ?,
                    requirements_clarity_score = ?,
                    scam_probability = ?,
                    is_active = ?,
                    is_verified = ?,
                    raw_data = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE vacancy_id = ?
                """
                
                params = (
                    vacancy.source,
                    vacancy.source_id,
                    vacancy.title,
                    vacancy.company_id,
                    vacancy.company_name,
                    vacancy.company_domain,
                    vacancy.location,
                    vacancy.country,
                    vacancy.city,
                    1 if vacancy.remote_possible else 0,
                    vacancy.remote_level,
                    vacancy.description,
                    vacancy.short_description,
                    requirements,
                    responsibilities,
                    benefits,
                    experience_level,
                    employment_type,
                    vacancy.industry,
                    vacancy.department,
                    salary_min,
                    salary_max,
                    salary_currency,
                    salary_period,
                    1 if vacancy.salary_disclosed else 0,
                    vacancy.posted_at.isoformat() if vacancy.posted_at else None,
                    vacancy.expires_at.isoformat() if vacancy.expires_at else None,
                    vacancy.application_url,
                    vacancy.internal_reference,
                    tags,
                    vacancy.description_quality_score,
                    vacancy.requirements_clarity_score,
                    vacancy.scam_probability,
                    1 if vacancy.is_active else 0,
                    1 if vacancy.is_verified else 0,
                    raw_data,
                    vacancy.vacancy_id
                )
            else:
                # Создаем новую вакансию
                sql = """
                INSERT INTO vacancies (
                    vacancy_id, source, source_id, title, company_id, company_name,
                    company_domain, location, country, city, remote_possible, remote_level,
                    description, short_description, requirements, responsibilities,
                    benefits, experience_level, employment_type, industry, department,
                    salary_min, salary_max, salary_currency, salary_period, salary_disclosed,
                    posted_at, expires_at, application_url, internal_reference, tags,
                    description_quality_score, requirements_clarity_score, scam_probability,
                    is_active, is_verified, raw_data
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                params = (
                    vacancy.vacancy_id,
                    vacancy.source,
                    vacancy.source_id,
                    vacancy.title,
                    vacancy.company_id,
                    vacancy.company_name,
                    vacancy.company_domain,
                    vacancy.location,
                    vacancy.country,
                    vacancy.city,
                    1 if vacancy.remote_possible else 0,
                    vacancy.remote_level,
                    vacancy.description,
                    vacancy.short_description,
                    requirements,
                    responsibilities,
                    benefits,
                    experience_level,
                    employment_type,
                    vacancy.industry,
                    vacancy.department,
                    salary_min,
                    salary_max,
                    salary_currency,
                    salary_period,
                    1 if vacancy.salary_disclosed else 0,
                    vacancy.posted_at.isoformat() if vacancy.posted_at else None,
                    vacancy.expires_at.isoformat() if vacancy.expires_at else None,
                    vacancy.application_url,
                    vacancy.internal_reference,
                    tags,
                    vacancy.description_quality_score,
                    vacancy.requirements_clarity_score,
                    vacancy.scam_probability,
                    1 if vacancy.is_active else 0,
                    1 if vacancy.is_verified else 0,
                    raw_data
                )
            
            self.db.execute(sql, params)
            return True
            
        except Exception as e:
            print(f"Error saving vacancy: {e}")
            return False
    
    def get_vacancy(self, vacancy_id: str) -> Optional[Vacancy]:
        """Получает вакансию по ID"""
        try:
            sql = "SELECT * FROM vacancies WHERE vacancy_id = ?"
            row = self.db.fetch_one(sql, (vacancy_id,))
            
            if not row:
                return None
            
            # Восстанавливаем списки из JSON
            requirements = json.loads(row['requirements']) if row['requirements'] else []
            responsibilities = json.loads(row['responsibilities']) if row['responsibilities'] else []
            benefits = json.loads(row['benefits']) if row['benefits'] else []
            tags = json.loads(row['tags']) if row['tags'] else []
            raw_data = json.loads(row['raw_data']) if row['raw_data'] else None
            
            # Salary range
            salary_range = None
            if row['salary_min'] is not None or row['salary_max'] is not None:
                salary_range = SalaryRange(
                    min=row['salary_min'],
                    max=row['salary_max'],
                    currency=row['salary_currency'] or "USD",
                    period=row['salary_period'] or "month"
                )
            
            # Experience level
            experience_level = None
            if row['experience_level']:
                try:
                    experience_level = ExperienceLevel(row['experience_level'])
                except:
                    pass
            
            # Employment type
            employment_type = EmploymentType(row['employment_type']) if row['employment_type'] else EmploymentType.FULL_TIME
            
            # Создаем объект Vacancy
            vacancy = Vacancy(
                vacancy_id=row['vacancy_id'],
                source=row['source'],
                source_id=row['source_id'],
                title=row['title'],
                company_id=row['company_id'],
                company_name=row['company_name'],
                company_domain=row['company_domain'],
                location=row['location'],
                country=row['country'],
                city=row['city'],
                remote_possible=bool(row['remote_possible']),
                remote_level=row['remote_level'],
                description=row['description'],
                short_description=row['short_description'],
                requirements=requirements,
                responsibilities=responsibilities,
                benefits=benefits,
                experience_level=experience_level,
                employment_type=employment_type,
                industry=row['industry'],
                department=row['department'],
                salary_range=salary_range,
                salary_disclosed=bool(row['salary_disclosed']),
                posted_at=datetime.fromisoformat(row['posted_at']) if row['posted_at'] else None,
                expires_at=datetime.fromisoformat(row['expires_at']) if row['expires_at'] else None,
                application_url=row['application_url'],
                internal_reference=row['internal_reference'],
                tags=tags,
                description_quality_score=row['description_quality_score'],
                requirements_clarity_score=row['requirements_clarity_score'],
                scam_probability=row['scam_probability'],
                is_active=bool(row['is_active']),
                is_verified=bool(row['is_verified']),
                raw_data=raw_data,
                created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
                updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            )
            
            return vacancy
            
        except Exception as e:
            print(f"Error getting vacancy: {e}")
            return None
    
    def get_active_vacancies(self, limit: int = 1000) -> List[Vacancy]:
        """Получает активные вакансии"""
        try:
            sql = """
            SELECT * FROM vacancies 
            WHERE is_active = 1 
            ORDER BY posted_at DESC 
            LIMIT ?
            """
            rows = self.db.fetch_all(sql, (limit,))
            
            vacancies = []
            for row in rows:
                vacancy = self.get_vacancy(row['vacancy_id'])
                if vacancy:
                    vacancies.append(vacancy)
            
            return vacancies
            
        except Exception as e:
            print(f"Error getting active vacancies: {e}")
            return []
    
    def get_fresh_vacancies(self, days: int = 14, limit: int = 500) -> List[Vacancy]:
        """Получает свежие вакансии"""
        try:
            sql = """
            SELECT * FROM vacancies 
            WHERE is_active = 1 
            AND posted_at >= datetime('now', ?) 
            ORDER BY posted_at DESC 
            LIMIT ?
            """
            rows = self.db.fetch_all(sql, (f'-{days} days', limit))
            
            vacancies = []
            for row in rows:
                vacancy = self.get_vacancy(row['vacancy_id'])
                if vacancy:
                    vacancies.append(vacancy)
            
            return vacancies
            
        except Exception as e:
            print(f"Error getting fresh vacancies: {e}")
            return []
    
    def search_vacancies(
        self,
        keyword: Optional[str] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
        experience_level: Optional[str] = None,
        limit: int = 100
    ) -> List[Vacancy]:
        """Ищет вакансии по критериям"""
        try:
            query_parts = ["SELECT * FROM vacancies WHERE is_active = 1"]
            params = []
            
            if keyword:
                query_parts.append("(title LIKE ? OR description LIKE ? OR requirements LIKE ?)")
                keyword_param = f"%{keyword}%"
                params.extend([keyword_param, keyword_param, keyword_param])
            
            if location:
                query_parts.append("location LIKE ?")
                params.append(f"%{location}%")
            
            if remote_only:
                query_parts.append("remote_possible = 1")
            
            if experience_level:
                query_parts.append("experience_level = ?")
                params.append(experience_level)
            
            query = " AND ".join(query_parts) + " ORDER BY posted_at DESC LIMIT ?"
            params.append(limit)
            
            rows = self.db.fetch_all(query, tuple(params))
            
            vacancies = []
            for row in rows:
                vacancy = self.get_vacancy(row['vacancy_id'])
                if vacancy:
                    vacancies.append(vacancy)
            
            return vacancies
            
        except Exception as e:
            print(f"Error searching vacancies: {e}")
            return []
    
    def get_vacancy_count(self) -> int:
        """Возвращает количество вакансий"""
        try:
            sql = "SELECT COUNT(*) as count FROM vacancies WHERE is_active = 1"
            result = self.db.fetch_one(sql)
            return result['count'] if result else 0
        except:
            return 0
    
    def deactivate_old_vacancies(self, days: int = 60) -> int:
        """Деактивирует старые вакансии, возвращает количество деактивированных"""
        try:
            sql = """
            UPDATE vacancies 
            SET is_active = 0 
            WHERE is_active = 1 
            AND posted_at < datetime('now', ?)
            """
            result = self.db.execute(sql, (f'-{days} days',))
            return result.rowcount
        except Exception as e:
            print(f"Error deactivating old vacancies: {e}")
            return 0
    
    def get_vacancies_by_company(self, company_name: str) -> List[Vacancy]:
        """Получает вакансии компании"""
        try:
            sql = """
            SELECT * FROM vacancies 
            WHERE company_name = ? AND is_active = 1 
            ORDER BY posted_at DESC
            """
            rows = self.db.fetch_all(sql, (company_name,))
            
            vacancies = []
            for row in rows:
                vacancy = self.get_vacancy(row['vacancy_id'])
                if vacancy:
                    vacancies.append(vacancy)
            
            return vacancies
            
        except Exception as e:
            print(f"Error getting vacancies by company: {e}")
            return []
    
    def mark_vacancy_as_scam(self, vacancy_id: str, probability: float = 0.9) -> bool:
        """Помечает вакансию как скам"""
        try:
            sql = """
            UPDATE vacancies 
            SET scam_probability = ?, is_active = 0, updated_at = CURRENT_TIMESTAMP 
            WHERE vacancy_id = ?
            """
            self.db.execute(sql, (probability, vacancy_id))
            return True
        except Exception as e:
            print(f"Error marking vacancy as scam: {e}")
            return False
