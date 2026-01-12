from aiogram.filters import BaseFilter
from aiogram.types import Message
from services.redis import redis_client

class IsAdmin(BaseFilter):
    def __init__(self, role: str | list[str] = None):
        self.target_roles = [role] if isinstance(role, str) else role

    async def __call__(self, message: Message) -> bool:
        if not message.from_user:
            return False
            
        user_id = str(message.from_user.id)
        user_role = await redis_client.hget("admins", user_id)
        
        if not user_role:
            return False
            
        if self.target_roles:
            return user_role in self.target_roles
            
        return True
