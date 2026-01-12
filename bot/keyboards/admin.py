from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, KeyboardButtonRequestUser, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
import json

# Main Admin Panel Keyboard
admin_panel_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="➕ Добавить"),
            KeyboardButton(text="👁 Посмотреть")
        ],
        [
            KeyboardButton(text="✏️ Поменять"),
            KeyboardButton(text="🗑 Удалить")
        ]
    ],
    resize_keyboard=True,
    is_persistent=True,
    input_field_placeholder="Выберите действие..."
)

# "Add" Submenu Keyboard
add_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Добавить категорию товаров")],
        [KeyboardButton(text="➕ Добавить товар в категорию")],
        [KeyboardButton(text="🔗 Добавить ссылку на товар")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# "Delete" Submenu Keyboard
delete_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🗑 Удалить категорию товаров")],
        [KeyboardButton(text="🗑 Удалить товар в категории")],
        [KeyboardButton(text="🗑 Удалить ссылку на товар")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# "Change" Main Submenu
change_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🔢 Очерёдность")],
        [KeyboardButton(text="✏️ Названия")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# "Change -> Order" Submenu
order_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📂 Очерёдность категории")],
        [KeyboardButton(text="📦 Очерёдность товара")],
        [KeyboardButton(text="🔗 Очерёдность ссылки")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# "Change -> Names" Submenu
name_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📂 Название категории")],
        [KeyboardButton(text="📦 Название товара")],
        [KeyboardButton(text="🔗 Название ссылки")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# "View" Submenu
view_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👥 Посмотреть пользователей в ботах")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# Role Based Menus
founder_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Добавить"), KeyboardButton(text="👁 Посмотреть")],
        [KeyboardButton(text="✏️ Поменять"), KeyboardButton(text="🗑 Удалить")]
    ],
    resize_keyboard=True
)

manager_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Добавить"), KeyboardButton(text="👁 Посмотреть")],
        [KeyboardButton(text="✏️ Поменять"), KeyboardButton(text="🗑 Удалить")]
    ],
    resize_keyboard=True
)

moderator_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👁 Посмотреть"), KeyboardButton(text="📤 Выгрузка")]
    ],
    resize_keyboard=True
)

# Management Panel (Founder only)
management_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📢 Рассылка"), KeyboardButton(text="🤖 Управление ботами")],
        [KeyboardButton(text="👥 Админы"), KeyboardButton(text="📤 Выгрузка")]
    ],
    resize_keyboard=True
)

management_admin_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📤 Выгрузка")]
    ],
    resize_keyboard=True
)

bot_management_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Добавить бота")],
        [KeyboardButton(text="➖ Удалить бота")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

admin_management_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Добавить")],
        [KeyboardButton(text="➖ Удалить")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

export_target_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👥 Пользователи")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

export_format_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📄 CSV"), KeyboardButton(text="📊 Excel")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

export_scope_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🌍 Все пользователи")],
        [KeyboardButton(text="🤖 Выбрать бота")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

# Alias for backward compatibility or easier use
admin_panel_kb = manager_kb

# Keyboard for selecting a user (using request_user)
choose_user_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👤 Выбрать пользователя", request_user=KeyboardButtonRequestUser(request_id=1, user_is_bot=False))],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True,
    input_field_placeholder="Или введите ID вручную..."
)

mailing_scope_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🌍 Всем ботам")],
        [KeyboardButton(text="🤖 Определенному боту")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True
)

mailing_confirm_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🚀 Отправить", callback_data="mailing_send"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="mailing_cancel")
        ]
    ]
)

def get_admin_role_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Со-Основатель", callback_data=f"set_role:co_founder:{user_id}")
            ],
            [
                InlineKeyboardButton(text="Администратор", callback_data=f"set_role:admin:{user_id}"),
                InlineKeyboardButton(text="Модератор", callback_data=f"set_role:moderator:{user_id}")
            ],
            [
                InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_admin_add")
            ]
        ]
    )

def get_admins_delete_kb(admins_page: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    
    # 1. Admin buttons
    for admin_id, display_name in admins_page:
        kb.append([InlineKeyboardButton(text=f"🗑 {display_name}", callback_data=f"del_admin:{admin_id}")])
    
    # 2. Navigation buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"admin_del_page:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"admin_del_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    # 3. Cancel button
    kb.append([InlineKeyboardButton(text="🔙 Отмена", callback_data="cancel_admin_del")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_bots_delete_kb(bots_page: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """
    bots_page: list of (token, metadata_json)
    """
    import json
    kb = []
    
    for token, metadata_json in bots_page:
        try:
            m = json.loads(metadata_json)
            name = m.get("first_name", "Unknown")
            username = m.get("username", "None")
            
            id_part = token.split(":")[0]
            btn_text = f"🗑 {id_part[:3]}...:...{token[-3:]} {name} (@{username})"
            
            kb.append([InlineKeyboardButton(text=btn_text, callback_data=f"del_bot:{token}")])
        except Exception:
            kb.append([InlineKeyboardButton(text=f"🗑 {token[:10]}...", callback_data=f"del_bot:{token}")])
            
    # 2. Navigation buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"bot_del_page:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"bot_del_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)

    kb.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_bot_del")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

cancel_bot_add_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_bot_add")]
    ]
)

def get_bots_selection_kb(bots_page: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """
    bots_page: list of (token, metadata_json)
    """
    import json
    kb = []
    
    for token, metadata_json in bots_page:
        try:
            m = json.loads(metadata_json)
            # Format: Name @username
            name = m.get('first_name', 'Unknown')
            username = m.get('username', '')
            display_text = f"🤖 {name}"
            if username:
                display_text += f" @{username}"
                
            kb.append([InlineKeyboardButton(text=display_text, callback_data=f"sel_bot_export:{token}")])
        except Exception:
            kb.append([InlineKeyboardButton(text=f"🤖 {token[:10]}...", callback_data=f"sel_bot_export:{token}")])
            
    # Navigation buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"bot_sel_page:{page-1}"))
    
    if total_pages > 0:
        nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"bot_sel_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)

    kb.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_bot_sel")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_bots_mailing_kb(bots_page: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """
    bots_page: list of (token, metadata_json)
    """
    kb = []
    
    for token, metadata_json in bots_page:
        try:
            m = json.loads(metadata_json)
            name = m.get('first_name', 'Unknown')
            username = m.get('username', '')
            display_text = f"🤖 {name}"
            if username:
                display_text += f" @{username}"
                
            kb.append([InlineKeyboardButton(text=display_text, callback_data=f"mail_bot:{token}")])
        except Exception:
            kb.append([InlineKeyboardButton(text=f"🤖 {token[:10]}...", callback_data=f"mail_bot:{token}")])
            
    # Navigation buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"bot_mail_page:{page-1}"))
    
    if total_pages > 0:
        nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"bot_mail_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)

    kb.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_bot_mail")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_categories_delete_kb(categories_page: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    
    # 1. Category buttons
    for cat in categories_page:
        kb.append([InlineKeyboardButton(text=f"🗑 {cat['name']}", callback_data=f"del_cat:{cat['id']}")])
    
    # 2. Navigation buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"cat_del_page:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"cat_del_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    # 3. Cancel button
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_cat_del")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_cat_delete_confirm_kb(cat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"del_cat_confirm:{cat_id}"),
            InlineKeyboardButton(text="❌ Нет, отмена", callback_data="del_cat_cancel")
        ]
    ])

def get_categories_order_kb(categories: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([
            InlineKeyboardButton(text=f"[{cat['position']}] {cat['name']}", callback_data="ignore"),
            InlineKeyboardButton(text="⬆️", callback_data=f"order_cat:{cat['id']}:up:{page}"),
            InlineKeyboardButton(text="⬇️", callback_data=f"order_cat:{cat['id']}:down:{page}")
        ])
        
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"order_cat_page:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"order_cat_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="back_to_order_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_products_order_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    for prod in products:
        kb.append([
            InlineKeyboardButton(text=f"[{prod['position']}] {prod['name']}", callback_data="ignore"),
            InlineKeyboardButton(text="⬆️", callback_data=f"order_prod:{prod['id']}:up:{page}"),
            InlineKeyboardButton(text="⬇️", callback_data=f"order_prod:{prod['id']}:down:{page}")
        ])
        
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"order_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"order_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data=f"back_to_cat_sel_order")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_cat_sel_for_prod_order_kb(categories: list) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"order_sel_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="back_to_order_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_categories_rename_kb(categories_page: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """
    Shows list of categories. Clicking one opens rename dialog.
    """
    kb = []
    
    # 1. Category buttons
    for cat in categories_page:
        kb.append([InlineKeyboardButton(text=f"✏️ {cat['name']}", callback_data=f"rename_cat:{cat['id']}")])
    
    # 2. Navigation buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"cat_rename_page:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"cat_rename_page:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    # 3. Cancel button
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_cat_rename")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_cat_sel_for_prod_rename_kb(categories: list) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"rename_sel_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_prod_rename")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_products_rename_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """
    Shows list of products to rename.
    """
    kb = []
    
    for prod in products:
        kb.append([InlineKeyboardButton(text=f"✏️ {prod['name']}", callback_data=f"rename_prod:{prod['id']}")])
    
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"rename_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"rename_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    # Back button
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_rename_prod_cat")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_users_list_kb(users: list, page: int, total_pages: int, is_search: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    # 1. Users List
    for user in users:
        # Format: username (Id: 123456)
        # If no username, use First Name
        u_name = f"@{user['username']}" if user.get('username') else user.get('first_name', 'Unknown')
        btn_text = f"{u_name} (Id: {user['user_id']})"
        builder.row(InlineKeyboardButton(text=btn_text, callback_data=f"view_user:{user['user_id']}"))
        
    # 2. Actions: Jump and Search
    actions = []
    actions.append(InlineKeyboardButton(text="🔢 Стр.", callback_data="jump_user_page"))
    if is_search:
        actions.append(InlineKeyboardButton(text="❌ Сброс поиска", callback_data="stop_user_search"))
    else:
        actions.append(InlineKeyboardButton(text="🔍 Поиск", callback_data="start_user_search"))
    builder.row(*actions)
    
    # 3. Navigation
    nav_row = []
    callback_prefix = "users_search_page" if is_search else "users_page"
    
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"{callback_prefix}:{page-1}"))
    
    # Center info (optional, or simple Next/Prev)
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"{callback_prefix}:{page+1}"))
        
    if nav_row:
        builder.row(*nav_row)
        
    # 4. Back
    builder.row(InlineKeyboardButton(text="✖️ Закрыть", callback_data="back_to_view_menu"))
    
    return builder.as_markup()

def get_cat_sel_for_add_link_kb(categories: list) -> InlineKeyboardMarkup:
    """
    Select category to find product to add link to.
    """
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"add_link_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_add_link")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_prod_sel_for_add_link_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """
    Select product to add link.
    Products must have 'link_count' field.
    """
    kb = []
    
    for prod in products:
        count = prod.get('link_count', 0)
        if count >= 5:
            # Full
            kb.append([InlineKeyboardButton(text=f"⛔ {prod['name']} (5/5)", callback_data="alert_links_full")])
        else:
            # Available
            kb.append([InlineKeyboardButton(text=f"🔗 {prod['name']} ({count}/5)", callback_data=f"add_link_prod:{prod['id']}")])
            
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"add_link_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"add_link_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_add_link_cat")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_cat_sel_for_prod_delete_kb(categories: list) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"del_prod_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_del_prod_flow")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_prod_sel_for_delete_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    for prod in products:
        kb.append([InlineKeyboardButton(text=f"🗑 {prod['name']}", callback_data=f"del_prod_sel:{prod['id']}")])
            
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"del_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"del_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_del_prod_cat")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_prod_delete_confirm_kb(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"del_prod_confirm:{product_id}"),
            InlineKeyboardButton(text="❌ Нет, отмена", callback_data="del_prod_cancel")
        ]
    ])

def get_cat_sel_for_del_link_kb(categories: list) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"del_link_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_del_link_flow")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_prod_sel_for_del_link_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    for prod in products:
        count = prod.get('link_count', 0)
        kb.append([InlineKeyboardButton(text=f"🗑 {prod['name']} ({count})", callback_data=f"del_link_prod:{prod['id']}")])
            
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"del_link_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"del_link_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_del_link_cat")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_links_delete_kb(links: list, product_id: int) -> InlineKeyboardMarkup:
    kb = []
    for link in links:
        kb.append([InlineKeyboardButton(text=f"🗑 {link['name']} ({link['url']})", callback_data=f"del_link_sel:{link['id']}")])
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_del_link_prod")]) # Go back to prod list? Or just cancel
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_link_delete_confirm_kb(link_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"del_link_confirm:{link_id}"),
            InlineKeyboardButton(text="❌ Нет, отмена", callback_data="del_link_cancel")
        ]
    ])

def get_cat_sel_for_link_rename_kb(categories: list) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"rename_link_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_rename_link_flow")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_prod_sel_for_link_rename_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    for prod in products:
        count = prod.get('link_count', 0)
        kb.append([InlineKeyboardButton(text=f"✏️ {prod['name']} ({count})", callback_data=f"rename_link_prod:{prod['id']}")])
            
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"rename_link_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"rename_link_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_rename_link_cat")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_links_rename_kb(links: list, product_id: int) -> InlineKeyboardMarkup:
    kb = []
    for link in links:
        kb.append([InlineKeyboardButton(text=f"✏️ {link['name']} ({link['url']})", callback_data=f"rename_link_sel:{link['id']}")])
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_rename_link_prod")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_cat_sel_for_link_order_kb(categories: list) -> InlineKeyboardMarkup:
    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=cat['name'], callback_data=f"order_link_cat:{cat['id']}")])
        
    kb.append([InlineKeyboardButton(text="✖️ Закрыть", callback_data="cancel_order_link")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_prod_sel_for_link_order_kb(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = []
    for prod in products:
        count = prod.get('link_count', 0)
        kb.append([InlineKeyboardButton(text=f"🔢 {prod['name']} ({count})", callback_data=f"order_link_prod:{prod['id']}")])
            
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"order_link_prod_page:{category_id}:{page-1}"))
    
    nav_row.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="ignore"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"order_link_prod_page:{category_id}:{page+1}"))
    
    if nav_row:
        kb.append(nav_row)
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_order_link_cat")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_links_order_kb(links: list, product_id: int) -> InlineKeyboardMarkup:
    kb = []
    for link in links:
        # Link logic similar to product order
        kb.append([
            InlineKeyboardButton(text=f"[{link['position']}] {link['name']}", callback_data="ignore"),
            InlineKeyboardButton(text="⬆️", callback_data=f"order_link_move:{link['id']}:up"),
            InlineKeyboardButton(text="⬇️", callback_data=f"order_link_move:{link['id']}:down")
        ])
        
    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_order_link_prod")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_user_close_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Закрыть", callback_data="close_user_view")]
    ])
