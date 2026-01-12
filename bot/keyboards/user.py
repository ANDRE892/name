from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

start_inline_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="тест", callback_data="test_callback")
        ]
    ]
)

def get_categories_keyboard(categories: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    # 1. Main categories (1 per row)
    for cat in categories:
        builder.row(InlineKeyboardButton(text=cat['name'], callback_data=f"select_cat:{cat['id']}"))
    
    # 2. Navigation row
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"cat_page:{page-1}"))
    
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"cat_page:{page+1}"))
    
    if nav_buttons:
        builder.row(*nav_buttons)
        
    return builder.as_markup()

def get_products_keyboard(products: list, category_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    # 1. Main products
    for prod in products:
        builder.row(InlineKeyboardButton(text=f"{prod['name']}", callback_data=f"select_prod:{prod['id']}"))
    
    # 2. Navigation row
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"prod_page:{category_id}:{page-1}"))
    
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"prod_page:{category_id}:{page+1}"))
    
    if nav_buttons:
        builder.row(*nav_buttons)
        
    # 3. Back to categories
    builder.row(InlineKeyboardButton(text="🔙 К категориям", callback_data="back_to_cats"))
        
    return builder.as_markup()


def get_product_view_kb(product_id: int, category_id: int, links: list, has_prev: bool, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    # 1. Links (vertical)
    for link in links:
        builder.row(InlineKeyboardButton(text=link['name'], url=link['url']))
        
    # 2. Navigation (Prev/Next Product)
    nav_row = []
    # We need to find the previous/next product IDs or handle it via callback
    # For simplicity, we can pass "prev_id" and "next_id" or just boolean flags and handle logic in handler
    # User request: "(inline button) - forward and back"
    
    if has_prev:
        nav_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"view_prod_prev:{category_id}:{product_id}"))
    else:
         # Placeholder to keep alignment or just skip? User said "forward and back".
         # Let's add dummy or skip. Efficient UI usually hides.
         pass
         
    if has_next:
         nav_row.append(InlineKeyboardButton(text="➡️ Вперед", callback_data=f"view_prod_next:{category_id}:{product_id}"))
         
    if nav_row:
        builder.row(*nav_row)

    # 3. Back to Main Menu
    builder.row(InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main_menu"))
    
    return builder.as_markup()
