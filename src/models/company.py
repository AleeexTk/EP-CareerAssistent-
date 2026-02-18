"""
Модели компаний и trust scoring
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class RiskFlagSeverity(str, Enum):
    """Серьезность красного флага"""
    LOW = "low"        # Незначительный риск
    MEDIUM = "medium"  # Средний риск
    HIGH = "high"      # Высокий риск
    CRITICAL = "critical"  # Критический риск


class RiskLevel(str, Enum):
    """Уровень риска компании"""
    UNKNOWN = "unknown"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class VerificationStatus(str, Enum):
    """Статус верификации компании"""
    UNVERIFIED = "unverified"
    VERIFIED_HIGH_TRUST = "verified_high_trust"
    VERIFIED_MEDIUM_TRUST = "verified_medium_trust"
    BLACKLISTED = "blacklisted"


class RiskFlag(BaseModel):
    """Красный флаг компании"""
    flag_type: str
    severity: RiskFlagSeverity
    description: str
    source: str  # Источник информации
    detected_at: datetime = Field(default_factory=datetime.now)
    evidence: Optional[str] = None  # Доказательства/ссылка
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None
    
    @property
    def is_active(self) -> bool:
        """Флаг активен, если не разрешен"""
        return not self.is_resolved
    
    @property
    def severity_weight(self) -> float:
        """Вес серьезности для расчетов"""
        weights = {
            RiskFlagSeverity.LOW: 0.1,
            RiskFlagSeverity.MEDIUM: 0.3,
            RiskFlagSeverity.HIGH: 0.6,
            RiskFlagSeverity.CRITICAL: 1.0
        }
        return weights[self.severity]


class PositiveSignal(BaseModel):
    """Позитивный сигнал доверия"""
    signal_type: str
    confidence: float
    description: str
    source: str
    detected_at: datetime = Field(default_factory=datetime.now)


class CompanySize(str, Enum):
    """Размер компании (для trust scoring)"""
    MICRO = "micro"        # 1-10 сотрудников
    SMALL = "small"        # 11-50 сотрудников
    MEDIUM = "medium"      # 51-250 сотрудников
    LARGE = "large"        # 251-1000 сотрудников
    ENTERPRISE = "enterprise"  # 1000+ сотрудников


class CompanyTrustProfile(BaseModel):
    """Профиль доверия компании"""
    company_id: Optional[str] = None # Added optional to avoid validation error if not passed, though logical referencing implies it belongs to company
    company_name: Optional[str] = None
    company_domain: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    last_updated: Optional[datetime] = Field(default_factory=datetime.now) # For compatibility with repo

    # Основные метрики доверия
    legal_entity_verification: bool = Field(False, description="Проверено юр. лицо")
    payment_history_score: float = Field(0.5, ge=0.0, le=1.0, description="История выплат")
    employee_churn_rate: Optional[float] = Field(None, ge=0.0, le=1.0, description="Текучесть кадров")
    review_consistency_score: float = Field(0.5, ge=0.0, le=1.0, description="Консистентность отзывов")
    hiring_process_score: float = Field(0.5, ge=0.0, le=1.0, description="Качество процесса найма")
    
    # Демографические данные (Duplicates from Company but useful for standalone profile)
    company_size: CompanySize = Field(CompanySize.SMALL, description="Размер компании")
    founded_year: Optional[int] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    
    # Красные флаги
    risk_flags: List[RiskFlag] = Field(default_factory=list)
    red_flags: List[RiskFlag] = Field(default_factory=list, alias="risk_flags") # Alias/Duplicate for repo compatibility? No, repo uses .red_flags. Let's make property or field.

    # Позитивные сигналы
    positive_signals: List[PositiveSignal] = Field(default_factory=list)

    # Внешние ссылки
    glassdoor_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    career_page_url: Optional[str] = None
    
    # Метрики
    total_reviews: int = 0
    average_rating: Optional[float] = None
    last_review_date: Optional[datetime] = None
    
    # Compatibility fields for Repo
    trust_score_override: Optional[float] = None
    risk_level: RiskLevel = RiskLevel.UNKNOWN
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        allow_population_by_field_name = True
    
    @property
    def trust_score(self) -> float:
        """Общий скоринг доверия (0-1, где 1 - максимальное доверие)"""
        if self.trust_score_override is not None:
             return self.trust_score_override
        return 1.0 - self.risk_score
    
    @property
    def risk_score(self) -> float:
        """Общий риск-скор компании (0-1, где 1 - максимальный риск)"""
        base_risk = 0.5
        
        # Корректировка на основе верификации
        if not self.legal_entity_verification:
            base_risk += 0.2
        
        # Корректировка на основе истории выплат
        payment_risk = 1.0 - self.payment_history_score
        base_risk = (base_risk + payment_risk * 0.3) / 1.3
        
        # Корректировка на основе текучести
        if self.employee_churn_rate is not None:
            if self.employee_churn_rate > 0.3:  # Высокая текучесть
                base_risk += 0.15
            elif self.employee_churn_rate < 0.1:  # Низкая текучесть
                base_risk -= 0.1
        
        # Добавление риска от красных флагов
        # Unified list
        all_flags = self.risk_flags + (self.red_flags if self.red_flags != self.risk_flags else [])
        active_flags = [f for f in all_flags if f.is_active]
        
        if active_flags:
            flag_risk = sum(f.severity_weight for f in active_flags)
            flag_risk = min(1.0, flag_risk * 0.5)  # Максимум +0.5 к риску
            base_risk += flag_risk
        
        # Нормализация
        risk_score = min(1.0, max(0.0, base_risk))
        
        # Корректировка на размер компании (крупные компании обычно стабильнее)
        size_adjustment = {
            CompanySize.MICRO: 0.1,
            CompanySize.SMALL: 0.05,
            CompanySize.MEDIUM: 0.0,
            CompanySize.LARGE: -0.05,
            CompanySize.ENTERPRISE: -0.1
        }
        risk_score += size_adjustment.get(self.company_size, 0.0)
        
        return min(1.0, max(0.0, risk_score))

    @property
    def trust_tier(self) -> str:
        """Уровень доверия компании"""
        score = self.trust_score
        
        if score >= 0.8:
            return "VERIFIED_HIGH_TRUST"
        elif score >= 0.6:
            return "VERIFIED_MEDIUM_TRUST"
        elif score >= 0.4:
            return "UNVERIFIED"
        else:
            return "BLACKLISTED"

    @property
    def critical_risk_flags(self) -> List[RiskFlag]:
        """Критические красные флаги"""
        all_flags = self.risk_flags + (self.red_flags if self.red_flags != self.risk_flags else [])
        return [
            f for f in all_flags 
            if f.is_active and f.severity == RiskFlagSeverity.CRITICAL
        ]
    
    @property
    def has_critical_risks(self) -> bool:
        """Есть ли критические риски"""
        return len(self.critical_risk_flags) > 0
    
    def add_risk_flag(self, flag: RiskFlag):
        """Добавляет красный флаг"""
        self.risk_flags.append(flag)
        self.updated_at = datetime.now()
    
    def resolve_risk_flag(self, flag_type: str, resolution_note: str = ""):
        """Разрешает красный флаг"""
        all_flags = self.risk_flags + (self.red_flags if self.red_flags != self.risk_flags else [])
        for flag in all_flags:
            if flag.flag_type == flag_type and flag.is_active:
                flag.is_resolved = True
                flag.resolved_at = datetime.now()
                if resolution_note:
                    flag.evidence = f"{flag.evidence or ''}\nResolved: {resolution_note}"
                self.updated_at = datetime.now()
                break


class Company(BaseModel):
    """Модель компании"""
    company_id: str
    name: str
    domains: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    industry: Optional[str] = None
    founded_year: Optional[int] = None
    headquarters: Optional[str] = None
    
    social_profiles: Dict[str, str] = Field(default_factory=dict)
    employee_count_history: Dict[str, int] = Field(default_factory=dict)
    tech_stack: List[str] = Field(default_factory=list)
    
    glassdoor_rating: Optional[float] = None
    linkedin_follower_count: Optional[int] = None
    
    # Trust Profile
    trust_profile: CompanyTrustProfile
