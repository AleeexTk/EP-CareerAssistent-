"""
Репозиторий для работы с пользователями
"""
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from models.user import UserProfile, HardRequirements, SoftPreferences, ContextHistory, CareerGoal, RiskTolerance, CompanySize
from storage.database import Database


class UserRepository:
    """Репозиторий для управления пользователями"""
    
    def __init__(self, db_path: str = "data/career_intelligence.db"):
        self.db = Database(db_path)
        self._ensure_tables()
    
    def _ensure_tables(self):
        """Убеждается, что таблицы существуют"""
        if not self.db.table_exists("users"):
            self.db.create_tables()
    
    def save_user(self, user: UserProfile) -> bool:
        """Сохраняет или обновляет пользователя"""
        try:
            # Преобразуем объекты в JSON строки
            primary_tech_stack = json.dumps(user.primary_tech_stack)
            secondary_tech_stack = json.dumps(user.secondary_tech_stack)
            
            # Hard requirements
            min_salary = user.hard_requirements.min_salary
            locations = json.dumps(user.hard_requirements.locations)
            remote_only = 1 if user.hard_requirements.remote_only else 0
            tech_stack_required = json.dumps(user.hard_requirements.tech_stack_required)
            avoid_companies = json.dumps(user.hard_requirements.avoid_companies)
            employment_type = json.dumps(user.hard_requirements.employment_type)
            
            # Soft preferences
            career_goals = json.dumps([goal.value for goal in user.soft_preferences.career_goals])
            risk_tolerance = user.soft_preferences.risk_tolerance.value
            company_size_preference = json.dumps([size.value for size in user.soft_preferences.company_size_preference])
            industry_preferences = json.dumps(user.soft_preferences.industry_preferences)
            work_life_balance_weight = user.soft_preferences.work_life_balance_weight
            learning_opportunities_weight = user.soft_preferences.learning_opportunities_weight
            
            # Context history
            viewed_vacancies = json.dumps(user.context_history.viewed_vacancies)
            applied_vacancies = json.dumps(user.context_history.applied_vacancies)
            liked_signals = json.dumps(user.context_history.liked_signals)
            disliked_signals = json.dumps(user.context_history.disliked_signals)
            feedback_history = json.dumps(user.context_history.feedback_history)
            
            # Проверяем, существует ли пользователь
            existing = self.get_user(user.user_id)
            
            if existing:
                # Обновляем существующего пользователя
                sql = """
                UPDATE users SET
                    experience_level = ?,
                    primary_tech_stack = ?,
                    secondary_tech_stack = ?,
                    min_salary = ?,
                    locations = ?,
                    remote_only = ?,
                    tech_stack_required = ?,
                    avoid_companies = ?,
                    employment_type = ?,
                    career_goals = ?,
                    risk_tolerance = ?,
                    company_size_preference = ?,
                    industry_preferences = ?,
                    work_life_balance_weight = ?,
                    learning_opportunities_weight = ?,
                    viewed_vacancies = ?,
                    applied_vacancies = ?,
                    liked_signals = ?,
                    disliked_signals = ?,
                    feedback_history = ?,
                    is_active = ?,
                    subscription_tier = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """
                
                params = (
                    user.experience_level,
                    primary_tech_stack,
                    secondary_tech_stack,
                    min_salary,
                    locations,
                    remote_only,
                    tech_stack_required,
                    avoid_companies,
                    employment_type,
                    career_goals,
                    risk_tolerance,
                    company_size_preference,
                    industry_preferences,
                    work_life_balance_weight,
                    learning_opportunities_weight,
                    viewed_vacancies,
                    applied_vacancies,
                    liked_signals,
                    disliked_signals,
                    feedback_history,
                    1 if user.is_active else 0,
                    user.subscription_tier,
                    user.user_id
                )
            else:
                # Создаем нового пользователя
                sql = """
                INSERT INTO users (
                    user_id, experience_level, primary_tech_stack, secondary_tech_stack,
                    min_salary, locations, remote_only, tech_stack_required, avoid_companies,
                    employment_type, career_goals, risk_tolerance, company_size_preference,
                    industry_preferences, work_life_balance_weight, learning_opportunities_weight,
                    viewed_vacancies, applied_vacancies, liked_signals, disliked_signals,
                    feedback_history, is_active, subscription_tier
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                params = (
                    user.user_id,
                    user.experience_level,
                    primary_tech_stack,
                    secondary_tech_stack,
                    min_salary,
                    locations,
                    remote_only,
                    tech_stack_required,
                    avoid_companies,
                    employment_type,
                    career_goals,
                    risk_tolerance,
                    company_size_preference,
                    industry_preferences,
                    work_life_balance_weight,
                    learning_opportunities_weight,
                    viewed_vacancies,
                    applied_vacancies,
                    liked_signals,
                    disliked_signals,
                    feedback_history,
                    1 if user.is_active else 0,
                    user.subscription_tier
                )
            
            self.db.execute(sql, params)
            return True
            
        except Exception as e:
            print(f"Error saving user: {e}")
            return False
    
    def get_user(self, user_id: str) -> Optional[UserProfile]:
        """Получает пользователя по ID"""
        try:
            sql = "SELECT * FROM users WHERE user_id = ?"
            row = self.db.fetch_one(sql, (user_id,))
            
            if not row:
                return None
            
            # Восстанавливаем списки из JSON
            primary_tech_stack = json.loads(row['primary_tech_stack']) if row['primary_tech_stack'] else []
            secondary_tech_stack = json.loads(row['secondary_tech_stack']) if row['secondary_tech_stack'] else []
            
            # Hard requirements
            locations = json.loads(row['locations']) if row['locations'] else []
            tech_stack_required = json.loads(row['tech_stack_required']) if row['tech_stack_required'] else []
            avoid_companies = json.loads(row['avoid_companies']) if row['avoid_companies'] else []
            employment_type = json.loads(row['employment_type']) if row['employment_type'] else ["full-time"]
            
            hard_req = HardRequirements(
                min_salary=row['min_salary'],
                locations=locations,
                remote_only=bool(row['remote_only']),
                tech_stack_required=tech_stack_required,
                avoid_companies=avoid_companies,
                employment_type=employment_type
            )
            
            # Soft preferences
            career_goals_raw = json.loads(row['career_goals']) if row['career_goals'] else []
            career_goals = [CareerGoal(goal) for goal in career_goals_raw]
            
            company_size_raw = json.loads(row['company_size_preference']) if row['company_size_preference'] else []
            company_size_preference = [CompanySize(size) for size in company_size_raw]
            
            industry_preferences = json.loads(row['industry_preferences']) if row['industry_preferences'] else []
            
            soft_pref = SoftPreferences(
                career_goals=career_goals,
                risk_tolerance=RiskTolerance(value=row['risk_tolerance']),
                company_size_preference=company_size_preference,
                industry_preferences=industry_preferences,
                work_life_balance_weight=row['work_life_balance_weight'],
                learning_opportunities_weight=row['learning_opportunities_weight']
            )
            
            # Context history
            viewed_vacancies = json.loads(row['viewed_vacancies']) if row['viewed_vacancies'] else []
            applied_vacancies = json.loads(row['applied_vacancies']) if row['applied_vacancies'] else []
            liked_signals = json.loads(row['liked_signals']) if row['liked_signals'] else []
            disliked_signals = json.loads(row['disliked_signals']) if row['disliked_signals'] else []
            feedback_history = json.loads(row['feedback_history']) if row['feedback_history'] else []
            
            context_history = ContextHistory(
                viewed_vacancies=viewed_vacancies,
                applied_vacancies=applied_vacancies,
                liked_signals=liked_signals,
                disliked_signals=disliked_signals,
                feedback_history=feedback_history,
                last_interaction=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            )
            
            # Создаем объект UserProfile
            user = UserProfile(
                user_id=row['user_id'],
                experience_level=row['experience_level'],
                primary_tech_stack=primary_tech_stack,
                secondary_tech_stack=secondary_tech_stack,
                hard_requirements=hard_req,
                soft_preferences=soft_pref,
                context_history=context_history,
                is_active=bool(row['is_active']),
                subscription_tier=row['subscription_tier'],
                created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
                updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            )
            
            return user
            
        except Exception as e:
            print(f"Error getting user: {e}")
            return None
    
    def update_user(self, user: UserProfile) -> bool:
        """Обновляет пользователя (алиас для save_user)"""
        return self.save_user(user)
    
    def delete_user(self, user_id: str) -> bool:
        """Удаляет пользователя"""
        try:
            sql = "DELETE FROM users WHERE user_id = ?"
            self.db.execute(sql, (user_id,))
            return True
        except Exception as e:
            print(f"Error deleting user: {e}")
            return False
    
    def get_all_users(self, active_only: bool = True) -> List[UserProfile]:
        """Получает всех пользователей"""
        try:
            if active_only:
                sql = "SELECT * FROM users WHERE is_active = 1"
                rows = self.db.fetch_all(sql)
            else:
                sql = "SELECT * FROM users"
                rows = self.db.fetch_all(sql)
            
            users = []
            for row in rows:
                user = self.get_user(row['user_id'])
                if user:
                    users.append(user)
            
            return users
            
        except Exception as e:
            print(f"Error getting all users: {e}")
            return []
    
    def get_user_count(self) -> int:
        """Возвращает количество пользователей"""
        try:
            sql = "SELECT COUNT(*) as count FROM users WHERE is_active = 1"
            result = self.db.fetch_one(sql)
            return result['count'] if result else 0
        except:
            return 0
    
    def search_users_by_tech(self, tech_stack: List[str]) -> List[UserProfile]:
        """Ищет пользователей по стеку технологий"""
        try:
            # Простой поиск по подстроке (для MVP)
            users = self.get_all_users()
            matching_users = []
            
            for user in users:
                user_tech = set(user.primary_tech_stack + user.secondary_tech_stack)
                required_tech = set(tech_stack)
                
                if required_tech.intersection(user_tech):
                    matching_users.append(user)
            
            return matching_users
            
        except Exception as e:
            print(f"Error searching users: {e}")
            return []
    
    def add_user_view(self, user_id: str, vacancy_id: str) -> bool:
        """Добавляет просмотр вакансии пользователем"""
        try:
            user = self.get_user(user_id)
            if not user:
                return False
            
            user.context_history.add_view(vacancy_id)
            return self.save_user(user)
            
        except Exception as e:
            print(f"Error adding user view: {e}")
            return False
    
    def add_user_application(self, user_id: str, vacancy_id: str) -> bool:
        """Добавляет отклик на вакансию"""
        try:
            user = self.get_user(user_id)
            if not user:
                return False
            
            user.context_history.add_application(vacancy_id)
            return self.save_user(user)
            
        except Exception as e:
            print(f"Error adding user application: {e}")
            return False
