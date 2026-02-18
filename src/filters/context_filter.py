"""
Уровень 2: Контекстный фильтр
Соответствие профилю пользователя
"""
from typing import Optional

from filters.base_filter import BaseFilter
from models.user import UserProfile
from models.vacancy import Vacancy, ExperienceLevel
from models.company import CompanyTrustProfile
from models.validation import FilterResult, ValidationStatus


class ContextFilter(BaseFilter):
    """Фильтр соответствия контексту пользователя"""
    
    def __init__(self):
        super().__init__("Context Matching", 2)
        self.description = "Проверка соответствия вакансии профилю пользователя"
        
        # Веса для разных аспектов соответствия
        self.weights = {
            "salary": 0.25,
            "location": 0.20,
            "experience": 0.20,
            "tech_stack": 0.25,
            "employment_type": 0.10
        }
    
    def filter(
        self, 
        vacancy: Vacancy, 
        user: UserProfile, 
        company: Optional[CompanyTrustProfile] = None
    ) -> FilterResult:
        """Проверяет соответствие вакансии контексту пользователя"""
        
        # Проверяем жесткие требования
        hard_requirements_check = self._check_hard_requirements(vacancy, user)
        if not hard_requirements_check["passed"]:
            result = self.create_result(False)
            result.status = ValidationStatus.FAILED
            result.blocked_reason = hard_requirements_check["reason"]
            
            # Добавляем сигнал о нарушении жестких требований
            self.add_signal(
                result,
                signal_type="hard_requirement_violation",
                value=hard_requirements_check["violated_requirement"],
                confidence=1.0,
                description=f"Нарушено жесткое требование: {hard_requirements_check['reason']}",
                impact=-1.0
            )
            return result
        
        # Проверяем мягкие соответствия
        match_scores = {}
        
        # 1. Соответствие зарплаты
        match_scores["salary"] = self._calculate_salary_match(vacancy, user)
        
        # 2. Соответствие локации
        match_scores["location"] = self._calculate_location_match(vacancy, user)
        
        # 3. Соответствие опыту
        match_scores["experience"] = self._calculate_experience_match(vacancy, user)
        
        # 4. Соответствие стеку технологий
        match_scores["tech_stack"] = self._calculate_tech_stack_match(vacancy, user)
        
        # 5. Соответствие типу занятости
        match_scores["employment_type"] = self._calculate_employment_type_match(vacancy, user)
        
        # Рассчитываем общий score
        total_score = 0.0
        for aspect, weight in self.weights.items():
            score = match_scores.get(aspect, 0.0)
            total_score += score * weight
        
        # Нормализуем score
        total_score = min(1.0, max(0.0, total_score))
        
        # Создаем результат
        passed = total_score >= 0.6  # Минимальный порог для прохождения
        result = self.create_result(passed)
        
        # Добавляем сигналы для каждого аспекта
        for aspect, score in match_scores.items():
            if score > 0.7:
                self.add_signal(
                    result,
                    signal_type=f"{aspect}_match",
                    value=round(score, 2),
                    confidence=0.8,
                    description=f"Хорошее соответствие по {self._get_aspect_name(aspect)}",
                    impact=score * 0.5,
                    evidence=self._get_evidence_for_aspect(aspect, vacancy, user)
                )
            elif score < 0.4:
                self.add_signal(
                    result,
                    signal_type=f"{aspect}_mismatch",
                    value=round(score, 2),
                    confidence=0.7,
                    description=f"Слабое соответствие по {self._get_aspect_name(aspect)}",
                    impact=-(0.5 - score),
                    evidence=self._get_evidence_for_aspect(aspect, vacancy, user)
                )
        
        # Если общий score низкий, добавляем общий сигнал
        if total_score < 0.6:
            self.add_signal(
                result,
                signal_type="overall_context_mismatch",
                value=round(total_score, 2),
                confidence=0.9,
                description=f"Общее соответствие низкое: {total_score:.1%}",
                impact=-0.5
            )
        
        return result
    
    def _check_hard_requirements(self, vacancy: Vacancy, user: UserProfile) -> dict:
        """Проверяет жесткие требования пользователя"""
        hard_req = user.hard_requirements
        
        # 1. Зарплата
        if vacancy.salary_range and vacancy.salary_range.median:
            if vacancy.salary_range.median < hard_req.min_salary:
                return {
                    "passed": False,
                    "violated_requirement": "salary",
                    "reason": f"Зарплата ниже минимальной ({vacancy.salary_range.median} < {hard_req.min_salary})"
                }
        
        # 2. Локация
        if hard_req.locations:
            if vacancy.location not in hard_req.locations:
                return {
                    "passed": False,
                    "violated_requirement": "location",
                    "reason": f"Локация не в списке допустимых: {vacancy.location}"
                }
        
        # 3. Удаленная работа
        if hard_req.remote_only and not vacancy.remote_possible:
            return {
                "passed": False,
                "violated_requirement": "remote",
                "reason": "Требуется удаленная работа, а вакансия не remote"
            }
        
        # 4. Стек технологий
        if hard_req.tech_stack_required:
            vacancy_tech = set(vacancy.requirements or [])
            required_tech = set(hard_req.tech_stack_required)
            missing_tech = required_tech - vacancy_tech
            
            if missing_tech:
                return {
                    "passed": False,
                    "violated_requirement": "tech_stack",
                    "reason": f"Отсутствуют обязательные технологии: {', '.join(list(missing_tech)[:3])}"
                }
        
        # 5. Черный список компаний
        if vacancy.company_name in hard_req.avoid_companies:
            return {
                "passed": False,
                "violated_requirement": "company_blacklist",
                "reason": f"Компания в черном списке: {vacancy.company_name}"
            }
        
        # 6. Тип занятости
        if vacancy.employment_type.value not in hard_req.employment_type:
            return {
                "passed": False,
                "violated_requirement": "employment_type",
                "reason": f"Тип занятости не соответствует: {vacancy.employment_type.value}"
            }
        
        return {"passed": True}
    
    def _calculate_salary_match(self, vacancy: Vacancy, user: UserProfile) -> float:
        """Рассчитывает соответствие зарплаты"""
        if not vacancy.salary_range or not vacancy.salary_range.median:
            return 0.3  # Зарплата не указана - низкий score
        
        median_salary = vacancy.salary_range.median
        min_required = user.hard_requirements.min_salary
        
        # Если зарплата выше минимальной - хороший score
        if median_salary >= min_required * 1.2:  # На 20% выше минимальной
            return 1.0
        elif median_salary >= min_required:
            return 0.8
        else:
            # Ниже минимальной, но прошла жесткую проверку (значит есть другие компенсации)
            return 0.4
    
    def _calculate_location_match(self, vacancy: Vacancy, user: UserProfile) -> float:
        """Рассчитывает соответствие локации"""
        if not user.hard_requirements.locations:
            # Пользователь не указал предпочтения по локации
            return 0.7 if vacancy.remote_possible else 0.5
        
        if vacancy.location in user.hard_requirements.locations:
            return 1.0
        
        # Проверяем частичное совпадение (например, по городу)
        vacancy_city = vacancy.location.split(',')[0].strip().lower()
        user_cities = [loc.split(',')[0].strip().lower() for loc in user.hard_requirements.locations]
        
        if vacancy_city in user_cities:
            return 0.9
        
        # Удаленная работа как компромисс
        if vacancy.remote_possible:
            return 0.8
        
        return 0.2
    
    def _calculate_experience_match(self, vacancy: Vacancy, user: UserProfile) -> float:
        """Рассчитывает соответствие уровню опыта"""
        if not vacancy.experience_level:
            return 0.5  # Уровень не указан
        
        user_level = user.experience_level
        vacancy_level = vacancy.experience_level.value
        
        # Матрица соответствия уровней
        compatibility_matrix = {
            "junior": {"junior": 1.0, "mid": 0.7, "senior": 0.3, "lead": 0.1, "principal": 0.0},
            "mid": {"junior": 0.5, "mid": 1.0, "senior": 0.8, "lead": 0.4, "principal": 0.2},
            "senior": {"junior": 0.2, "mid": 0.6, "senior": 1.0, "lead": 0.7, "principal": 0.5},
            "lead": {"junior": 0.1, "mid": 0.4, "senior": 0.8, "lead": 1.0, "principal": 0.9},
            "principal": {"junior": 0.0, "mid": 0.3, "senior": 0.6, "lead": 0.8, "principal": 1.0}
        }
        
        return compatibility_matrix.get(user_level, {}).get(vacancy_level, 0.5)
    
    def _calculate_tech_stack_match(self, vacancy: Vacancy, user: UserProfile) -> float:
        """Рассчитывает соответствие стеку технологий"""
        user_tech = set(user.primary_tech_stack + user.secondary_tech_stack)
        vacancy_tech = set(vacancy.requirements or [])
        
        if not user_tech or not vacancy_tech:
            return 0.3
        
        # Jaccard similarity
        intersection = len(user_tech.intersection(vacancy_tech))
        union = len(user_tech.union(vacancy_tech))
        
        if union == 0:
            return 0.0
        
        similarity = intersection / union
        
        # Усиливаем score если есть совпадения по основному стеку
        primary_intersection = len(set(user.primary_tech_stack).intersection(vacancy_tech))
        if primary_intersection > 0:
            similarity = min(1.0, similarity + 0.2)
        
        return similarity
    
    def _calculate_employment_type_match(self, vacancy: Vacancy, user: UserProfile) -> float:
        """Рассчитывает соответствие типу занятости"""
        vacancy_type = vacancy.employment_type.value
        user_types = user.hard_requirements.employment_type
        
        if vacancy_type in user_types:
            return 1.0
        
        # Частичное соответствие (например, full-time vs part-time)
        if "full-time" in user_types and vacancy_type == "part-time":
            return 0.6
        elif "part-time" in user_types and vacancy_type == "full-time":
            return 0.4
        
        return 0.2
    
    def _get_aspect_name(self, aspect: str) -> str:
        """Возвращает читаемое название аспекта"""
        names = {
            "salary": "зарплате",
            "location": "локации",
            "experience": "опыту",
            "tech_stack": "стеху технологий",
            "employment_type": "типу занятости"
        }
        return names.get(aspect, aspect)
    
    def _get_evidence_for_aspect(self, aspect: str, vacancy: Vacancy, user: UserProfile) -> str:
        """Возвращает доказательства для аспекта"""
        if aspect == "salary":
            if vacancy.salary_range and vacancy.salary_range.median:
                return f"Зарплата: {vacancy.salary_range.median}, минимум пользователя: {user.hard_requirements.min_salary}"
            return "Зарплата не указана"
        
        elif aspect == "location":
            return f"Локация вакансии: {vacancy.location}, предпочтения пользователя: {user.hard_requirements.locations}"
        
        elif aspect == "experience":
            return f"Уровень вакансии: {vacancy.experience_level}, уровень пользователя: {user.experience_level}"
        
        elif aspect == "tech_stack":
            user_tech = user.primary_tech_stack[:3]
            vacancy_tech = vacancy.requirements[:3] if vacancy.requirements else []
            return f"Стек пользователя: {user_tech}, требования вакансии: {vacancy_tech}"
        
        elif aspect == "employment_type":
            return f"Тип вакансии: {vacancy.employment_type}, предпочтения пользователя: {user.hard_requirements.employment_type}"
        
        return ""
