from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# Main Developer Menu
developer_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Redis"),
            KeyboardButton(text="State")
        ]
    ],
    resize_keyboard=True,
    is_persistent=True,
    input_field_placeholder="Панель разработчика"
)

# Redis Submenu
redis_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Redis JSON"),
            KeyboardButton(text="Redis Ping")
        ],
        [
            KeyboardButton(text="🔙 Назад")
        ]
    ],
    resize_keyboard=True,
    is_persistent=True,
    input_field_placeholder="Redis Tools"
)
