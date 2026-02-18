"""
Модели валидации и объяснимости
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ValidationStatus(str, Enum):
    """Статус валидации"""
    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"
    BLOCKED = "blocked"


class SignalType(str, Enum):
    """Типы сигналов для объяснимости"""
    SKILL_MATCH = "skill_match"
    SALARY_MATCH = "salary_match"
    LOCATION_MATCH = "location_match"
    EXPERIENCE_MATCH = "experience_match"
    TRUST_SCORE = "trust_score"
    QUALITY_SCORE = "quality_score"
    FRESHNESS = "freshness"
    RED_FLAG = "red_flag"
    USER_PREFERENCE = "user_preference"


class Signal(BaseModel):
    """Сигнал для объяснения решения"""
    signal_type: SignalType
    value: Any
    confidence: float = Field(..., ge=0.0, le=1.0)
    description: str
    impact: float = Field(..., ge=-1.0, le=1.0)  # Влияние на решение
    evidence: Optional[str] = None  # Доказательства/источник
    
    @property
    def is_positive(self) -> bool:
        """Положительный ли сигнал"""
        return self.impact > 0
    
    @property
    def is_negative(self) -> bool:
        """Отрицательный ли сигнал"""
        return self.impact < 0
    
    @property
    def is_neutral(self) -> bool:
        """Нейтральный ли сигнал"""
        return self.impact == 0


class FilterResult(BaseModel):
    """Результат фильтрации на одном уровне"""
    filter_name: str
    filter_level: int  # 1-4
    status: ValidationStatus
    passed: bool
    signals: List[Signal] = Field(default_factory=list)
    blocked_reason: Optional[str] = None
    processing_time_ms: float = 0
    
    @property
    def has_warnings(self) -> bool:
        """Есть ли предупреждения"""
        return any(s for s in self.signals if s.confidence < 0.7)
    
    @property
    def has_critical_issues(self) -> bool:
        """Есть ли критические проблемы"""
        return any(s for s in self.signals if s.signal_type == SignalType.RED_FLAG and s.impact < -0.5)
    
    def add_signal(self, signal: Signal):
        """Добавляет сигнал к результату"""
        self.signals.append(signal)
        
        # Обновляем статус на основе сигналов
        if signal.signal_type == SignalType.RED_FLAG and signal.impact < -0.7:
            self.status = ValidationStatus.BLOCKED
            self.passed = False
        elif signal.confidence < 0.5:
            self.status = ValidationStatus.WARNING


class ValidationResult(BaseModel):
    """Полный результат валидации вакансии"""
    vacancy_id: str
    user_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Общий результат
    overall_status: ValidationStatus
    final_score: float = Field(..., ge=0.0, le=1.0)
    recommended: bool
    
    # Результаты по уровням фильтрации
    filter_results: List[FilterResult] = Field(default_factory=list)
    
    # Объяснимость
    positive_signals: List[Signal] = Field(default_factory=list)
    negative_signals: List[Signal] = Field(default_factory=list)
    decision_reasons: List[str] = Field(default_factory=list)
    
    # Метаданные
    processing_time_total_ms: float = 0
    system_version: str = "1.0.0"
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    @property
    def passed_all_filters(self) -> bool:
        """Прошла ли вакансия все фильтры"""
        return all(r.passed for r in self.filter_results)
    
    @property
    def blocked_at_level(self) -> Optional[int]:
        """На каком уровне была заблокирована (если была)"""
        for result in self.filter_results:
            if result.status == ValidationStatus.BLOCKED:
                return result.filter_level
        return None
    
    def add_filter_result(self, result: FilterResult):
        """Добавляет результат фильтрации"""
        self.filter_results.append(result)
        
        # Обновляем общий статус
        if result.status == ValidationStatus.BLOCKED:
            self.overall_status = ValidationStatus.BLOCKED
            self.recommended = False
        elif result.status == ValidationStatus.FAILED:
            self.overall_status = ValidationStatus.FAILED
            self.recommended = False
        elif result.status == ValidationStatus.WARNING and self.overall_status == ValidationStatus.PASSED:
            self.overall_status = ValidationStatus.WARNING
        
        # Разделяем сигналы на положительные и отрицательные
        for signal in result.signals:
            if signal.is_positive:
                self.positive_signals.append(signal)
            elif signal.is_negative:
                self.negative_signals.append(signal)
    
    def get_summary(self) -> Dict[str, Any]:
        """Краткое описание результата"""
        return {
            "vacancy_id": self.vacancy_id,
            "status": self.overall_status.value,
            "recommended": self.recommended,
            "final_score": round(self.final_score, 3),
            "positive_signals_count": len(self.positive_signals),
            "negative_signals_count": len(self.negative_signals),
            "blocked_at_level": self.blocked_at_level,
            "processing_time_ms": round(self.processing_time_total_ms, 2)
        }
    
    def get_explanation(self) -> str:
        """Генерирует объяснение решения для пользователя"""
        if not self.recommended:
            if self.blocked_at_level:
                return f"Вакансия заблокирована на уровне {self.blocked_at_level}: {self.filter_results[self.blocked_at_level-1].blocked_reason}"
            
            negative_reasons = [s.description for s in self.negative_signals if s.confidence > 0.7]
            if negative_reasons:
                return f"Вакансия не рекомендована: {', '.join(negative_reasons[:3])}"
            return "Вакансия не соответствует критериям"
        
        # Для рекомендованных вакансий
        positive_reasons = [s.description for s in self.positive_signals if s.confidence > 0.7]
        if positive_reasons:
            return f"Рекомендована: {', '.join(positive_reasons[:3])}"
        
        return f"Рекомендована с score {self.final_score:.2f}"
