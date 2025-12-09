import logging
import pickle

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Максимальная длина пожеланий
MAX_WISHES_LENGTH = 200

def escape_markdown(text):
    """Экранирует символы Markdown"""
    if not text:
        return text
    
    # Экранируем специальные символы Markdown
    escape_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in escape_chars:
        text = text.replace(char, f'\\{char}')
    
    return text

def safe_text(text, for_markdown=True):
    """Подготавливает текст для безопасного отображения"""
    if not text:
        return text
    
    # Ограничиваем длину
    text = text[:MAX_WISHES_LENGTH] if for_markdown else text
    
    if for_markdown:
        # Экранируем Markdown символы
        return escape_markdown(text)
    else:
        # Просто безопасный текст
        replacements = {
            '*': '✱',
            '_': '＿',
            '`': "'",
            '[': '⟦',
            ']': '⟧',
            '(': '⦅',
            ')': '⦆',
            '~': '∽'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text