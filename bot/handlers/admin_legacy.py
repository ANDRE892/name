from aiogram import Router, F, Bot
from aiogram.filters import Command, StateFilter
from aiogram.enums import ChatAction
from aiogram.types import Message, CallbackQuery, InputMediaPhoto, InputMediaVideo, InputMediaAudio, InputMediaDocument, FSInputFile, BufferedInputFile
from aiogram.fsm.context import FSMContext
from filters.admin import IsAdmin
from services.redis import redis_client
from utils.states import AdminStates, DevStates, ManagementStates
import json
import math
import logging
import os
import io
from typing import TYPE_CHECKING, List
from config import Config
from services.export_service import ExportService

if TYPE_CHECKING:
    from managers.bot_manager import BotManager

from keyboards.admin import (
    admin_panel_kb, add_menu_kb, delete_menu_kb, change_menu_kb, 
    order_menu_kb, name_menu_kb, view_menu_kb, founder_kb, 
    manager_kb, moderator_kb, choose_user_kb, get_admin_role_kb,
    get_admins_delete_kb, management_kb, management_admin_kb, bot_management_kb,
    admin_management_kb, export_target_kb, export_format_kb,
    get_bots_delete_kb, cancel_bot_add_kb, export_scope_kb, get_bots_selection_kb,
    get_categories_order_kb, get_products_order_kb, get_cat_sel_for_prod_order_kb,
    get_categories_delete_kb, get_categories_rename_kb, get_products_rename_kb,
    get_categories_delete_kb, get_categories_rename_kb, get_products_rename_kb,
    get_cat_delete_confirm_kb,
    get_cat_sel_for_prod_rename_kb, get_users_list_kb,
    get_cat_sel_for_add_link_kb, get_prod_sel_for_add_link_kb,
    get_cat_sel_for_prod_delete_kb, get_prod_sel_for_delete_kb, get_prod_delete_confirm_kb,
    get_cat_sel_for_del_link_kb, get_prod_sel_for_del_link_kb, get_links_delete_kb, get_link_delete_confirm_kb,
    get_cat_sel_for_link_rename_kb, get_prod_sel_for_link_rename_kb, get_links_rename_kb,
    get_cat_sel_for_link_order_kb, get_prod_sel_for_link_order_kb, get_links_order_kb,
    get_cat_sel_for_link_order_kb, get_prod_sel_for_link_order_kb, get_links_order_kb,
    mailing_scope_kb, mailing_confirm_kb, get_bots_mailing_kb, get_user_close_kb
)
from keyboards.developer import developer_kb, redis_kb
from aiogram.types import FSInputFile, BufferedInputFile, InputMediaPhoto
from database import (
    get_categories, get_categories_paginated, count_categories,
    get_products_paginated, count_products, get_category_by_id,
    get_pool, update_category_position, update_category_name,
    get_pool, update_category_position, update_category_name,
    update_product_position, update_product_name, delete_category,
    get_users_paginated, count_users, search_users, count_search_users,
    get_users_paginated, count_users, search_users, count_search_users,
    get_users_paginated, count_users, search_users, count_search_users,
    add_product_link, delete_product, get_product_links, delete_product_link,
    update_link_name, update_link_position, remove_admin, get_users_for_export,
    get_users_for_mailing, get_link_by_id, get_adjacent_link,
    get_users_for_mailing, get_link_by_id, get_adjacent_link,
    get_product_by_id, get_adjacent_product, get_user_details
)

# Standalone handlers
async def cmd_admin_panel(message: Message, state: FSMContext):
    await state.set_state(AdminStates.menu)
    
    # Contextual keyboard based on role
    user_id = str(message.from_user.id)
    role = await redis_client.hget("admins", user_id)
    
    kb = manager_kb
    if role in ['founder', 'co_founder']:
        kb = founder_kb
    elif role == 'moderator':
        kb = moderator_kb
        
    await message.answer("⚙️ Админ-панель открыта.", reply_markup=kb)

async def cmd_add_menu(message: Message, state: FSMContext):
    await state.set_state(AdminStates.add)
    await message.answer("➕ Что именно вы хотите добавить?", reply_markup=add_menu_kb)

async def cmd_delete_menu(message: Message, state: FSMContext):
    await state.set_state(AdminStates.delete)
    await message.answer("🗑 Что именно вы хотите удалить?", reply_markup=delete_menu_kb)

async def cmd_change_menu(message: Message, state: FSMContext):
    await state.set_state(AdminStates.change)
    await message.answer("🔄 Что вы хотите изменить?", reply_markup=change_menu_kb)

async def cmd_order_menu(message: Message, state: FSMContext):
    await state.set_state(AdminStates.order)
    await message.answer("🔢 Выберите объект для изменения очерёдности:", reply_markup=order_menu_kb)

async def cmd_order_cat_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Категории еще не созданы.")
    
    limit = 15
    total_pages = math.ceil(len(cats) / limit)
    page_cats = cats[:limit]
    
    await message.answer("🔢 Изменение очерёдности категорий:", reply_markup=get_categories_order_kb(page_cats, 0, total_pages))

async def process_order_cat_callback(callback_query: CallbackQuery):
    parts = callback_query.data.split(":")
    # Expected: order_cat:ID:dir:page
    cat_id = int(parts[1])
    direction = parts[2]
    page = int(parts[3]) if len(parts) > 3 else 0
    
    direction = parts[2]
    page = int(parts[3]) if len(parts) > 3 else 0
    
    cats = await get_categories()
    # Logic to swap positions
    idx = next((i for i, c in enumerate(cats) if c['id'] == cat_id), None)
    if idx is None: return await callback_query.answer()
    
    current_pos = cats[idx]['position']
    if direction == "up" and idx > 0:
        target_cat = cats[idx-1]
        await update_category_position(cat_id, target_cat['position'])
        await update_category_position(target_cat['id'], current_pos)
    elif direction == "down" and idx < len(cats) - 1:
        target_cat = cats[idx+1]
        await update_category_position(cat_id, target_cat['position'])
        await update_category_position(target_cat['id'], current_pos)
    
    # Refresh
    
    # Refresh
    new_cats = await get_categories()
    limit = 15
    total_pages = math.ceil(len(new_cats) / limit)
    
    if page >= total_pages: page = total_pages - 1
    if page < 0: page = 0
    
    start = page * limit
    page_cats = new_cats[start:start+limit]
    
    try:
        await callback_query.message.edit_reply_markup(reply_markup=get_categories_order_kb(page_cats, page, total_pages))
    except Exception as e:
        # Ignore "message is not modified" errors
        pass
    await callback_query.answer()

async def process_order_cat_pagination(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    cats = await get_categories()
    
    limit = 15
    total_pages = math.ceil(len(cats) / limit)
    start = page * limit
    page_cats = cats[start:start+limit]
    
    await callback_query.message.edit_reply_markup(reply_markup=get_categories_order_kb(page_cats, page, total_pages))
    await callback_query.answer()

async def back_to_order_menu_callback(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer()

async def cmd_order_prod_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Сначала создайте категории.")
    await message.answer("📂 Выберите категорию для настройки очерёдности товаров:", reply_markup=get_cat_sel_for_prod_order_kb(cats))

async def process_order_sel_cat_callback(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ В этой категории нет товаров.", show_alert=True)
        return
        
    await callback_query.message.edit_text("🔢 Изменение очерёдности товаров:", reply_markup=get_products_order_kb(prods, cat_id, 0, total_pages))
    await callback_query.answer()

async def process_order_prod_pagination(callback_query: CallbackQuery):
    # Data: order_prod_page:cat_id:page
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(reply_markup=get_products_order_kb(prods, cat_id, page, total_pages))
    await callback_query.answer()

async def cmd_delete_category_ui(message: Message, state: FSMContext):
    limit = 5
    cats = await get_categories_paginated(limit, 0)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    if not cats:
        return await message.reply("⚠️ Нет категорий для удаления.")
        
    await message.answer(
        "🗑 <b>Выберите категорию для удаления:</b>\n"
        "<i>Внимание: Удаление категории удалит все товары в ней!</i>",
        parse_mode="HTML",
        reply_markup=get_categories_delete_kb(cats, 0, total_pages)
    )

async def process_delete_category_pagination(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    limit = 5
    offset = page * limit
    cats = await get_categories_paginated(limit, offset)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_categories_delete_kb(cats, page, total_pages)
    )
    await callback_query.answer()

async def process_delete_category_callback(callback_query: CallbackQuery):
    cat_id = int(callback_query.data.split(":")[1])
    
    cat = await get_category_by_id(cat_id)
    cat_name = cat['name'] if cat else "Неизвестно"
    
    await callback_query.message.edit_text(
        f"⚠️ Вы уверены, что хотите удалить категорию <b>{cat_name}</b>?\n"
        "‼️ <b>Все товары и ссылки внутри будут удалены!</b>",
        parse_mode="HTML",
        reply_markup=get_cat_delete_confirm_kb(cat_id)
    )
    await callback_query.answer()

async def process_delete_category_back(callback_query: CallbackQuery, state: FSMContext):
    limit = 5
    cats = await get_categories_paginated(limit, 0)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    if not cats:
        await callback_query.message.edit_text("⚠️ Нет категорий для удаления.")
        return
        
    await callback_query.message.edit_text(
        "🗑 <b>Выберите категорию для удаления:</b>\n"
        "<i>Внимание: Удаление категории удалит все товары в ней!</i>",
        parse_mode="HTML",
        reply_markup=get_categories_delete_kb(cats, 0, total_pages)
    )

async def process_delete_category_confirm(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    
    cat = await get_category_by_id(cat_id)
    cat_name = cat['name'] if cat else "Неизвестно"
    
    await delete_category(cat_id)
    await callback_query.answer(f"✅ Категория {cat_name} удалена.", show_alert=True)
    
    # Refresh list
    await process_delete_category_back(callback_query, state)

async def cancel_cat_del_callback(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_order_prod_callback(callback_query: CallbackQuery):
    parts = callback_query.data.split(":")
    # order_prod:ID:dir:page
    prod_id = int(parts[1])
    direction = parts[2]
    page = int(parts[3]) if len(parts) > 3 else 0
    
    prod = await get_product_by_id(prod_id)
    if not prod: return await callback_query.answer()
    
    cat_id = prod['category_id']
    
    current_pos = prod['position']
    target = await get_adjacent_product(cat_id, current_pos, direction)
        
    if target:
        await update_product_position(prod_id, target['position'])
        await update_product_position(target['id'], current_pos)
        
        # Refresh current page
        limit = 15
        total_count = await count_products(cat_id)
        total_pages = math.ceil(total_count / limit)
        
        if page >= total_pages: page = total_pages - 1
        if page < 0: page = 0
        
        offset = page * limit
        new_prods = await get_products_paginated(cat_id, limit, offset)
        
        if not new_prods and page > 0:
             # handle empty page case
             page -= 1
             offset = page * limit
             new_prods = await get_products_paginated(cat_id, limit, offset)

        await callback_query.message.edit_reply_markup(reply_markup=get_products_order_kb(new_prods, cat_id, page, total_pages))
    await callback_query.answer()

async def process_order_prod_back_to_cat(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    if not cats:
        await callback_query.answer("Нет категорий", show_alert=True)
        return
    await callback_query.message.edit_text("📂 Выберите категорию для настройки очерёдности товаров:", reply_markup=get_cat_sel_for_prod_order_kb(cats))
    await callback_query.answer()

async def cmd_name_menu(message: Message, state: FSMContext):
    await state.set_state(AdminStates.names)
    await message.answer("📝 Выберите объект для изменения названия:", reply_markup=name_menu_kb)

async def cmd_rename_category_ui(message: Message, state: FSMContext):
    limit = 5
    cats = await get_categories_paginated(limit, 0)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    if not cats:
        return await message.reply("⚠️ Нет категорий для переименования.")
        
    await message.answer(
        "📝 <b>Выберите категорию для переименования:</b>",
        parse_mode="HTML",
        reply_markup=get_categories_rename_kb(cats, 0, total_pages)
    )

async def process_rename_category_pagination(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    limit = 5
    offset = page * limit
    cats = await get_categories_paginated(limit, offset)
    total_count = await count_categories()
    total_pages = math.ceil(total_count / limit)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_categories_rename_kb(cats, page, total_pages)
    )
    await callback_query.answer()

async def process_rename_category_start(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    
    cat = await get_category_by_id(cat_id)
    if not cat:
        await callback_query.answer("⚠️ Категория не найдена.", show_alert=True)
        return

    await state.update_data(rename_cat_id=cat_id)
    await state.set_state(AdminStates.waiting_for_category_new_name)
    
    await callback_query.message.answer(
        f"✏️ Введите новое название для категории <b>{cat['name']}</b>:",
        parse_mode="HTML"
    )
    await callback_query.answer()

async def cancel_cat_rename_callback(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Закрыто")

async def process_category_new_name(message: Message, state: FSMContext):
    new_name = message.text.strip()
    if len(new_name) > 50:
         await message.reply("⚠️ Название слишком длинное. Максимум 50 символов.")
         return
         
    data = await state.get_data()
    cat_id = data.get("rename_cat_id")
    
    data = await state.get_data()
    cat_id = data.get("rename_cat_id")
    
    await update_category_name(cat_id, new_name)
    
    await state.clear()
    await state.set_state(AdminStates.names) 
    await message.reply(f"✅ Категория успешно переименована в <b>{new_name}</b>.", parse_mode="HTML", reply_markup=name_menu_kb)

async def cmd_rename_product_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Сначала создайте категории.")
    await message.answer("📂 Выберите категорию, в которой находится товар:", reply_markup=get_cat_sel_for_prod_rename_kb(cats))

async def process_rename_prod_sel_cat_callback(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ В этой категории нет товаров.", show_alert=True)
        return
        
    await callback_query.message.edit_text(
        "📝 <b>Выберите товар для переименования:</b>",
        parse_mode="HTML",
        reply_markup=get_products_rename_kb(prods, cat_id, 0, total_pages)
    )
    await callback_query.answer()

async def process_rename_product_pagination(callback_query: CallbackQuery):
    # rename_prod_page:cat_id:page
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_products_rename_kb(prods, cat_id, page, total_pages)
    )
    await callback_query.answer()

async def process_rename_product_start(callback_query: CallbackQuery, state: FSMContext):
    prod_id = int(callback_query.data.split(":")[1])
    
    prod = await get_product_by_id(prod_id)
    
    if not prod:
        await callback_query.answer("⚠️ Товар не найден.", show_alert=True)
        return

    await state.update_data(rename_prod_id=prod_id)
    await state.set_state(AdminStates.waiting_for_product_new_name)
    
    await callback_query.message.answer(
        f"✏️ Введите новое название для товара <b>{prod['name']}</b>:",
        parse_mode="HTML"
    )
    await callback_query.answer()

async def process_product_new_name(message: Message, state: FSMContext):
    if not message.text: return
    new_name = message.text.strip()
    
    if len(new_name) > 100: 
         await message.reply("⚠️ Название слишком длинное. Максимум 100 символов.")
         return
         
    data = await state.get_data()
    prod_id = data.get("rename_prod_id")
    
    await update_product_name(prod_id, new_name)
    
    await state.clear()
    await state.set_state(AdminStates.names) 
    await message.reply(f"✅ Товар успешно переименован в <b>{new_name}</b>.", parse_mode="HTML", reply_markup=name_menu_kb)

async def cancel_prod_rename_callback(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_rename_prod_back_to_cat(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    if not cats:
         await callback_query.answer("Нет категорий", show_alert=True)
         return
    await callback_query.message.edit_text("📦 Выберите категорию, в которой находится товар:", reply_markup=get_cat_sel_for_prod_rename_kb(cats))





async def cmd_view_menu(message: Message, state: FSMContext):
    await state.set_state(AdminStates.view)
    await message.answer("👀 Меню просмотра", reply_markup=view_menu_kb)

async def cmd_view_users_handler(message: Message, state: FSMContext):
    limit = 15
    users = await get_users_paginated(limit, 0)
    total_count = await count_users()
    total_pages = math.ceil(total_count / limit)
    
    await message.answer(
        f"👥 <b>Пользователи (Всего: {total_count})</b>:",
        parse_mode="HTML",
        reply_markup=get_users_list_kb(users, 0, total_pages)
    )

async def process_view_users_pagination(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    limit = 15
    offset = page * limit
    
    users = await get_users_paginated(limit, offset)
    total_count = await count_users()
    total_pages = math.ceil(total_count / limit)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_users_list_kb(users, page, total_pages)
    )
    await callback_query.answer()

async def cmd_start_user_search(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_user_search_query)
    await callback_query.message.answer("🔍 Введите ID, имя или username для поиска:")
    await callback_query.answer()

async def process_user_search_query(message: Message, state: FSMContext):
    query = message.text.strip()
    await state.update_data(search_query=query)
    
    limit = 15
    users = await search_users(query, limit, 0)
    total_count = await count_search_users(query)
    total_pages = math.ceil(total_count / limit)
    
    if not users:
        await message.reply(f"🔍 По запросу '{query}' ничего не найдено.")
        # Return to normal view? Or stay? Stay is better.
        return

    await message.reply(
        f"🔍 <b>Результаты поиска '{query}' (Найдено: {total_count})</b>:",
        parse_mode="HTML",
        reply_markup=get_users_list_kb(users, 0, total_pages, is_search=True)
    )
    # Don't change state, allows for new messages (not optimal for callbacks though).
    # Ideally should set a state "viewing search results" but our callbacks are stateless with FSM data.
    # We stay in `waiting_for_user_search_query` or go back to `AdminStates.view`?
    # If we stay, next message is search query. Good.
    await state.set_state(AdminStates.view) # Reset to view state to avoid loop if user types command

async def process_view_users_search_pagination(callback_query: CallbackQuery, state: FSMContext):
    page = int(callback_query.data.split(":")[1])
    data = await state.get_data()
    query = data.get("search_query")
    
    if not query:
        await callback_query.answer("⚠️ Поисковый запрос устарел.", show_alert=True)
        return

    limit = 15
    offset = page * limit
    
    users = await search_users(query, limit, offset)
    total_count = await count_search_users(query)
    total_pages = math.ceil(total_count / limit)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_users_list_kb(users, page, total_pages, is_search=True)
    )
    await callback_query.answer()

async def cmd_stop_user_search(callback_query: CallbackQuery, state: FSMContext):
    # Reset to full list
    await state.update_data(search_query=None)
    await cmd_view_users_handler(callback_query.message, state) # Reuse logic (might send new message)
    # Ideally edit existing message
    # Let's verify cmd_view_users_handler sends new message. Yes `message.answer`.
    # We should delete old search result message to avoid clutter?
    try: await callback_query.message.delete()
    except: pass
    await callback_query.answer("Поиск сброшен")

async def cmd_jump_user_page(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_user_page_number)
    await callback_query.message.answer("🔢 Введите номер страницы для перехода:")
    await callback_query.answer()

async def process_user_page_jump(message: Message, state: FSMContext):
    try:
        page_num = int(message.text)
        if page_num < 1: raise ValueError
    except ValueError:
        await message.reply("⚠️ Введите корректное число.")
        return
        
    page = page_num - 1
    
    # Needs context: are we searching or viewing all?
    # We can check data `search_query`
    data = await state.get_data()
    query = data.get("search_query")
    
    limit = 15
    offset = page * limit
    
    if query:
        total_count = await count_search_users(query)
        users = await search_users(query, limit, offset)
        is_search = True
    else:
        total_count = await count_users()
        users = await get_users_paginated(limit, offset)
        is_search = False
        
    total_pages = math.ceil(total_count / limit)
    
    if page >= total_pages:
        await message.reply(f"⚠️ Слишком большая страница. Всего страниц: {total_pages}")
        return

    await message.answer(
        f"📄 <b>Страница {page+1}</b>:",
        parse_mode="HTML",
        reply_markup=get_users_list_kb(users, page, total_pages, is_search=is_search)
    )
    await state.set_state(AdminStates.view)

async def process_view_user_callback(callback_query: CallbackQuery):
    user_id = int(callback_query.data.split(":")[1])
    
    data = await get_user_details(user_id)
    if not data or not data['user']:
        await callback_query.answer("Пользователь не найден", show_alert=True)
        return

    u = data['user']
    bots = data['bots']
    
    # Format dates
    reg_date = u['first_seen'].strftime("%Y-%m-%d %H:%M") if u['first_seen'] else "N/A"
    last_active = u['last_active'].strftime("%Y-%m-%d %H:%M") if u['last_active'] else "N/A"
    
    text = (
        f"👤 <b>Пользователь:</b> {u['first_name'] or 'Без имени'}\n"
        f"🆔 <b>ID:</b> <code>{u['user_id']}</code>\n"
        f"🏷 <b>Username:</b> @{u['username'] if u['username'] else 'Нет'}\n"
        f"📅 <b>Регистрация:</b> {reg_date}\n"
        f"🕒 <b>Активность:</b> {last_active}\n"
        f"💎 <b>Premium:</b> {'Да' if u['is_premium'] else 'Нет'}\n"
        f"🤖 <b>Ботов используется:</b> {len(bots)}\n"
        f"🌐 <b>Язык:</b> {u['language_code'] or 'N/A'}"
    )
    
    await callback_query.message.answer(text, parse_mode="HTML", reply_markup=get_user_close_kb())
    await callback_query.answer()

async def process_close_user_view(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer()
    
async def back_to_view_menu_callback(callback_query: CallbackQuery, state: FSMContext):
     await callback_query.message.delete()
     await cmd_view_menu(callback_query.message, state)
     await callback_query.answer()

async def cmd_back_to_main(message: Message, state: FSMContext):
    current_state = await state.get_state()
    user_id = str(message.from_user.id)
    role = await redis_client.hget("admins", user_id)
    
    # Logic for admin selection -> Admin Management Menu
    if current_state == AdminStates.waiting_for_admin_id:
        await state.set_state(ManagementStates.admins)
        await message.reply("👥 Управление администраторами.", reply_markup=admin_management_kb)
        return

    # Logic for Admin Submenus -> Admin Menu
    if current_state in [AdminStates.add, AdminStates.delete, AdminStates.change, AdminStates.view]:
        await state.set_state(AdminStates.menu)
        
        kb = manager_kb
        if role in ['founder', 'co_founder']:
            kb = founder_kb
        elif role == 'moderator':
            kb = moderator_kb
        await message.reply("⚙️ Админ-панель", reply_markup=kb)
    
    # Logic for Nested submenus (Order/Names) -> Change Menu
    elif current_state in [AdminStates.order, AdminStates.names]:
        await state.set_state(AdminStates.change)
        await message.reply("🔄 Что вы хотите изменить?", reply_markup=change_menu_kb)
    
    # Logic for Dev Submenus -> Dev Menu
    elif current_state == DevStates.redis:
        await state.set_state(DevStates.menu)
        await message.reply("👨‍💻 Панель разработчика.", reply_markup=developer_kb)
    
    # Logic for Management Submenus -> Management Menu
    elif current_state in [ManagementStates.bot_management, ManagementStates.admins, ManagementStates.export_target, ManagementStates.waiting_for_bot_token]:
        if role == 'moderator':
            await state.set_state(AdminStates.menu)
            await message.reply("⚙️ Админ-панель", reply_markup=moderator_kb)
        else:
            await state.set_state(ManagementStates.menu)
            kb = management_kb
            if role in ['admin', 'moderator']:
                kb = management_admin_kb
            await message.reply("📈 Управление системой", reply_markup=kb)
    
    elif current_state == ManagementStates.export_format:
        # Check what was the source
        data = await state.get_data()
        if data.get("export_scope") == "bot":
            await state.set_state(ManagementStates.export_bot_selection)
            # Re-fetch bots and show selection (similar to cmd_bot_sel_for_export)
            bots_metadata = await redis_client.hgetall("bots_metadata")
            bots_list = list(bots_metadata.items())
            total_pages = math.ceil(len(bots_list) / 5)
            await message.reply("🤖 Выберите бота для выгрузки:", reply_markup=get_bots_selection_kb(bots_list[:5], 0, total_pages))
        else:
            await state.set_state(ManagementStates.export_scope)
            await message.reply("🎯 Что именно выгружаем?", reply_markup=export_scope_kb)

    elif current_state == ManagementStates.export_scope:
        await state.set_state(ManagementStates.export_target)
        await message.reply("📤 Выберите данные для выгрузки:", reply_markup=export_target_kb)

    elif current_state == ManagementStates.export_bot_selection:
        await state.set_state(ManagementStates.export_scope)
        await message.reply("🎯 Что именно выгружаем?", reply_markup=export_scope_kb)
        
    elif current_state == ManagementStates.mailing_scope:
        await state.set_state(ManagementStates.menu)
        await message.reply("📈 Управление системой", reply_markup=management_kb)
        
    elif current_state == ManagementStates.mailing_bot_selection:
        await state.set_state(ManagementStates.mailing_scope)
        await message.reply("📢 Настройте параметры рассылки:", reply_markup=mailing_scope_kb)
        
    elif current_state == ManagementStates.mailing_content:
        data = await state.get_data()
        if data.get("mailing_scope") == "bot":
            await state.set_state(ManagementStates.mailing_bot_selection)
            bots_metadata = await redis_client.hgetall("bots_metadata")
            bots_list = list(bots_metadata.items())
            total_pages = math.ceil(len(bots_list) / 5)
            await message.reply("🤖 Выберите бота для рассылки:", reply_markup=get_bots_mailing_kb(bots_list[:5], 0, total_pages))
        else:
            await state.set_state(ManagementStates.mailing_scope)
            await message.reply("📢 Настройте параметры рассылки:", reply_markup=mailing_scope_kb)
            
    elif current_state == ManagementStates.mailing_preview:
        await state.set_state(ManagementStates.mailing_content)
        await message.reply("📝 Пришлите сообщение для рассылки:\n\n• Текст\n• Фото\n• Фотографии в медиагруппе с текстом\n• Документ с текстом")
        
    elif current_state == ManagementStates.menu:
        await state.set_state(AdminStates.menu)
        
        kb = manager_kb
        if role == 'founder':
            kb = founder_kb
        elif role == 'moderator':
            kb = moderator_kb
        await message.reply("⚙️ Главное меню админ-панели", reply_markup=kb)

    else:
        # Fallback: return to main admin panel with role keyboard
        await state.set_state(AdminStates.menu)
        
        kb = manager_kb
        if role in ['founder', 'co_founder']:
            kb = founder_kb
        elif role == 'moderator':
            kb = moderator_kb
            
        await message.reply("⚙️ Главное меню админ-панели", reply_markup=kb)

async def cmd_management(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    role = await redis_client.hget("admins", user_id)
    
    await state.set_state(ManagementStates.menu)
    
    kb = management_kb
    if role in ['admin', 'moderator']:
        kb = management_admin_kb
        
    await message.reply("📈 Панель управления системой.", reply_markup=kb)

async def cmd_mailing_menu(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.mailing_scope)

    await message.reply("📢 Настройте параметры рассылки:", reply_markup=mailing_scope_kb)

async def cmd_mailing_scope_handler(message: Message, state: FSMContext):
    if message.text and "Всем ботам" in message.text:
        await state.update_data(mailing_scope="all", mailing_bot_token=None)
        await state.set_state(ManagementStates.mailing_content)
        await message.reply("📝 Пришлите сообщение для рассылки (текст, фото или файл):")
    elif message.text and "Определенному боту" in message.text:
        await state.update_data(mailing_scope="bot")
        await cmd_bot_sel_for_mailing(message, state)

async def cmd_bot_sel_for_mailing(message: Message, state: FSMContext):
    bots_metadata = await redis_client.hgetall("bots_metadata") or {}
    
    # Always include the Main Bot (Current Bot)
    try:
        me = await message.bot.get_me()
        main_bot_meta = {
            "id": me.id,
            "first_name": me.first_name,
            "username": me.username
        }
        # If main bot not in list, add it temporarily for this view
        if message.bot.token not in bots_metadata:
            bots_metadata[message.bot.token] = json.dumps(main_bot_meta)
    except Exception as e:
        logging.error(f"Error getting main bot info: {e}")

    if not bots_metadata:
        await message.reply("🤖 Список ботов пуст.")
        return

    bots_list = list(bots_metadata.items())
    total_pages = math.ceil(len(bots_list) / 5)
    await state.set_state(ManagementStates.mailing_bot_selection)
    
    kb = get_bots_mailing_kb(bots_list[:5], 0, total_pages)
    await message.reply("🤖 Выберите бота для рассылки:", reply_markup=kb)


async def process_bot_mail_pagination_callback(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    bots_metadata = await redis_client.hgetall("bots_metadata")
    bots_list = list(bots_metadata.items())
    total_pages = math.ceil(len(bots_list) / 5)
    start = page * 5
    start = page * 5

    await callback_query.message.edit_reply_markup(reply_markup=get_bots_mailing_kb(bots_list[start:start+5], page, total_pages))
    await callback_query.answer()

async def process_sel_bot_mailing_callback(callback_query: CallbackQuery, state: FSMContext):
    token = callback_query.data.split(":", 1)[1]
    await state.update_data(mailing_bot_token=token)
    await state.set_state(ManagementStates.mailing_content)
    await callback_query.message.delete()
    await callback_query.message.answer("📝 Пришлите сообщение для рассылки (текст, фото или файл):")
    await callback_query.answer()

async def cancel_bot_mail_callback(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(ManagementStates.mailing_scope)
    await callback_query.message.delete()
    await callback_query.message.answer("📢 Настройте параметры рассылки:", reply_markup=mailing_scope_kb)
    await callback_query.answer()

async def process_mailing_content(message: Message, state: FSMContext, album: List[Message] = None):
    # Capture unified media list: [(type, file_id), ...]
    logging.info(f"process_mailing_content: Processing message. Album present: {album is not None}")
    if album:
        logging.info(f"process_mailing_content: Album size: {len(album)}")
    
    media_items = []
    text = message.html_text if message.text or message.caption else None
    
    def collect_from_msg(msg: Message):
        nonlocal text
        if msg.photo: media_items.append(('photo', msg.photo[-1].file_id))
        elif msg.video: media_items.append(('video', msg.video.file_id))
        elif msg.document: media_items.append(('document', msg.document.file_id))
        elif msg.audio: media_items.append(('audio', msg.audio.file_id))
        elif msg.animation: media_items.append(('animation', msg.animation.file_id))
        elif msg.voice: media_items.append(('voice', msg.voice.file_id))
        elif msg.video_note: media_items.append(('video_note', msg.video_note.file_id))
        
        if not text and msg.caption:
            text = msg.html_text

    if album:
        for msg in album:
            collect_from_msg(msg)
    else:
        collect_from_msg(message)

    if not text and not media_items:
        await message.reply("⚠️ Сообщение пустое. Пришлите текст или медиа:")
        return

    content_data = {
        "text": text,
        "media_items": media_items, # List of (type, file_id)
        "source_bot_token": message.bot.token
    }
    
    await state.update_data(mailing_msg=content_data)
    await state.set_state(ManagementStates.mailing_preview)

    await message.reply("👀 <b>Предпросмотр сообщения:</b>", parse_mode="HTML")
    
    if media_items:
        if len(media_items) > 1:
            # Preserving order and types in group
            mg = []
            for idx, (m_type, f_id) in enumerate(media_items):
                cap = text if idx == 0 else None
                if m_type == 'photo': mg.append(InputMediaPhoto(media=f_id, caption=cap, parse_mode="HTML"))
                elif m_type == 'video': mg.append(InputMediaVideo(media=f_id, caption=cap, parse_mode="HTML"))
                elif m_type == 'document': mg.append(InputMediaDocument(media=f_id, caption=cap, parse_mode="HTML"))
                elif m_type == 'audio': mg.append(InputMediaAudio(media=f_id, caption=cap, parse_mode="HTML"))
            
            if mg:
                await message.answer_media_group(mg)
                await message.answer("👆 Эти медиа будут отправлены как группа. Подтверждаете?", reply_markup=mailing_confirm_kb)
            else:
                # Fallback for types that can't be grouped (voice, video_note)
                await message.answer("⚠️ Некоторые типы медиа нельзя группировать. Будут отправлены по одному.")
                await message.answer(text or "...", reply_markup=mailing_confirm_kb)
        else:
            m_type, f_id = media_items[0]
            if m_type == 'photo': await message.answer_photo(f_id, caption=text, parse_mode="HTML", reply_markup=mailing_confirm_kb)
            elif m_type == 'video': await message.answer_video(f_id, caption=text, parse_mode="HTML", reply_markup=mailing_confirm_kb)
            elif m_type == 'document': await message.answer_document(f_id, caption=text, parse_mode="HTML", reply_markup=mailing_confirm_kb)
            elif m_type == 'audio': await message.answer_audio(f_id, caption=text, parse_mode="HTML", reply_markup=mailing_confirm_kb)
            elif m_type == 'animation': await message.answer_animation(f_id, caption=text, parse_mode="HTML", reply_markup=mailing_confirm_kb)
            elif m_type == 'voice': await message.answer_voice(f_id, caption=text, parse_mode="HTML", reply_markup=mailing_confirm_kb)
            elif m_type == 'video_note': await message.answer_video_note(f_id, reply_markup=mailing_confirm_kb)
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=mailing_confirm_kb)

async def mailing_send_callback(callback_query: CallbackQuery, state: FSMContext, bot: Bot, bot_manager: 'BotManager'):
    await callback_query.answer("🚀 Начинаю рассылку...")
    data = await state.get_data()
    msg = data.get("mailing_msg")
    if not msg:
        await callback_query.message.answer("❌ Ошибка: данные рассылки потеряны. Попробуйте создать сообщение заново.")
        await state.clear()
        return
        
    scope = data.get("mailing_scope")
    target_token = data.get("mailing_bot_token")
    source_token = msg.get("source_bot_token")
    
    if scope == "all":
        users = await get_users_for_mailing()
    else:
        users = await get_users_for_mailing(target_token)
            
    if not users:
        await callback_query.message.answer("⚠️ Нет получателей для рассылки.")
        await state.clear()
        return
        
    # Delete the preview message (which might be an album or non-editable media)
    try:
        await callback_query.message.delete()
    except Exception:
        pass

    status_msg = await callback_query.message.answer(f"⏳ Подготовка... (0/{len(users)})")
    
    success_count = 0
    fail_count = 0
    
    # Tier 1 Cache: Downloaded Bytes {original_file_id: (bytes, filename)}
    download_cache = {}
    
    # Tier 2 Cache: Target Bot File IDs {bot_token: {original_file_id: synced_file_id}}
    synced_cache = {}
    
    async def get_downloaded_bytes(file_id: str):
        if file_id in download_cache:
            return download_cache[file_id]
        
        source_bot = Bot(token=source_token)
        try:
            file = await source_bot.get_file(file_id)
            buf = io.BytesIO()
            await source_bot.download_file(file.file_path, buf)
            data = buf.getvalue()
            filename = getattr(file, 'file_unique_id', 'file')
            download_cache[file_id] = (data, filename)
            return data, filename
        finally:
            await source_bot.session.close()

    async def get_target_media(target_bot: Bot, orig_file_id: str, bot_token: str):
        if bot_token == source_token:
            return orig_file_id
        
        # Check T2 cache
        bot_synced = synced_cache.setdefault(bot_token, {})
        if orig_file_id in bot_synced:
            return bot_synced[orig_file_id]
            
        # Download (T1) and return as BufferedInputFile for the first upload in this bot
        content, fname = await get_downloaded_bytes(orig_file_id)
        return BufferedInputFile(content, filename=fname)

    async def send_media_handler(c_bot: Bot, u_id: int, bot_token: str, media_items: list, caption: str):
        if not media_items:
            return False
        
        # We try to group compatible items (Photo/Video can be grouped, Doc/Audio/etc usually sent as separate MG)
        if len(media_items) > 1:
            # Most common case: Photo album
            mg = []
            for idx, (m_type, f_id) in enumerate(media_items):
                file = await get_target_media(c_bot, f_id, bot_token)
                cap = caption if idx == 0 else None
                
                if m_type == 'photo': mg.append(InputMediaPhoto(media=file, caption=cap, parse_mode="HTML"))
                elif m_type == 'video': mg.append(InputMediaVideo(media=file, caption=cap, parse_mode="HTML"))
                elif m_type == 'document': mg.append(InputMediaDocument(media=file, caption=cap, parse_mode="HTML"))
                elif m_type == 'audio': mg.append(InputMediaAudio(media=file, caption=cap, parse_mode="HTML"))
                # Animation, Voice, VideoNote can't be in MediaGroup
            
            if mg:
                sent_msgs = await c_bot.send_media_group(u_id, mg)
                # Cache IDs
                if bot_token != source_token:
                    for idx, m in enumerate(sent_msgs):
                        m_type_orig = media_items[idx][0]
                        orig_id = media_items[idx][1]
                        new_id = None
                        if m_type_orig == 'photo': new_id = m.photo[-1].file_id
                        elif m_type_orig == 'video': new_id = m.video.file_id
                        elif m_type_orig == 'document': new_id = m.document.file_id
                        elif m_type_orig == 'audio': new_id = m.audio.file_id
                        if new_id: synced_cache[bot_token][orig_id] = new_id
                return True
            else:
                # Fallback to single sending if nothing groupable
                for m_type, f_id in media_items:
                    await send_single_media(c_bot, u_id, bot_token, m_type, f_id, caption)
                return True
        else:
            m_type, f_id = media_items[0]
            await send_single_media(c_bot, u_id, bot_token, m_type, f_id, caption)
            return True

    async def send_single_media(c_bot: Bot, u_id: int, bot_token: str, m_type: str, f_id: str, caption: str):
        file = await get_target_media(c_bot, f_id, bot_token)
        res = None
        if m_type == 'photo': res = await c_bot.send_photo(u_id, file, caption=caption, parse_mode="HTML")
        elif m_type == 'video': res = await c_bot.send_video(u_id, file, caption=caption, parse_mode="HTML")
        elif m_type == 'document': res = await c_bot.send_document(u_id, file, caption=caption, parse_mode="HTML")
        elif m_type == 'audio': res = await c_bot.send_audio(u_id, file, caption=caption, parse_mode="HTML")
        elif m_type == 'animation': res = await c_bot.send_animation(u_id, file, caption=caption, parse_mode="HTML")
        elif m_type == 'voice': res = await c_bot.send_voice(u_id, file, caption=caption, parse_mode="HTML")
        elif m_type == 'video_note': res = await c_bot.send_video_note(u_id, file)
        
        if bot_token != source_token and res and isinstance(file, BufferedInputFile):
            new_id = None
            if m_type == 'photo': new_id = res.photo[-1].file_id
            elif m_type == 'video': new_id = res.video.file_id
            elif m_type == 'document': new_id = res.document.file_id
            elif m_type == 'audio': new_id = res.audio.file_id
            elif m_type == 'animation': new_id = res.animation.file_id
            elif m_type == 'voice': new_id = res.voice.file_id
            elif m_type == 'video_note': new_id = res.video_note.file_id
            if new_id: synced_cache[bot_token][f_id] = new_id

    for i, user in enumerate(users):
        u_id = user['user_id']
        b_token = user['bot_token']
        
        try:
            active_bot_data = bot_manager.bot_tasks.get(b_token)
            c_bot = active_bot_data["bot"] if active_bot_data else Bot(token=b_token)
            
            caption = msg["text"]
            media_items = msg.get("media_items", [])
            
            if media_items:
                await send_media_handler(c_bot, u_id, b_token, media_items, caption)
            else:
                await c_bot.send_message(u_id, caption, parse_mode="HTML")
            
            success_count += 1
            if not active_bot_data:
                await c_bot.session.close()
                
        except Exception as e:
            fail_count += 1
            logging.error(f"Mailing error for user {u_id} via {b_token[:10]}: {e}")
            
        if (i + 1) % 10 == 0:
            try:
                await status_msg.edit_text(f"⏳ Отправка... ({i+1}/{len(users)})\nУспешно: {success_count} | Ошибок: {fail_count}")
            except Exception: pass
            
    await status_msg.edit_text(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📊 Всего: {len(users)}\n"
        f"➕ Успешно: {success_count}\n"
        f"➖ Ошибок: {fail_count}",
        parse_mode="HTML"
    )
    await state.set_state(ManagementStates.menu)
    await callback_query.message.answer("📈 Панель управления.", reply_markup=management_kb)

async def mailing_cancel_callback(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(ManagementStates.menu)
    try:
        await callback_query.message.delete()
    except Exception:
        pass
    await callback_query.message.answer("❌ Рассылка отменена.")
    await callback_query.message.answer("📈 Панель управления.", reply_markup=management_kb)
    await callback_query.answer()

async def cmd_admin_management_menu(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.admins)
    await message.reply("👥 Управление администраторами.", reply_markup=admin_management_kb)

async def cmd_export_target_menu(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.export_target)
    await message.reply("📤 Выберите данные для выгрузки:", reply_markup=export_target_kb)

async def cmd_export_scope_init(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.export_scope)
    await message.reply("🎯 Что именно выгружаем?", reply_markup=export_scope_kb)

async def cmd_export_scope_handler(message: Message, state: FSMContext):
    if message.text and "Все пользователи" in message.text:
        await state.update_data(export_scope="all", bot_token=None)
        await state.set_state(ManagementStates.export_format)
        await message.reply("⚙️ Выберите формат файла:", reply_markup=export_format_kb)
    elif message.text and "Выбрать бота" in message.text:
        await state.update_data(export_scope="bot")
        await cmd_bot_sel_for_export(message, state)

async def cmd_bot_sel_for_export(message: Message, state: FSMContext):

    bots_metadata = await redis_client.hgetall("bots_metadata")
    if not bots_metadata:
        await message.reply("🤖 Список ботов пуст.")
        return
        
    bots_list = list(bots_metadata.items())
    total_pages = math.ceil(len(bots_list) / 5)
    
    await state.set_state(ManagementStates.export_bot_selection)
    await message.reply("🤖 Выберите бота для <b>выгрузки</b>:", parse_mode="HTML", reply_markup=get_bots_selection_kb(bots_list[:5], 0, total_pages))

async def process_bot_export_pagination_callback(callback_query: CallbackQuery):

    page = int(callback_query.data.split(":")[1])
    bots_metadata = await redis_client.hgetall("bots_metadata")
    bots_list = list(bots_metadata.items())
    
    total_pages = math.ceil(len(bots_list) / 5)
    start = page * 5
    bots_page = bots_list[start:start+5]
    
    await callback_query.message.edit_reply_markup(reply_markup=get_bots_selection_kb(bots_page, page, total_pages))
    await callback_query.answer()

async def process_sel_bot_export_callback(callback_query: CallbackQuery, state: FSMContext):
    token = callback_query.data.split(":", 1)[1]
    
    from database import get_users_for_export
    users = await get_users_for_export(token)
    
    if not users:
        await callback_query.answer("⚠️ В этом боте еще нет пользователей.", show_alert=True)
        return
        
    await state.update_data(bot_token=token)
    await state.set_state(ManagementStates.export_format)
    await callback_query.message.delete()
    await callback_query.message.answer("⚙️ Выберите формат файла:", reply_markup=export_format_kb)
    await callback_query.answer()

async def cancel_bot_sel_callback(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(ManagementStates.export_scope)
    await callback_query.message.delete()
    await callback_query.message.answer("🎯 Что именно выгружаем?", reply_markup=export_scope_kb)
    await callback_query.answer()

async def cmd_export_format_menu(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.export_format)
    await message.reply("⚙️ Выберите формат файла:", reply_markup=export_format_kb)

async def process_export_final(message: Message, state: FSMContext):
    fmt = "CSV" if message.text and "CSV" in message.text else "Excel"
    data = await state.get_data()
    bot_token = data.get("bot_token")
    
    await message.reply(f"⏳ Генерирую файл <b>{fmt}</b>...", parse_mode="HTML")
    

    
    users = await get_users_for_export(bot_token)
    
    if not users:
        await message.reply("⚠️ Нет данных для выгрузки.")
        return
        
    filepath = await ExportService.generate_export(users, fmt, bot_token)
    
    if os.path.exists(filepath):
        await message.reply_document(
            document=FSInputFile(filepath),
            caption=f"✅ Выгрузка пользователей ({fmt}) готова."
        )
        # Cleanup
        os.remove(filepath)
    else:
        await message.reply("❌ Произошла ошибка при генерации файла.")
    
    await state.set_state(ManagementStates.menu)
    await message.answer("Возвращаю вас в ⚙️ Админ-панель.", reply_markup=management_kb)

async def cmd_bot_management_menu(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.bot_management)
    await message.reply("🤖 Управление ботами.", reply_markup=bot_management_kb)

async def cmd_add_bot_ui(message: Message, state: FSMContext):
    await state.set_state(ManagementStates.waiting_for_bot_token)
    await message.reply("🔑 Отправьте <b>Токен</b> нового бота:", parse_mode="HTML", reply_markup=cancel_bot_add_kb)

async def process_add_bot_token(message: Message, state: FSMContext, bot_manager: 'BotManager'):
    token = message.text.strip()
    if ":" not in token or len(token) < 20:
        await message.reply("⚠️ Это не похоже на правильный токен. Попробуйте еще раз:", reply_markup=cancel_bot_add_kb)
        return

    success, result = await bot_manager.create_bot(token)
    if success:
        await state.set_state(ManagementStates.bot_management)
        await message.reply(f"✅ Бот <b>@{result}</b> успешно добавлен и запущен!", parse_mode="HTML", reply_markup=bot_management_kb)
    else:
        await message.reply(f"❌ Ошибка при запуске: {result}", reply_markup=cancel_bot_add_kb)

async def cancel_bot_add_callback(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(ManagementStates.bot_management)
    await callback_query.message.edit_text("❌ Добавление нового бота отменено.")
    await callback_query.message.answer("🤖 Управление ботами.", reply_markup=bot_management_kb)
    await callback_query.answer()

async def cmd_remove_bot_ui(message: Message):
    # Fetch bots metadata from Redis
    bots_metadata = await redis_client.hgetall("bots_metadata")
    if not bots_metadata:
        await message.reply("🤖 Список ботов пуст.")
        return
        
    bots_list = list(bots_metadata.items())
    total_pages = math.ceil(len(bots_list) / 5)
    bots_page = bots_list[:5]
    
    await message.reply("🗑 Выберите бота для <b>удаления</b>:", parse_mode="HTML", reply_markup=get_bots_delete_kb(bots_page, 0, total_pages))

async def process_bot_pagination_callback(callback_query: CallbackQuery):
    page = int(callback_query.data.split(":")[1])
    bots_metadata = await redis_client.hgetall("bots_metadata")
    bots_list = list(bots_metadata.items())
    
    total_pages = math.ceil(len(bots_list) / 5)
    start = page * 5
    end = start + 5
    bots_page = bots_list[start:end]
    
    await callback_query.message.edit_reply_markup(reply_markup=get_bots_delete_kb(bots_page, page, total_pages))
    await callback_query.answer()

async def process_delete_bot_callback(callback_query: CallbackQuery, bot_manager: 'BotManager'):
    token = callback_query.data.split(":", 1)[1]
    
    if token == Config.BOT_TOKEN:
        await callback_query.message.edit_text(
            "⚠️ <b>Этот бот является основным!</b>\n\n"
            "Его невозможно удалить через панель управления. Чтобы заменить или удалить этого бота, "
            "необходимо изменить значение <code>BOT_TOKEN</code> в файле <code>.env</code> на сервере (VPS).",
            parse_mode="HTML"
        )
        await callback_query.answer()
        return
    
    success = await bot_manager.remove_bot(token)
    if success:
        await callback_query.message.edit_text("✅ Бот успешно <b>удален</b> и остановлен.", parse_mode="HTML")
    else:
        await callback_query.answer("❌ Бот уже удален или не найден.")
    
    await callback_query.answer()

async def cancel_bot_del_callback(callback_query: CallbackQuery):
    await callback_query.message.edit_text("❌ Удаление отменено.")
    await callback_query.answer()

async def cmd_developer(message: Message, state: FSMContext):
    await state.set_state(DevStates.menu)
    await message.reply("👨‍💻 Панель разработчика.", reply_markup=developer_kb)

async def cmd_open_redis_menu(message: Message, state: FSMContext):
    await state.set_state(DevStates.redis)
    await message.reply("🔴 Redis Tools", reply_markup=redis_kb)

async def cmd_change_placeholder(message: Message):
    await message.reply("🏗 Эта функция в разработке...")

async def cmd_remove_admin_ui(message: Message, state: FSMContext):


    # 1. Get all admins and their roles
    admins_data = await redis_client.hgetall("admins") # {user_id: role}
    
    # 2. Get all admin IDs
    admin_ids = list(admins_data.keys())
    
    if not admin_ids:
        await message.reply("📋 Список пуст. Нет администраторов, которых можно удалить (кроме основателей).")
        return

    # 3. Fetch names for the first page
    admins_list = []
    for uid in admin_ids:
        role = admins_data.get(uid, "moderator")
        try:
            chat = await message.bot.get_chat(int(uid))
            name = chat.first_name
            if chat.username:
                name += f" (@{chat.username})"
            else:
                name += f" [ID: {uid}]"
        except Exception:
            name = f"Unknown [ID: {uid}]"
        
        if role == 'founder':
            name += " (Основатель) 👑"
            
        admins_list.append((uid, name))

    total_pages = math.ceil(len(admins_list) / 5)
    kb = get_admins_delete_kb(admins_list[:5], 0, total_pages)
    
    await message.reply("🗑 Выберите администратора для <b>удаления</b>:", reply_markup=kb, parse_mode="HTML")

async def process_admin_delete_pagination(callback_query: CallbackQuery):

    
    page = int(callback_query.data.split(":")[1])
    
    admins_data = await redis_client.hgetall("admins")
    admin_ids = list(admins_data.keys())
    
    admins_list = []
    for uid in admin_ids:
        role = admins_data.get(uid, "moderator")
        try:
            chat = await callback_query.bot.get_chat(int(uid))
            name = chat.first_name
            if chat.username:
                name += f" (@{chat.username})"
            else:
                name += f" [ID: {uid}]"
        except Exception:
            name = f"Unknown [ID: {uid}]"
        
        if role == 'founder':
            name += " (Основатель) 👑"
            
        admins_list.append((uid, name))

    total_pages = math.ceil(len(admins_list) / 5)
    start = page * 5
    end = start + 5
    kb = get_admins_delete_kb(admins_list[start:end], page, total_pages)
    
    await callback_query.message.edit_text("🗑 Выберите администратора для <b>удаления</b>:", reply_markup=kb, parse_mode="HTML")
    await callback_query.answer()

async def process_delete_admin_callback(callback_query: CallbackQuery):
    user_id = int(callback_query.data.split(":")[1])
    

    
    # Check role before deletion
    role = await redis_client.hget("admins", str(user_id))
    if role == 'founder':
        await callback_query.message.edit_text(
            "⚠️ <b>Этот пользователь является Главным Администратором!</b>\n\n"
            "Его невозможно удалить через панель администратора. Чтобы удалить этого пользователя, "
            "необходимо удалить его ID из переменной <code>ADMIN_IDS</code> в файле <code>.env</code> на сервере (VPS).",
            parse_mode="HTML"
        )
        await callback_query.answer()
        return

    # Get user name one last time for the final message
    try:
        chat = await callback_query.bot.get_chat(user_id)
        name = chat.first_name
    except Exception:
        name = str(user_id)
        
    await remove_admin(user_id)
    await redis_client.hdel("admins", str(user_id))
    
    await callback_query.message.edit_text(f"✅ Пользователь <b>{name}</b> ({user_id}) успешно <b>удален</b> из списка администраторов.", parse_mode="HTML")
    await callback_query.answer()

async def cancel_admin_del_callback(callback_query: CallbackQuery):
    await callback_query.message.edit_text("❌ Удаление отменено.")
    await callback_query.answer()

async def cmd_add_category(message: Message, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_category_name)
    await message.reply("📝 Введите название для новой <b>категории</b>:", parse_mode="HTML")

async def process_category_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if not name or len(name) < 2:
        await message.reply("⚠️ Название категории слишком короткое. Введите другое:")
        return

    from database import add_category
    try:
        await add_category(name)
        await state.clear()
        await message.reply(f"✅ Категория <b>{name}</b> успешно создана!", parse_mode="HTML")
    except Exception as e:
        await message.reply(f"❌ Ошибка при создании категории: {e}")

async def cmd_add_new_admin(message: Message, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_admin_id)
    from keyboards.admin import choose_user_kb
    await message.reply("👤 Выберите пользователя из списка контактов или введите его Telegram ID вручную:", reply_markup=choose_user_kb)

async def process_admin_id(message: Message, state: FSMContext):
    user_id = None
    
    if message.user_shared:
        user_id = message.user_shared.user_id
    elif message.text:
        if message.text.isdigit():
            user_id = int(message.text)
    
    if user_id:
        # Check if already admin
        existing_role = await redis_client.hget("admins", str(user_id))
        if existing_role:
            role_name = "Основатель" if existing_role == "founder" else ("Со-Основатель" if existing_role == "co_founder" else ("Администратор" if existing_role == "admin" else "Модератор"))
            await message.reply(
                f"⚠️ Пользователь <code>{user_id}</code> уже имеет роль <b>{role_name}</b>.\n"
                "Повторное добавление запрещено.",
                parse_mode="HTML"
            )
            return

        # DO NOT clear state here, so the 'Back' button in choose_user_kb still works
        await message.reply(
            f"👤 Вы выбрали пользователя <code>{user_id}</code>.\nТеперь выберите его роль:", 
            reply_markup=get_admin_role_kb(user_id),
            parse_mode="HTML"
        )
    else:
        await message.reply("⚠️ Пожалуйста, введите корректный числовой ID или выберите пользователя через кнопку.")

async def process_admin_role_callback(callback_query: CallbackQuery, state: FSMContext):
    # Data format: "set_role:role:user_id"
    _, role, user_id = callback_query.data.split(":")
    user_id = int(user_id)
    
    await state.clear() # Process finished, clear state
    
    from database import add_admin
    from services.redis import redis_client
    
    await add_admin(user_id, role=role)
    await redis_client.hset("admins", str(user_id), role)
    
    role_name = "Со-Основатель" if role == "co_founder" else ("Администратор" if role == "admin" else "Модератор")
    
    # Try to get user name
    try:
        user_chat = await callback_query.bot.get_chat(user_id)
        name_display = user_chat.first_name
        if user_chat.username:
            name_display += f" (@{user_chat.username})"
    except Exception:
        name_display = str(user_id)

    await callback_query.message.edit_text(
        f"✅ Пользователь <b>{name_display}</b> успешно добавлен как <b>{role_name}</b>.", 
        parse_mode="HTML"
    )
    
    # Return to Admin Management Menu
    await state.set_state(ManagementStates.admins)
    await callback_query.message.answer("👥 Управление администраторами.", reply_markup=admin_management_kb)
    await callback_query.answer()

async def cancel_admin_add_callback(callback_query: CallbackQuery, state: FSMContext):
    await state.set_state(ManagementStates.admins)
    await callback_query.message.edit_text("❌ Добавление администратора отменено.")
    await callback_query.message.answer("👥 Управление администраторами.", reply_markup=admin_management_kb)
    await callback_query.answer()

async def cmd_ping_redis(message: Message):
    try:
        await redis_client.set("ping", "pong", expire=10)
        result = await redis_client.get("ping")
        if result == "pong":
            await message.reply("✅ Redis работает! Ответ: pong")
        else:
            await message.reply(f"⚠️ Redis записал, но вернул: {result}")
    except Exception as e:
        await message.reply(f"❌ Ошибка Redis: {e}")

async def cmd_redis_dump(message: Message):
    try:
        data = await redis_client.get_all_data()
        text = json.dumps(data, indent=2, ensure_ascii=False)
        if len(text) > 4000:
             text = text[:4000] + "\n... (truncated)"
        await message.reply(f"📦 Redis Dump:\n<pre>{text}</pre>")
    except Exception as e:
        await message.reply(f"❌ Ошибка: {e}")

async def cmd_show_states(message: Message):
    """
    Shows statistics about current FSM states of all users.
    Using Redis keys: fsm:{user_id}:{bot_id}:state
    """
    try:
        # 1. Get all FSM state keys
        keys = await redis_client.keys("fsm:*:search") 
        # Note: aiogram redis storage default key format is "fsm:{user_id}:{chat_id}:{bot_id}:state"
        # Since we use custom key maker or default, let's try to scan for fsm keys
        
        # Actually, let's rely on the method 'keys' in our Redis wrapper if it supports patterns
        # If not, we might need to iterate.
        # Assuming standard aiogram 3.x RedisStorage key pattern: "fsm:{bot_id}:{chat_id}:{user_id}:state"
        
        # NOTE: Scan might be slow on huge DB, but for admin panel it's acceptable
        all_keys = await redis_client.keys("fsm:*")
        
        state_counts = {}
        total_users_with_state = 0
        
        for key in all_keys:
            if not key.endswith(":state"):
                continue
            
            state_val = await redis_client.get(key)
            if state_val:
                state_counts[state_val] = state_counts.get(state_val, 0) + 1
                total_users_with_state += 1
                
        if not state_counts:
            await message.reply("📊 <b>States Statistics:</b>\nCurrently no active states found.", parse_mode="HTML")
            return

        text = f"📊 <b>States Statistics ({total_users_with_state} active):</b>\n\n"
        
        # Sort by count desc
        sorted_states = sorted(state_counts.items(), key=lambda x: x[1], reverse=True)
        
        for state_name, count in sorted_states:
            text += f"🔹 <code>{state_name}</code>: {count}\n"
            
        await message.reply(text, parse_mode="HTML")
        
    except Exception as e:
        await message.reply(f"❌ Не удалось получить статистику стейтов: {e}")

async def cmd_add_bot(message: Message, bot_manager: 'BotManager'):
    """
    Usage: /add_bot <token>
    """
    if not message.text:
        return
    args = message.text.split()
    if len(args) > 1:
        new_token = args[1]
        await message.reply(f"Пытаюсь запустить бота с токеном: {new_token[:10]}...")
        try:
            await bot_manager.create_bot(new_token)
            await message.reply(f"Бот {new_token[:10]}... успешно добавлен и запущен.")
        except Exception as e:
            await message.reply(f"Ошибка при запуске: {e}")
    else:
        await message.reply("Использование: /add_bot &lt;токен&gt;")

async def cmd_add_link_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Сначала создайте категории.")
    await message.answer("🔗 Выберите категорию, в которой находится товар:", reply_markup=get_cat_sel_for_add_link_kb(cats))

async def process_add_link_sel_cat(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    
    limit = 15
    total_count = await count_products(cat_id) # This just counts rows
    total_pages = math.ceil(total_count / limit)
    
    # get_products_paginated now includes link_count
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ В этой категории нет товаров.", show_alert=True)
        return
        
    await callback_query.message.edit_text(
        "🔗 <b>Выберите товар для добавления ссылки:</b>\n"
        "<i>Если лимит ссылок (5) исчерпан, кнопка будет недоступна.</i>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_add_link_kb(prods, cat_id, 0, total_pages)
    )
    await callback_query.answer()

async def process_add_link_prod_pagination(callback_query: CallbackQuery):
    # add_link_prod_page:cat_id:page
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_prod_sel_for_add_link_kb(prods, cat_id, page, total_pages)
    )
    await callback_query.answer()

async def process_add_link_prod_sel(callback_query: CallbackQuery, state: FSMContext):
    prod_id = int(callback_query.data.split(":")[1])
    
    # Check link count again for safety? Or trust UI.
    # Let's trust UI for speed, or re-check.
    # UI logic handles "alert_links_full" callback separately.
    
    await state.update_data(add_link_prod_id=prod_id)
    await state.set_state(AdminStates.waiting_for_link_name)
    
    await callback_query.message.answer("📝 Введите название для кнопки-ссылки:")
    await callback_query.answer()

async def alert_links_full_callback(callback_query: CallbackQuery):
    await callback_query.answer("⛔ У этого товара уже 5 ссылок (максимум).", show_alert=True)

async def cancel_add_link_callback(callback_query: CallbackQuery, state: FSMContext):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")
    
async def back_to_add_link_cat_callback(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    await callback_query.message.edit_text("🔗 Выберите категорию, в которой находится товар:", reply_markup=get_cat_sel_for_add_link_kb(cats))

async def process_add_link_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) > 30:
        await message.reply("⚠️ Название слишком длинное. Максимум 30 символов.")
        return
        
    await state.update_data(add_link_name=name)
    await state.set_state(AdminStates.waiting_for_link_url)
    await message.reply("🔗 Теперь отправьте ссылку (URL):")

async def process_add_link_url(message: Message, state: FSMContext):
    url = message.text.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
         # Auto-fix?
         url = "https://" + url
         
    # Basic validation
    if "." not in url:
        await message.reply("⚠️ Некорректная ссылка. Попробуйте еще раз.")
        return

    data = await state.get_data()
    prod_id = data.get("add_link_prod_id")
    name = data.get("add_link_name")
    
    from database import add_product_link
    try:
        await add_product_link(prod_id, name, url)
        await message.reply(f"✅ Ссылка <b>{name}</b> успешно добавлена к товару!", parse_mode="HTML")
        await state.clear()
        
        # Return to Add Menu?
        await cmd_add_menu(message, state)
        
    except Exception as e:
         await message.reply(f"❌ Ошибка добавления: {e}")


async def cmd_delete_prod_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Нет категорий.")
    await message.answer("🗑 Выберите категорию для удаления товара:", reply_markup=get_cat_sel_for_prod_delete_kb(cats))

async def process_delete_prod_sel_cat(callback_query: CallbackQuery):
    cat_id = int(callback_query.data.split(":")[1])
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ В этой категории нет товаров.", show_alert=True)
        return

    await callback_query.message.edit_text(
        "🗑 <b>Выберите товар для удаления:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_delete_kb(prods, cat_id, 0, total_pages)
    )
    await callback_query.answer()

async def process_delete_prod_pagination(callback_query: CallbackQuery):
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_prod_sel_for_delete_kb(prods, cat_id, page, total_pages)
    )
    await callback_query.answer()

async def process_delete_prod_select(callback_query: CallbackQuery):
    prod_id = int(callback_query.data.split(":")[1])
    # Fetch prod name for confirmation
    prod = await get_product_by_id(prod_id)
    
    name = prod['name'] if prod else "Unknown"
    
    await callback_query.message.edit_text(
        f"⚠️ Вы уверены, что хотите удалить товар <b>{name}</b>?\nЭто действие нельзя отменить.",
        parse_mode="HTML",
        reply_markup=get_prod_delete_confirm_kb(prod_id)
    )
    await callback_query.answer()

async def process_delete_prod_confirm(callback_query: CallbackQuery):
    prod_id = int(callback_query.data.split(":")[1])
    
    try:
        await delete_product(prod_id)
        await callback_query.message.edit_text("✅ Товар успешно удален.")
    except Exception as e:
        await callback_query.message.edit_text(f"❌ Ошибка удаления: {e}")
        
    await callback_query.answer()

async def process_delete_prod_cancel(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_delete_prod_back_to_cat(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    if not cats:
         await callback_query.answer("Нет категорий", show_alert=True)
         return
    await callback_query.message.edit_text("🗑 Выберите категорию для удаления товара:", reply_markup=get_cat_sel_for_prod_delete_kb(cats))

async def cmd_delete_link_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Нет категорий.")
    await message.answer("🔗 Выберите категорию для удаления ссылки:", reply_markup=get_cat_sel_for_del_link_kb(cats))

async def process_del_link_sel_cat(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    await state.update_data(del_link_cat_id=cat_id)
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    
    # get_products_paginated includes link_count
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ В этой категории нет товаров.", show_alert=True)
        return

    await callback_query.message.edit_text(
        "🔗 <b>Выберите товар у которого удалить ссылку:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_del_link_kb(prods, cat_id, 0, total_pages)
    )
    await callback_query.answer()

async def process_del_link_prod_pagination(callback_query: CallbackQuery):
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_prod_sel_for_del_link_kb(prods, cat_id, page, total_pages)
    )
    await callback_query.answer()

async def process_del_link_prod_sel(callback_query: CallbackQuery, state: FSMContext):
    prod_id = int(callback_query.data.split(":")[1])
    await state.update_data(del_link_prod_id=prod_id)
    
    links = await get_product_links(prod_id)
    if not links:
        await callback_query.answer("⚠️ У этого товара нет ссылок.", show_alert=True)
        return
        
    await callback_query.message.edit_text(
        "🔗 <b>Выберите ссылку для удаления:</b>",
        parse_mode="HTML",
        reply_markup=get_links_delete_kb(links, prod_id)
    )
    await callback_query.answer()

async def process_del_link_sel_link(callback_query: CallbackQuery):
    link_id = int(callback_query.data.split(":")[1])
    
    # Fetch link details for confirm ?? or just confirm
    await callback_query.message.edit_text(
        "⚠️ Вы уверены, что хотите удалить эту ссылку?",
        reply_markup=get_link_delete_confirm_kb(link_id)
    )
    await callback_query.answer()

async def process_del_link_confirm(callback_query: CallbackQuery, state: FSMContext):
    link_id = int(callback_query.data.split(":")[1])
    try:
        await delete_product_link(link_id)
        await callback_query.answer("✅ Ссылка успешно удалена.", show_alert=True)
        # Refresh list
        await process_del_link_back_to_list(callback_query, state)
    except Exception as e:
        await callback_query.message.edit_text(f"❌ Ошибка: {e}")
        await callback_query.answer()

async def process_del_link_cancel(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_del_link_back_to_list(callback_query: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    prod_id = data.get("del_link_prod_id")
    if not prod_id:
        await callback_query.answer("Ошибка контекста", show_alert=True)
        return
        
    links = await get_product_links(prod_id)
    # If links empty, maybe go back to cat?
    if not links:
         # Fallback to category/product list?
         # Let's just show empty or back.
         await callback_query.message.edit_text("🔗 Ссылок больше нет.", reply_markup=None) 
         # Or better: call process_del_link_back_to_prod logic?
         # But that shows products.
         # Let's show links kb anyway (it handles empty list? get_links_delete_kb iterates.)
    
    if links:
        await callback_query.message.edit_text(
            "🔗 <b>Выберите ссылку для удаления:</b>",
            parse_mode="HTML",
            reply_markup=get_links_delete_kb(links, prod_id)
        )
    else:
        # Show alert and go back to product
        await callback_query.answer("Ссылок нет", show_alert=True)
        # We need to call process_del_link_back_to_prod manually
        await process_del_link_back_to_prod(callback_query, state)

async def process_del_link_back_to_cat(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    if not cats:
         await callback_query.answer("Нет категорий", show_alert=True)
         return
    await callback_query.message.edit_text("🔗 Выберите категорию для удаления ссылки:", reply_markup=get_cat_sel_for_del_link_kb(cats))

async def process_del_link_back_to_prod(callback_query: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cat_id = data.get("del_link_cat_id")
    
    if not cat_id:
        await process_del_link_back_to_cat(callback_query, state)
        return

    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    prods = await get_products_paginated(cat_id, limit, 0)
    
    await callback_query.message.edit_text(
        "🗑 <b>Выберите товар для удаления ссылки:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_del_link_kb(prods, cat_id, 0, total_pages)
    )


async def cmd_rename_link_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Нет категорий.")
    await message.answer("✏️ Выберите категорию для смены названия ссылки:", reply_markup=get_cat_sel_for_link_rename_kb(cats))

async def process_rename_link_sel_cat(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    await state.update_data(rename_link_cat_id=cat_id)
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ Нет товаров.", show_alert=True)
        return

    await callback_query.message.edit_text(
        "✏️ <b>Выберите товар:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_link_rename_kb(prods, cat_id, 0, total_pages)
    )
    await callback_query.answer()

async def process_rename_link_prod_pagination(callback_query: CallbackQuery):
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_prod_sel_for_link_rename_kb(prods, cat_id, page, total_pages)
    )
    await callback_query.answer()

async def process_rename_link_prod_sel(callback_query: CallbackQuery):
    prod_id = int(callback_query.data.split(":")[1])
    
    links = await get_product_links(prod_id)
    if not links:
        await callback_query.answer("⚠️ Нет ссылок.", show_alert=True)
        return
        
    await callback_query.message.edit_text(
        "✏️ <b>Выберите ссылку для переименования:</b>",
        parse_mode="HTML",
        reply_markup=get_links_rename_kb(links, prod_id)
    )
    await callback_query.answer()

async def process_rename_link_sel_link(callback_query: CallbackQuery, state: FSMContext):
    link_id = int(callback_query.data.split(":")[1])
    
    # We should fetch current name? Or just ask new.
    # Just ask new.
    await state.update_data(rename_link_id=link_id)
    await state.set_state(AdminStates.waiting_for_link_new_name)
    
    await callback_query.message.edit_text(f"✏️ Введите новое название для ссылки:")
    await callback_query.answer()

async def process_link_new_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) > 30:
        await message.reply("⚠️ Название слишком длинное (макс 30).")
        return
        
    data = await state.get_data()
    link_id = data.get("rename_link_id")
    
    try:
        await update_link_name(link_id, name)
        await message.reply(f"✅ Название изменено на <b>{name}</b>.", parse_mode="HTML", reply_markup=name_menu_kb)
        await state.clear()
        
    except Exception as e:
        await message.reply(f"❌ Ошибка: {e}")

async def process_rename_link_cancel(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_rename_link_back_to_cat(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    if not cats:
         await callback_query.answer("Нет категорий", show_alert=True)
         return
    await callback_query.message.edit_text("✏️ Выберите категорию для смены названия ссылки:", reply_markup=get_cat_sel_for_link_rename_kb(cats))

async def process_rename_link_back_to_prod(callback_query: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cat_id = data.get("rename_link_cat_id")
    
    if not cat_id:
        await process_rename_link_back_to_cat(callback_query, state)
        return

    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    prods = await get_products_paginated(cat_id, limit, 0) # Page 0 default
    
    await callback_query.message.edit_text(
        "✏️ <b>Выберите товар:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_link_rename_kb(prods, cat_id, 0, total_pages)
    )

async def cmd_order_link_handler(message: Message, state: FSMContext):
    cats = await get_categories()
    if not cats:
        return await message.reply("⚠️ Нет категорий.")
    await message.answer("🔗 Выберите категорию для настройки очерёдности ссылок:", reply_markup=get_cat_sel_for_link_order_kb(cats))

async def process_order_link_sel_cat(callback_query: CallbackQuery, state: FSMContext):
    cat_id = int(callback_query.data.split(":")[1])
    await state.update_data(order_link_cat_id=cat_id)
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    
    prods = await get_products_paginated(cat_id, limit, 0)
    
    if not prods:
        await callback_query.answer("⚠️ Нет товаров.", show_alert=True)
        return

    await callback_query.message.edit_text(
        "🔗 <b>Выберите товар:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_link_order_kb(prods, cat_id, 0, total_pages)
    )
    await callback_query.answer()

async def process_order_link_prod_pagination(callback_query: CallbackQuery):
    parts = callback_query.data.split(":")
    cat_id = int(parts[1])
    page = int(parts[2])
    
    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    offset = page * limit
    
    prods = await get_products_paginated(cat_id, limit, offset)
    
    await callback_query.message.edit_reply_markup(
        reply_markup=get_prod_sel_for_link_order_kb(prods, cat_id, page, total_pages)
    )
    await callback_query.answer()

async def process_order_link_prod_sel(callback_query: CallbackQuery):
    prod_id = int(callback_query.data.split(":")[1])
    
    links = await get_product_links(prod_id)
    if not links:
        await callback_query.answer("⚠️ Нет ссылок у этого товара.", show_alert=True)
        return
        
    await callback_query.message.edit_text(
        "🔗 <b>Настройка очерёдности ссылок:</b>",
        parse_mode="HTML",
        reply_markup=get_links_order_kb(links, prod_id)
    )
    await callback_query.answer()

async def process_order_link_move(callback_query: CallbackQuery):
    parts = callback_query.data.split(":") 
    # order_link_move:LINK_ID:DIR
    link_id = int(parts[1])
    direction = parts[2]
    
    link = await get_link_by_id(link_id)
    if not link:
        return await callback_query.answer("Ссылка не найдена")
        
    prod_id = link['product_id']
    current_pos = link['position']
    target = await get_adjacent_link(prod_id, current_pos, direction)
         
    if target:
        await update_link_position(link_id, target['position'])
        await update_link_position(target['id'], current_pos)
            
        # Refresh
        links = await get_product_links(prod_id)
        
        await callback_query.message.edit_reply_markup(
            reply_markup=get_links_order_kb(links, prod_id)
        )
    await callback_query.answer()

async def process_order_link_cancel(callback_query: CallbackQuery):
    await callback_query.message.delete()
    await callback_query.answer("Отменено")

async def process_order_link_back_to_cat(callback_query: CallbackQuery, state: FSMContext):
    cats = await get_categories()
    if not cats:
         await callback_query.answer("Нет категорий", show_alert=True)
         return
    await callback_query.message.edit_text("🔗 Выберите категорию для настройки очерёдности ссылок:", reply_markup=get_cat_sel_for_link_order_kb(cats))

async def process_order_link_back_to_prod(callback_query: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cat_id = data.get("order_link_cat_id")
    
    if not cat_id:
        await process_order_link_back_to_cat(callback_query, state)
        return

    limit = 15
    total_count = await count_products(cat_id)
    total_pages = math.ceil(total_count / limit)
    prods = await get_products_paginated(cat_id, limit, 0)
    
    await callback_query.message.edit_text(
        "🔗 <b>Выберите товар:</b>",
        parse_mode="HTML",
        reply_markup=get_prod_sel_for_link_order_kb(prods, cat_id, 0, total_pages)
    )

async def cmd_remove_bot(message: Message, bot_manager: 'BotManager'):
    """
    Usage: /remove_bot <token>
    """
    if not message.text:
        return
    args = message.text.split()
    if len(args) > 1:
        remove_token_arg = args[1]
        try:
            await bot_manager.remove_bot(remove_token_arg)
            await message.reply(f"Бот {remove_token_arg[:10]}... удален.")
        except Exception as e:
            await message.reply(f"Ошибка при удалении: {e}")
    else:
        await message.reply("Использование: /remove_bot &lt;токен&gt;")

# Factory function
def setup_admin_router() -> Router:
    router = Router()
    router.message.filter(IsAdmin())
    
    # Global Back button
    router.message.register(cmd_back_to_main, F.text == "🔙 Назад")
    
    # Main Commands
    router.message.register(cmd_admin_panel, Command("admin_panel"))
    
    # Founder Only
    router.message.register(cmd_developer, Command("developer"), IsAdmin(role="founder"))
    router.message.register(cmd_add_bot, Command("add_bot"), IsAdmin(role="founder"))
    router.message.register(cmd_remove_bot, Command("remove_bot"), IsAdmin(role="founder"))
    
    # Management (Founder Only - Extended for Co-Founder)
    router.message.register(cmd_management, Command("management"), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.message.register(cmd_mailing_menu, F.text == "📢 Рассылка", StateFilter(ManagementStates.menu), IsAdmin(role=["founder", "co_founder"]))
    router.message.register(cmd_mailing_scope_handler, ManagementStates.mailing_scope, IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(process_bot_mail_pagination_callback, F.data.startswith("bot_mail_page:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(process_sel_bot_mailing_callback, F.data.startswith("mail_bot:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(cancel_bot_mail_callback, F.data == "cancel_bot_mail", IsAdmin(role=["founder", "co_founder"]))
    router.message.register(process_mailing_content, ManagementStates.mailing_content, IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(mailing_send_callback, F.data == "mailing_send", IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(mailing_cancel_callback, F.data == "mailing_cancel", IsAdmin(role=["founder", "co_founder"]))
    router.message.register(cmd_bot_management_menu, F.text == "🤖 Управление ботами", StateFilter(ManagementStates.menu), IsAdmin(role=["founder", "co_founder"]))
    router.message.register(cmd_add_bot_ui, F.text == "➕ Добавить бота", StateFilter(ManagementStates.bot_management), IsAdmin(role=["founder", "co_founder"]))
    router.message.register(process_add_bot_token, ManagementStates.waiting_for_bot_token, IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(cancel_bot_add_callback, F.data == "cancel_bot_add", IsAdmin(role=["founder", "co_founder"]))
    
    router.message.register(cmd_remove_bot_ui, F.text == "➖ Удалить бота", StateFilter(ManagementStates.bot_management), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(process_bot_pagination_callback, F.data.startswith("bot_del_page:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(process_delete_bot_callback, F.data.startswith("del_bot:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(cancel_bot_del_callback, F.data == "cancel_bot_del", IsAdmin(role=["founder", "co_founder"]))

    router.message.register(cmd_admin_management_menu, F.text == "👥 Админы", StateFilter(ManagementStates.menu), IsAdmin(role=["founder", "co_founder"]))
    router.message.register(cmd_add_new_admin, F.text == "➕ Добавить", StateFilter(ManagementStates.admins), IsAdmin(role=["founder", "co_founder"]))
    router.message.register(cmd_remove_admin_ui, F.text == "➖ Удалить", StateFilter(ManagementStates.admins), IsAdmin(role=["founder", "co_founder"]))
    
    # Admin deletion callbacks
    router.callback_query.register(process_admin_delete_pagination, F.data.startswith("admin_del_page:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(process_delete_admin_callback, F.data.startswith("del_admin:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(cancel_admin_del_callback, F.data == "cancel_admin_del", IsAdmin(role=["founder", "co_founder"]))

    router.message.register(cmd_export_target_menu, F.text == "📤 Выгрузка", StateFilter(ManagementStates.menu, AdminStates.menu), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.message.register(cmd_export_scope_init, F.text == "👥 Пользователи", ManagementStates.export_target, IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.message.register(cmd_export_scope_handler, ManagementStates.export_scope, IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(process_bot_export_pagination_callback, F.data.startswith("bot_sel_page:"), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(process_sel_bot_export_callback, F.data.startswith("sel_bot_export:"), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(cancel_bot_sel_callback, F.data == "cancel_bot_sel", IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.message.register(process_export_final, F.text.in_(["📄 CSV", "📊 Excel"]), ManagementStates.export_format, IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    
    # Content Managers (Founder, Co-Founder or Admin)
    router.message.register(cmd_add_menu, F.text == "➕ Добавить", StateFilter(AdminStates.menu), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(cmd_delete_menu, F.text == "🗑 Удалить", StateFilter(AdminStates.menu), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(cmd_change_menu, F.text == "✏️ Поменять", StateFilter(AdminStates.menu), IsAdmin(role=["founder", "co_founder", "admin"]))
    
    # View (All Admins)
    router.message.register(cmd_view_menu, F.text == "👁 Посмотреть")
    
    # Change Submenus
    router.message.register(cmd_order_menu, F.text == "🔢 Очерёдность", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(cmd_name_menu, F.text == "✏️ Названия", IsAdmin(role=["founder", "co_founder", "admin"]))
    
    # Dev Navigation (Founder Only)
    router.message.register(cmd_open_redis_menu, F.text == "Redis", IsAdmin(role="founder"))
    
    # Action Placeholders (Add)
    router.message.register(cmd_add_category, F.text == "➕ Добавить категорию товаров", IsAdmin(role=["founder", "co_founder", "admin"]))
    
    # Add Admin Logic
    router.message.register(process_category_name, AdminStates.waiting_for_category_name, IsAdmin(role=["founder", "co_founder", "admin"]))
    
    router.message.register(process_admin_id, AdminStates.waiting_for_admin_id, IsAdmin(role=["founder", "co_founder"]), F.user_shared | F.text)
    router.callback_query.register(process_admin_role_callback, F.data.startswith("set_role:"), IsAdmin(role=["founder", "co_founder"]))
    router.callback_query.register(cancel_admin_add_callback, F.data == "cancel_admin_add", IsAdmin(role=["founder", "co_founder"]))
    
    # Action Placeholders (Delete - Actual UI)
    router.message.register(cmd_delete_category_ui, F.text == "🗑 Удалить категорию товаров", IsAdmin(role=["founder", "co_founder", "admin"]))
    
    # Debug Actions (Founder Only)
    router.message.register(cmd_ping_redis, F.text == "Redis Ping", IsAdmin(role="founder"))
    router.message.register(cmd_redis_dump, F.text == "Redis JSON", IsAdmin(role="founder"))
    router.message.register(cmd_show_states, F.text == "State", IsAdmin(role="founder"))
    
    # Ordering handlers
    router.message.register(cmd_order_cat_handler, AdminStates.order, F.text == "📂 Очерёдность категории", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(cmd_order_prod_handler, AdminStates.order, F.text == "📦 Очерёдность товара", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_cat_pagination, F.data.startswith("order_cat_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_cat_callback, F.data.startswith("order_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_sel_cat_callback, F.data.startswith("order_sel_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_prod_pagination, F.data.startswith("order_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_prod_callback, F.data.startswith("order_prod:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(back_to_order_menu_callback, F.data == "back_to_order_menu", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_prod_back_to_cat, F.data == "back_to_cat_sel_order", IsAdmin(role=["founder", "co_founder", "admin"]))

    # Category deletion callbacks
    router.callback_query.register(process_delete_category_pagination, F.data.startswith("cat_del_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_category_callback, F.data.startswith("del_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_category_confirm, F.data.startswith("del_cat_confirm:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_category_back, F.data == "del_cat_cancel", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(cancel_cat_del_callback, F.data == "cancel_cat_del", IsAdmin(role=["founder", "co_founder", "admin"]))

    # Category Rename Handlers
    router.message.register(cmd_rename_category_ui, F.text == "📂 Название категории", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_category_pagination, F.data.startswith("cat_rename_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_category_start, F.data.startswith("rename_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(cancel_cat_rename_callback, F.data == "cancel_cat_rename", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(process_category_new_name, AdminStates.waiting_for_category_new_name, IsAdmin(role=["founder", "co_founder", "admin"]))

    # Product Rename Handlers
    router.message.register(cmd_rename_product_handler, F.text == "📦 Название товара", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_prod_sel_cat_callback, F.data.startswith("rename_sel_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_product_pagination, F.data.startswith("rename_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_product_start, F.data.startswith("rename_prod:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_prod_back_to_cat, F.data == "back_to_rename_prod_cat", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(cancel_prod_rename_callback, F.data == "cancel_prod_rename", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(process_product_new_name, AdminStates.waiting_for_product_new_name, IsAdmin(role=["founder", "co_founder", "admin"]))

    # User Viewer Handlers
    router.message.register(cmd_view_users_handler, F.text == "👥 Посмотреть пользователей в ботах", IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(process_view_users_pagination, F.data.startswith("users_page:"), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(cmd_start_user_search, F.data == "start_user_search", IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.message.register(process_user_search_query, AdminStates.waiting_for_user_search_query, IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(process_view_users_search_pagination, F.data.startswith("users_search_page:"), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(cmd_stop_user_search, F.data == "stop_user_search", IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(cmd_jump_user_page, F.data == "jump_user_page", IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.message.register(process_user_page_jump, AdminStates.waiting_for_user_page_number, IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(process_view_user_callback, F.data.startswith("view_user:"), IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))
    router.callback_query.register(back_to_view_menu_callback, F.data == "back_to_view_menu", IsAdmin(role=["founder", "co_founder", "admin", "moderator"]))

    # Add Link Handlers
    router.message.register(cmd_add_link_handler, F.text == "🔗 Добавить ссылку на товар", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_add_link_sel_cat, F.data.startswith("add_link_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_add_link_prod_pagination, F.data.startswith("add_link_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_add_link_prod_sel, F.data.startswith("add_link_prod:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(alert_links_full_callback, F.data == "alert_links_full", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(cancel_add_link_callback, F.data == "cancel_add_link", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(back_to_add_link_cat_callback, F.data == "back_to_add_link_cat", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(process_add_link_name, AdminStates.waiting_for_link_name, IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(process_add_link_url, AdminStates.waiting_for_link_url, IsAdmin(role=["founder", "co_founder", "admin"]))

    # Delete Product Handlers
    router.message.register(cmd_delete_prod_handler, F.text == "🗑 Удалить товар в категории", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_sel_cat, F.data.startswith("del_prod_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_pagination, F.data.startswith("del_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_select, F.data.startswith("del_prod_sel:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_confirm, F.data.startswith("del_prod_confirm:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_cancel, F.data == "del_prod_cancel", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_cancel, F.data == "cancel_del_prod_flow", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_delete_prod_back_to_cat, F.data == "back_to_del_prod_cat", IsAdmin(role=["founder", "co_founder", "admin"]))

    # Delete Link Handlers
    router.message.register(cmd_delete_link_handler, F.text == "🗑 Удалить ссылку на товар", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_sel_cat, F.data.startswith("del_link_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_prod_pagination, F.data.startswith("del_link_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_prod_sel, F.data.startswith("del_link_prod:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_sel_link, F.data.startswith("del_link_sel:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_confirm, F.data.startswith("del_link_confirm:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_back_to_list, F.data == "del_link_cancel", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_cancel, F.data == "cancel_del_link_flow", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_back_to_cat, F.data == "back_to_del_link_cat", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_del_link_back_to_prod, F.data == "back_to_del_link_prod", IsAdmin(role=["founder", "co_founder", "admin"]))
    
    # Rename Link Handlers
    router.message.register(cmd_rename_link_handler, F.text == "🔗 Название ссылки", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_sel_cat, F.data.startswith("rename_link_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_prod_pagination, F.data.startswith("rename_link_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_prod_sel, F.data.startswith("rename_link_prod:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_sel_link, F.data.startswith("rename_link_sel:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.message.register(process_link_new_name, AdminStates.waiting_for_link_new_name, IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_cancel, F.data == "cancel_rename_link_flow", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_back_to_cat, F.data == "back_to_rename_link_cat", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_rename_link_back_to_prod, F.data == "back_to_rename_link_prod", IsAdmin(role=["founder", "co_founder", "admin"]))

    # Order Link Handlers
    router.message.register(cmd_order_link_handler, F.text == "🔗 Очерёдность ссылки", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_sel_cat, F.data.startswith("order_link_cat:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_prod_pagination, F.data.startswith("order_link_prod_page:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_prod_sel, F.data.startswith("order_link_prod:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_move, F.data.startswith("order_link_move:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_cancel, F.data == "cancel_order_link", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_back_to_cat, F.data == "back_to_order_link_cat", IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_order_link_back_to_prod, F.data == "back_to_order_link_prod", IsAdmin(role=["founder", "co_founder", "admin"]))
    
    # User Details
    router.callback_query.register(process_view_user_callback, F.data.startswith("view_user:"), IsAdmin(role=["founder", "co_founder", "admin"]))
    router.callback_query.register(process_close_user_view, F.data == "close_user_view", IsAdmin(role=["founder", "co_founder", "admin"]))
    
    return router
