from aiogram import Router, Bot, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from services.redis import redis_client
from utils.commands import update_user_commands
from keyboards.admin import founder_kb, manager_kb, moderator_kb
from keyboards.user import start_inline_kb, get_categories_keyboard, get_products_keyboard, get_product_view_kb
import logging
import math
from aiogram.fsm.context import FSMContext
from utils.states import AdminStates

from database import (
    upsert_user, get_categories_paginated, count_categories, 
    get_products_paginated, count_products, get_category_by_id,
    get_product_details, # Needed for navigation queries or helper
    get_cached_file_id, save_cached_file_id, delete_cached_file_id,
    get_adjacent_product, get_product_by_id
)
from config import Config
from aiogram.types import BufferedInputFile
import io

async def cmd_start(message: Message, bot: Bot, state: FSMContext):
    user_id = str(message.from_user.id)
    # 1. Log user and check if new
    is_new = await upsert_user(message.from_user, bot.token)
    
    # 2. Check role
    role = await redis_client.hget("admins", user_id)
    await update_user_commands(bot, message.from_user.id, role)
    
    # Admin Panel & Role (First)
    reply_kb = None
    role_name = None
    if role == 'founder': 
        reply_kb = founder_kb
        role_name = "Основатель"
    elif role == 'co_founder':
        # Explicit check to ensure correct keyboard
        reply_kb = founder_kb
        role_name = "Со-Основатель"
    elif role == 'admin':  
        reply_kb = manager_kb
        role_name = "Администратор"
    elif role == 'moderator': 
        reply_kb = moderator_kb
        role_name = "Модератор"
        
    if reply_kb:
        await state.set_state(AdminStates.menu)
        await message.answer(f"👮‍♂️ Ваша роль: <b>{role_name}</b>\n🛠 Панель управления доступна в меню:", reply_markup=reply_kb, parse_mode="HTML")

    # 3. Welcome Message (ONLY for first start)
    if is_new:
        welcome_text = (
            f"👋 Привет, <b>{message.from_user.first_name}</b>!\n\n"
            "Добро пожаловать в нашего бота. Здесь вы найдете лучшие предложения и сервис.\n\n"
        )
        await message.answer(welcome_text, parse_mode="HTML")
    
    # 4. Show Categories (Always)
    limit = 10
    categories = await get_categories_paginated(limit, 0)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    kb = get_categories_keyboard(categories, 0, total_pages)

    if not categories:
        await message.answer(
            "📂 <b>Список категорий товаров пуст.</b>", 
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "📂 <b>Список категорий товаров:</b>", 
            parse_mode="HTML", 
            reply_markup=kb
        )

async def process_cat_pagination(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    limit = 10
    offset = page * limit
    
    categories = await get_categories_paginated(limit, offset)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    kb = get_categories_keyboard(categories, page, total_pages)
    await callback_query.message.edit_reply_markup(reply_markup=kb)
    await callback_query.answer()

async def process_category_select(callback_query: CallbackQuery):
    category_id = int(callback_query.data.split(":")[1])
    limit = 10
    
    products = await get_products_paginated(category_id, limit, 0)
    
    if not products:
        await callback_query.answer("⚠️ В этой категории пока нет товаров.", show_alert=True)
        return
    total_count = await count_products(category_id)
    total_pages = math.ceil(total_count / limit)
    
    category = await get_category_by_id(category_id)
    cat_name = category['name'] if category else "Категория"
    
    kb = get_products_keyboard(products, category_id, 0, total_pages)
    await callback_query.message.edit_text(
        f"📦 <b>{cat_name}</b>\n\nВыберите товар:", 
        parse_mode="HTML", 
        reply_markup=kb
    )
    await callback_query.answer()

async def process_product_pagination(callback_query: CallbackQuery):
    # Format: prod_page:cat_id:page
    _, category_id, page = callback_query.data.split(":")
    category_id = int(category_id)
    page = int(page)
    limit = 10
    offset = page * limit
    
    products = await get_products_paginated(category_id, limit, offset)
    total_count = await count_products(category_id)
    total_pages = math.ceil(total_count / limit)
    
    kb = get_products_keyboard(products, category_id, page, total_pages)
    await callback_query.message.edit_reply_markup(reply_markup=kb)
    await callback_query.answer()

async def process_back_to_cats(callback_query: CallbackQuery):
    limit = 10
    categories = await get_categories_paginated(limit, 0)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    kb = get_categories_keyboard(categories, 0, total_pages)
    if not categories:
        await callback_query.message.edit_text(
            "📂 <b>Список категорий товаров пуст.</b>", 
            parse_mode="HTML"
        )
    else:
        await callback_query.message.edit_text(
            "📂 <b>Список категорий товаров:</b>", 
            parse_mode="HTML", 
            reply_markup=kb
        )
    await callback_query.answer()

async def show_product_details(message_or_callback, product_id: int, is_callback=True):
    # Fetch details
    data = await get_product_details(product_id)
    if not data:
        if is_callback: await message_or_callback.answer("❌ Товар не найден.", show_alert=True)
        return

    prod = data["product"]
    photo_blob = prod.get("photo_blob") # Bytes from DB
    links = data["links"]   # list of {name, url}
    cat_id = prod["category_id"]
    
    # Navigation Logic: Find prev/next IDs in same category
    # UP = Prev, DOWN = Next in our semantic
    prev_row = await get_adjacent_product(cat_id, prod['position'], "up", current_id=prod['id'])
    next_row = await get_adjacent_product(cat_id, prod['position'], "down", current_id=prod['id'])
        
    has_prev = prev_row is not None
    prev_id = prev_row['id'] if prev_row else None
    has_next = next_row is not None
    next_id = next_row['id'] if next_row else None
    
    # Construct Text
    text = f"<b>{prod['name']}</b>\n\n"
    if prod['description']:
        text += f"{prod['description']}\n\n"
    
    # Add Price if > 0
    if prod['price'] and prod['price'] > 0:
         text += f"💰 Цена: {prod['price']} ₽"

    kb = get_product_view_kb(product_id, cat_id, links, has_prev, has_next)
    
    # Handling Navigation callbacks manually in KB generator logic
    # We need to pass data to KB to generate correct callback_data
    # Actually, we passed 'has_prev' bools. 
    # But wait, KB button needs TARGET ID.
    # The KB function signature I made: (product_id, category_id, links, has_prev, has_next)
    # It generates callbacks: view_prod_prev:{cat}:{curr_id}
    # So the handler must calculate the PREV ID based on curr_id.
    # My helper calculated it here. 
    # Let's adjust logic:
    # 1. Option A: Pass target IDs to KB.
    # 2. Option B: Handler calculates targets.
    # User requested: "(inline button) - forward and back)".
    # I will stick to Option B (Handler calculates) to keep KB simple signatures or mod KB.
    # Let's Modify KB signature slightly? No, I can't edit unrelated file easily now.
    # I will let the handler `process_view_prod_nav` Calculate the neighbor ID again. 
    # It's a bit redundant DB call but safe.
    
    msg = message_or_callback.message if is_callback else message_or_callback
    
    current_token = msg.bot.token
    
    if photo_blob:
        # 1. Try Cache
        cached_id = await get_cached_file_id(prod['id'], current_token)
        sent_msg = None
        
        async def try_send(media):
            if is_callback:
                try: await msg.delete() 
                except: pass
                return await msg.answer_photo(media, caption=text, parse_mode="HTML", reply_markup=kb)
            else:
                return await msg.answer_photo(media, caption=text, parse_mode="HTML", reply_markup=kb)
                
        if cached_id:
            try:
                sent_msg = await try_send(cached_id)
            except Exception as e:
                # Cache invalid
                logging.warning(f"Cached photo failed ({e}), retrying download...")
                await delete_cached_file_id(prod['id'], current_token)
                cached_id = None
        
        if not sent_msg and not cached_id:
            # Cache Miss -> Send BLOB from DB
            try:
                media = BufferedInputFile(photo_blob, filename="product.jpg")
                sent_msg = await try_send(media)
                
                # Update Cache
                if sent_msg and sent_msg.photo:
                     await save_cached_file_id(prod['id'], current_token, sent_msg.photo[-1].file_id)
            except Exception as e:
                 logging.error(f"Failed to send blob: {e}")
                 
        if not sent_msg:
             # Fallback
             if is_callback:
                try: await msg.delete() 
                except: pass
             await msg.answer(text, parse_mode="HTML", reply_markup=kb)
    else:
        # No photo
        if is_callback:
            try: await msg.delete()
            except: pass
            await msg.answer(text, parse_mode="HTML", reply_markup=kb)
        else:
            await msg.answer(text, parse_mode="HTML", reply_markup=kb)

async def process_product_select(callback_query: CallbackQuery):
    product_id = int(callback_query.data.split(":")[1])
    # await callback_query.answer(f"Вы выбрали товар ID: {product_id}", show_alert=True)
    await show_product_details(callback_query, product_id)
    await callback_query.answer()

async def process_view_prod_nav(callback_query: CallbackQuery):
    # data: view_prod_prev:cat_id:current_id
    parts = callback_query.data.split(":")
    direction = parts[0] # view_prod_prev or view_prod_next
    cat_id = int(parts[1])
    eff_id = int(parts[2]) # ID of the product currently viewed
    
    # Calculate Target ID - using database helper
    # We need current position again.
    curr_prod = await get_product_by_id(eff_id)
         
    if not curr_prod:
         await callback_query.answer("Товар не найден", show_alert=True)
         return
             
    curr_pos = curr_prod['position']
    
    adj_dir = "up" if "prev" in direction else "down"
    row = await get_adjacent_product(cat_id, curr_pos, adj_dir, current_id=eff_id)
            
    if row:
        target_id = row['id']
        await show_product_details(callback_query, target_id)
    else:
        await callback_query.answer("Больше нет товаров в этом направлении.", show_alert=True)

async def process_back_to_main_menu(callback_query: CallbackQuery):
    await callback_query.message.delete() # Clean up product view
    # Send Main Menu
    # Reuse cmd_start logic or similar
    # But start is specific. Let's just send Categories (Main Screen)
    limit = 10
    categories = await get_categories_paginated(limit, 0)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    kb = get_categories_keyboard(categories, 0, total_pages)
    await callback_query.message.answer("📂 <b>Список категорий товаров:</b>", parse_mode="HTML", reply_markup=kb)
    await callback_query.answer()

async def callback_test_handler(callback_query: CallbackQuery):
    await callback_query.answer() # Answer callback to remove loading state
    await callback_query.message.answer("тест пройден")

# Factory function
def setup_user_router() -> Router:
    router = Router()
    router.message.register(cmd_start, Command("start"))
    router.callback_query.register(process_cat_pagination, F.data.startswith("cat_page:"))
    router.callback_query.register(process_category_select, F.data.startswith("select_cat:"))
    router.callback_query.register(process_product_pagination, F.data.startswith("prod_page:"))
    router.callback_query.register(process_back_to_cats, F.data == "back_to_cats")
    router.callback_query.register(process_product_select, F.data.startswith("select_prod:"))
    router.callback_query.register(process_view_prod_nav, F.data.startswith("view_prod_prev:"))
    router.callback_query.register(process_view_prod_nav, F.data.startswith("view_prod_next:"))
    router.callback_query.register(process_back_to_main_menu, F.data == "back_to_main_menu")
    router.callback_query.register(callback_test_handler, F.data == "test_callback")
    
    # Catch-all for text messages (must be last)
    router.message.register(cmd_start, F.text)
    
    return router
