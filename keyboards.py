from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from database import get_user_rooms

# Главное меню
def get_main_menu_keyboard(user_id):
    keyboard = []
    
    # Получаем комнаты, где пользователь участник
    user_rooms = get_user_rooms(user_id)
    
    # Добавляем кнопки для каждой комнаты, где пользователь участник
    if user_rooms:
        for room_id, room in user_rooms[:3]:  # Показываем максимум 3 комнаты
            room_name = room.name[:15] + "..." if len(room.name) > 15 else room.name
            keyboard.append([InlineKeyboardButton(f"🏠 {room_name}", callback_data=f"enter_{room_id}")])
    
    # Основные кнопки
    keyboard.extend([
        [InlineKeyboardButton("🎅 Создать комнату", callback_data="create")],
        [InlineKeyboardButton("🚪 Присоединиться", callback_data="join")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")]
    ])
    
    return InlineKeyboardMarkup(keyboard)

# Меню админа
def get_admin_keyboard(room_id):
    keyboard = [
        [InlineKeyboardButton("👥 Участники", callback_data=f"list_{room_id}")],
        [InlineKeyboardButton("🔀 Жеребьевка", callback_data=f"shuffle_{room_id}")],
        [InlineKeyboardButton("🎁 Моя пара", callback_data=f"mypair_{room_id}")],
        [
            InlineKeyboardButton("📝 Описание", callback_data=f"desc_{room_id}"),
            InlineKeyboardButton("💰 Бюджет", callback_data=f"budget_{room_id}")
        ],
        [
            InlineKeyboardButton("🔄 Название", callback_data=f"rename_{room_id}"),
            InlineKeyboardButton("✏️ Пожелания", callback_data=f"wishes_{room_id}")
        ],
        [InlineKeyboardButton("📤 Поделиться", callback_data=f"share_{room_id}")],
        [InlineKeyboardButton("🗑️ Удалить комнату", callback_data=f"delete_{room_id}")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main")]
    ]
    return InlineKeyboardMarkup(keyboard)

# Меню участника (без пожеланий других участников)
def get_user_keyboard(room_id):
    keyboard = [
        [InlineKeyboardButton("✏️ Мои пожелания", callback_data=f"wishes_{room_id}")],
        [InlineKeyboardButton("🎁 Моя пара", callback_data=f"mypair_{room_id}")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main")]
    ]
    return InlineKeyboardMarkup(keyboard)

# Клавиатура для подтверждения удаления
def get_delete_confirm_keyboard(room_id):
    keyboard = [
        [
            InlineKeyboardButton("✅ Да, удалить", callback_data=f"confirm_delete_{room_id}"),
            InlineKeyboardButton("❌ Нет, отмена", callback_data=f"enter_{room_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# Простые кнопки
def back_button(to="main"):
    if to.startswith("room_"):
        room_id = to[5:]
        return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Назад", callback_data=f"enter_{room_id}")]])
    else:
        return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Назад", callback_data="main")]])

def cancel_button():
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ Отмена", callback_data="main")]])