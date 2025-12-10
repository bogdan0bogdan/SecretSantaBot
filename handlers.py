from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters, CommandHandler, CallbackQueryHandler
from database import rooms, create_new_room, get_room, get_admin_rooms, get_user_rooms, save_rooms
from keyboards import get_main_menu_keyboard, get_admin_keyboard, get_user_keyboard, back_button, cancel_button, get_delete_confirm_keyboard
from utils import safe_text, MAX_WISHES_LENGTH, logger
import states

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========

async def process_wishes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ввода пожеланий"""
    user = update.effective_user
    wishes = update.message.text
    
    room_id = context.user_data.get('room_id')
    if not room_id:
        user_rooms = get_user_rooms(user.id)
        if not user_rooms:
            await update.message.reply_text("❌ Ошибка!", reply_markup=back_button())
            return ConversationHandler.END
        room_id = user_rooms[0][0]
    
    room = get_room(room_id)
    if not room:
        await update.message.reply_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    if len(wishes) > MAX_WISHES_LENGTH:
        wishes = wishes[:MAX_WISHES_LENGTH]
        await update.message.reply_text(f"⚠️ Текст сокращен до {MAX_WISHES_LENGTH} символов.")
    
    if user.id in room.participants:
        room.participants[user.id]['wishes'] = safe_text(wishes, False)
        save_rooms()
    
    # Возвращаем в комнату
    if room.admin_id == user.id:
        await update.message.reply_text("✅ Пожелания сохранены!", reply_markup=get_admin_keyboard(room_id))
        return states.ADMIN_MENU
    else:
        await update.message.reply_text("✅ Пожелания сохранены!", reply_markup=get_user_keyboard(room_id))
        return ConversationHandler.END

# ========== БАЗОВЫЕ КОМАНДЫ ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    # Проверяем deep linking (приглашение по ссылке)
    if update.message and context.args:
        for arg in context.args:
            if arg.startswith('join_'):
                room_id = arg[5:]  # Убираем "join_"
                room = get_room(room_id)
                
                if room:
                    if user.id in room.participants:
                        await update.message.reply_text(
                            f"✅ Вы уже участник комнаты '{room.name}'!",
                            reply_markup=get_main_menu_keyboard(user.id)
                        )
                    else:
                        # Добавляем участника
                        room.add_participant(user.id, user.username or str(user.id))
                        save_rooms()
                        
                        # Запрашиваем пожелания
                        context.user_data['room_id'] = room_id
                        
                        await update.message.reply_text(
                            f"🎉 Вы присоединились к комнате '{room.name}'!\n\n"
                            f"Теперь напишите ваши пожелания к подарку (до {MAX_WISHES_LENGTH} символов):",
                            reply_markup=cancel_button()
                        )
                        return states.WAITING_FOR_WISHES
                else:
                    await update.message.reply_text(
                        "❌ Комната не найдена! Возможно, она была удалена.",
                        reply_markup=get_main_menu_keyboard(user.id)
                    )
                return ConversationHandler.END
    
    # Обычный старт
    text = f"🎅 Привет, {user.first_name}!\n\nЯ бот для организации Тайного Санты!\n\nВыберите действие:"
    
    if update.message:
        # Если start вызван командой /start
        await update.message.reply_text(text, reply_markup=get_main_menu_keyboard(user.id))
    elif update.callback_query:
        # Если start вызван кнопкой "Назад" или "В меню"
        await update.callback_query.edit_message_text(text, reply_markup=get_main_menu_keyboard(user.id))
    else:
        # На всякий случай
        return ConversationHandler.END
    
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "🎅 Тайный Санта - Помощь\n\n"
        "Основные команды:\n"
        "• Нажмите на название комнаты, чтобы перейти в нее\n"
        "• Создайте новую комнату (вы станете админом)\n"
        "• Присоединитесь к существующей комнате по ID\n"
        "• Укажите пожелания для подарков\n"
        "• Админ может проводить жеребьевку\n\n"
        "Пожелания можно писать до 200 символов."
    )
    
    if update.message:
        await update.message.reply_text(help_text, reply_markup=back_button())
    else:
        await update.callback_query.edit_message_text(help_text, reply_markup=back_button())
    
    return ConversationHandler.END

# ========== СОЗДАНИЕ КОМНАТЫ ==========

async def create_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    room = create_new_room(user.id, user.username)
    
    text = (
        f"✅ Комната создана!\n\n"
        f"Название: {room.name}\n"
        f"ID: {room.id}\n"
        f"Участников: 1 (вы)\n\n"
        f"Для присоединения:\n/join {room.id}\n\n"
        f"Или отправьте ссылку:\n"
        f"https://t.me/{(await context.bot.get_me()).username}?start=join_{room.id}"
    )
    
    await query.edit_message_text(text, reply_markup=get_admin_keyboard(room.id))
    return states.ADMIN_MENU

# ========== ПРИСОЕДИНЕНИЕ К КОМНАТЕ ==========

async def join_room_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    text = "Введите ID комнаты:"
    await query.edit_message_text(text, reply_markup=back_button())
    return states.WAITING_FOR_ROOM_ID

async def join_room_process(update: Update, context: ContextTypes.DEFAULT_TYPE):
    room_id = update.message.text.strip()
    user = update.effective_user
    
    room = get_room(room_id)
    if not room:
        await update.message.reply_text("❌ Комната не найдена!", reply_markup=back_button())
        return states.WAITING_FOR_ROOM_ID
    
    if user.id in room.participants:
        await update.message.reply_text("✅ Вы уже в комнате!", reply_markup=back_button())
        return ConversationHandler.END
    
    room.add_participant(user.id, user.username or str(user.id))
    save_rooms()
    
    context.user_data['room_id'] = room_id
    
    await update.message.reply_text(
        f"🎉 Вы в комнате '{room.name}'!\n\nВведите пожелания (до {MAX_WISHES_LENGTH} символов):",
        reply_markup=cancel_button()
    )
    
    return states.WAITING_FOR_WISHES

# ========== ВХОД В КОМНАТУ ==========

async def enter_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[6:]  # "enter_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Комната не найдена!", reply_markup=back_button())
        return ConversationHandler.END
    
    user = query.from_user
    
    if user.id not in room.participants:
        await query.edit_message_text("❌ Вы не в этой комнате!", reply_markup=back_button())
        return ConversationHandler.END
    
    # Показываем информацию о комнате
    status = "✅ проведена" if room.is_shuffled else "❌ не проведена"
    user_info = room.participants[user.id]
    
    text = (
        f"{'👑 АДМИН' if room.admin_id == user.id else '👤 УЧАСТНИК'}\n\n"
        f"🏠 {room.name}\n"
        f"📝 {room.description or 'Нет описания'}\n"
        f"💰 {room.budget or 'Бюджет не указан'}\n"
        f"👥 Участников: {len(room.participants)}\n"
        f"🎲 Жеребьевка: {status}\n"
        f"🆔 ID: {room_id}\n\n"
        f"✏️ Ваши пожелания:\n{user_info['wishes'] or 'Пока не указаны'}"
    )
    
    if room.admin_id == user.id:
        await query.edit_message_text(text, reply_markup=get_admin_keyboard(room_id))
        return states.ADMIN_MENU
    else:
        await query.edit_message_text(text, reply_markup=get_user_keyboard(room_id))
        return ConversationHandler.END

# ========== СПИСОК УЧАСТНИКОВ ==========

async def list_participants(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[5:]  # "list_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    user = query.from_user
    is_admin = room.admin_id == user.id
    
    if is_admin:
        # Админ видит всех с пожеланиями
        text = f"👥 *Участники комнаты '{room.name}' ({len(room.participants)}):*\n\n"
        
        for idx, (user_id, info) in enumerate(room.participants.items(), 1):
            is_admin_mark = "👑 " if user_id == room.admin_id else "👤 "
            
            # Отображаем имя пользователя
            display_name = info['display_name']
            if not display_name or display_name.startswith('ID:'):
                display_name = f"👤 Пользователь {idx}"
            
            text += f"{idx}. {is_admin_mark}{display_name}\n"
            
            # Показываем дополнительную информацию для админа
            if info['full_name'] and info['full_name'] != display_name:
                text += f"   📛 Имя: {info['full_name']}\n"
            
            has_wishes = "✅" if info['wishes'] else "❌"
            text += f"   📝 Пожелания: {has_wishes}\n"
            
            if info['wishes']:
                text += f"   💬 {info['wishes'][:50]}...\n"
            
            text += "\n"
    else:
        # Обычный участник видит только имена без пожеланий
        text = f"👥 *Участники комнаты '{room.name}' ({len(room.participants)}):*\n\n"
        
        for idx, (user_id, info) in enumerate(room.participants.items(), 1):
            is_admin_mark = "👑 " if user_id == room.admin_id else "👤 "
            
            # Отображаем имя пользователя
            display_name = info['display_name']
            if not display_name or display_name.startswith('ID:'):
                # Скрываем ID для обычных пользователей
                display_name = f"👤 Участник {idx}"
            
            text += f"{idx}. {is_admin_mark}{display_name}\n"
    
    await query.edit_message_text(text, reply_markup=back_button(f"room_{room_id}"), parse_mode='Markdown')
    return ConversationHandler.END

# ========== ЖЕРЕБЬЕВКА ==========

async def shuffle_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[8:]  # "shuffle_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    if query.from_user.id != room.admin_id:
        await query.edit_message_text("❌ Только админ может делать жеребьевку!", reply_markup=back_button(f"room_{room_id}"))
        return ConversationHandler.END
    
    if len(room.participants) < 2:
        await query.edit_message_text("❌ Нужно минимум 2 участника!", reply_markup=back_button(f"room_{room_id}"))
        return ConversationHandler.END
    
    # Проверяем, была ли уже проведена жеребьевка
    if room.is_shuffled and len(room.pairs) > 0:
        # Жеребьевка уже проводилась - показываем предупреждение
        warning_text = (
            f"⚠️ *ВНИМАНИЕ! В этой комнате уже проводилась жеребьевка!*\n\n"
            f"Было создано пар: {len(room.pairs)}\n"
            f"Участники уже получили свои пары.\n\n"
            f"*Новая жеребьевка изменит все существующие пары!*\n"
            f"Участники получат новые уведомления о новых парах.\n\n"
            f"Вы уверены, что хотите провести новую жеребьевку?"
        )
        
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        keyboard = [
            [
                InlineKeyboardButton("✅ Да, переделать", callback_data=f"reshuffle_{room_id}"),
                InlineKeyboardButton("❌ Нет, оставить как есть", callback_data=f"enter_{room_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(warning_text, reply_markup=reply_markup, parse_mode='Markdown')
        return ConversationHandler.END
    
    # Проверяем, есть ли у всех пожелания
    users_without_wishes = []
    for user_id, info in room.participants.items():
        if not info['wishes'] or not info['wishes'].strip():
            users_without_wishes.append(info['username'])
    
    if users_without_wishes:
        warning = f"⚠️ У этих участников нет пожеланий:\n"
        for username in users_without_wishes:
            warning += f"• @{username}\n"
        warning += "\nВсе равно провести жеребьевку?"
        
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        keyboard = [
            [
                InlineKeyboardButton("✅ Да", callback_data=f"confirm_shuffle_{room_id}"),
                InlineKeyboardButton("❌ Нет", callback_data=f"enter_{room_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(warning, reply_markup=reply_markup)
        return ConversationHandler.END
    
    # Если у всех есть пожелания и жеребьевка еще не проводилась
    return await do_shuffle(room_id, room, query, context)

async def reshuffle_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик подтверждения повторной жеребьевки"""
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[10:]  # "reshuffle_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    # Уведомляем участников о смене пар
    try:
        for user_id in room.participants.keys():
            if user_id != room.admin_id:  # Не уведомляем админа (он сам запускает)
                try:
                    await context.bot.send_message(
                        user_id,
                        "ℹ️ *Администратор начал новую жеребьевку.*\n"
                        "Старые пары будут изменены. Ожидайте новое распределение!"
                    )
                except:
                    pass
    except:
        pass
    
    # Проверяем, есть ли у всех пожелания
    users_without_wishes = []
    for user_id, info in room.participants.items():
        if not info['wishes'] or not info['wishes'].strip():
            users_without_wishes.append(info['username'])
    
    if users_without_wishes:
        warning = f"⚠️ У этих участников нет пожеланий:\n"
        for username in users_without_wishes:
            warning += f"• @{username}\n"
        warning += "\nВсе равно провести жеребьевку?"
        
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        keyboard = [
            [
                InlineKeyboardButton("✅ Да", callback_data=f"confirm_reshuffle_{room_id}"),
                InlineKeyboardButton("❌ Нет", callback_data=f"enter_{room_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(warning, reply_markup=reply_markup)
        return ConversationHandler.END
    
    # Если у всех есть пожелания, проводим жеребьевку
    return await do_shuffle(room_id, room, query, context, is_reshuffle=True)

async def confirm_shuffle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Подтверждение жеребьевки при отсутствии пожеланий"""
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[16:]  # "confirm_shuffle_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    return await do_shuffle(room_id, room, query, context)

async def confirm_reshuffle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Подтверждение повторной жеребьевки при отсутствии пожеланий"""
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[18:]  # "confirm_reshuffle_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    return await do_shuffle(room_id, room, query, context, is_reshuffle=True)

async def do_shuffle(room_id, room, query, context, is_reshuffle=False):
    """Выполняет жеребьевку"""
    # Если это повторная жеребьевка, сбрасываем старые пары
    if is_reshuffle:
        room.pairs = {}
        room.is_shuffled = False
        for participant in room.participants.values():
            participant['giftee'] = None
    
    if room.shuffle():
        # Рассылаем сообщения участникам с пожеланиями получателей
        successful = 0
        failed = []
        
        for giver_id, receiver_id in room.pairs.items():
            giver_info = room.participants[giver_id]
            receiver_info = room.participants[receiver_id]
            
            if is_reshuffle:
                message_title = "🔄 *Жеребьевка переделана!*"
            else:
                message_title = "🎅 *Жеребьевка проведена!*"
            
            message_text = (
                f"{message_title}\n\n"
                f"Вы дарите подарок: @{receiver_info['username']}\n\n"
                f"*Пожелания получателя:*\n{receiver_info['wishes'] or 'Пожелания не указаны'}\n\n"
                f"💰 *Бюджет:* {room.budget or 'Не указан'}\n"
                f"📝 *Описание комнаты:* {room.description or 'Нет описания'}\n\n"
                f"💝 *Удачных покупок!*"
            )
            
            try:
                await context.bot.send_message(giver_id, message_text, parse_mode='Markdown')
                successful += 1
            except Exception as e:
                failed.append(receiver_info['username'])
                logger.error(f"Не удалось отправить сообщение {giver_id}: {e}")
        
        # Сообщение админу
        if is_reshuffle:
            result_text = f"🔄 *Жеребьевка успешно переделана!*\n\n"
        else:
            result_text = f"✅ *Жеребьевка успешно проведена!*\n\n"
        
        result_text += f"*Уведомлено участников:* {successful}/{len(room.pairs)}\n"
        
        if failed:
            result_text += f"\n*Не удалось уведомить:*\n"
            for username in failed[:5]:
                result_text += f"• @{username}\n"
            if len(failed) > 5:
                result_text += f"... и еще {len(failed) - 5}\n"
        
        # Сохраняем результаты
        save_rooms()
        
        # Показываем новые пары админу
        pairs_text = "🎁 *Созданные пары:*\n\n"
        for idx, (giver_id, receiver_id) in enumerate(room.pairs.items(), 1):
            giver_info = room.participants[giver_id]
            receiver_info = room.participants[receiver_id]
            pairs_text += f"{idx}. @{giver_info['username']} → @{receiver_info['username']}\n"
            if receiver_info['wishes']:
                pairs_text += f"   📝 {receiver_info['wishes'][:50]}...\n"
            pairs_text += "\n"
        
        result_text += "\n" + pairs_text
        
        await query.edit_message_text(result_text, reply_markup=back_button(f"room_{room_id}"), parse_mode='Markdown')
    else:
        if is_reshuffle:
            await query.edit_message_text("❌ Не удалось переделать жеребьевку!", reply_markup=back_button(f"room_{room_id}"))
        else:
            await query.edit_message_text("❌ Не удалось провести жеребьевку!", reply_markup=back_button(f"room_{room_id}"))
    
    return ConversationHandler.END

# ========== МОЯ ПАРА (для всех участников включая админа) ==========

async def my_pair(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[7:]  # "mypair_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    user = query.from_user
    
    if not room.is_shuffled:
        await query.edit_message_text("🎲 Жеребьевка еще не проводилась!", reply_markup=back_button(f"room_{room_id}"))
        return ConversationHandler.END
    
    if user.id not in room.pairs:
        await query.edit_message_text("🤷 У вас нет пары.", reply_markup=back_button(f"room_{room_id}"))
        return ConversationHandler.END
    
    receiver_id = room.pairs[user.id]
    receiver = room.participants[receiver_id]
    
    # Формируем отображаемое имя получателя
    receiver_name = receiver['display_name']
    if not receiver_name or receiver_name.startswith('ID:'):
        receiver_name = receiver['full_name'] or f"Участник {list(room.participants.keys()).index(receiver_id) + 1}"
    
    text = (
        f"🎁 *Ваша пара:*\n\n"
        f"Вы дарите подарок: *{receiver_name}*\n\n"
    )
    
    # Добавляем дополнительную информацию, если есть
    if receiver['username'] and not receiver_name.startswith('@'):
        text += f"Username: @{receiver['username']}\n"
    
    text += f"\n*Пожелания получателя:*\n{receiver['wishes'] or 'Пожелания не указаны'}\n\n"
    text += f"💰 *Бюджет:* {room.budget or 'Не указан'}\n"
    text += f"📝 *Описание комнаты:* {room.description or 'Нет описания'}"
    
    await query.edit_message_text(text, reply_markup=back_button(f"room_{room_id}"), parse_mode='Markdown')
    return ConversationHandler.END

# ========== УДАЛЕНИЕ КОМНАТЫ ==========

async def delete_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[7:]  # "delete_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Комната не найдена!", reply_markup=back_button())
        return ConversationHandler.END
    
    if query.from_user.id != room.admin_id:
        await query.edit_message_text("❌ Только администратор может удалить комнату!", 
                                    reply_markup=back_button(f"room_{room_id}"))
        return ConversationHandler.END
    
    warning_text = (
        f"⚠️ *ВНИМАНИЕ! Вы собираетесь удалить комнату!*\n\n"
        f"Название: {room.name}\n"
        f"Участников: {len(room.participants)}\n"
        f"Статус жеребьевки: {'✅ проведена' if room.is_shuffled else '❌ не проведена'}\n\n"
        f"*Это действие нельзя отменить!*\n"
        f"Все данные комнаты будут удалены навсегда.\n\n"
        f"Вы уверены, что хотите удалить комнату?"
    )
    
    await query.edit_message_text(warning_text, reply_markup=get_delete_confirm_keyboard(room_id), parse_mode='Markdown')
    return ConversationHandler.END

async def confirm_delete_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[15:]  # "confirm_delete_"
    
    if room_id in rooms:
        room = rooms[room_id]
        room_name = room.name
        
        # Уведомляем участников об удалении комнаты
        for user_id in room.participants.keys():
            if user_id != room.admin_id:  # Не уведомляем админа (он сам удаляет)
                try:
                    await context.bot.send_message(
                        user_id,
                        f"ℹ️ Комната '{room_name}' была удалена администратором."
                    )
                except:
                    pass
        
        # Удаляем комнату
        del rooms[room_id]
        save_rooms()
        
        await query.edit_message_text(
            f"✅ Комната '{room_name}' успешно удалена!\n\n"
            f"Все участники были уведомлены об удалении.",
            reply_markup=back_button()
        )
    else:
        await query.edit_message_text("❌ Комната уже удалена или не найдена!", reply_markup=back_button())
    
    return ConversationHandler.END

# ========== ПОЖЕЛАНИЯ ==========

async def change_wishes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[7:]  # "wishes_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    user = query.from_user
    context.user_data['room_id'] = room_id
    
    current = room.participants[user.id]['wishes'] if user.id in room.participants else ""
    
    await query.edit_message_text(
        f"✏️ Ваши пожелания:\n{current or 'Пока не указаны'}\n\nВведите новые (до {MAX_WISHES_LENGTH} символов):",
        reply_markup=cancel_button()
    )
    
    return states.WAITING_FOR_WISHES

# ========== ПОДЕЛИТЬСЯ ==========

async def share_room(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[6:]  # "share_"
    room = get_room(room_id)
    
    if not room:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    bot_username = (await context.bot.get_me()).username
    invite_link = f"https://t.me/{bot_username}?start=join_{room_id}"
    
    text = (
        f"📤 Приглашение в комнату Тайного Санты!\n\n"
        f"Название: {room.name}\n"
        f"Описание: {room.description or 'Нет описания'}\n"
        f"Бюджет: {room.budget or 'Не указан'}\n"
        f"Участников: {len(room.participants)}\n"
        f"Админ: @{room.participants[room.admin_id]['username'] if room.admin_id in room.participants else 'неизвестен'}\n\n"
        f"Для присоединения отправьте команду:\n"
        f"/join {room_id}\n\n"
        f"Или перейдите по ссылке:\n"
        f"{invite_link}\n\n"
        f"При переходе по ссылке пользователь автоматически присоединится к комнате!"
    )
    
    await query.edit_message_text(text, reply_markup=back_button(f"room_{room_id}"))
    return ConversationHandler.END

# ========== ИЗМЕНЕНИЕ ДАННЫХ КОМНАТЫ ==========

async def edit_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[5:]  # "desc_"
    room = get_room(room_id)
    
    if not room or query.from_user.id != room.admin_id:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    context.user_data['edit_room'] = room_id
    context.user_data['edit_type'] = 'description'
    
    await query.edit_message_text(
        f"Текущее описание:\n{room.description or 'Нет'}\n\nВведите новое:",
        reply_markup=back_button(f"room_{room_id}")
    )
    
    return states.WAITING_FOR_DESCRIPTION

async def edit_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[7:]  # "budget_"
    room = get_room(room_id)
    
    if not room or query.from_user.id != room.admin_id:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    context.user_data['edit_room'] = room_id
    context.user_data['edit_type'] = 'budget'
    
    await query.edit_message_text(
        f"Текущий бюджет:\n{room.budget or 'Не указан'}\n\nВведите новый:",
        reply_markup=back_button(f"room_{room_id}")
    )
    
    return states.WAITING_FOR_BUDGET

async def edit_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    room_id = query.data[7:]  # "rename_"
    room = get_room(room_id)
    
    if not room or query.from_user.id != room.admin_id:
        await query.edit_message_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    context.user_data['edit_room'] = room_id
    context.user_data['edit_type'] = 'rename'
    
    await query.edit_message_text(
        f"Текущее название:\n{room.name}\n\nВведите новое:",
        reply_markup=back_button(f"room_{room_id}")
    )
    
    return states.WAITING_FOR_ROOM_NAME

async def save_room_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    room_id = context.user_data.get('edit_room')
    edit_type = context.user_data.get('edit_type')
    
    if not room_id:
        await update.message.reply_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    room = get_room(room_id)
    if not room:
        await update.message.reply_text("❌ Ошибка!", reply_markup=back_button())
        return ConversationHandler.END
    
    text = update.message.text
    
    if edit_type == 'description':
        room.description = safe_text(text, False)
        message = "✅ Описание сохранено!"
    elif edit_type == 'budget':
        room.budget = safe_text(text, False)
        message = "✅ Бюджет сохранен!"
    elif edit_type == 'rename':
        old_name = room.name
        room.rename(safe_text(text, False))
        message = f"✅ Название изменено!\nБыло: {old_name}\nСтало: {room.name}"
    
    save_rooms()
    
    # Очищаем данные
    if 'edit_room' in context.user_data:
        del context.user_data['edit_room']
    if 'edit_type' in context.user_data:
        del context.user_data['edit_type']
    
    await update.message.reply_text(message, reply_markup=get_admin_keyboard(room_id))
    return states.ADMIN_MENU

# ========== АДМИН ПАНЕЛЬ ==========

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    admin_rooms = get_admin_rooms(user.id)
    if not admin_rooms:
        text = "Вы не администрируете ни одной комнаты."
        if update.message:
            await update.message.reply_text(text, reply_markup=back_button())
        else:
            await update.callback_query.edit_message_text(text, reply_markup=back_button())
        return ConversationHandler.END
    
    room_id, room = admin_rooms[0]
    text = f"🛠 Управление комнатой '{room.name}'"
    
    if update.message:
        await update.message.reply_text(text, reply_markup=get_admin_keyboard(room_id))
    else:
        await update.callback_query.edit_message_text(text, reply_markup=get_admin_keyboard(room_id))
    
    return states.ADMIN_MENU

# ========== ОБРАБОТКА КНОПОК ==========

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "main":
        # Возвращаемся в главное меню через start
        return await start(update, context)
    elif data == "create":
        return await create_room(update, context)
    elif data == "join":
        return await join_room_start(update, context)
    elif data == "help":
        return await help_command(update, context)
    elif data.startswith("enter_"):
        return await enter_room(update, context)
    elif data.startswith("list_"):
        return await list_participants(update, context)
    elif data.startswith("shuffle_"):
        return await shuffle_room(update, context)
    elif data.startswith("reshuffle_"):
        return await reshuffle_room(update, context)
    elif data.startswith("confirm_shuffle_"):
        return await confirm_shuffle(update, context)
    elif data.startswith("confirm_reshuffle_"):
        return await confirm_reshuffle(update, context)
    elif data.startswith("mypair_"):
        return await my_pair(update, context)
    elif data.startswith("delete_"):
        return await delete_room(update, context)
    elif data.startswith("confirm_delete_"):
        return await confirm_delete_room(update, context)
    elif data.startswith("share_"):
        return await share_room(update, context)
    elif data.startswith("wishes_"):
        return await change_wishes(update, context)
    elif data.startswith("desc_"):
        return await edit_description(update, context)
    elif data.startswith("budget_"):
        return await edit_budget(update, context)
    elif data.startswith("rename_"):
        return await edit_name(update, context)
    
    return ConversationHandler.END

# ========== ФАБРИКА ОБРАБОТЧИКОВ ==========

def get_conversation_handler():
    """Создает и возвращает ConversationHandler"""
    from states import (
        WAITING_FOR_ROOM_ID, WAITING_FOR_WISHES, WAITING_FOR_DESCRIPTION,
        WAITING_FOR_BUDGET, WAITING_FOR_ROOM_NAME, ADMIN_MENU
    )
    
    return ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CommandHandler("help", help_command),
            CommandHandler("admin", admin_panel),
            CallbackQueryHandler(button_handler)
        ],
        states={
            WAITING_FOR_ROOM_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, join_room_process)
            ],
            WAITING_FOR_WISHES: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_wishes)
            ],
            WAITING_FOR_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_room_data)
            ],
            WAITING_FOR_BUDGET: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_room_data)
            ],
            WAITING_FOR_ROOM_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_room_data)
            ],
            ADMIN_MENU: [
                CallbackQueryHandler(button_handler)
            ]
        },
        fallbacks=[
            CommandHandler("start", start),
            CallbackQueryHandler(start, pattern="^main$")
        ],
        allow_reentry=True
    )
