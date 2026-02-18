"""
Уровень 1: TRINITY валидация
Формальная проверка структуры и безопасности
"""
from typing import Optional
import re

from filters.base_filter import BaseFilter
from models.user import UserProfile
from models.vacancy import Vacancy
from models.company import CompanyTrustProfile
from models.validation import FilterResult, ValidationStatus


class TrinityFilter(BaseFilter):
    """Фильтр формальной валидации TRINITY"""
    
    def __init__(self):
        super().__init__("TRINITY Validation", 1)
        self.description = "Формальная проверка структуры и безопасности вакансии"
        
        # Паттерны для обнаружения потенциальных угроз
        self.threat_patterns = {
            "injection": re.compile(r'[;\{\}\[\]\(\)\"\']\s*[\{\[\("]', re.IGNORECASE),
            "sql_injection": re.compile(r'\b(?:DROP|DELETE|INSERT|UPDATE|SELECT|ALTER|CREATE)\b.*\b(?:TABLE|DATABASE|USER)\b', re.IGNORECASE),
            "xss": re.compile(r'<\s*script\b|javascript:|on\w+\s*=', re.IGNORECASE),
            "phishing": re.compile(r'\b(?:пароль|логин|аккаунт|карта|перевод)\s+(?:отправь|пришли|укажи)\b', re.IGNORECASE),
            "crypto_scam": re.compile(r'\b(?:крипто|биткоин|блокчейн)\s+(?:инвестиц|вложен|заработок)\b', re.IGNORECASE),
        }
        
        # Паттерны для проверки качества
        self.quality_patterns = {
            "salary_format": re.compile(r'\$\d+[Kk]?\s*[-–]\s*\$\d+[Kk]?|\d+\s*[-–]\s*\d+\s*(?:тыс|k|€|£)', re.IGNORECASE),
            "email_format": re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
            "phone_format": re.compile(r'\+?[0-9\s\-\(\)]{7,}'),
        }
    
    def filter(
        self, 
        vacancy: Vacancy, 
        user: UserProfile, 
        company: Optional[CompanyTrustProfile] = None
    ) -> FilterResult:
        """Выполняет формальную валидацию вакансии"""
        
        # Базовые проверки
        checks = []
        
        # 1. Проверка структуры
        checks.append(self._check_structure(vacancy))
        
        # 2. Проверка безопасности
        checks.append(self._check_security(vacancy))
        
        # 3. Проверка качества данных
        checks.append(self._check_data_quality(vacancy))
        
        # 4. Проверка URL
        checks.append(self._check_urls(vacancy))
        
        # Анализ результатов
        passed_checks = sum(1 for check in checks if check["passed"])
        total_checks = len(checks)
        
        # Создаем результат
        result = self.create_result(passed_checks == total_checks)
        
        # Добавляем сигналы из проверок
        for check in checks:
            if check.get("signal"):
                self.add_signal(
                    result,
                    signal_type=check["signal"]["type"],
                    value=check["signal"]["value"],
                    confidence=check["signal"].get("confidence", 0.8),
                    description=check["signal"]["description"],
                    impact=check["signal"]["impact"],
                    evidence=check["signal"].get("evidence")
                )
        
        # Если есть критичные проблемы - блокируем
        critical_issues = [c for c in checks if not c["passed"] and c.get("critical", False)]
        if critical_issues:
            result.status = ValidationStatus.BLOCKED
            result.passed = False
            result.blocked_reason = critical_issues[0].get("reason", "Критическая ошибка валидации")
        
        return result
    
    def _check_structure(self, vacancy: Vacancy) -> dict:
        """Проверка структуры вакансии"""
        issues = []
        
        # Проверка обязательных полей
        required_fields = [
            ("title", vacancy.title, "Заголовок вакансии"),
            ("description", vacancy.description, "Описание вакансии"),
            ("application_url", vacancy.application_url, "Ссылка для отклика"),
            ("company_name", vacancy.company_name, "Название компании"),
        ]
        
        for field_name, field_value, field_desc in required_fields:
            if not field_value or (isinstance(field_value, str) and not field_value.strip()):
                issues.append(f"Отсутствует {field_desc}")
        
        # Проверка длины описания
        if vacancy.description and len(vacancy.description.strip()) < 100:
            issues.append("Слишком короткое описание (менее 100 символов)")
        
        # Проверка требований
        if not vacancy.requirements:
            issues.append("Не указаны требования")
        elif len(vacancy.requirements) < 2:
            issues.append("Слишком мало требований")
        
        passed = len(issues) == 0
        
        return {
            "name": "Структурная проверка",
            "passed": passed,
            "issues": issues,
            "critical": not passed,  # Структурные проблемы критичны
            "signal": {
                "type": "structure_validation",
                "value": len(issues),
                "description": "Структурная проверка" + (": " + "; ".join(issues) if issues else " пройдена"),
                "impact": -0.1 * len(issues) if issues else 0.1,
                "confidence": 0.9
            } if not passed or issues else None
        }
    
    def _check_security(self, vacancy: Vacancy) -> dict:
        """Проверка безопасности"""
        threats_found = []
        
        # Проверяем все текстовые поля на угрозы
        text_fields = [
            ("title", vacancy.title),
            ("description", vacancy.description),
            ("application_url", vacancy.application_url),
        ]
        
        if vacancy.raw_data and isinstance(vacancy.raw_data, dict):
            # Добавляем raw данные для проверки
            text_fields.append(("raw_data", str(vacancy.raw_data)))
        
        for field_name, field_value in text_fields:
            if not field_value:
                continue
                
            text = str(field_value).lower()
            
            for threat_type, pattern in self.threat_patterns.items():
                if pattern.search(text):
                    threats_found.append({
                        "type": threat_type,
                        "field": field_name,
                        "match": pattern.search(text).group()[:50]
                    })
        
        passed = len(threats_found) == 0
        
        return {
            "name": "Проверка безопасности",
            "passed": passed,
            "threats": threats_found,
            "critical": not passed,  # Угрозы безопасности критичны
            "reason": f"Обнаружены угрозы: {', '.join(t['type'] for t in threats_found[:3])}" if threats_found else None,
            "signal": {
                "type": "security_check",
                "value": len(threats_found),
                "description": f"Проверка безопасности: {len(threats_found)} угроз" if threats_found else "Безопасность подтверждена",
                "impact": -0.5 * len(threats_found) if threats_found else 0.2,
                "confidence": 0.95,
                "evidence": "; ".join(f"{t['type']} в {t['field']}" for t in threats_found[:2]) if threats_found else None
            } if not passed or threats_found else None
        }
    
    def _check_data_quality(self, vacancy: Vacancy) -> dict:
        """Проверка качества данных"""
        quality_issues = []
        
        # Проверка формата зарплаты
        if vacancy.salary_range:
            if vacancy.salary_range.min and vacancy.salary_range.max:
                if vacancy.salary_range.min > vacancy.salary_range.max:
                    quality_issues.append("Некорректный диапазон зарплаты (min > max)")
        
        # Проверка дат
        if vacancy.posted_at:
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc)
            if vacancy.posted_at > now:
                quality_issues.append("Дата публикации в будущем")
        
        # Проверка email/phone в описании (может быть признаком скама)
        description = vacancy.description.lower()
        if self.quality_patterns["email_format"].search(description):
            quality_issues.append("Email в описании (возможный scam)")
        
        if self.quality_patterns["phone_format"].search(description):
            quality_issues.append("Телефон в описании (возможный scam)")
        
        passed = len(quality_issues) == 0
        
        return {
            "name": "Проверка качества данных",
            "passed": passed,
            "issues": quality_issues,
            "critical": False,  # Проблемы качества не критичны, но важны
            "signal": {
                "type": "data_quality",
                "value": len(quality_issues),
                "description": f"Качество данных: {len(quality_issues)} проблем" if quality_issues else "Данные в порядке",
                "impact": -0.05 * len(quality_issues) if quality_issues else 0.05,
                "confidence": 0.8
            } if not passed or quality_issues else None
        }
    
    def _check_urls(self, vacancy: Vacancy) -> dict:
        """Проверка URL"""
        url_issues = []
        
        # Проверка application_url
        if vacancy.application_url:
            if not vacancy.application_url.startswith(('http://', 'https://')):
                url_issues.append("Некорректный URL для отклика")
            
            # Проверка подозрительных доменов
            suspicious_domains = [
                'bit.ly', 'tinyurl.com', 'short.url', 'cutt.ly',
                'telegram.me', 't.me', 'chat.whatsapp.com'
            ]
            
            import urllib.parse
            try:
                domain = urllib.parse.urlparse(vacancy.application_url).netloc.lower()
                for suspicious in suspicious_domains:
                    if suspicious in domain:
                        url_issues.append(f"Подозрительный домен: {domain}")
                        break
            except:
                url_issues.append("Невозможно разобрать URL")
        
        passed = len(url_issues) == 0
        
        return {
            "name": "Проверка URL",
            "passed": passed,
            "issues": url_issues,
            "critical": any("подозрительный" in issue.lower() for issue in url_issues),
            "signal": {
                "type": "url_validation",
                "value": len(url_issues),
                "description": f"Проверка URL: {len(url_issues)} проблем" if url_issues else "URL в порядке",
                "impact": -0.3 if any("подозрительный" in issue.lower() for issue in url_issues) else -0.1 * len(url_issues) if url_issues else 0.05,
                "confidence": 0.85
            } if not passed or url_issues else None
        }
