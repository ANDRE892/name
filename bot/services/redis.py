import redis.asyncio as redis
from config import Config

class RedisService:
    def __init__(self):
        self.redis = redis.from_url(Config.REDIS_URL, encoding="utf-8", decode_responses=True)

    async def close(self):
        await self.redis.close()

    async def get(self, key: str):
        return await self.redis.get(key)

    async def set(self, key: str, value: str, expire: int = None):
        if expire:
            await self.redis.set(key, value, ex=expire)
        else:
            await self.redis.set(key, value)

    async def delete(self, key: str):
        await self.redis.delete(key)

    async def add_to_set(self, key: str, value: str):
        await self.redis.sadd(key, value)
    
    async def get_set_members(self, key: str):
        return await self.redis.smembers(key)

    async def remove_from_set(self, key: str, value: str):
        await self.redis.srem(key, value)

    async def is_set_member(self, key: str, value: str) -> bool:
        return await self.redis.sismember(key, value)

    async def hset(self, name: str, key: str, value: str):
        await self.redis.hset(name, key, value)

    async def hget(self, name: str, key: str):
        return await self.redis.hget(name, key)

    async def hgetall(self, name: str):
        return await self.redis.hgetall(name)

    async def hdel(self, name: str, key: str):
        await self.redis.hdel(name, key)

    async def get_all_data(self):
        """Debug method to dump all keys"""
        data = {}
        keys = await self.redis.keys("*")
        for key in keys:
            k_type = await self.redis.type(key)
            if k_type == 'string':
                data[key] = await self.redis.get(key)
            elif k_type == 'set':
                data[key] = list(await self.redis.smembers(key))
            elif k_type == 'hash':
                data[key] = await self.redis.hgetall(key)
        return data

    async def keys(self, pattern: str = "*"):
        return await self.redis.keys(pattern)

# Global instance
redis_client = RedisService()
