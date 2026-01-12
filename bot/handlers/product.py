from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InputMediaPhoto, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from filters.admin import IsAdmin
from utils.states import ProductStates, AdminStates
from database import (
    get_categories, get_categories_paginated, count_categories,
    get_products_paginated, count_products, get_product_details,
    add_product, add_product_link,
    update_product_description, update_product_name,
    delete_product, delete_product_link,
    update_link_position, save_cached_file_id
)
from keyboards.admin import (
    manager_kb, get_categories_delete_kb, get_products_order_kb
)
import math
import io

# We will need some new keyboards for product wizard
def get_skip_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="➡️ Пропустить")]],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def get_done_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="✅ Готово")]],
        resize_keyboard=True,
        one_time_keyboard=True
    )

# --- Router ---
def setup_product_router():
    router = Router()
    
    # --- ADD PRODUCT WIZARD ---
    
    # 1. Start: Select Category
    router.message.register(cmd_add_product_start, F.text == "➕ Добавить товар в категорию", IsAdmin(role=["founder", "admin"]))
    
    # Re-use category selection pagination from admin (needs to be adapted or duplicated if callbacks differ)
    # We will use a specific callback prefix 'add_prod_cat:' to avoid conflict
    router.callback_query.register(process_add_prod_cat_pagination, F.data.startswith("add_prod_cat_page:"), IsAdmin(role=["founder", "admin"]))
    router.callback_query.register(process_add_prod_cat_select, F.data.startswith("add_prod_cat:"), IsAdmin(role=["founder", "admin"]))
    router.callback_query.register(process_cancel_add_prod, F.data == "cancel_add_prod", IsAdmin(role=["founder", "admin"]))
    
    # 2. Input Name
    router.message.register(process_input_name, ProductStates.input_name, IsAdmin(role=["founder", "admin"]))
    
    # 3. Input Description
    router.message.register(process_input_desc, ProductStates.input_description, IsAdmin(role=["founder", "admin"]))
    
    # 4. Input Photos (Loop)
    router.message.register(process_input_photo, ProductStates.input_photo, IsAdmin(role=["founder", "admin"]))
    
    # 5. Input Links (Loop)
    router.message.register(process_input_link_name, ProductStates.input_link_name, IsAdmin(role=["founder", "admin"]))
    router.message.register(process_input_link_url, ProductStates.input_link_url, IsAdmin(role=["founder", "admin"]))
    
    # --- EDIT PRODUCT ---
    # TODO: Add edit handlers
    
    return router

async def cmd_add_product_start(message: Message, state: FSMContext):
    limit = 5
    cats = await get_categories_paginated(limit, 0)
    if not cats:
        await message.reply("⚠️ Сначала создайте категории.")
        return
        
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    # Custom KB for valid category selection logic
    def get_cat_kb(c_list, page, t_pages):
        kb = []
        for c in c_list:
            kb.append([InlineKeyboardButton(text=c['name'], callback_data=f"add_prod_cat:{c['id']}")])
        
        nav = []
        if page > 0: nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"add_prod_cat_page:{page-1}"))
        if t_pages > 1: nav.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
        if page < t_pages - 1: nav.append(InlineKeyboardButton(text="➡️", callback_data=f"add_prod_cat_page:{page+1}"))
        if nav: kb.append(nav)
        
        kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_add_prod")])
        return InlineKeyboardMarkup(inline_keyboard=kb)

    await state.set_state(ProductStates.select_category)
    await message.reply("📂 Выберите категорию для нового товара:", reply_markup=get_cat_kb(cats, 0, total_pages))

async def process_add_prod_cat_pagination(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    limit = 5
    offset = page * limit
    cats = await get_categories_paginated(limit, offset)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    def get_cat_kb(c_list, page, t_pages):
        kb = []
        for c in c_list:
            kb.append([InlineKeyboardButton(text=c['name'], callback_data=f"add_prod_cat:{c['id']}")])
        nav = []
        if page > 0: nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"add_prod_cat_page:{page-1}"))
        if t_pages > 1: nav.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
        if page < t_pages - 1: nav.append(InlineKeyboardButton(text="➡️", callback_data=f"add_prod_cat_page:{page+1}"))
        if nav: kb.append(nav)
        kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_add_prod")])
        return InlineKeyboardMarkup(inline_keyboard=kb)
        
    await callback_query.message.edit_reply_markup(reply_markup=get_cat_kb(cats, page, total_pages))
    await callback_query.answer()

async def process_add_prod_cat_select(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    await state.update_data(cat_id=cat_id)
    await state.set_state(ProductStates.input_name)
    await callback_query.message.delete()
    await callback_query.message.answer("📝 Введите <b>название</b> товара:", parse_mode="HTML", reply_markup=ReplyKeyboardRemove())
    await callback_query.answer()

async def process_cancel_add_prod(callback_query: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_input_name(message: Message, state: FSMContext):
    if not message.text: return
    await state.update_data(name=message.html_text) # Use html_text to preserve formatting if any (though usually name is simple)
    await state.set_state(ProductStates.input_description)
    await message.reply("📝 Введите <b>описание</b> товара (можно использовать форматирование):", parse_mode="HTML")

async def process_input_desc(message: Message, state: FSMContext):
    if not message.text: return
    await state.update_data(description=message.html_text)
    await state.set_state(ProductStates.input_photo)
    await state.set_state(ProductStates.input_photo)
    await message.reply("📸 Отправьте <b>фотографию</b> товара.\nНажмите 'Пропустить', если фото нет.", parse_mode="HTML", reply_markup=get_skip_kb())
    # Initialize photos list
    await state.update_data(photo=None)

async def process_input_photo(message: Message, state: FSMContext):
    
    if message.text and message.text.lower() in ["➡️ пропустить"]:
        # Skip photo step
        await state.set_state(ProductStates.input_link_name)
        await state.update_data(links=[])
        await message.reply("🔗 Теперь добавление ссылок (до 5).\nВведите <b>Название</b> первой ссылки (или 'Пропустить'):", parse_mode="HTML", reply_markup=get_skip_kb())
        return

    if message.photo:
        file_id = message.photo[-1].file_id
        await state.update_data(photo=file_id)
        
        # Auto-advance
        await state.set_state(ProductStates.input_link_name)
        await state.update_data(links=[])
        await message.reply("✅ Фото добавлено.\n🔗 Теперь добавление ссылок (до 5).\nВведите <b>Название</b> первой ссылки (или 'Пропустить'):", parse_mode="HTML", reply_markup=get_skip_kb())
    else:
        await message.reply("⚠️ Это не фото. Отправьте фото или нажмите 'Пропустить'.")

async def process_input_link_name(message: Message, state: FSMContext):
    if message.text and message.text.lower() in ["➡️ пропустить", "✅ готово"]:
        # Finish wizard -> SAVE
        await save_product(message, state)
        return

    link_name = message.text
    await state.update_data(temp_link_name=link_name)
    await state.set_state(ProductStates.input_link_url)
    await message.reply(f"🔗 Введите URL для ссылки '<b>{link_name}</b>':", parse_mode="HTML")

async def process_input_link_url(message: Message, state: FSMContext):
    url = message.text
    if not url.startswith("http"):
        await message.reply("⚠️ Ссылка должна начинаться с http:// или https://. Попробуйте еще раз:")
        return

    data = await state.get_data()
    links = data.get("links", [])
    link_name = data.get("temp_link_name")
    
    links.append({"name": link_name, "url": url})
    await state.update_data(links=links)
    
    if len(links) >= 5:
        await message.reply("⚠️ Достигнут лимит в 5 ссылок.")
        await save_product(message, state)
    else:
        await state.set_state(ProductStates.input_link_name)
        await message.reply(f"✅ Ссылка добавлена (всего {len(links)}).\nВведите название следующей ссылки или нажмите 'Готово':", reply_markup=get_done_kb())

async def save_product(message: Message, state: FSMContext):
    data = await state.get_data()
    cat_id = data.get("cat_id")
    name = data.get("name")
    desc = data.get("description")
    photo = data.get("photo")
    links = data.get("links", [])
    
    # Save to DB
    try:
        photo_blob = None
        if photo:
            # Download photo to bytes
            # We use the current bot (message.bot) which definitely sees the file
            f = await message.bot.download(photo)
            photo_blob = f.read()
            
        prod_id = await add_product(cat_id, name, desc, photo_blob=photo_blob)
        
        # Save source cache for current bot (optimization)
        if photo:
             await save_cached_file_id(prod_id, message.bot.token, photo)
            
        for link in links:
            await add_product_link(prod_id, link["name"], link["url"])
            
        await message.reply(f"✅ Товар <b>{name}</b> успешно добавлен!", parse_mode="HTML", reply_markup=manager_kb)
    except Exception as e:
        await message.reply(f"❌ Ошибка при сохранении: {e}", reply_markup=manager_kb)
        
    await state.set_state(AdminStates.menu)
