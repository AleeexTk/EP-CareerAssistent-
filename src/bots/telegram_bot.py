"""
Telegram бот для Career Intelligence Assistant
"""
import logging
import json
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    filters
)

from core.engine import CareerIntelligenceEngine
from models.user import UserProfile, HardRequirements, SoftPreferences, CareerGoal, RiskTolerance, CompanySize
from storage.user_repository import UserRepository


# Состояния диалога
class ConversationState(Enum):
    START = 0
    SETTING_EXPERIENCE = 1
    SETTING_TECH_STACK = 2
    SETTING_SALARY = 3
    SETTING_LOCATION = 4
    SETTING_PREFERENCES = 5
    MAIN_MENU = 6
    GETTING_RECOMMENDATIONS = 7
    PROVIDING_FEEDBACK = 8


@dataclass
class BotConfig:
    """Конфигурация бота"""
    token: str
    admin_ids: list
    log_channel_id: Optional[str] = None
    support_username: Optional[str] = None


class CareerTelegramBot:
    """Telegram бот для карьерного ассистента"""
    
    def __init__(
        self, 
        config: BotConfig, 
        engine: CareerIntelligenceEngine,
        user_repository: UserRepository
    ):
        self.config = config
        self.engine = engine
        self.user_repo = user_repository
        
        # Создаем приложение
        self.application = Application.builder().token(config.token).build()
        
        # Настраиваем логирование
        logging.basicConfig(
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            level=logging.INFO
        )
        self.logger = logging.getLogger(__name__)
        
        # Регистрируем обработчики
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Настраивает обработчики команд"""
        
        # Обработчик команды /start
        start_handler = CommandHandler('start', self.start_command)
        
        # Обработчик команды /profile
        profile_handler = CommandHandler('profile', self.profile_command)
        
        # Обработчик команды /recommend
        recommend_handler = CommandHandler('recommend', self.recommend_command)
        
        # Обработчик команды /stats
        stats_handler = CommandHandler('stats', self.stats_command)
        
        # Обработчик команды /help
        help_handler = CommandHandler('help', self.help_command)
        
        # Обработчик кнопок
        button_handler = CallbackQueryHandler(self.button_callback)
        
        # Обработчик текстовых сообщений
        text_handler = MessageHandler(filters.TEXT & ~filters.COMMAND, self.text_message)
        
        # Регистрируем все обработчики
        self.application.add_handler(start_handler)
        self.application.add_handler(profile_handler)
        self.application.add_handler(recommend_handler)
        self.application.add_handler(stats_handler)
        self.application.add_handler(help_handler)
        self.application.add_handler(button_handler)
        self.application.add_handler(text_handler)
    
        self.application.add_handler(button_handler)
        self.application.add_handler(text_handler)
    
    def run(self):
        """Запускает бота"""
        self.application.run_polling()
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает команду /start"""
        user_id = str(update.effective_user.id)
        username = update.effective_user.username or update.effective_user.first_name
        
        self.logger.info(f"User {user_id} ({username}) started the bot")
        
        # Проверяем, есть ли пользователь в системе
        user = self.user_repo.get_user(user_id)
        
        if user:
            # Пользователь уже есть - приветствуем
            await update.message.reply_text(
                f"👋 С возвращением, {username}!\n"
                f"Ваш профиль уже настроен.\n\n"
                f"Используйте команды:\n"
                f"/profile - просмотр и редактирование профиля\n"
                f"/recommend - получить рекомендации\n"
                f"/help - помощь\n"
            )
            
            # Показываем кнопки
            keyboard = [
                [
                    InlineKeyboardButton("📋 Профиль", callback_data="profile"),
                    InlineKeyboardButton("🎯 Рекомендации", callback_data="recommend")
                ],
                [
                    InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
                    InlineKeyboardButton("📊 Статистика", callback_data="stats")
                ]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "Что вы хотите сделать?",
                reply_markup=reply_markup
            )
        else:
            # Новый пользователь - начинаем onboarding
            await update.message.reply_text(
                f"👋 Привет, {username}!\n\n"
                f"Я — ваш персональный карьерный ассистент.\n"
                f"Я помогу найти подходящие вакансии, "
                f"оценить компании и принять взвешенное решение.\n\n"
                f"📋 Сначала нужно создать ваш профиль.\n"
                f"Это займет 2-3 минуты.\n\n"
                f"Начнем?",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Начать настройку", callback_data="start_onboarding")]
                ])
            )
    
    async def profile_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает команду /profile"""
        user_id = str(update.effective_user.id)
        user = self.user_repo.get_user(user_id)
        
        if not user:
            await update.message.reply_text(
                "У вас еще нет профиля. Используйте /start для создания."
            )
            return
        
        # Формируем информацию о профиле
        profile_text = self._format_profile(user)
        
        keyboard = [
            [
                InlineKeyboardButton("✏️ Редактировать", callback_data="edit_profile"),
                InlineKeyboardButton("🎯 Рекомендации", callback_data="recommend")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            profile_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def recommend_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает команду /recommend"""
        user_id = str(update.effective_user.id)
        user = self.user_repo.get_user(user_id)
        
        if not user:
            await update.message.reply_text(
                "У вас еще нет профиля. Используйте /start для создания."
            )
            return
        
        # Показываем сообщение о начале поиска
        processing_msg = await update.message.reply_text(
            "🔍 Ищу подходящие вакансии...\n"
            "Это займет несколько секунд."
        )
        
        try:
            # Получаем рекомендации
            recommendations, metadata = self.engine.get_recommendations(user_id)
            
            if not recommendations:
                await processing_msg.edit_text(
                    "😔 К сожалению, сейчас нет подходящих вакансий.\n\n"
                    "Попробуйте:\n"
                    "• Обновить критерии в профиле (/profile)\n"
                    "• Подождать новых вакансий\n"
                    "• Расширить поисковые критерии"
                )
                return
            
            # Отправляем первую рекомендацию
            first_rec = recommendations[0]
            await self._send_recommendation(update, processing_msg, first_rec, 1, len(recommendations))
            
            # Сохраняем остальные рекомендации в контексте
            context.user_data['recommendations'] = recommendations
            context.user_data['current_index'] = 0
            
        except Exception as e:
            self.logger.error(f"Error getting recommendations: {e}")
            await processing_msg.edit_text(
                "⚠️ Произошла ошибка при поиске вакансий.\n"
                "Попробуйте позже или обратитесь в поддержку."
            )
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает команду /stats"""
        user_id = str(update.effective_user.id)
        
        # Получаем статистику системы
        stats = self.engine.get_system_stats()
        
        # Получаем статистику пользователя
        user = self.user_repo.get_user(user_id)
        user_stats = {}
        
        if user:
            user_stats = {
                "Профиль создан": user.created_at.strftime("%d.%m.%Y"),
                "Просмотрено вакансий": len(user.context_history.viewed_vacancies),
                "Откликнулись на": len(user.context_history.applied_vacancies),
                "Дано оценок": len(user.context_history.feedback_history)
            }
        
        # Формируем сообщение
        stats_text = "📊 *Статистика системы*\n\n"
        
        stats_text += "*Общая статистика:*\n"
        stats_text += f"• Пользователей: {stats['users']}\n"
        stats_text += f"• Вакансий в базе: {stats['vacancies']}\n"
        stats_text += f"• Компаний: {stats['companies']}\n"
        stats_text += f"• Принято решений: {stats['decisions_logged']}\n\n"
        
        if user_stats:
            stats_text += "*Ваша статистика:*\n"
            for key, value in user_stats.items():
                stats_text += f"• {key}: {value}\n"
        
        await update.message.reply_text(
            stats_text,
            parse_mode='Markdown'
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает команду /help"""
        help_text = """
        🤖 *Career Intelligence Assistant*\n
        *Доступные команды:*\n
        /start - Начать работу с ботом
        /profile - Просмотреть и редактировать профиль
        /recommend - Получить рекомендации вакансий
        /stats - Показать статистику
        /help - Показать это сообщение\n
        *Как это работает:*\n
        1. Создайте профиль с вашими требованиями
        2. Получайте персонализированные рекомендации
        3. Оценивайте рекомендации для улучшения точности
        4. Принимайте взвешенные карьерные решения\n
        *Принципы системы:*\n
        ✅ Filter, not generator - мы отбираем, а не создаем
        ✅ Truth > engagement - лучше молчать, чем врать
        ✅ Explainability - каждое решение можно объяснить
        """
        
        await update.message.reply_text(
            help_text,
            parse_mode='Markdown'
        )
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает нажатия на кнопки"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        user_id = str(update.effective_user.id)
        
        if data == "start_onboarding":
            await self._start_onboarding(query)
        
        elif data == "profile":
            await self.profile_command_from_callback(query)
        
        elif data == "recommend":
            await self.recommend_command_from_callback(query)
        
        elif data == "edit_profile":
            await self._edit_profile(query)
        
        elif data.startswith("rec_"):
            await self._handle_recommendation_action(query, data)
        
        elif data == "next_recommendation":
            await self._show_next_recommendation(query, context)
        
        elif data == "like_recommendation":
            await self._handle_feedback(query, context, liked=True)
        
        elif data == "dislike_recommendation":
            await self._handle_feedback(query, context, liked=False)
        
        elif data == "help":
            await self.help_command_from_callback(query)
        
        elif data == "stats":
            await self.stats_command_from_callback(query)

        # Обработка выбора уровня опыта
        elif data.startswith("set_level_"):
            level = data.replace("set_level_", "")
            context.user_data['experience_level'] = level
            
            await query.edit_message_text(
                f"✅ Выбран уровень: {level.capitalize()}\n\n"
                f"💻 *Следующий шаг: Стек технологий*\n\n"
                f"Введите ваш основной стек технологий через запятую:\n"
                f"Пример: Python, Django, PostgreSQL, Docker",
                parse_mode='Markdown'
            )
            context.user_data['waiting_for_input'] = "tech_stack"

    async def text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает текстовые сообщения"""
        text = update.message.text
        user_id = str(update.effective_user.id)
        
        # Проверяем, есть ли ожидание ввода
        if 'waiting_for_input' in context.user_data:
            input_type = context.user_data['waiting_for_input']
            
            if input_type == "tech_stack":
                await self._process_tech_stack_input(update, context, text)
            elif input_type == "salary":
                await self._process_salary_input(update, context, text)
            elif input_type == "location":
                await self._process_location_input(update, context, text)
            
            # Очищаем состояние ожидания
            del context.user_data['waiting_for_input']
        else:
            # Обычное сообщение
            await update.message.reply_text(
                "Используйте команды для работы с ботом.\n"
                "Нажмите /help для списка команд."
            )
    
    def _format_profile(self, user: UserProfile) -> str:
        """Форматирует профиль пользователя для отображения"""
        profile_text = f"👤 *Профиль пользователя*\n\n"
        
        profile_text += f"*Уровень:* {user.experience_level}\n"
        
        if user.primary_tech_stack:
            profile_text += f"*Основной стек:* {', '.join(user.primary_tech_stack[:5])}\n"
        
        if user.secondary_tech_stack:
            profile_text += f"*Дополнительный стек:* {', '.join(user.secondary_tech_stack[:3])}\n\n"
        
        profile_text += "*Жесткие требования:*\n"
        profile_text += f"• Мин. зарплата: ${user.hard_requirements.min_salary}\n"
        
        if user.hard_requirements.locations:
            profile_text += f"• Локации: {', '.join(user.hard_requirements.locations[:3])}\n"
        
        if user.hard_requirements.remote_only:
            profile_text += "• Только удаленная работа\n"
        
        if user.hard_requirements.tech_stack_required:
            profile_text += f"• Обязательные технологии: {', '.join(user.hard_requirements.tech_stack_required[:3])}\n"
        
        profile_text += f"• Тип занятости: {', '.join(user.hard_requirements.employment_type)}\n\n"
        
        profile_text += "*Предпочтения:*\n"
        if user.soft_preferences.career_goals:
            goals = [g.value for g in user.soft_preferences.career_goals]
            profile_text += f"• Цели: {', '.join(goals)}\n"
        
        profile_text += f"• Толерантность к риску: {user.soft_preferences.risk_tolerance.value:.1f}\n"
        
        if user.soft_preferences.company_size_preference:
            sizes = [s.value for s in user.soft_preferences.company_size_preference]
            profile_text += f"• Размер компании: {', '.join(sizes)}\n"
        
        profile_text += f"\n*Статистика:*\n"
        profile_text += f"• Просмотрено: {len(user.context_history.viewed_vacancies)}\n"
        profile_text += f"• Откликов: {len(user.context_history.applied_vacancies)}\n"
        profile_text += f"• Оценок: {len(user.context_history.feedback_history)}\n"
        
        return profile_text
    
    async def _send_recommendation(
        self, 
        update: Update, 
        processing_msg: Any,
        recommendation: Dict[str, Any],
        current: int,
        total: int
    ):
        """Отправляет рекомендацию пользователю"""
        vacancy = recommendation['vacancy']
        validation = recommendation['validation']
        company = recommendation['company_info']
        
        # Формируем сообщение
        message_text = f"🎯 *Рекомендация {current} из {total}*\n\n"
        
        message_text += f"*{vacancy['title']}*\n"
        message_text += f"🏢 {vacancy['company_name']}\n"
        message_text += f"📍 {vacancy['location']}\n"
        
        if vacancy.get('salary_range') and vacancy['salary_range'].get('median'):
            salary = vacancy['salary_range']['median']
            currency = vacancy['salary_range'].get('currency', 'USD')
            message_text += f"💰 {salary} {currency}/мес\n"
        
        message_text += f"📅 Опубликована: {vacancy['days_since_posted']} дней назад\n\n"
        
        # Объяснение решения
        message_text += "*🤔 Почему рекомендована:*\n"
        for reason in validation['reasons'][:3]:
            message_text += f"• {reason}\n"
        
        # Информация о компании
        message_text += f"\n*🏢 О компании:*\n"
        message_text += f"Уровень доверия: {company['trust_tier'].replace('_', ' ')}\n"
        
        if company['trust_score']:
            message_text += f"Trust score: {company['trust_score']:.1%}\n"
        
        if company['risk_score']:
            message_text += f"Risk score: {company['risk_score']:.1%}\n"
        
        # Действия
        message_text += f"\n*🎯 Что делать дальше:*\n"
        for action in recommendation['action_items'][:2]:
            message_text += f"• {action['title']}\n"
        
        # Кнопки
        keyboard = []
        
        # Основные действия
        action_buttons = []
        for action in recommendation['action_items']:
            if action['type'] == 'apply' and action.get('url'):
                action_buttons.append(
                    InlineKeyboardButton("📝 Откликнуться", url=action['url'])
                )
                break
        
        if action_buttons:
            keyboard.append(action_buttons)
        
        # Кнопки навигации и фидбека
        nav_buttons = []
        
        if current < total:
            nav_buttons.append(
                InlineKeyboardButton("➡️ Следующая", callback_data="next_recommendation")
            )
        
        nav_buttons.append(
            InlineKeyboardButton("👍 Нравится", callback_data="like_recommendation")
        )
        nav_buttons.append(
            InlineKeyboardButton("👎 Не нравится", callback_data="dislike_recommendation")
        )
        
        keyboard.append(nav_buttons)
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Отправляем или редактируем сообщение
        if hasattr(processing_msg, 'edit_text'):
            await processing_msg.edit_text(
                message_text,
                reply_markup=reply_markup,
                parse_mode='Markdown',
                disable_web_page_preview=True
            )
        else:
            await update.message.reply_text(
                message_text,
                reply_markup=reply_markup,
                parse_mode='Markdown',
                disable_web_page_preview=True
            )
    
    async def _start_onboarding(self, query):
        """Начинает процесс onboarding"""
        await query.edit_message_text(
            "🎯 *Настройка профиля*\n\n"
            "Для персонализированных рекомендаций нужно понять:\n"
            "1. Ваш уровень и стек технологий\n"
            "2. Зарплатные ожидания\n"
            "3. Предпочтения по локации\n"
            "4. Карьерные цели\n\n"
            "Начнем с уровня опыта:",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("👶 Junior", callback_data="set_level_junior"),
                    InlineKeyboardButton("👨‍💻 Mid", callback_data="set_level_mid")
                ],
                [
                    InlineKeyboardButton("👨‍🎓 Senior", callback_data="set_level_senior"),
                    InlineKeyboardButton("👨‍🏫 Lead", callback_data="set_level_lead")
                ]
            ])
        )
    
    async def profile_command_from_callback(self, query):
        """Обрабатывает /profile из callback"""
        user_id = str(query.from_user.id)
        user = self.user_repo.get_user(user_id)
        if user:
            profile_text = self._format_profile(user)
            await query.edit_message_text(
                profile_text,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✏️ Редактировать", callback_data="edit_profile"),
                     InlineKeyboardButton("🎯 Рекомендации", callback_data="recommend")]
                ]),
                parse_mode='Markdown'
            )
        else:
             await query.edit_message_text("Профиль не найден")

    async def recommend_command_from_callback(self, query):
        # Stub to reuse recommend logic, simplified
        await query.message.reply_text("Используйте /recommend для поиска")
    
    async def help_command_from_callback(self, query):
         await query.message.reply_text("Справка доступна через /help")
         
    async def stats_command_from_callback(self, query):
         # Reuse stats logic logic, needs context, tricky in callback
         await query.message.reply_text("Статистика доступна через /stats")

    async def _process_tech_stack_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
        """Обрабатывает ввод стека технологий"""
        user_id = str(update.effective_user.id)
        
        # Разбиваем на технологии
        tech_stack = [tech.strip() for tech in text.split(',') if tech.strip()]
        
        if len(tech_stack) < 1:
            await update.message.reply_text(
                "Пожалуйста, укажите хотя бы одну технологию.\n"
                "Пример: Python, FastAPI, PostgreSQL, Docker"
            )
            return

        # Сохраняем в контексте
        context.user_data['tech_stack'] = tech_stack
        
        # Переходим к следующему шагу
        await update.message.reply_text(
            f"✅ Сохранено {len(tech_stack)} технологий\n\n"
            f"📊 *Следующий шаг: Зарплатные ожидания*\n\n"
            f"Укажите минимальную зарплату в USD/месяц (после налогов):\n"
            f"Пример: 2000",
            parse_mode='Markdown'
        )
        
        context.user_data['waiting_for_input'] = "salary"
        
        context.user_data['waiting_for_input'] = "salary"
    
    async def _process_salary_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
        """Обрабатывает ввод зарплаты"""
        try:
            min_salary = int(text.strip())
            
            if min_salary < 100:
                await update.message.reply_text(
                    "Пожалуйста, укажите реальную зарплату (минимум 100 USD)."
                )
                return
            
            # Сохраняем в контексте
            context.user_data['min_salary'] = min_salary
            
            # Переходим к следующему шагу
            await update.message.reply_text(
                f"✅ Минимальная зарплата: ${min_salary}/месяц\n\n"
                f"📍 *Следующий шаг: Локация*\n\n"
                f"Укажите города или страны, где готовы работать:\n"
                f"Пример: Москва, Санкт-Петербург, Удаленно\n"
                f"Или: Россия, Германия, Удаленно",
                parse_mode='Markdown'
            )
            
            context.user_data['waiting_for_input'] = "location"
            
        except ValueError:
            await update.message.reply_text(
                "Пожалуйста, укажите число (например: 2000)."
            )
    
    async def _process_location_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
        """Обрабатывает ввод локации"""
        user_id = str(update.effective_user.id)
        
        # Разбиваем на локации
        locations = [loc.strip() for loc in text.split(',') if loc.strip()]
        
        if len(locations) < 1:
            await update.message.reply_text(
                "Пожалуйста, укажите хотя бы одну локацию."
            )
            return
        
        # Проверяем, есть ли "удаленно" в списке
        remote_only = any('удален' in loc.lower() or 'remote' in loc.lower() for loc in locations)
        
        # Сохраняем в контексте
        context.user_data['locations'] = locations
        context.user_data['remote_only'] = remote_only
        
        # Собираем все данные и создаем пользователя
        user_profile = self._create_user_profile(user_id, update.effective_user.username, context.user_data)
        
        # Сохраняем пользователя
        self.user_repo.save_user(user_profile)
        
        # Завершаем onboarding
        await update.message.reply_text(
            "🎉 *Профиль создан!*\n\n"
            "Теперь вы можете получать персонализированные рекомендации.\n\n"
            "Используйте команды:\n"
            "/profile - просмотр профиля\n"
            "/recommend - получить рекомендации\n"
            "/help - помощь\n\n"
            "Нажмите /recommend чтобы начать поиск вакансий!",
            parse_mode='Markdown'
        )
    
    def _create_user_profile(self, user_id: str, username: str, data: dict) -> UserProfile:
        """Создает профиль пользователя из данных onboarding"""
        # Создаем жесткие требования
        hard_req = HardRequirements(
            min_salary=data.get('min_salary', 1000),
            locations=data.get('locations', ['Удаленно']),
            remote_only=data.get('remote_only', False),
            tech_stack_required=data.get('tech_stack', []),
            avoid_companies=[],
            employment_type=["full-time"]
        )
        
        # Создаем мягкие предпочтения
        soft_pref = SoftPreferences(
            career_goals=[CareerGoal.GROWTH, CareerGoal.MONEY],
            risk_tolerance=RiskTolerance(value=0.5),
            company_size_preference=[CompanySize.MEDIUM, CompanySize.LARGE],
            industry_preferences=[],
            work_life_balance_weight=0.7,
            learning_opportunities_weight=0.8
        )
        
        # Создаем профиль пользователя
        profile = UserProfile(
            user_id=user_id,
            experience_level=data.get('experience_level', 'mid'),
            primary_tech_stack=data.get('tech_stack', []),
            secondary_tech_stack=[],
            hard_requirements=hard_req,
            soft_preferences=soft_pref
        )
        
        return profile

    # --- Methods from P2 Supplement ---

    async def _show_next_recommendation(self, query, context):
        """Показываем следующую рекомендацию"""
        if 'recommendations' not in context.user_data:
            await query.answer("Рекомендации устарели, используйте /recommend")
            return
            
        recommendations = context.user_data['recommendations']
        current = context.user_data.get('current_index', 0)
        
        next_index = current + 1
        
        if next_index < len(recommendations):
            context.user_data['current_index'] = next_index
            rec = recommendations[next_index]
            
            # Используем existing helper
            # Note: _send_recommendation is usually for new messages, but here we edit
            # Reuse _send_recommendation logic or call it if adapted
            await self._send_recommendation(
                query, # update is query basically
                query.message, # message to edit
                rec,
                next_index + 1,
                len(recommendations)
            )
        else:
            await query.answer("Это была последняя рекомендация")
    
    async def _handle_feedback(self, query, context, liked: bool):
        """Обрабатывает лайк/дизлайк"""
        if 'recommendations' not in context.user_data:
            await query.answer("Ошибка контекста")
            return
            
        current = context.user_data.get('current_index', 0)
        recommendations = context.user_data['recommendations']
        
        if current >= len(recommendations):
            return
            
        rec = recommendations[current]
        vacancy_id = rec['vacancy']['vacancy_id']
        user_id = str(query.from_user.id)
        
        try:
            # Сохраняем фидбек
            result = self.engine.process_user_feedback(
                user_id=user_id,
                vacancy_id=vacancy_id,
                liked=liked,
                reasons=["telegram_feedback"]
            )
            
            if result['success']:
                if liked:
                    message = "✅ Спасибо за обратную связь! Будем учитывать ваши предпочтения."
                else:
                    message = "✅ Спасибо! Это поможет улучшить рекомендации."
                
                await query.answer(message) # Show simple notification
                
                # Показываем следующую рекомендацию
                await self._show_next_recommendation(query, context)
            else:
                await query.answer("Ошибка сохранения фидбека", show_alert=True)
                
        except Exception as e:
            self.logger.error(f"Error handling feedback: {e}")
            await query.answer("Ошибка обработки", show_alert=True)
    
    async def _edit_profile(self, query):
        """Начинает редактирование профиля"""
        keyboard = [
            [
                InlineKeyboardButton("🎯 Уровень опыта", callback_data="edit_level"),
                InlineKeyboardButton("💻 Стек технологий", callback_data="edit_tech")
            ],
            [
                InlineKeyboardButton("💰 Зарплата", callback_data="edit_salary"),
                InlineKeyboardButton("📍 Локация", callback_data="edit_location")
            ],
            [
                InlineKeyboardButton("🎯 Цели", callback_data="edit_goals"),
                InlineKeyboardButton("📋 Все параметры", callback_data="edit_all")
            ],
            [
                InlineKeyboardButton("🔙 Назад", callback_data="profile")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "📝 *Редактирование профиля*\n\n"
            "Что вы хотите изменить?",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def _handle_recommendation_action(self, query, data):
        """Stub for handling specific recommendation actions if needed"""
        await query.answer("Action recorded")

    def run(self):
        """Запускает бота"""
        self.logger.info("Starting Career Intelligence Assistant bot...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)
