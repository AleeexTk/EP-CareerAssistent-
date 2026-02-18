"""
Уровень 4: Качественный фильтр
Проверка качества вакансии
"""
from typing import Optional
from datetime import datetime
import re

from filters.base_filter import BaseFilter
from models.user import UserProfile
from models.vacancy import Vacancy
from models.company import CompanyTrustProfile
from models.validation import FilterResult, ValidationStatus


class QualityFilter(BaseFilter):
    """Фильтр качества вакансии"""
    
    def __init__(self):
        super().__init__("Quality Assessment", 4)
        self.description = "Оценка качества вакансии и вероятности скама"
        
        # Веса для разных аспектов качества
        self.quality_weights = {
            "freshness": 0.25,
            "completeness": 0.30,
            "clarity": 0.25,
            "scam_probability": 0.20
        }
    
    def filter(
        self, 
        vacancy: Vacancy, 
        user: UserProfile, 
        company: Optional[CompanyTrustProfile] = None
    ) -> FilterResult:
        """Оценивает качество вакансии"""
        
        # Проверяем вероятность скама
        if vacancy.scam_probability > 0.7:
            result = self.create_result(False)
            result.status = ValidationStatus.BLOCKED
            result.blocked_reason = "Высокая вероятность скама"
            
            self.add_signal(
                result,
                signal_type="scam_high_probability",
                value=vacancy.scam_probability,
                confidence=0.8,
                description=f"Высокая вероятность скама: {vacancy.scam_probability:.0%}",
                impact=-1.0,
                evidence=vacancy.tags  # Теги могут содержать причины
            )
            return result
        
        # Рассчитываем аспекты качества
        quality_scores = {}
        
        # 1. Свежесть вакансии
        quality_scores["freshness"] = self._calculate_freshness_score(vacancy)
        
        # 2. Полнота информации
        quality_scores["completeness"] = self._calculate_completeness_score(vacancy)
        
        # 3. Ясность требований
        quality_scores["clarity"] = self._calculate_clarity_score(vacancy)
        
        # 4. Вероятность скама (инвертируем, так чем меньше scam, тем лучше)
        quality_scores["scam_probability"] = 1.0 - vacancy.scam_probability
        
        # Рассчитываем общий quality score
        total_score = 0.0
        for aspect, weight in self.quality_weights.items():
            score = quality_scores.get(aspect, 0.0)
            total_score += score * weight
        
        # Проверяем, просрочена ли вакансия
        if vacancy.is_expired:
            total_score *= 0.3  # Сильно снижаем score для просроченных
        
        # Проверяем порог
        passed = total_score >= 0.5
        result = self.create_result(passed)
        
        if not passed:
            result.blocked_reason = f"Качество вакансии слишком низкое: {total_score:.2f}"
        
        # Добавляем сигналы
        self._add_quality_signals(result, vacancy, quality_scores, total_score)
        
        return result
    
    def _calculate_freshness_score(self, vacancy: Vacancy) -> float:
        """Рассчитывает score свежести вакансии"""
        if not vacancy.posted_at:
            return 0.3
        
        days_since_posted = vacancy.days_since_posted
        
        if days_since_posted < 7:  # Менее недели
            return 1.0
        elif days_since_posted < 14:  # 1-2 недели
            return 0.8
        elif days_since_posted < 30:  # 2-4 недели
            return 0.6
        elif days_since_posted < 60:  # 1-2 месяца
            return 0.4
        else:  # Более 2 месяцев
            return 0.2
    
    def _calculate_completeness_score(self, vacancy: Vacancy) -> float:
        """Рассчитывает score полноты информации"""
        completeness_factors = []
        
        # Основная информация
        if vacancy.title and len(vacancy.title.strip()) > 5:
            completeness_factors.append(0.1)
        
        if vacancy.description and len(vacancy.description.strip()) > 200:
            completeness_factors.append(0.2)
        
        # Контактная информация
        if vacancy.application_url and vacancy.application_url.startswith('http'):
            completeness_factors.append(0.15)
        
        # Зарплата
        if vacancy.salary_range and vacancy.salary_range.median:
            completeness_factors.append(0.15)
        
        # Требования
        if vacancy.requirements and len(vacancy.requirements) >= 3:
            completeness_factors.append(0.15)
        
        # Ответственности
        if vacancy.responsibilities and len(vacancy.responsibilities) >= 3:
            completeness_factors.append(0.15)
        
        # Бенефиты
        if vacancy.benefits and len(vacancy.benefits) >= 2:
            completeness_factors.append(0.1)
        
        return sum(completeness_factors)
    
    def _calculate_clarity_score(self, vacancy: Vacancy) -> float:
        """Рассчитывает score ясности требований"""
        clarity_factors = []
        
        # Проверяем требования на конкретность
        if vacancy.requirements:
            vague_keywords = ['опыт', 'знание', 'умение', 'понимание']
            specific_keywords = ['Python', 'Django', 'PostgreSQL', 'AWS', 'Docker']
            
            # Приводим к нижнему регистру для поиска для vague
            vague_count = sum(1 for req in vacancy.requirements 
                            if any(keyword in req.lower() for keyword in vague_keywords))
            
            # Для специфичных просто ищем вхождение
            specific_count = sum(1 for req in vacancy.requirements 
                               if any(keyword in req for keyword in specific_keywords))
            
            total_reqs = len(vacancy.requirements)
            if total_reqs > 0:
                vagueness_ratio = vague_count / total_reqs
                specificity_ratio = specific_count / total_reqs
                
                # Штраф за размытость, бонус за конкретность
                clarity = 0.5 + (specificity_ratio * 0.3) - (vagueness_ratio * 0.2)
                clarity_factors.append(max(0.0, min(1.0, clarity)))
        
        # Проверяем ясность описания
        if vacancy.description:
            # Длина предложений (слишком длинные предложения могут быть неясными)
            sentences = vacancy.description.split('.')
            avg_sentence_length = sum(len(s.split()) for s in sentences if s.strip()) / max(len(sentences), 1)
            
            if avg_sentence_length < 25:  # Оптимальная длина предложения
                clarity_factors.append(0.3)
            elif avg_sentence_length < 40:
                clarity_factors.append(0.2)
            else:
                clarity_factors.append(0.1)
        
        # Проверяем структурированность
        structure_markers = ['Требования:', 'Обязанности:', 'Условия:', 'Бонусы:', 'Зарплата:']
        markers_found = sum(1 for marker in structure_markers if marker in vacancy.description)
        
        clarity_factors.append(min(0.3, markers_found * 0.1))
        
        return sum(clarity_factors) if clarity_factors else 0.3
    
    def _add_quality_signals(
        self, 
        result: FilterResult,
        vacancy: Vacancy,
        quality_scores: dict,
        total_score: float
    ):
        """Добавляет сигналы о качестве"""
        
        # Общий quality score
        quality_impact = (total_score - 0.5) * 0.5  # Нормализуем
        
        self.add_signal(
            result,
            signal_type="quality_score",
            value=round(total_score, 2),
            confidence=0.8,
            description=f"Общее качество вакансии: {total_score:.1%}",
            impact=quality_impact
        )
        
        # Свежесть
        freshness = quality_scores.get("freshness", 0.0)
        if freshness > 0.8:
            self.add_signal(
                result,
                signal_type="freshness",
                value=freshness,
                confidence=0.9,
                description=f"Свежая вакансия ({vacancy.days_since_posted} дней назад)",
                impact=0.15,
                evidence=f"Опубликована: {vacancy.posted_at.date()}"
            )
        elif freshness < 0.4:
            self.add_signal(
                result,
                signal_type="freshness",
                value=freshness,
                confidence=0.85,
                description=f"Старая вакансия ({vacancy.days_since_posted} дней назад)",
                impact=-0.15,
                evidence=f"Опубликована: {vacancy.posted_at.date()}"
            )
        
        # Полнота
        completeness = quality_scores.get("completeness", 0.0)
        if completeness > 0.8:
            self.add_signal(
                result,
                signal_type="completeness",
                value=completeness,
                confidence=0.85,
                description="Полная информация о вакансии",
                impact=0.15
            )
        elif completeness < 0.4:
            self.add_signal(
                result,
                signal_type="completeness",
                value=completeness,
                confidence=0.8,
                description="Неполная информация о вакансии",
                impact=-0.15
            )
        
        # Ясность
        clarity = quality_scores.get("clarity", 0.0)
        if clarity > 0.7:
            self.add_signal(
                result,
                signal_type="clarity",
                value=clarity,
                confidence=0.8,
                description="Четкие и конкретные требования",
                impact=0.1
            )
        elif clarity < 0.3:
            self.add_signal(
                result,
                signal_type="clarity",
                value=clarity,
                confidence=0.75,
                description="Размытые и неконкретные требования",
                impact=-0.1
            )
        
        # Вероятность скама
        scam_prob = vacancy.scam_probability
        if scam_prob > 0.3:
            self.add_signal(
                result,
                signal_type="scam_risk",
                value=scam_prob,
                confidence=0.7,
                description=f"Повышенная вероятность скама: {scam_prob:.0%}",
                impact=-0.3,
                evidence=f"Теги: {vacancy.tags[:3] if vacancy.tags else 'нет'}"
            )
        
        # Просроченность
        if vacancy.is_expired:
            self.add_signal(
                result,
                signal_type="expired",
                value=True,
                confidence=1.0,
                description="Вакансия просрочена",
                impact=-0.4,
                evidence=f"Опубликована: {vacancy.posted_at.date()}, просрочена"
            )
