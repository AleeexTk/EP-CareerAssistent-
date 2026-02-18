"""
Модели вакансий
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class EmploymentType(str, Enum):
    """Тип занятости"""
    FULL_TIME = "full-time"
    PART_TIME = "part-time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    FREELANCE = "freelance"


class ExperienceLevel(str, Enum):
    """Уровень опыта"""
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"


class SalaryRange(BaseModel):
    """Диапазон зарплаты"""
    min: Optional[int] = None
    max: Optional[int] = None
    currency: str = "USD"
    period: str = "month"  # month, year, hour
    
    @validator('currency')
    def validate_currency(cls, v):
        valid_currencies = ["USD", "EUR", "GBP", "RUB", "KZT"]
        if v.upper() not in valid_currencies:
            return "USD"
        return v.upper()
    
    @property
    def median(self) -> Optional[int]:
        """Медианная зарплата"""
        if self.min is not None and self.max is not None:
            return (self.min + self.max) // 2
        return self.min or self.max
    
    @property
    def is_competitive(self, market_median: Optional[int] = None) -> bool:
        """Конкурентная ли зарплата относительно рынка"""
        if self.median is None:
            return False
        
        if market_median is None:
            # Базовые проверки
            return self.median > 1000  # Минимум $1000 в месяц
        
        return self.median >= market_median * 0.8  # Не менее 80% от рыночной


class Vacancy(BaseModel):
    """Модель вакансии"""
    vacancy_id: str
    source: str  # greenhouse, lever, direct, etc.
    source_id: Optional[str] = None  # ID в системе источника
    
    # Основная информация
    title: str
    company_id: str
    company_name: str
    company_domain: Optional[str] = None
    
    # Локация
    location: str
    country: Optional[str] = None
    city: Optional[str] = None
    remote_possible: bool = False
    remote_level: Optional[str] = None  # fully_remote, hybrid, occasional
    
    # Описание
    description: str
    short_description: Optional[str] = None
    requirements: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    benefits: List[str] = Field(default_factory=list)
    
    # Квалификация
    experience_level: Optional[ExperienceLevel] = None
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    industry: Optional[str] = None
    department: Optional[str] = None
    
    # Зарплата
    salary_range: Optional[SalaryRange] = None
    salary_disclosed: bool = False
    
    # Временные метки
    posted_at: datetime
    expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Метаданные
    application_url: str
    internal_reference: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    
    # Качество вакансии
    description_quality_score: float = Field(0.5, ge=0.0, le=1.0)
    requirements_clarity_score: float = Field(0.5, ge=0.0, le=1.0)
    scam_probability: float = Field(0.0, ge=0.0, le=1.0)
    
    # Для фильтрации
    is_active: bool = True
    is_verified: bool = False
    
    # Raw данные для аудита
    raw_data: Optional[Dict[str, Any]] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            ExperienceLevel: lambda v: v.value,
            EmploymentType: lambda v: v.value
        }
    
    @property
    def is_expired(self) -> bool:
        """Просрочена ли вакансия"""
        if self.expires_at:
            return datetime.now() > self.expires_at
        # По умолчанию вакансия действительна 60 дней
        expiry_date = self.posted_at.replace(tzinfo=None) + datetime.timedelta(days=60)
        return datetime.now() > expiry_date
    
    @property
    def days_since_posted(self) -> int:
        """Дней с момента публикации"""
        delta = datetime.now() - self.posted_at.replace(tzinfo=None)
        return delta.days
    
    @property
    def is_fresh(self) -> bool:
        """Свежая ли вакансия (< 14 дней)"""
        return self.days_since_posted < 14
    
    @property
    def quality_score(self) -> float:
        """Общий score качества вакансии"""
        scores = []
        
        # Качество описания
        scores.append(self.description_quality_score * 0.3)
        
        # Ясность требований
        scores.append(self.requirements_clarity_score * 0.3)
        
        # Полнота информации
        completeness = self._calculate_completeness()
        scores.append(completeness * 0.2)
        
        # Свежесть
        freshness = max(0.0, 1.0 - (self.days_since_posted / 60))
        scores.append(freshness * 0.2)
        
        # Корректировка на scam вероятность
        scam_penalty = self.scam_probability * 0.5
        total_score = sum(scores) * (1.0 - scam_penalty)
        
        return min(1.0, max(0.0, total_score))
    
    def _calculate_completeness(self) -> float:
        """Рассчитывает полноту информации о вакансии"""
        fields_to_check = [
            ('title', bool(self.title)),
            ('description', len(self.description) > 100),
            ('requirements', len(self.requirements) > 0),
            ('location', bool(self.location)),
            ('application_url', bool(self.application_url)),
            ('salary_range', self.salary_range is not None),
            ('experience_level', self.experience_level is not None),
        ]
        
        completed = sum(1 for _, has_value in fields_to_check if has_value)
        total = len(fields_to_check)
        
        return completed / total if total > 0 else 0.0
    
    def add_tag(self, tag: str):
        """Добавляет тег к вакансии"""
        if tag not in self.tags:
            self.tags.append(tag)
            self.updated_at = datetime.now()
    
    def mark_as_scam(self, probability: float = 0.9, reason: str = ""):
        """Помечает вакансию как потенциальный scam"""
        self.scam_probability = max(self.scam_probability, probability)
        if reason:
            self.add_tag(f"scam_risk:{reason}")
        self.updated_at = datetime.now()
    
    def to_public_dict(self) -> Dict[str, Any]:
        """Публичное представление вакансии (без raw данных)"""
        data = self.dict(exclude={'raw_data', 'scam_probability'})
        
        # Добавляем вычисляемые поля
        data['quality_score'] = self.quality_score
        data['is_fresh'] = self.is_fresh
        data['is_expired'] = self.is_expired
        data['days_since_posted'] = self.days_since_posted
        
        return data
