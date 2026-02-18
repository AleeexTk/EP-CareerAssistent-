"""
Репозиторий для работы с компаниями
"""
import json
from datetime import datetime
from typing import List, Optional, Dict
from models.company import Company, CompanyTrustProfile
from storage.database import Database


class CompanyRepository:
    """Репозиторий для управления данными компаний"""
    
    def __init__(self, db_path: str = "data/career_intelligence.db"):
        self.db = Database(db_path)
        self._ensure_tables()
    
    def _ensure_tables(self):
        """Убеждается, что таблицы существуют"""
        if not self.db.table_exists("companies"):
            self.db.create_tables()
            
    def save_company(self, company: Company) -> bool:
        """Сохраняет или обновляет компанию"""
        try:
            # Сериализуем сложные поля
            domains = json.dumps(company.domains)
            social_profiles = json.dumps(company.social_profiles) if company.social_profiles else None
            employee_count_history = json.dumps(company.employee_count_history) if company.employee_count_history else None
            tech_stack = json.dumps(company.tech_stack) if company.tech_stack else None
            
            # Trust Profile
            trust_score = company.trust_profile.trust_score
            risk_level = company.trust_profile.risk_level.value
            verification_status = company.trust_profile.verification_status.value
            red_flags = json.dumps([f.dict() for f in company.trust_profile.red_flags]) if company.trust_profile.red_flags else None
            positive_signals = json.dumps([f.dict() for f in company.trust_profile.positive_signals]) if company.trust_profile.positive_signals else None
            
            existing = self.get_company(company.company_id)
            
            if existing:
                sql = """
                UPDATE companies SET
                    name = ?,
                    domains = ?,
                    description = ?,
                    industry = ?,
                    founded_year = ?,
                    headquarters = ?,
                    social_profiles = ?,
                    employee_count_history = ?,
                    tech_stack = ?,
                    glassdoor_rating = ?,
                    linkedin_follower_count = ?,
                    trust_score = ?,
                    risk_level = ?,
                    verification_status = ?,
                    red_flags = ?,
                    positive_signals = ?,
                    last_analyzed = CURRENT_TIMESTAMP
                WHERE company_id = ?
                """
                
                params = (
                    company.name,
                    domains,
                    company.description,
                    company.industry,
                    company.founded_year,
                    company.headquarters,
                    social_profiles,
                    employee_count_history,
                    tech_stack,
                    company.glassdoor_rating,
                    company.linkedin_follower_count,
                    trust_score,
                    risk_level,
                    verification_status,
                    red_flags,
                    positive_signals,
                    company.company_id
                )
            else:
                sql = """
                INSERT INTO companies (
                    company_id, name, domains, description, industry, founded_year,
                    headquarters, social_profiles, employee_count_history, tech_stack,
                    glassdoor_rating, linkedin_follower_count, trust_score, risk_level,
                    verification_status, red_flags, positive_signals, last_analyzed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """
                
                params = (
                    company.company_id,
                    company.name,
                    domains,
                    company.description,
                    company.industry,
                    company.founded_year,
                    company.headquarters,
                    social_profiles,
                    employee_count_history,
                    tech_stack,
                    company.glassdoor_rating,
                    company.linkedin_follower_count,
                    trust_score,
                    risk_level,
                    verification_status,
                    red_flags,
                    positive_signals
                )
            
            self.db.execute(sql, params)
            return True
            
        except Exception as e:
            print(f"Error saving company: {e}")
            return False
    
    def get_company(self, company_id: str) -> Optional[Company]:
        """Получает компанию по ID"""
        try:
            sql = "SELECT * FROM companies WHERE company_id = ?"
            row = self.db.fetch_one(sql, (company_id,))
            
            if not row:
                return None
            
            return self._row_to_company(row)
            
        except Exception as e:
            print(f"Error getting company: {e}")
            return None
            
    def get_company_by_domain(self, domain: str) -> Optional[Company]:
        """Получает компанию по домену"""
        try:
            # Ищем, где домен есть в списке доменов
            # Для SQLite используем LIKE, так как domains хранится как JSON массив
            sql = "SELECT * FROM companies WHERE domains LIKE ?"
            row = self.db.fetch_one(sql, (f'%"{domain}"%',))
            
            if not row:
                return None
            
            return self._row_to_company(row)
            
        except Exception as e:
            print(f"Error getting company by domain: {e}")
            return None
            
    def get_company_by_name(self, name: str) -> Optional[Company]:
        """Получает компанию по названию (точное совпадение)"""
        try:
            sql = "SELECT * FROM companies WHERE name = ?"
            row = self.db.fetch_one(sql, (name,))
            
            if not row:
                return None
            
            return self._row_to_company(row)
            
        except Exception as e:
            print(f"Error getting company by name: {e}")
            return None
    
    def _row_to_company(self, row: dict) -> Company:
        """Преобразует строку БД в объект Company"""
        # Десериализация
        domains = json.loads(row['domains']) if row['domains'] else []
        social_profiles = json.loads(row['social_profiles']) if row['social_profiles'] else {}
        employee_count_history = json.loads(row['employee_count_history']) if row['employee_count_history'] else {}
        tech_stack = json.loads(row['tech_stack']) if row['tech_stack'] else []
        
        # Trust Profile components
        from models.company import RiskLevel, VerificationStatus, RiskFlag, PositiveSignal
        
        risk_level = RiskLevel(row['risk_level']) if row['risk_level'] else RiskLevel.UNKNOWN
        verification_status = VerificationStatus(row['verification_status']) if row['verification_status'] else VerificationStatus.UNVERIFIED
        
        red_flags_data = json.loads(row['red_flags']) if row['red_flags'] else []
        positive_signals_data = json.loads(row['positive_signals']) if row['positive_signals'] else []
        
        red_flags = [RiskFlag(**rf) for rf in red_flags_data]
        positive_signals = [PositiveSignal(**ps) for ps in positive_signals_data]
        
        trust_profile = CompanyTrustProfile(
            trust_score=row['trust_score'],
            risk_level=risk_level,
            verification_status=verification_status,
            red_flags=red_flags,
            positive_signals=positive_signals,
            last_updated=datetime.fromisoformat(row['last_analyzed']) if row['last_analyzed'] else None
        )
        
        return Company(
            company_id=row['company_id'],
            name=row['name'],
            domains=domains,
            description=row['description'],
            industry=row['industry'],
            founded_year=row['founded_year'],
            headquarters=row['headquarters'],
            social_profiles=social_profiles,
            employee_count_history=employee_count_history,
            tech_stack=tech_stack,
            glassdoor_rating=row['glassdoor_rating'],
            linkedin_follower_count=row['linkedin_follower_count'],
            trust_profile=trust_profile
        )

    def get_company_count(self) -> int:
        """Возвращает количество компаний"""
        try:
            sql = "SELECT COUNT(*) as count FROM companies"
            result = self.db.fetch_one(sql)
            return result['count'] if result else 0
        except:
            return 0
