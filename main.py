from telegram.ext import Application
from database import load_rooms
from handlers import get_conversation_handler
import logging

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Ваш токен бота
TOKEN = "7283926962:AAHWaGhZTOyHFs_gUf8KXT-IVyJH_4e1oIg"

def main():
    # Загружаем сохраненные данные
    print("🔄 Загрузка данных...")
    load_rooms()
    
    # Создаем приложение
    print("🚀 Создание приложения...")
    application = Application.builder().token(TOKEN).build()
    
    # Добавляем ConversationHandler
    print("🔧 Настройка обработчиков...")
    conversation_handler = get_conversation_handler()
    application.add_handler(conversation_handler)
    
    # Запускаем бота
    print("=" * 50)
    print("🎅 Бот 'Тайный Санта' запущен!")
    print("=" * 50)
    print("\n✨ Функции:")
    print("✅ Создание комнаты")
    print("✅ Присоединение к комнате")
    print("✅ Управление комнатой (админ)")
    print("✅ Изменение пожеланий")
    print("✅ Жеребьевка")
    print("✅ Поделиться комнатой")
    print("=" * 50)
    
    application.run_polling()

if __name__ == '__main__':
    main()