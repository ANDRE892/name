from aiogram.fsm.state import State, StatesGroup

class AdminStates(StatesGroup):
    menu = State()        # Main Admin Panel
    add = State()         # Add Submenu
    delete = State()      # Delete Submenu
    change = State()      # Change Submenu
    order = State()       # Order Submenu (Nested)
    names = State()       # Names Submenu (Nested)
    view = State()        # View Submenu
    
    # Logic states
    waiting_for_admin_id = State()
    waiting_for_category_name = State()
    waiting_for_category_new_name = State()
    waiting_for_product_new_name = State()
    waiting_for_user_search_query = State()
    waiting_for_user_page_number = State()
    waiting_for_link_name = State()
    waiting_for_link_url = State()
    waiting_for_link_new_name = State()

class DevStates(StatesGroup):
    menu = State()        # Main Dev Panel
    redis = State()       # Redis Submenu

class ManagementStates(StatesGroup):
    menu = State()
    mailing = State()
    bot_management = State()
    admins = State()
    export_target = State()
    export_scope = State()
    export_bot_selection = State()
    export_format = State()
    
    mailing_scope = State()
    mailing_bot_selection = State()
    mailing_content = State()
    mailing_preview = State()
    
    waiting_for_bot_token = State()

class ProductStates(StatesGroup):
    # Add Wizard
    select_category = State()
    input_name = State()
    input_description = State()
    input_price = State() # Optional but good to have
    input_photo = State() # Loop
    input_link_name = State() # Loop start
    input_link_url = State() # Loop end
    confirm_add = State()
    
    # Edit Logic
    select_product = State()
    edit_menu = State()
    
    # Specific Edit Consumers
    edit_name = State()
    edit_description = State()
    
    # Link Management
    manage_links = State()
    add_link_name = State()
    add_link_url = State()
    
    # Photo Management
    manage_photos = State()
    add_photo_single = State()
