"""
Core Engine системы
Координация работы фильтров, репозиториев и логики решений
"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from models.user import UserProfile
from models.vacancy import Vacancy
from models.validation import ValidationResult, ValidationStatus
from storage.user_repository import UserRepository
from storage.vacancy_repository import VacancyRepository
from storage.company_repository import CompanyRepository
from filters.trinity_filter import TrinityFilter
from filters.context_filter import ContextFilter
from filters.trust_filter import TrustFilter
from filters.quality_filter import QualityFilter
from core.decision_logger import DecisionLogger


class CareerIntelligenceEngine:
    """
    Основной движок системы Career Intelligence.
    Координирует процесс фильтрации и подбора вакансий.
    """
    
    def __init__(
        self,
        config: Dict[str, Any],
        user_repo: UserRepository,
        vacancy_repo: VacancyRepository,
        company_repo: CompanyRepository,
        decision_logger: DecisionLogger
    ):
        self.config = config
        self.user_repo = user_repo
        self.vacancy_repo = vacancy_repo
        self.company_repo = company_repo
        self.decision_logger = decision_logger
        
        # Инициализация фильтров
        self.filters = [
            TrinityFilter(),     # Level 1
            ContextFilter(),     # Level 2
            TrustFilter(),       # Level 3
            QualityFilter()      # Level 4
        ]
        
        # Загрузка весов и настроек
        self.min_score_threshold = config.get("min_score_threshold", 0.6)
    
    def get_recommendations(
        self, 
        user_id: str, 
        limit: int = 5
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Главный метод получения рекомендаций для пользователя
        """
        # 1. Получаем профиль пользователя
        user = self.user_repo.get_user(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")
        
        # 2. Получаем активные вакансии (кандидаты)
        # В MVP берем свежие вакансии, в проде тут будет сложный поиск/retrieval
        candidates = self.vacancy_repo.get_fresh_vacancies(days=14, limit=500)
        
        recommendations = []
        processed_count = 0
        decisions_made = 0
        
        # 3. Прогоняем через воронку фильтров
        for vacancy in candidates:
            # Пропускаем уже просмотренные (если нужно)
            if vacancy.vacancy_id in user.context_history.viewed_vacancies:
                continue
                
            processed_count += 1
            
            # Валидация вакансии
            validation_result = self.validate_vacancy(vacancy, user)
            
            # Логгируем решение
            self.decision_logger.log_validation(validation_result)
            decisions_made += 1
            
            # Если рекомендовано - добавляем в список
            if validation_result.recommended:
                # Создаем объект рекомендации
                rec = self._create_recommendation(vacancy, validation_result, user)
                recommendations.append(rec)
            
            # Ограничение количества рекомендаций
            if len(recommendations) >= limit:
                break
        
        # Сортируем рекомендации по score
        recommendations.sort(key=lambda x: x['scoring']['combined_score'], reverse=True)
        
        # Метаданные ответа
        metadata = {
            "user_id": user_id,
            "processed_vacancies": processed_count,
            "recommendations_found": len(recommendations),
            "timestamp": datetime.now().isoformat()
        }
        
        return recommendations, metadata
    
    def validate_vacancy(self, vacancy: Vacancy, user: UserProfile) -> ValidationResult:
        """
        Проводит полную валидацию вакансии через все фильтры
        """
        start_time = datetime.now()
        
        # Получаем данные о компании
        company = self.company_repo.get_company(vacancy.company_id)
        if not company:
            # Пытаемся найти по домену или имени
            if vacancy.company_domain:
                company = self.company_repo.get_company_by_domain(vacancy.company_domain)
            
            if not company:
                company = self.company_repo.get_company_by_name(vacancy.company_name)
        
        # Результат валидации
        validation_result = ValidationResult(
            vacancy_id=vacancy.vacancy_id,
            user_id=user.user_id,
            overall_status=ValidationStatus.PENDING
        )
        
        # Прогон по фильтрам (последовательно)
        for filter_ in self.filters:
            # Выполняем фильтрацию
            filter_result = filter_.filter(vacancy, user, company)
            validation_result.add_filter_result(filter_result)
            
            # Если заблокировано - прерываем
            if filter_result.status == ValidationStatus.BLOCKED:
                validation_result.overall_status = ValidationStatus.BLOCKED
                validation_result.blocked_at_level = filter_.level
                validation_result.recommended = False
                break
            
            # Если провалено (но не заблокировано) - продолжаем, но статус FAILED
            if filter_result.status == ValidationStatus.FAILED:
                validation_result.overall_status = ValidationStatus.FAILED
        
        # Если статус все еще PENDING - значит все фильтры PASSED или WARNING
        if validation_result.overall_status == ValidationStatus.PENDING:
            # Проверяем, были ли FAILED в истории (но не BLOCKED)
            has_failures = any(r.status == ValidationStatus.FAILED for r in validation_result.filter_results)
            if has_failures:
                validation_result.overall_status = ValidationStatus.FAILED
            else:
                validation_result.overall_status = ValidationStatus.PASSED
        
        # Рассчитываем финальный score
        self._calculate_final_score(validation_result)
        
        # Принимаем решение о рекомендации
        # Рекомендуем, если PASSED или (WARNING и высокий score)
        if validation_result.overall_status == ValidationStatus.PASSED:
            validation_result.recommended = True
        elif validation_result.overall_status == ValidationStatus.WARNING:
            validation_result.recommended = validation_result.final_score > self.min_score_threshold
        else:
            validation_result.recommended = False
        
        # Генерируем объяснения
        validation_result.decision_reasons = self._generate_decision_reasons(validation_result)
        
        # Завершаем замер времени
        end_time = datetime.now()
        validation_result.processing_time_total_ms = (end_time - start_time).total_seconds() * 1000
        
        return validation_result

    def _calculate_final_score(self, validation_result: ValidationResult):
        """Рассчитывает финальный score на основе сигналов"""
        base_score = 0.5
        
        # Суммируем влияние сигналов (с затуханием)
        total_impact = 0.0
        
        # Положительные сигналы
        for signal in validation_result.positive_signals:
            total_impact += signal.impact * signal.confidence
            
        # Отрицательные сигналы
        for signal in validation_result.negative_signals:
            total_impact += signal.impact * signal.confidence
            
        final_score = base_score + total_impact
        
        # Нормализация [0.0, 1.0]
        validation_result.final_score = max(0.0, min(1.0, final_score))

    def _generate_decision_reasons(self, validation_result: ValidationResult) -> List[str]:
        """Генерирует причины решения для объяснимости"""
        reasons = []
        
        if validation_result.recommended:
            # Для рекомендованных вакансий
            top_positive = sorted(
                validation_result.positive_signals, 
                key=lambda s: abs(s.impact), 
                reverse=True
            )[:3]
            
            for signal in top_positive:
                if signal.confidence > 0.7:
                    reasons.append(signal.description)
            
            if not reasons:
                reasons.append(f"Вакансия соответствует критериям (score: {validation_result.final_score:.1%})")
        else:
            # Для нерекомендованных вакансий
            top_negative = sorted(
                validation_result.negative_signals, 
                key=lambda s: abs(s.impact), 
                reverse=True
            )[:2]
            
            for signal in top_negative:
                if signal.confidence > 0.7:
                    reasons.append(signal.description)
            
            # Если есть блокировка на уровне
            blocked_level = validation_result.blocked_at_level
            if blocked_level:
                filter_result = validation_result.filter_results[blocked_level - 1]
                reasons.append(f"Заблокировано на уровне {blocked_level}: {filter_result.blocked_reason}")
            
            if not reasons:
                reasons.append("Вакансия не соответствует требованиям")
        
        return reasons
    
    def _create_recommendation(
        self, 
        vacancy: Vacancy, 
        validation: ValidationResult,
        user: UserProfile
    ) -> Dict[str, Any]:
        """Создает рекомендацию для пользователя"""
        
        # Получаем информацию о компании
        company = self.company_repo.get_company_by_name(vacancy.company_name)
        
        # Рассчитываем аффинити пользователя
        user_affinity = user.get_vacancy_affinity(vacancy)
        
        # Рассчитываем preference score
        preference_score = 0.5
        if company:
            preference_score = user.soft_preferences.calculate_preference_score(vacancy, company)
        
        # Комбинированный score
        combined_score = (
            validation.final_score * 0.4 +
            user_affinity * 0.3 +
            preference_score * 0.3
        )
        
        # Формируем рекомендацию
        recommendation = {
            "vacancy": vacancy.to_public_dict(),
            "validation": {
                "final_score": validation.final_score,
                "status": validation.overall_status.value,
                "reasons": validation.decision_reasons,
                "explanation": validation.get_explanation(),
                "summary": validation.get_summary()
            },
            "scoring": {
                "user_affinity": round(user_affinity, 3),
                "preference_score": round(preference_score, 3),
                "combined_score": round(combined_score, 3)
            },
            "company_info": {
                "name": vacancy.company_name,
                "trust_tier": company.trust_tier if company else "UNKNOWN",
                "trust_score": company.trust_score if company else None,
                "risk_score": company.risk_score if company else None
            },
            "action_items": self._generate_action_items(vacancy, validation, user)
        }
        
        return recommendation
    
    def _generate_action_items(
        self, 
        vacancy: Vacancy, 
        validation: ValidationResult,
        user: UserProfile
    ) -> List[Dict[str, str]]:
        """Генерирует конкретные действия для пользователя"""
        actions = []
        
        # Основное действие - откликнуться
        actions.append({
            "type": "apply",
            "title": "Откликнуться на вакансию",
            "description": "Перейти к форме отклика",
            "url": vacancy.application_url,
            "priority": "high"
        })
        
        # Исследовать компанию
        if vacancy.company_domain:
            actions.append({
                "type": "research",
                "title": "Исследовать компанию",
                "description": "Посмотреть информацию о компании",
                "url": f"https://{vacancy.company_domain}",
                "priority": "medium"
            })
        
        # Проверить отзывы (если есть low trust signals)
        low_trust_signals = [s for s in validation.negative_signals 
                           if "trust" in s.signal_type.value.lower() or 
                              "risk" in s.signal_type.value.lower()]
        
        if low_trust_signals:
            actions.append({
                "type": "check_reviews",
                "title": "Проверить отзывы о компании",
                "description": "Изучить отзывы сотрудников на Glassdoor/Indeed",
                "priority": "medium"
            })
        
        # Подготовить вопросы для собеседования
        weak_signals = [s for s in validation.negative_signals 
                       if s.confidence > 0.6 and s.impact < -0.2]
        
        if weak_signals:
            questions = []
            for signal in weak_signals[:2]:
                if "salary" in signal.signal_type.value:
                    questions.append("Уточнить условия компенсации")
                elif "location" in signal.signal_type.value:
                    questions.append("Обсудить возможность удаленной работы")
                elif "experience" in signal.signal_type.value:
                    questions.append("Обсудить соответствие уровню")
            
            if questions:
                actions.append({
                    "type": "prepare_questions",
                    "title": "Подготовить вопросы",
                    "description": f"Вопросы для обсуждения: {', '.join(questions)}",
                    "priority": "low"
                })
        
        # Обновить профиль (если есть несоответствия)
        if validation.final_score < 0.7:
            actions.append({
                "type": "update_profile",
                "title": "Обновить профиль",
                "description": "Рассмотреть обновление предпочтений для лучших рекомендаций",
                "priority": "low"
            })
        
        return actions
    
    def process_user_feedback(
        self, 
        user_id: str, 
        vacancy_id: str, 
        liked: bool, 
        reasons: List[str]
    ) -> Dict[str, Any]:
        """
        Обрабатывает фидбек пользователя
        """
        user = self.user_repo.get_user(user_id)
        if not user:
            return {"success": False, "error": "Пользователь не найден"}
        
        # Добавляем фидбек в историю
        user.context_history.add_feedback(vacancy_id, liked, reasons)
        
        # Обновляем пользователя
        self.user_repo.update_user(user)
        
        # Логируем фидбек
        self.decision_logger.log_feedback(
            user_id=user_id,
            vacancy_id=vacancy_id,
            liked=liked,
            reasons=reasons,
            timestamp=datetime.now()
        )
        
        # Анализируем фидбек для улучшения рекомендаций
        if liked:
            # Пользователю понравилось - можно усилить похожие сигналы
            pass
        else:
            # Пользователю не понравилось - нужно понять почему
            self._analyze_negative_feedback(user, vacancy_id, reasons)
        
        return {
            "success": True,
            "message": "Фидбек сохранен",
            "user_id": user_id,
            "vacancy_id": vacancy_id,
            "feedback_count": len(user.context_history.feedback_history)
        }
    
    def _analyze_negative_feedback(
        self, 
        user: UserProfile, 
        vacancy_id: str, 
        reasons: List[str]
    ):
        """Анализирует негативный фидбек для улучшения рекомендаций"""
        # Здесь можно добавить логику анализа фидбека
        # Например, обновление весов фильтров или предпочтений пользователя
        pass
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Возвращает статистику системы"""
        stats = {
            "users": self.user_repo.get_user_count(),
            "vacancies": self.vacancy_repo.get_vacancy_count(),
            "companies": self.company_repo.get_company_count(),
            "decisions_logged": self.decision_logger.get_decision_count(),
            "active_filters": len(self.filters),
            "config": self.config
        }
        
        return stats
    
    def update_config(self, **kwargs):
        """Обновляет конфигурацию системы"""
        for key, value in kwargs.items():
            if key in self.config:
                self.config[key] = value
