"""
Базовый класс для фильтров
"""
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Any
import time

from models.user import UserProfile
from models.vacancy import Vacancy
from models.company import CompanyTrustProfile
from models.validation import FilterResult, ValidationStatus, Signal


class BaseFilter(ABC):
    """Абстрактный базовый класс фильтра"""
    
    def __init__(self, name: str, level: int):
        self.name = name
        self.level = level
        self.description = ""
    
    @abstractmethod
    def filter(
        self, 
        vacancy: Vacancy, 
        user: UserProfile, 
        company: Optional[CompanyTrustProfile] = None
    ) -> FilterResult:
        """
        Основной метод фильтрации
        
        Args:
            vacancy: Вакансия для проверки
            user: Профиль пользователя
            company: Профиль компании (опционально)
            
        Returns:
            FilterResult с результатом проверки
        """
        pass
    
    def create_result(self, passed: bool) -> FilterResult:
        """Создает базовый результат фильтрации"""
        status = ValidationStatus.PASSED if passed else ValidationStatus.FAILED
        return FilterResult(
            filter_name=self.name,
            filter_level=self.level,
            status=status,
            passed=passed
        )
    
    def add_signal(
        self, 
        result: FilterResult,
        signal_type: str,
        value: Any,
        confidence: float,
        description: str,
        impact: float,
        evidence: Optional[str] = None
    ) -> None:
        """Добавляет сигнал к результату"""
        signal = Signal(
            signal_type=signal_type,
            value=value,
            confidence=confidence,
            description=description,
            impact=impact,
            evidence=evidence
        )
        result.add_signal(signal)
    
    def run_with_timing(
        self, 
        vacancy: Vacancy, 
        user: UserProfile, 
        company: Optional[CompanyTrustProfile] = None
    ) -> FilterResult:
        """Запускает фильтр с замером времени"""
        start_time = time.time()
        result = self.filter(vacancy, user, company)
        end_time = time.time()
        
        result.processing_time_ms = (end_time - start_time) * 1000
        return result
