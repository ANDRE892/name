import asyncio
import asyncpg
import random
import string
import logging
import base64
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SEEDS")

# 1x1 Pixel Red Dot (PNG)
DUMMY_IMG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKwMIQAAAABJRU5ErkJggg=="
DUMMY_IMG_BYTES = base64.b64decode(DUMMY_IMG_B64)

def random_string(length=10):
    letters = string.ascii_lowercase
    return ''.join(random.choice(letters) for i in range(length))

def random_name():
    first = ["Red", "Blue", "Green", "Super", "Mega", "Ultra", "Fast", "Slow", "Cool", "Hot"]
    second = ["Car", "Bike", "Phone", "Laptop", "Mouse", "Screen", "Key", "Wallet", "Bag", "Shoe"]
    return f"{random.choice(first)} {random.choice(second)} {random.randint(100,999)}"

async def seed_db():
    logger.info(f"Connecting to DB: {Config.DATABASE_URL.split('@')[1] if '@' in Config.DATABASE_URL else '...'}")
    pool = await asyncpg.create_pool(Config.DATABASE_URL)
    
    async with pool.acquire() as conn:
        logger.info("--- Starting Full Seeding ---")

        # 1. Categories (50)
        logger.info("Generating Categories...")
        categories = []
        for i in range(50):
            cat_name = f"Category {random_string(5).capitalize()} {i}"
            categories.append((cat_name, i))
        
        await conn.executemany('''
            INSERT INTO categories (name, position) VALUES ($1, $2)
            ON CONFLICT (name) DO NOTHING
        ''', categories)
        
        # Get category IDs
        cat_ids = await conn.fetch("SELECT id FROM categories")
        cat_ids = [r['id'] for r in cat_ids]
        
        # 2. Products (2000) with Photos
        product_ids = []
        if cat_ids:
            logger.info("Generating Products with Photos...")
            products = []
            for i in range(2000):
                cat_id = random.choice(cat_ids)
                name = random_name()
                desc = f"Features: {random_string(20)}\nCondition: New\nRef: {i}"
                price = round(random.uniform(10.0, 5000.0), 2)
                products.append((cat_id, name, desc, price, i, DUMMY_IMG_BYTES))
            
            # Using RETURNING id to create links later
            # executemany doesn't support RETURNING easily with asyncpg in one go for fetching
            # So we stick to simple insert and then fetch ids
            await conn.executemany('''
                INSERT INTO products (category_id, name, description, price, position, photo_blob) 
                VALUES ($1, $2, $3, $4, $5, $6)
            ''', products)
            
            # Fetch all product IDs for linking
            rows = await conn.fetch("SELECT id FROM products")
            product_ids = [r['id'] for r in rows]
            logger.info("Products inserted.")

        # 3. Product Links
        if product_ids:
            logger.info("Generating Product Links...")
            links = []
            for pid in product_ids:
                # 1-3 links per product
                for j in range(random.randint(1, 3)):
                    link_name = f"Buy on {random.choice(['Amazon', 'eBay', 'AliExpress'])}"
                    url = f"https://example.com/product/{pid}/{j}"
                    links.append((pid, link_name, url, j))
            
            await conn.executemany('''
                INSERT INTO product_links (product_id, name, url, position)
                VALUES ($1, $2, $3, $4)
            ''', links)
            logger.info("Product Links inserted.")

        # 4. Users (10000)
        logger.info("Generating Users...")
        users = []
        user_ids_list = []
        for i in range(10000):
            uid = 1000000 + i
            user_ids_list.append(uid)
            uname = f"user_{i}"
            fname = f"User{i}"
            lname = "Test"
            lang = "ru" if i % 2 == 0 else "en"
            is_prem = i % 10 == 0 
            users.append((uid, uname, fname, lname, lang, is_prem))
        
        await conn.executemany('''
            INSERT INTO users (user_id, username, first_name, last_name, language_code, is_premium)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (user_id) DO NOTHING
        ''', users)
        
        # 5. Admins
        logger.info("Generating Admins...")
        # Pick 5 random users to be admins
        random_admins = random.sample(user_ids_list, 5)
        admin_data = [(uid, 'admin') for uid in random_admins]
        # Add a specific known admin if needed, e.g. for testing
        
        await conn.executemany('''
            INSERT INTO admins (user_id, role) VALUES ($1, $2)
            ON CONFLICT (user_id) DO NOTHING
        ''', admin_data)
        logger.info(f"Admins inserted: {random_admins}")

        # 6. User Bots
        bot_tokens = await conn.fetch("SELECT token FROM bot_tokens")
        if bot_tokens:
            token = bot_tokens[0]['token']
            logger.info(f"Linking users to bot {token[:10]}...")
            user_bots = []
            for i in range(5000):
                uid = 1000000 + i
                user_bots.append((uid, token))
            
            await conn.executemany('''
                INSERT INTO user_bots (user_id, bot_token)
                VALUES ($1, $2)
                ON CONFLICT (user_id, bot_token) DO NOTHING
            ''', user_bots)
        
        logger.info("--- DONE ---")

    await pool.close()

if __name__ == "__main__":
    asyncio.run(seed_db())
