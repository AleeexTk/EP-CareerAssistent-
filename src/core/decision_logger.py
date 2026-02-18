"""
Логгирование решений системы для аудита и аналитики
"""
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from models.validation import ValidationResult, Signal
from storage.database import Database


class DecisionLogger:
    """Логгер для записи всех решений системы"""
    
    def __init__(self, db_path: str = "data/career_intelligence.db"):
        self.db = Database(db_path)
        self._ensure_tables()
    
    def _ensure_tables(self):
        """Убеждается, что таблицы существуют"""
        if not self.db.table_exists("decisions"):
            self.db.create_tables()
    
    def log_validation(self, validation_result: ValidationResult):
        """Логгирует результат валидации вакансии"""
        try:
            # Преобразуем объекты в JSON
            filter_results_json = json.dumps([
                {
                    "filter_name": r.filter_name,
                    "filter_level": r.filter_level,
                    "status": r.status.value,
                    "passed": r.passed,
                    "signals": [
                        {
                            "signal_type": s.signal_type.value,
                            "value": s.value,
                            "confidence": s.confidence,
                            "description": s.description,
                            "impact": s.impact,
                            "evidence": s.evidence
                        }
                        for s in r.signals
                    ],
                    "blocked_reason": r.blocked_reason,
                    "processing_time_ms": r.processing_time_ms
                }
                for r in validation_result.filter_results
            ]) if validation_result.filter_results else None
            
            positive_signals_json = json.dumps([
                {
                    "signal_type": s.signal_type.value,
                    "value": s.value,
                    "confidence": s.confidence,
                    "description": s.description,
                    "impact": s.impact,
                    "evidence": s.evidence
                }
                for s in validation_result.positive_signals
            ]) if validation_result.positive_signals else None
            
            negative_signals_json = json.dumps([
                {
                    "signal_type": s.signal_type.value,
                    "value": s.value,
                    "confidence": s.confidence,
                    "description": s.description,
                    "impact": s.impact,
                    "evidence": s.evidence
                }
                for s in validation_result.negative_signals
            ]) if validation_result.negative_signals else None
            
            decision_reasons_json = json.dumps(validation_result.decision_reasons) if validation_result.decision_reasons else None
            
            # Сохраняем в базу
            sql = """
            INSERT INTO decisions (
                vacancy_id, user_id, overall_status, final_score, recommended,
                filter_results, positive_signals, negative_signals, decision_reasons,
                processing_time_total_ms, system_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                validation_result.vacancy_id,
                validation_result.user_id,
                validation_result.overall_status.value,
                validation_result.final_score,
                1 if validation_result.recommended else 0,
                filter_results_json,
                positive_signals_json,
                negative_signals_json,
                decision_reasons_json,
                validation_result.processing_time_total_ms,
                validation_result.system_version
            )
            
            self.db.execute(sql, params)
            return True
            
        except Exception as e:
            print(f"Error logging validation: {e}")
            return False
    
    def log_feedback(
        self,
        user_id: str,
        vacancy_id: str,
        liked: bool,
        reasons: List[str],
        timestamp: datetime
    ):
        """Логгирует фидбек пользователя"""
        try:
            reasons_json = json.dumps(reasons) if reasons else None
            
            sql = """
            INSERT INTO feedback (
                user_id, vacancy_id, liked, reasons, created_at
            ) VALUES (?, ?, ?, ?, ?)
            """
            
            params = (
                user_id,
                vacancy_id,
                1 if liked else 0,
                reasons_json,
                timestamp.isoformat()
            )
            
            self.db.execute(sql, params)
            return True
            
        except Exception as e:
            print(f"Error logging feedback: {e}")
            return False
    
    def get_decision_count(self) -> int:
        """Возвращает количество записанных решений"""
        try:
            sql = "SELECT COUNT(*) as count FROM decisions"
            result = self.db.fetch_one(sql)
            return result['count'] if result else 0
        except:
            return 0
    
    def get_feedback_count(self) -> int:
        """Возвращает количество отзывов"""
        try:
            sql = "SELECT COUNT(*) as count FROM feedback"
            result = self.db.fetch_one(sql)
            return result['count'] if result else 0
        except:
            return 0
    
    def get_decisions_by_user(
        self, 
        user_id: str, 
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Получает решения для конкретного пользователя"""
        try:
            sql = """
            SELECT * FROM decisions 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
            """
            
            rows = self.db.fetch_all(sql, (user_id, limit, offset))
            
            decisions = []
            for row in rows:
                decision = dict(row)
                
                # Парсим JSON поля
                if decision.get('filter_results'):
                     decision['filter_results'] = json.loads(decision['filter_results'])

                if decision.get('positive_signals'):
                    decision['positive_signals'] = json.loads(decision['positive_signals'])
                
                if decision.get('negative_signals'):
                    decision['negative_signals'] = json.loads(decision['negative_signals'])
                
                if decision.get('decision_reasons'):
                    decision['decision_reasons'] = json.loads(decision['decision_reasons'])
                
                decisions.append(decision)
            
            return decisions
            
        except Exception as e:
            print(f"Error getting decisions by user: {e}")
            return []
    
    def get_decisions_by_vacancy(
        self, 
        vacancy_id: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Получает решения по конкретной вакансии"""
        try:
            sql = """
            SELECT * FROM decisions 
            WHERE vacancy_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
            """
            
            rows = self.db.fetch_all(sql, (vacancy_id, limit))
            
            decisions = []
            for row in rows:
                decision = dict(row)
                
                # Парсим JSON поля
                if decision.get('filter_results'):
                    decision['filter_results'] = json.loads(decision['filter_results'])
                
                if decision.get('positive_signals'):
                    decision['positive_signals'] = json.loads(decision['positive_signals'])
                
                if decision.get('negative_signals'):
                    decision['negative_signals'] = json.loads(decision['negative_signals'])
                
                if decision.get('decision_reasons'):
                    decision['decision_reasons'] = json.loads(decision['decision_reasons'])
                
                decisions.append(decision)
            
            return decisions
            
        except Exception as e:
            print(f"Error getting decisions by vacancy: {e}")
            return []
    
    def get_decision_stats(self) -> Dict[str, Any]:
        """Возвращает статистику решений"""
        try:
            stats = {}
            
            # Общая статистика
            sql_total = "SELECT COUNT(*) as count FROM decisions"
            result_total = self.db.fetch_one(sql_total)
            stats['total_decisions'] = result_total['count'] if result_total else 0
            
            # Статистика по статусам
            sql_status = """
            SELECT overall_status, COUNT(*) as count 
            FROM decisions 
            GROUP BY overall_status
            """
            rows_status = self.db.fetch_all(sql_status)
            stats['by_status'] = {row['overall_status']: row['count'] for row in rows_status}
            
            # Средний score
            sql_avg_score = "SELECT AVG(final_score) as avg_score FROM decisions"
            result_avg = self.db.fetch_one(sql_avg_score)
            stats['average_score'] = round(result_avg['avg_score'], 3) if result_avg and result_avg['avg_score'] else 0.0
            
            # Количество рекомендованных
            sql_recommended = "SELECT COUNT(*) as count FROM decisions WHERE recommended = 1"
            result_rec = self.db.fetch_one(sql_recommended)
            stats['recommended_count'] = result_rec['count'] if result_rec else 0
            
            # Процент рекомендованных
            if stats['total_decisions'] > 0:
                stats['recommended_percentage'] = round(
                    stats['recommended_count'] / stats['total_decisions'] * 100, 1
                )
            else:
                stats['recommended_percentage'] = 0.0
            
            # Последние решения
            sql_recent = """
            SELECT vacancy_id, user_id, overall_status, final_score, recommended, created_at 
            FROM decisions 
            ORDER BY created_at DESC 
            LIMIT 10
            """
            stats['recent_decisions'] = self.db.fetch_all(sql_recent)
            
            return stats
            
        except Exception as e:
            print(f"Error getting decision stats: {e}")
            return {}
    
    def get_feedback_stats(self) -> Dict[str, Any]:
        """Возвращает статистику фидбека"""
        try:
            stats = {}
            
            # Общая статистика
            sql_total = "SELECT COUNT(*) as count FROM feedback"
            result_total = self.db.fetch_one(sql_total)
            stats['total_feedback'] = result_total['count'] if result_total else 0
            
            # Лайки/дизлайки
            sql_likes = """
            SELECT liked, COUNT(*) as count 
            FROM feedback 
            GROUP BY liked
            """
            rows_likes = self.db.fetch_all(sql_likes)
            
            stats['likes'] = 0
            stats['dislikes'] = 0
            
            for row in rows_likes:
                if row['liked'] == 1:
                    stats['likes'] = row['count']
                else:
                    stats['dislikes'] = row['count']
            
            # Процент лайков
            if stats['total_feedback'] > 0:
                stats['like_percentage'] = round(
                    stats['likes'] / stats['total_feedback'] * 100, 1
                )
            else:
                stats['like_percentage'] = 0.0
            
            # Самые популярные причины
            sql_reasons = """
            SELECT reasons 
            FROM feedback 
            WHERE reasons IS NOT NULL AND reasons != '[]'
            LIMIT 100
            """
            rows_reasons = self.db.fetch_all(sql_reasons)
            
            reason_counts = {}
            for row in rows_reasons:
                try:
                    reasons = json.loads(row['reasons'])
                    for reason in reasons:
                        reason_counts[reason] = reason_counts.get(reason, 0) + 1
                except:
                    pass
            
            # Топ 10 причин
            top_reasons = sorted(
                reason_counts.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            stats['top_reasons'] = top_reasons
            
            return stats
            
        except Exception as e:
            print(f"Error getting feedback stats: {e}")
            return {}
    
    def cleanup_old_decisions(self, days: int = 90) -> int:
        """Удаляет старые решения, возвращает количество удаленных"""
        try:
            sql = """
            DELETE FROM decisions 
            WHERE created_at < datetime('now', ?)
            """
            result = self.db.execute(sql, (f'-{days} days',))
            return result.rowcount
        except Exception as e:
            print(f"Error cleaning up old decisions: {e}")
            return 0
    
    def export_decisions(
        self, 
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        format: str = 'json'
    ) -> str:
        """Экспортирует решения в указанном формате"""
        try:
            # Строим запрос с фильтрацией по дате
            query_parts = ["SELECT * FROM decisions"]
            params = []
            
            if start_date:
                query_parts.append("created_at >= ?")
                params.append(start_date.isoformat())
            
            if end_date:
                query_parts.append("created_at <= ?")
                params.append(end_date.isoformat())
            
            if len(query_parts) > 1:
                query = " WHERE " + " AND ".join(query_parts[1:])
            else:
                query = ""
            
            query += " ORDER BY created_at DESC"
            
            rows = self.db.fetch_all(query, tuple(params))
            
            # Преобразуем в нужный формат
            if format.lower() == 'json':
                import json
                decisions = []
                for row in rows:
                    decision = dict(row)
                    
                    # Парсим JSON поля
                    for field in ['filter_results', 'positive_signals', 'negative_signals', 'decision_reasons']:
                        if decision.get(field):
                            decision[field] = json.loads(decision[field])
                    
                    decisions.append(decision)
                
                return json.dumps({
                    "metadata": {
                        "export_date": datetime.now().isoformat(),
                        "count": len(decisions),
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None
                    },
                    "decisions": decisions
                }, indent=2, ensure_ascii=False)
            
            elif format.lower() == 'csv':
                import csv
                import io
                
                output = io.StringIO()
                writer = csv.writer(output)
                
                # Заголовки
                if rows:
                    writer.writerow(rows[0].keys())
                
                # Данные
                for row in rows:
                    writer.writerow(row.values())
                
                return output.getvalue()
            
            else:
                raise ValueError(f"Unsupported format: {format}")
            
        except Exception as e:
            print(f"Error exporting decisions: {e}")
            return ""
