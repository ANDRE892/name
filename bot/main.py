import asyncio
import logging
from aiogram import Dispatcher

from database import create_table, sync_env_to_db
from managers.bot_manager import BotManager

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

async def main():
    await create_table()
    await sync_env_to_db()

    # --- DEV: SEED DATABASE ---
    from seeds_gen import seed_db
    logging.info("STARTING DATABASE SEEDING...")
    await seed_db()
    logging.info("DATABASE SEEDING COMPLETED")
    # --------------------------
    
    # Initialize Manager (it will create its own Dispatchers for each bot)
    manager = BotManager()
    
    # Start all bots stored in DB
    await manager.start_all_bots()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped!")
