import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramRetryAfter, TelegramNetworkError
from aiohttp import ClientConnectorError
from database import add_token, remove_token
from services.redis import redis_client

logger = logging.getLogger(__name__)

from handlers.admin_legacy import setup_admin_router
from handlers.user import setup_user_router
from handlers.product import setup_product_router
from middlewares.media_group import AlbumMiddleware

from config import Config
from aiogram.fsm.storage.redis import RedisStorage
from utils.commands import set_default_commands
import json

class BotManager:
    def __init__(self):
        self.bot_tasks: dict[str, tuple[asyncio.Task, Bot]] = {}
        self.tokens = set()
        # Configure FSM Storage with 7-day TTL
        self.storage = RedisStorage.from_url(
            Config.REDIS_URL,
            state_ttl=604800,  # 7 days
            data_ttl=604800    # 7 days
        )

    async def create_bot(self, token: str):
        if token in self.tokens:
            logging.info(f"Бот с токеном {token[:10]}... уже запущен.")
            return

        try:
            bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
            bot_me = await bot.get_me()
            
            # Metadata for UI
            metadata = {
                "first_name": bot_me.first_name,
                "username": bot_me.username
            }
            await redis_client.hset("bots_metadata", token, json.dumps(metadata))
            
            self.tokens.add(token)
            await add_token(token)
            await redis_client.add_to_set("bot_tokens", token)
            
            bot_logger = logging.getLogger(f"Bot-{token[:10]}")
            
            # Set default commands (Menu)
            await set_default_commands(bot)
            
            # Create a FRESH Dispatcher for each bot
            dp = Dispatcher(storage=self.storage)
            # Outer middleware for media groups
            dp.message.outer_middleware(AlbumMiddleware())
            
            dp.include_router(setup_product_router())
            dp.include_router(setup_admin_router())
            dp.include_router(setup_user_router())
            
            workflow_data = {"bot_manager": self}
            task = asyncio.create_task(self._run_custom_polling(dp, bot, bot_logger, workflow_data))
            self.bot_tasks[token] = {"task": task, "bot": bot}
            logger.info(f"Бот {bot_me.username} успешно запущен!")
            return True, bot_me.username
        except Exception as e:
            logger.error(f"Ошибка при запуске бота {token[:5]}...: {e}")
            return False, str(e)

    async def remove_bot(self, token: str):
        if token not in self.tokens:
            logging.info(f"Бот с токеном {token[:10]}... не найден.")
            return False
        
        data = self.bot_tasks.get(token)
        if data:
            task = data["task"]
            bot = data["bot"]
            
            logger.info(f"Остановка бота {token[:10]}...")
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            del self.bot_tasks[token]
        
        self.tokens.remove(token)
        await remove_token(token)
        await redis_client.remove_from_set("bot_tokens", token)
        await redis_client.hdel("bots_metadata", token)
        logger.info(f"Бот {token[:10]}... остановлен.")
        return True

    async def _run_custom_polling(self, dp, bot, logger, workflow_data):
        logger.info("Starting custom polling loop...")
        offset = 0
        try:
            # Check self.tokens to allow "soft" stopping by removing token from set
            while bot.token in self.tokens:
                try:
                    # Explicit short timeout to check cancellation frequently
                    # Explicitly request updates we care about
                    allowed = ["message", "callback_query"]
                    updates = await bot.get_updates(offset=offset, timeout=10, allowed_updates=allowed)
                    if updates:
                        for update in updates:
                            offset = update.update_id + 1
                            # Concurrent processing is MUST for AlbumMiddleware/Grouping
                            asyncio.create_task(dp.feed_update(bot, update, **workflow_data))
                except asyncio.CancelledError:
                    logger.info(f"Polling task cancelled for bot {bot.token[:5]}...")
                    raise
                except TelegramRetryAfter as e:
                    logger.warning(f"Flood control for bot {bot.token[:10]}. Sleeping for {e.retry_after} seconds.")
                    await asyncio.sleep(e.retry_after + 1)
                except (TelegramNetworkError, ClientConnectorError) as e:
                    logger.warning(f"Network error for bot {bot.token[:10]}: {e}. Retrying in 5s...")
                    await asyncio.sleep(5)
                except Exception as e:
                    import traceback
                    tb = traceback.format_exc()
                    logger.error(f"CRITICAL Error in polling loop for bot {bot.token[:10]}:\n{e}\nTraceback:\n{tb}")
                    await asyncio.sleep(5)
            logger.info("Token removed from active list, stopping polling.")
        finally:
            logger.info("Closing bot session...")
            await bot.session.close()

    async def start_all_bots(self):
        # Redis-First: Load tokens from Cache
        tokens = await redis_client.get_set_members("bot_tokens")
        for token in tokens:
            await self.create_bot(token)
        if not tokens:
            logging.warning("Нет токенов в БД.")
        
        # Keep main loop alive
        while True:
            await asyncio.sleep(3600)
