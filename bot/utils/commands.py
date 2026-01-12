from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeDefault, BotCommandScopeChat

# Define command lists
USER_COMMANDS = [
    BotCommand(command="start", description="🚀 Запустить бота"),
]

# For Admin and Moderator
ADMIN_COMMANDS = [
    BotCommand(command="start", description="🚀 Запустить бота"),
    BotCommand(command="admin_panel", description="⚙️ Админ-панель"),
    BotCommand(command="management", description="📈 Управление системой"),
]

# Only for Founders
FOUNDER_COMMANDS = [
    BotCommand(command="start", description="🚀 Запустить бота"),
    BotCommand(command="admin_panel", description="⚙️ Админ-панель"),
    BotCommand(command="management", description="📈 Управление системой"),
    BotCommand(command="developer", description="👨‍💻 Панель разработчика"),
]

# For Co-Founders (Everything except developer)
CO_FOUNDER_COMMANDS = [
    BotCommand(command="start", description="🚀 Запустить бота"),
    BotCommand(command="admin_panel", description="⚙️ Админ-панель"),
    BotCommand(command="management", description="📈 Управление системой"),
]

async def set_default_commands(bot: Bot):
    """
    Sets the default commands for the bot (visible to everyone by default).
    """
    try:
        await bot.set_my_commands(USER_COMMANDS, scope=BotCommandScopeDefault())
    except Exception as e:
        print(f"Failed to set default commands: {e}")

async def update_user_commands(bot: Bot, user_id: int, role: str | None):
    """
    Updates commands for a specific user based on their specific role.
    """
    try:
        # Clear specific commands for this user first
        await bot.delete_my_commands(scope=BotCommandScopeChat(chat_id=user_id))
        
        if role == 'founder':
            commands = FOUNDER_COMMANDS
        elif role == 'co_founder':
            commands = CO_FOUNDER_COMMANDS
        elif role in ['admin', 'moderator']:
            commands = ADMIN_COMMANDS
        else:
            commands = USER_COMMANDS
            
        await bot.set_my_commands(commands, scope=BotCommandScopeChat(chat_id=user_id))
    except Exception as e:
        print(f"Failed to update commands for user {user_id}: {e}")
