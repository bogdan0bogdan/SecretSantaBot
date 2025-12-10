import pickle
from datetime import datetime
import random
from utils import MAX_WISHES_LENGTH

# Глобальное хранилище данных
rooms = {}

class Room:
    def __init__(self, room_id, admin_id, name):
        self.id = room_id
        self.admin_id = admin_id
        self.name = name
        self.description = ""
        self.participants = {}
        self.budget = ""
        self.pairs = {}
        self.is_shuffled = False
    
    def add_participant(self, user_id, user_data, wishes=""):
        """Добавляет участника с полной информацией"""
        self.participants[user_id] = {
            'id': user_id,
            'username': user_data.get('username', ''),
            'first_name': user_data.get('first_name', ''),
            'last_name': user_data.get('last_name', ''),
            'full_name': self._get_full_name(user_data),
            'display_name': self._get_display_name(user_data),
            'wishes': wishes[:MAX_WISHES_LENGTH] if wishes else "",
            'giftee': None
        }
    
    def _get_full_name(self, user_data):
        """Полное имя пользователя"""
        first = user_data.get('first_name', '')
        last = user_data.get('last_name', '')
        if first and last:
            return f"{first} {last}"
        elif first:
            return first
        elif last:
            return last
        else:
            return ""
    
    def _get_display_name(self, user_data):
        """Отображаемое имя (username или полное имя)"""
        username = user_data.get('username', '')
        if username:
            return f"@{username}"
        else:
            return self._get_full_name(user_data) or f"ID: {user_data.get('id', '')}"
    
    def remove_participant(self, user_id):
        if user_id in self.participants:
            del self.participants[user_id]
    
    def shuffle(self):
        if len(self.participants) < 2:
            return False
        
        participants_list = list(self.participants.keys())
        shuffled = participants_list.copy()
        
        while any(shuffled[i] == participants_list[i] for i in range(len(participants_list))):
            random.shuffle(shuffled)
        
        self.pairs = {}
        for i in range(len(participants_list)):
            giver = participants_list[i]
            receiver = shuffled[i]
            self.participants[giver]['giftee'] = receiver
            self.pairs[giver] = receiver
        
        self.is_shuffled = True
        return True
    
    def rename(self, new_name):
        self.name = new_name[:100]

# Сохранение данных комнаты в файл
def save_rooms():
    try:
        data_to_save = {}
        for room_id, room in rooms.items():
            data_to_save[room_id] = {
                'id': room.id,
                'admin_id': room.admin_id,
                'name': room.name,
                'description': room.description,
                'participants': room.participants,
                'budget': room.budget,
                'pairs': room.pairs,
                'is_shuffled': room.is_shuffled
            }
        
        with open('rooms_data.pkl', 'wb') as f:
            pickle.dump(data_to_save, f)
        
        print(f"✅ Сохранено {len(data_to_save)} комнат")
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения: {e}")
        return False

# Загрузка данных комнаты из файла
def load_rooms():
    global rooms
    try:
        with open('rooms_data.pkl', 'rb') as f:
            data = pickle.load(f)
        
        for room_id, room_data in data.items():
            room = Room(room_data['id'], room_data['admin_id'], room_data['name'])
            room.description = room_data['description']
            room.participants = room_data['participants']
            room.budget = room_data['budget']
            room.pairs = room_data['pairs']
            room.is_shuffled = room_data['is_shuffled']
            rooms[room_id] = room
        
        print(f"✅ Загружено {len(rooms)} комнат")
        return True
    except FileNotFoundError:
        print("ℹ️ Файл с данными не найден, создаем новую базу")
        rooms = {}
        return True
    except Exception as e:
        print(f"❌ Ошибка загрузки: {e}")
        rooms = {}
        return False

# Получение комнаты по ID
def get_room(room_id):
    return rooms.get(room_id)

# Получение комнат пользователя как админа
def get_admin_rooms(user_id):
    return [(room_id, room) for room_id, room in rooms.items() if room.admin_id == user_id]

# Получение комнат пользователя как участника
def get_user_rooms(user_id):
    return [(room_id, room) for room_id, room in rooms.items() if user_id in room.participants]

# Создание новой комнаты
def create_new_room(user_id, username):
    room_id = str(abs(hash(f"{user_id}{datetime.now()}")))[:10]
    room_name = f"Комната {username}" if username else f"Комната {user_id}"
    
    room = Room(room_id, user_id, room_name)
    room.add_participant(user_id, username or str(user_id))
    rooms[room_id] = room
    
    save_rooms()

    return room
