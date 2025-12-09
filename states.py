# Состояния для ConversationHandler
(
    WAITING_FOR_ROOM_ID,      # Ожидание ID комнаты для присоединения
    WAITING_FOR_WISHES,       # Ожидание пожеланий
    WAITING_FOR_DESCRIPTION,  # Ожидание описания комнаты
    WAITING_FOR_BUDGET,       # Ожидание бюджета
    WAITING_FOR_ROOM_NAME,    # Ожидание нового названия комнаты
    ADMIN_MENU                # Меню админа
) = range(6)