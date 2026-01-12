import asyncpg
import logging
from config import Config

DATABASE_URL = Config.DATABASE_URL

pool = None

async def get_pool():
    global pool
    if pool is None:
        pool = await asyncpg.create_pool(Config.DATABASE_URL, min_size=1, max_size=10)
    return pool

async def create_table():
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS bot_tokens (
                id SERIAL PRIMARY KEY,
                token TEXT UNIQUE NOT NULL
            )
        ''')
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS admins (
                id SERIAL PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                role TEXT DEFAULT 'admin'
            )
        ''')
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id SERIAL PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                position INT DEFAULT 0
            )
        ''')
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                category_id INTEGER REFERENCES categories(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                description TEXT,
                price DECIMAL(10, 2) DEFAULT 0,
                photo_blob BYTEA,
                position INT DEFAULT 0
            )
        ''')

        await conn.execute('''
            CREATE TABLE IF NOT EXISTS product_links (
                id SERIAL PRIMARY KEY,
                product_id INTEGER REFERENCES products(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                position INT DEFAULT 0
            )
        ''')
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                language_code TEXT,
                is_premium BOOLEAN DEFAULT FALSE,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS user_bots (
                user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
                bot_token TEXT REFERENCES bot_tokens(token) ON DELETE CASCADE,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, bot_token)
            )
        ''')
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS product_media_cache (
                product_id INTEGER,
                bot_token TEXT,
                file_id TEXT,
                PRIMARY KEY (product_id, bot_token)
            )
        ''')

async def upsert_user(user, bot_token: str) -> bool:
    p = await get_pool()
    async with p.acquire() as conn:
        # Check if user exists to return is_new
        user_exists = await conn.fetchval('SELECT 1 FROM users WHERE user_id = $1', user.id)
        is_new = user_exists is None

        # 1. Update/Insert User info
        await conn.execute('''
            INSERT INTO users (user_id, username, first_name, last_name, language_code, is_premium, last_active)
            VALUES ($1, $2, $3, $4, $5, $6, CURRENT_TIMESTAMP)
            ON CONFLICT (user_id) DO UPDATE SET
                username = EXCLUDED.username,
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                language_code = EXCLUDED.language_code,
                is_premium = EXCLUDED.is_premium,
                last_active = CURRENT_TIMESTAMP
        ''', user.id, user.username, user.first_name, user.last_name, user.language_code, user.is_premium)
        
        # 2. Link user to bot
        await conn.execute('''
            INSERT INTO user_bots (user_id, bot_token)
            VALUES ($1, $2)
            ON CONFLICT (user_id, bot_token) DO NOTHING
        ''', user.id, bot_token)
        
        return is_new

async def get_users_for_export(bot_token: str = None):
    p = await get_pool()
    async with p.acquire() as conn:
        if bot_token:
            # Users for a specific bot
            return await conn.fetch('''
                SELECT u.* FROM users u
                JOIN user_bots ub ON u.user_id = ub.user_id
                WHERE ub.bot_token = $1
                ORDER BY u.first_seen DESC
            ''', bot_token)
        else:
            # All unique users with bot list (tokens)
            return await conn.fetch('''
                SELECT u.*, ARRAY_AGG(ub.bot_token) as joined_bots
                FROM users u
                LEFT JOIN user_bots ub ON u.user_id = ub.user_id
                GROUP BY u.user_id
                ORDER BY u.first_seen DESC
            ''')





async def add_token(token: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('INSERT INTO bot_tokens (token) VALUES ($1) ON CONFLICT (token) DO NOTHING', token)

async def remove_token(token: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('DELETE FROM bot_tokens WHERE token = $1', token)

async def add_admin(user_id: int, role: str = 'admin'):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('''
            INSERT INTO admins (user_id, role) 
            VALUES ($1, $2) 
            ON CONFLICT (user_id) DO UPDATE SET role = EXCLUDED.role
        ''', user_id, role)

async def add_category(name: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('INSERT INTO categories (name) VALUES ($1) ON CONFLICT (name) DO NOTHING', name)

async def count_users() -> int:
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchval('SELECT COUNT(*) FROM users')

async def get_users_paginated(limit: int, offset: int) -> list:
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetch('SELECT * FROM users ORDER BY first_seen DESC LIMIT $1 OFFSET $2', limit, offset)

async def search_users(query: str, limit: int, offset: int) -> list:
    pattern = f"%{query}%"
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetch('''
            SELECT * FROM users 
            WHERE (username ILIKE $1 OR first_name ILIKE $1 OR CAST(user_id AS TEXT) ILIKE $1)
            ORDER BY first_seen DESC LIMIT $2 OFFSET $3
        ''', pattern, limit, offset)

async def count_search_users(query: str) -> int:
    pattern = f"%{query}%"
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchval('''
            SELECT COUNT(*) FROM users 
            WHERE (username ILIKE $1 OR first_name ILIKE $1 OR CAST(user_id AS TEXT) ILIKE $1)
        ''', pattern)

async def get_categories():
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetch('SELECT * FROM categories ORDER BY position ASC, id ASC')

async def get_categories_paginated(limit: int, offset: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetch('''
            SELECT * FROM categories 
            ORDER BY position ASC, id ASC 
            LIMIT $1 OFFSET $2
        ''', limit, offset)

async def count_categories():
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchval('SELECT COUNT(*) FROM categories')

async def get_products_paginated(category_id: int, limit: int, offset: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetch('''
            SELECT p.id, p.category_id, p.name, p.description, p.price, p.position, 
                   (SELECT COUNT(*) FROM product_links WHERE product_id = p.id) as link_count 
            FROM products p 
            WHERE category_id = $1 
            ORDER BY position ASC, id ASC 
            LIMIT $2 OFFSET $3
        ''', category_id, limit, offset)

async def count_products(category_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchval('SELECT COUNT(*) FROM products WHERE category_id = $1', category_id)

async def get_category_by_id(category_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchrow('SELECT * FROM categories WHERE id = $1', category_id)

async def add_category(name: str):
    """Add a new category with auto-assigned position (max + 1)"""
    p = await get_pool()
    async with p.acquire() as conn:
        # Get the current max position
        max_pos = await conn.fetchval('SELECT COALESCE(MAX(position), -1) FROM categories')
        new_position = max_pos + 1
        await conn.execute(
            'INSERT INTO categories (name, position) VALUES ($1, $2)',
            name, new_position
        )

async def reset_category_positions():
    """Reset all category positions to sequential values (0, 1, 2, ...)"""
    p = await get_pool()
    async with p.acquire() as conn:
        # Get all categories ordered by current position, then by id
        categories = await conn.fetch('SELECT id FROM categories ORDER BY position, id')
        # Update each with new sequential position
        for idx, cat in enumerate(categories):
            await conn.execute('UPDATE categories SET position = $1 WHERE id = $2', idx, cat['id'])

async def reset_product_positions():
    """Reset all product positions within each category to sequential values"""
    p = await get_pool()
    async with p.acquire() as conn:
        # Get all unique category IDs
        cat_ids = await conn.fetch('SELECT DISTINCT category_id FROM products')
        for cat_row in cat_ids:
            cat_id = cat_row['category_id']
            # Get products for this category
            products = await conn.fetch(
                'SELECT id FROM products WHERE category_id = $1 ORDER BY position, id',
                cat_id
            )
            # Update each with new sequential position
            for idx, prod in enumerate(products):
                await conn.execute(
                    'UPDATE products SET position = $1 WHERE id = $2',
                    idx, prod['id']
                )

async def add_product(category_id: int, name: str, description: str = None, price: float = 0, photo_blob: bytes = None) -> int:
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchval('''
            INSERT INTO products (category_id, name, description, price, position, photo_blob)
            VALUES ($1, $2, $3, $4, (SELECT COALESCE(MAX(position), -1) + 1 FROM products WHERE category_id = $1), $5)
            RETURNING id
        ''', category_id, name, description, price, photo_blob)

async def update_product_description(product_id: int, description: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE products SET description = $1 WHERE id = $2', description, product_id)



async def add_product_link(product_id: int, name: str, url: str):
    p = await get_pool()
    async with p.acquire() as conn:
        # Auto-position
        pos = await conn.fetchval('SELECT COALESCE(MAX(position), -1) + 1 FROM product_links WHERE product_id = $1', product_id)
        await conn.execute('INSERT INTO product_links (product_id, name, url, position) VALUES ($1, $2, $3, $4)', product_id, name, url, pos)

async def get_cached_file_id(product_id: int, bot_token: str):
    p = await get_pool()
    async with p.acquire() as conn:
        # We assume table 'product_media_cache' exists
        return await conn.fetchval('SELECT file_id FROM product_media_cache WHERE product_id = $1 AND bot_token = $2', product_id, bot_token)

async def get_source_file_info(product_id: int):
    # Deprecated/Unused with BLOB strategy, but keeping signature valid or removing
    pass

async def get_product_blob(product_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchval('SELECT photo_blob FROM products WHERE id = $1', product_id)

async def save_cached_file_id(product_id: int, bot_token: str, file_id: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('''
            INSERT INTO product_media_cache (product_id, bot_token, file_id) 
            VALUES ($1, $2, $3)
            ON CONFLICT (product_id, bot_token) DO UPDATE SET file_id = EXCLUDED.file_id
        ''', product_id, bot_token, file_id)

async def delete_cached_file_id(product_id: int, bot_token: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('DELETE FROM product_media_cache WHERE product_id = $1 AND bot_token = $2', product_id, bot_token)

async def get_product_details(product_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        product = await conn.fetchrow('SELECT * FROM products WHERE id = $1', product_id)
        if not product: return None
        links = await conn.fetch('SELECT * FROM product_links WHERE product_id = $1 ORDER BY position ASC, id ASC', product_id)
        return {"product": product, "links": links}

async def get_product_links(product_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetch('SELECT * FROM product_links WHERE product_id = $1 ORDER BY position ASC, id ASC', product_id)



async def delete_product_link(link_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('DELETE FROM product_links WHERE id = $1', link_id)

async def update_link_position(link_id: int, position: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE product_links SET position = $1 WHERE id = $2', position, link_id)

async def update_link_name(link_id: int, new_name: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE product_links SET name = $1 WHERE id = $2', new_name, link_id)

async def delete_category(category_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('DELETE FROM categories WHERE id = $1', category_id)

async def delete_product(product_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('DELETE FROM products WHERE id = $1', product_id)

async def remove_admin(user_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('DELETE FROM admins WHERE user_id = $1', user_id)

async def update_category_name(category_id: int, new_name: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE categories SET name = $1 WHERE id = $2', new_name, category_id)

async def update_category_position(category_id: int, position: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE categories SET position = $1 WHERE id = $2', position, category_id)

async def update_product_name(product_id: int, new_name: str):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE products SET name = $1 WHERE id = $2', new_name, product_id)

async def update_product_position(product_id: int, position: int):
    p = await get_pool()
    async with p.acquire() as conn:
        await conn.execute('UPDATE products SET position = $1 WHERE id = $2', position, product_id)

async def get_users_for_mailing(target_token: str = None):
    p = await get_pool()
    async with p.acquire() as conn:
        if target_token:
            return await conn.fetch("SELECT user_id, bot_token FROM user_bots WHERE bot_token = $1", target_token)
        else:
            return await conn.fetch("SELECT user_id, bot_token FROM user_bots")

async def get_link_by_id(link_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchrow('SELECT * FROM product_links WHERE id = $1', link_id)

async def get_adjacent_link(product_id: int, current_pos: int, direction: str):
    p = await get_pool()
    async with p.acquire() as conn:
        if direction == 'up':
             return await conn.fetchrow('SELECT * FROM product_links WHERE product_id=$1 AND position < $2 ORDER BY position DESC LIMIT 1', product_id, current_pos)
        else:
             return await conn.fetchrow('SELECT * FROM product_links WHERE product_id=$1 AND position > $2 ORDER BY position ASC LIMIT 1', product_id, current_pos)

async def get_product_by_id(product_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        return await conn.fetchrow('SELECT * FROM products WHERE id = $1', product_id)

async def get_adjacent_product(category_id: int, current_pos: int, direction: str, current_id: int = None):
    p = await get_pool()
    async with p.acquire() as conn:
        if direction == "up":
            if current_id is not None:
                return await conn.fetchrow('''
                    SELECT id, category_id, name, description, price, position FROM products 
                    WHERE category_id = $1 AND (position < $2 OR (position = $2 AND id < $3)) 
                    ORDER BY position DESC, id DESC LIMIT 1
                ''', category_id, current_pos, current_id)
            else:
                return await conn.fetchrow('SELECT id, category_id, name, description, price, position FROM products WHERE category_id = $1 AND position < $2 ORDER BY position DESC LIMIT 1', category_id, current_pos)
        else:
            if current_id is not None:
                return await conn.fetchrow('''
                    SELECT id, category_id, name, description, price, position FROM products 
                    WHERE category_id = $1 AND (position > $2 OR (position = $2 AND id > $3)) 
                    ORDER BY position ASC, id ASC LIMIT 1
                ''', category_id, current_pos, current_id)
            else:
                return await conn.fetchrow('SELECT id, category_id, name, description, price, position FROM products WHERE category_id = $1 AND position > $2 ORDER BY position ASC LIMIT 1', category_id, current_pos)

async def get_user_details(user_id: int):
    p = await get_pool()
    async with p.acquire() as conn:
        user = await conn.fetchrow('SELECT * FROM users WHERE user_id = $1', user_id)
        bots = await conn.fetch('SELECT bot_token, joined_at FROM user_bots WHERE user_id = $1', user_id)
        return {"user": user, "bots": bots}

from services.redis import redis_client

async def sync_env_to_db():
    # 1. Sync Config -> DB
    if Config.BOT_TOKEN:
        await add_token(Config.BOT_TOKEN)
    
    for admin_id in Config.ADMIN_IDS:
        await add_admin(int(admin_id), role='founder')
        
    # 2. Sync DB -> Redis Cache
    await redis_client.delete("admins") # Clear old Set type to avoid WRONGTYPE error
    p = await get_pool()
    async with p.acquire() as conn:
        # Load Tokens
        tokens = await conn.fetch('SELECT token FROM bot_tokens')
        for row in tokens:
            await redis_client.add_to_set("bot_tokens", row['token'])
            
        # Load Admins & Roles
        admins = await conn.fetch('SELECT user_id, role FROM admins')
        for row in admins:
            await redis_client.hset("admins", str(row['user_id']), row['role'])
