"""
Модели пользователя с разделением на hard/soft требования
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class CareerGoal(str, Enum):
    """Цели карьеры"""
    MONEY = "money"          # Максимизация дохода
    GROWTH = "growth"        # Профессиональный рост
    STABILITY = "stability"  # Стабильность
    LEARNING = "learning"    # Обучение
    IMPACT = "impact"        # Влияние


class CompanySize(str, Enum):
    """Размер компании"""
    STARTUP = "startup"      # < 50 человек
    MEDIUM = "medium"        # 50-500 человек
    ENTERPRISE = "enterprise"  # > 500 человек


class RiskTolerance(BaseModel):
    """Толерантность к риску (0-1)"""
    value: float = Field(..., ge=0.0, le=1.0)
    
    @validator('value')
    def validate_risk(cls, v):
        if v < 0 or v > 1:
            raise ValueError('Risk tolerance must be between 0 and 1')
        return round(v, 2)
    
    @property
    def is_risk_averse(self) -> bool:
        return self.value < 0.3
    
    @property
    def is_risk_neutral(self) -> bool:
        return 0.3 <= self.value <= 0.7
    
    @property
    def is_risk_seeking(self) -> bool:
        return self.value > 0.7


class HardRequirements(BaseModel):
    """Жесткие требования пользователя (deal-breakers)"""
    min_salary: int = Field(..., gt=0, description="Минимальная зарплата")
    locations: List[str] = Field(default_factory=list, description="Допустимые локации")
    remote_only: bool = Field(False, description="Только удаленная работа")
    tech_stack_required: List[str] = Field(default_factory=list, description="Обязательные технологии")
    avoid_companies: List[str] = Field(default_factory=list, description="Черный список компаний")
    employment_type: List[str] = Field(
        default_factory=lambda: ["full-time"], 
        description="Тип занятости: full-time, part-time, contract"
    )
    
    def validate_vacancy(self, vacancy: 'Vacancy') -> bool:
        """Проверяет вакансию на соответствие жестким требованиям"""
        # Проверка зарплаты
        if vacancy.salary_range and vacancy.salary_range.max < self.min_salary:
            return False
        
        # Проверка локации
        if self.locations and vacancy.location not in self.locations:
            return False
        
        # Проверка удаленки
        if self.remote_only and not vacancy.remote_possible:
            return False
        
        # Проверка стека технологий
        if self.tech_stack_required:
            vacancy_tech = set(vacancy.requirements or [])
            required_tech = set(self.tech_stack_required)
            if not required_tech.issubset(vacancy_tech):
                return False
        
        # Проверка черного списка
        if vacancy.company_name in self.avoid_companies:
            return False
        
        return True


class SoftPreferences(BaseModel):
    """Гибкие предпочтения пользователя"""
    career_goals: List[CareerGoal] = Field(
        default_factory=lambda: [CareerGoal.GROWTH],
        description="Карьерные цели"
    )
    risk_tolerance: RiskTolerance = Field(
        default_factory=lambda: RiskTolerance(value=0.5),
        description="Толерантность к риску"
    )
    company_size_preference: List[CompanySize] = Field(
        default_factory=lambda: [CompanySize.MEDIUM],
        description="Предпочтительный размер компании"
    )
    industry_preferences: List[str] = Field(
        default_factory=list,
        description="Предпочтительные индустрии"
    )
    work_life_balance_weight: float = Field(
        0.7, ge=0.0, le=1.0,
        description="Важность work-life balance"
    )
    learning_opportunities_weight: float = Field(
        0.8, ge=0.0, le=1.0,
        description="Важность возможностей обучения"
    )
    
    def calculate_preference_score(self, vacancy: 'Vacancy', company: 'CompanyTrustProfile') -> float:
        """Рассчитывает score соответствия предпочтениям (0-1)"""
        score = 0.5  # Базовый score
        
        # Учет размера компании
        if company.size in self.company_size_preference:
            score += 0.1
        
        # Учет индустрии
        if vacancy.industry in self.industry_preferences:
            score += 0.1
        
        # Учет карьерных целей
        if CareerGoal.MONEY in self.career_goals and vacancy.salary_range:
            # Чем выше зарплата относительно рынка, тем лучше
            salary_score = min(1.0, (vacancy.salary_range.median / 100000) * 0.2)
            score += salary_score
        
        # Учет рисков
        risk_adjustment = 1.0 - (company.risk_score * (1 - self.risk_tolerance.value))
        score *= risk_adjustment
        
        return min(1.0, max(0.0, score))


class ContextHistory(BaseModel):
    """История взаимодействий пользователя"""
    viewed_vacancies: List[str] = Field(default_factory=list, description="Просмотренные вакансии (ID)")
    applied_vacancies: List[str] = Field(default_factory=list, description="Вакансии, на которые откликнулись")
    liked_signals: List[str] = Field(default_factory=list, description="Понравившиеся сигналы")
    disliked_signals: List[str] = Field(default_factory=list, description="Не понравившиеся сигналы")
    feedback_history: List[Dict[str, Any]] = Field(default_factory=list, description="История фидбека")
    last_interaction: Optional[datetime] = None
    
    def add_view(self, vacancy_id: str):
        """Добавляет просмотр вакансии"""
        if vacancy_id not in self.viewed_vacancies:
            self.viewed_vacancies.append(vacancy_id)
        self.last_interaction = datetime.now()
    
    def add_application(self, vacancy_id: str):
        """Добавляет отклик на вакансию"""
        if vacancy_id not in self.applied_vacancies:
            self.applied_vacancies.append(vacancy_id)
        self.last_interaction = datetime.now()
    
    def add_feedback(self, vacancy_id: str, liked: bool, reasons: List[str]):
        """Добавляет фидбек пользователя"""
        feedback = {
            "vacancy_id": vacancy_id,
            "timestamp": datetime.now().isoformat(),
            "liked": liked,
            "reasons": reasons
        }
        self.feedback_history.append(feedback)
        
        if liked:
            self.liked_signals.extend(reasons)
        else:
            self.disliked_signals.extend(reasons)
        
        # Убираем дубликаты
        self.liked_signals = list(set(self.liked_signals))
        self.disliked_signals = list(set(self.disliked_signals))
        
        self.last_interaction = datetime.now()


class UserProfile(BaseModel):
    """Полный профиль пользователя"""
    user_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Базовая информация
    experience_level: str = Field("mid", description="junior, mid, senior, lead")
    primary_tech_stack: List[str] = Field(default_factory=list, description="Основной стек технологий")
    secondary_tech_stack: List[str] = Field(default_factory=list, description="Вторичный стек")
    
    # Требования и предпочтения
    hard_requirements: HardRequirements
    soft_preferences: SoftPreferences
    
    # Контекстная история
    context_history: ContextHistory = Field(default_factory=ContextHistory)
    
    # Метаданные
    is_active: bool = True
    subscription_tier: str = Field("free", description="free, premium, enterprise")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def update_profile(self, **kwargs):
        """Обновляет профиль пользователя"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.updated_at = datetime.now()
    
    def get_vacancy_affinity(self, vacancy: 'Vacancy') -> float:
        """Рассчитывает аффинити пользователя к вакансии (0-1)"""
        # Базовый расчет на основе стека технологий
        user_tech = set(self.primary_tech_stack + self.secondary_tech_stack)
        vacancy_tech = set(vacancy.requirements or [])
        
        if not user_tech or not vacancy_tech:
            return 0.5
        
        # Jaccard similarity для технологий
        intersection = len(user_tech.intersection(vacancy_tech))
        union = len(user_tech.union(vacancy_tech))
        tech_similarity = intersection / union if union > 0 else 0
        
        # Учет уровня опыта
        level_weights = {
            "junior": {"junior": 1.0, "mid": 0.7, "senior": 0.3, "lead": 0.1},
            "mid": {"junior": 0.5, "mid": 1.0, "senior": 0.8, "lead": 0.4},
            "senior": {"junior": 0.2, "mid": 0.6, "senior": 1.0, "lead": 0.9},
            "lead": {"junior": 0.1, "mid": 0.3, "senior": 0.7, "lead": 1.0}
        }
        
        user_level = self.experience_level
        vacancy_level = vacancy.experience_level or "mid"
        
        level_score = level_weights.get(user_level, {}).get(vacancy_level, 0.5)
        
        # Комбинированный score
        final_score = (tech_similarity * 0.6) + (level_score * 0.4)
        
        return min(1.0, max(0.0, final_score))
