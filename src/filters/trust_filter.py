"""
Уровень 3: Фильтр доверия к компании
Оценка рисков и надежности работодателя
"""
from typing import Optional

from filters.base_filter import BaseFilter
from models.user import UserProfile
from models.vacancy import Vacancy
from models.company import CompanyTrustProfile
from models.validation import FilterResult, ValidationStatus


class TrustFilter(BaseFilter):
    """Фильтр доверия к компании"""
    
    def __init__(self):
        super().__init__("Trust Assessment", 3)
        self.description = "Оценка доверия к компании и рисков"
        
        # Пороги для разных уровней доверия
        self.thresholds = {
            "VERIFIED_HIGH_TRUST": 0.8,
            "VERIFIED_MEDIUM_TRUST": 0.6,
            "UNVERIFIED": 0.4,
            "BLACKLISTED": 0.0
        }
    
    def filter(
        self, 
        vacancy: Vacancy, 
        user: UserProfile, 
        company: Optional[CompanyTrustProfile] = None
    ) -> FilterResult:
        """Оценивает доверие к компании"""
        
        # Если нет информации о компании
        if not company:
            result = self.create_result(False)
            result.status = ValidationStatus.WARNING
            result.blocked_reason = "Нет информации о компании"
            
            self.add_signal(
                result,
                signal_type="company_data_missing",
                value=None,
                confidence=0.9,
                description="Отсутствует информация о компании для проверки доверия",
                impact=-0.3
            )
            return result
        
        # Проверяем критические риски
        if company.has_critical_risks:
            result = self.create_result(False)
            result.status = ValidationStatus.BLOCKED
            
            critical_flags = company.critical_risk_flags
            flag_descriptions = [f.flag_type for f in critical_flags[:2]]
            
            result.blocked_reason = f"Критические риски: {', '.join(flag_descriptions)}"
            
            self.add_signal(
                result,
                signal_type="critical_risk",
                value=len(critical_flags),
                confidence=0.95,
                description=f"Обнаружены критические риски: {len(critical_flags)}",
                impact=-1.0,
                evidence=f"Типы рисков: {', '.join(flag_descriptions)}"
            )
            return result
        
        # Рассчитываем общий trust score
        trust_score = company.trust_score
        risk_score = company.risk_score
        
        # Учитываем толерантность пользователя к риску
        user_risk_tolerance = user.soft_preferences.risk_tolerance.value
        
        # Адаптивный порог: пользователи с высокой толерантностью принимают большие риски
        adaptive_threshold = 0.5 - (user_risk_tolerance * 0.2)
        
        # Проверяем пороги
        passed = True
        status = ValidationStatus.PASSED
        
        # 1. Базовый порог доверия
        if trust_score < adaptive_threshold:
            passed = False
            status = ValidationStatus.FAILED
        
        # 2. Проверка уровня доверия
        trust_tier = company.trust_tier
        if trust_tier == "BLACKLISTED":
            passed = False
            status = ValidationStatus.BLOCKED
        
        # Создаем результат
        result = self.create_result(passed)
        result.status = status
        
        if not passed:
            if status == ValidationStatus.BLOCKED:
                result.blocked_reason = "Компания в черном списке"
            else:
                result.blocked_reason = f"Trust score слишком низкий: {trust_score:.2f} < {adaptive_threshold:.2f}"
        
        # Добавляем сигналы
        self._add_trust_signals(result, company, user, trust_score, risk_score)
        
        return result
    
    def _add_trust_signals(
        self, 
        result: FilterResult,
        company: CompanyTrustProfile,
        user: UserProfile,
        trust_score: float,
        risk_score: float
    ):
        """Добавляет сигналы о доверии"""
        
        # Сигнал о trust score
        trust_impact = trust_score - 0.5  # Нормализуем к диапазону [-0.5, 0.5]
        
        self.add_signal(
            result,
            signal_type="trust_score",
            value=round(trust_score, 2),
            confidence=0.85,
            description=f"Trust score компании: {trust_score:.1%}",
            impact=trust_impact,
            evidence=self._get_trust_evidence(company)
        )
        
        # Сигнал о risk score
        risk_impact = -risk_score * 0.5  # Максимальное негативное влияние -0.5
        
        self.add_signal(
            result,
            signal_type="risk_score",
            value=round(risk_score, 2),
            confidence=0.8,
            description=f"Risk score компании: {risk_score:.1%}",
            impact=risk_impact,
            evidence=self._get_risk_evidence(company)
        )
        
        # Сигнал о верификации юрлица
        if company.legal_entity_verification:
            self.add_signal(
                result,
                signal_type="legal_verification",
                value=True,
                confidence=0.9,
                description="Компания имеет верифицированное юр. лицо",
                impact=0.2,
                evidence="Юридическая верификация пройдена"
            )
        else:
            self.add_signal(
                result,
                signal_type="legal_verification",
                value=False,
                confidence=0.7,
                description="Компания не имеет верифицированного юр. лица",
                impact=-0.2,
                evidence="Отсутствует юридическая верификация"
            )
        
        # Сигнал о истории выплат
        if company.payment_history_score > 0.8:
            self.add_signal(
                result,
                signal_type="payment_history",
                value=round(company.payment_history_score, 2),
                confidence=0.75,
                description="Хорошая история выплат зарплат",
                impact=0.15,
                evidence=f"Payment history score: {company.payment_history_score:.1%}"
            )
        elif company.payment_history_score < 0.4:
            self.add_signal(
                result,
                signal_type="payment_history",
                value=round(company.payment_history_score, 2),
                confidence=0.7,
                description="Проблемы с выплатой зарплат",
                impact=-0.2,
                evidence=f"Payment history score: {company.payment_history_score:.1%}"
            )
        
        # Сигнал о текучести кадров
        if company.employee_churn_rate is not None:
            if company.employee_churn_rate < 0.1:
                self.add_signal(
                    result,
                    signal_type="employee_retention",
                    value=round(company.employee_churn_rate, 2),
                    confidence=0.8,
                    description="Низкая текучесть кадров (хороший знак)",
                    impact=0.1,
                    evidence=f"Текучесть: {company.employee_churn_rate:.1%}"
                )
            elif company.employee_churn_rate > 0.3:
                self.add_signal(
                    result,
                    signal_type="employee_retention",
                    value=round(company.employee_churn_rate, 2),
                    confidence=0.75,
                    description="Высокая текучесть кадров (потенциальные проблемы)",
                    impact=-0.15,
                    evidence=f"Текучесть: {company.employee_churn_rate:.1%}"
                )
        
        # Сигналы о красных флагах
        active_flags = [f for f in company.risk_flags if f.is_active]
        if active_flags:
            high_severity_flags = [f for f in active_flags if f.severity in ["HIGH", "CRITICAL"]]
            
            if high_severity_flags:
                flag_types = [f.flag_type for f in high_severity_flags[:2]]
                self.add_signal(
                    result,
                    signal_type="red_flags",
                    value=len(high_severity_flags),
                    confidence=0.85,
                    description=f"Высокорисковые флаги: {len(high_severity_flags)}",
                    impact=-0.3,
                    evidence=f"Типы флагов: {', '.join(flag_types)}"
                )
            
            # Для пользователей с низкой толерантностью к риску любые флаги важны
            if user.soft_preferences.risk_tolerance.is_risk_averse and active_flags:
                self.add_signal(
                    result,
                    signal_type="risk_averse_warning",
                    value=len(active_flags),
                    confidence=0.9,
                    description=f"Обнаружены риски ({len(active_flags)}), а вы не любите рисковать",
                    impact=-0.25,
                    evidence="Низкая толерантность к риску + обнаруженные флаги"
                )
    
    def _get_trust_evidence(self, company: CompanyTrustProfile) -> str:
        """Возвращает доказательства trust score"""
        evidence_parts = []
        
        if company.legal_entity_verification:
            evidence_parts.append("Верифицированное юр. лицо")
        
        if company.payment_history_score > 0.7:
            evidence_parts.append(f"Хорошая история выплат ({company.payment_history_score:.0%})")
        
        if company.review_consistency_score > 0.7:
            evidence_parts.append(f"Консистентные отзывы ({company.review_consistency_score:.0%})")
        
        if company.hiring_process_score > 0.7:
            evidence_parts.append(f"Качественный процесс найма ({company.hiring_process_score:.0%})")
        
        return "; ".join(evidence_parts) if evidence_parts else "Ограниченные данные о компании"
    
    def _get_risk_evidence(self, company: CompanyTrustProfile) -> str:
        """Возвращает доказательства risk score"""
        evidence_parts = []
        
        if not company.legal_entity_verification:
            evidence_parts.append("Нет верификации юр. лица")
        
        if company.payment_history_score < 0.4:
            evidence_parts.append(f"Проблемы с выплатами ({company.payment_history_score:.0%})")
        
        if company.employee_churn_rate and company.employee_churn_rate > 0.3:
            evidence_parts.append(f"Высокая текучесть ({company.employee_churn_rate:.0%})")
        
        active_flags = [f for f in company.risk_flags if f.is_active]
        if active_flags:
            flag_types = [f.flag_type for f in active_flags[:2]]
            evidence_parts.append(f"Красные флаги: {', '.join(flag_types)}")
        
        return "; ".join(evidence_parts) if evidence_parts else "Без явных рисков"
