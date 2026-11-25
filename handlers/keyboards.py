from aiogram import types
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ================ REMOVE KEYBOARD ======================

remove = ReplyKeyboardRemove()

# ================ KEYBOARDS LIST =======================

yesOrNo = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="✅ㅤ"),
            KeyboardButton(text="❌ㅤ"),
        ],
        [
            KeyboardButton(text="Отмена")
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

daOrNet = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Да"),
            KeyboardButton(text="Нет"),
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

daOrNet_cancel = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Да"),
            KeyboardButton(text="Нет"),
        ],
        [
            KeyboardButton(text='Отмена')
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

daOrNetSend_cancel = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Да, отправить"),
            KeyboardButton(text="Нет, изменить"),
        ],
        [
            KeyboardButton(text='Отмена')
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

cancel_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Отмена")
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

go_back_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Назад")
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

accept_go_back_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text='Подтвердить')
        ],
        [
            KeyboardButton(text="Назад")
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

start_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📌 Список локаций"),
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

pick_loc_kb = ReplyKeyboardMarkup(
    keyboard=[#💸☕️📄
        [
            KeyboardButton(text="Наличие ингредиентов"),
            KeyboardButton(text="Накладные"),
            KeyboardButton(text="Промежуточный отчёт"),
        ],
        [
            KeyboardButton(text="Отчёт о закрытии")
        ],
        [
            KeyboardButton(text="Отмена"),
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

pick_loc_kb_admin = ReplyKeyboardMarkup(
    keyboard=[#💸☕️📄
        [
            KeyboardButton(text="Наличие ингредиентов"),
            KeyboardButton(text="Накладные"),
            KeyboardButton(text="Промежуточный отчёт"),
        ],
        [
            KeyboardButton(text='Удалить локацию')
        ],
        [
            KeyboardButton(text="Отмена"),
        ],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

ingr_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text='Добавить ингредиент'),
            KeyboardButton(text='Удалить ингредиент'),
        ],
        [
            KeyboardButton(text='Предусмотренные ингредиенты')
        ],
        [
            KeyboardButton(text='Обновить таблицу ингредиентов')
        ],
        [
            KeyboardButton(text='Отмена')
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

sendNowKeyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text='Отправить с сохранением'),
            KeyboardButton(text='Отправить без сохранения')
        ],
        [
            KeyboardButton(text='Отмена')
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Выберите действие из меню",
    selective=True,
)

async def createConnectButton(chat_id):
    inlRegButton = InlineKeyboardBuilder()
    inlRegButton.add(types.InlineKeyboardButton(
        text="Подключиться к локации",
        callback_data=f"connect_{chat_id}")
    )
    return inlRegButton


buttons = [
    [
        types.InlineKeyboardButton(text="<<<", callback_data="menu_left"),
        types.InlineKeyboardButton(text="1 / 5", callback_data="menu_page"),
        types.InlineKeyboardButton(text=">>>", callback_data="menu_left"),
    ]
]

inlFlipKeyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)

buttons = [
    [
        types.InlineKeyboardButton(text='☕️ Редактировать ингредиенты', callback_data='adminmenu_structure')
    ],
    [
        types.InlineKeyboardButton(text='🔔 Настроить уведомления', callback_data='adminmenu_notifications')
    ],
    [
        types.InlineKeyboardButton(text='📄 Настроить поставщиков', callback_data='provider_settings')
    ],
    [
        types.InlineKeyboardButton(text='🤝 Настроить составы партнёров', callback_data='partner_settings')
    ],
    [
        types.InlineKeyboardButton(text="👑 Список админов", callback_data="adminmenu_list")
    ],
    [
        types.InlineKeyboardButton(text="❌ Удаление локаций", callback_data="adminmenu_locdell")
    ],
    [
        types.InlineKeyboardButton(text="🗑 Удалить админа", callback_data="adminmenu_dell"),
        types.InlineKeyboardButton(text="📝 Добавить админа", callback_data="adminmenu_add")
    ],
    [
        types.InlineKeyboardButton(text='🎚 Включить/Выключить удаление неактуальных отчётов', callback_data='adminmenu_shoulddelete')
    ]
]
inlAdminMenuKeyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)

provide_menu_buttons = [
    [
        types.InlineKeyboardButton(text='Удалить поставщика', callback_data='provider_delete'),
        types.InlineKeyboardButton(text='Добавить поставщика', callback_data='provider_add'),
    ],
]

inlProvideMenuKeyboard = types.InlineKeyboardMarkup(inline_keyboard=provide_menu_buttons)

notif_buttons = [
    [
        types.InlineKeyboardButton(text='Отправить сейчас', callback_data='notif_sendnow'),
    ],
    [
        types.InlineKeyboardButton(text='Отправить позже', callback_data='notif_sendlater'),
    ],
    [
        types.InlineKeyboardButton(text='Настроить периодичность отправки', callback_data='notif_settings'),
    ],
    [
        types.InlineKeyboardButton(text='Настроить позже', callback_data='notif_save'),
    ],
]

inlNotifKeyboard = types.InlineKeyboardMarkup(inline_keyboard=notif_buttons)

notif_settings_buttons = [
    [
        types.InlineKeyboardButton(text='Отправлять раз в час', callback_data='settings_hour')
    ],
    [
        types.InlineKeyboardButton(text='Отправлять раз в день', callback_data='settings_day')
    ],
    [
        types.InlineKeyboardButton(text='Отправлять раз в неделю', callback_data='settings_week')
    ],
    [
        types.InlineKeyboardButton(text='Отправлять раз в месяц', callback_data='settings_month')
    ],
]
inlNotifSettingsKeyboard = types.InlineKeyboardMarkup(inline_keyboard=notif_settings_buttons)

week_days_buttons = [
    [
        types.InlineKeyboardButton(text='Понедельник', callback_data='week_monday')
    ],
    [
        types.InlineKeyboardButton(text='Вторник', callback_data='week_tuesday')
    ],
    [
        types.InlineKeyboardButton(text='Среда', callback_data='week_wednesday')
    ],
    [
        types.InlineKeyboardButton(text='Четверг', callback_data='week_thursday')
    ],
    [
        types.InlineKeyboardButton(text='Пятница', callback_data='week_friday')
    ],
    [
        types.InlineKeyboardButton(text='Суббота', callback_data='week_saturday')
    ],
    [
        types.InlineKeyboardButton(text='Воскресенье', callback_data='week_sunday')
    ],

]

inlWeekDaySettingsKeyboard = types.InlineKeyboardMarkup(inline_keyboard=week_days_buttons)

partner_menu_buttons = [
    [
        types.InlineKeyboardButton(text='Список партнёров', callback_data='partner_menu_list')
    ],
    [
        types.InlineKeyboardButton(text='Добавить партнёра', callback_data='partner_menu_add'),
        types.InlineKeyboardButton(text='Удалить партнёра', callback_data='partner_menu_dell')
    ],
    [
        types.InlineKeyboardButton(text='Настроить состав бесед партнёров', callback_data='partner_menu_settings')
    ],
]

partner_menu_keyboard = types.InlineKeyboardMarkup(inline_keyboard=partner_menu_buttons)

async def createPartnerCurrentMenuKeyboard(partner_hash):
    partner_current_menu_keyboard_buttons = [
        [
            types.InlineKeyboardButton(text='Переименовать партнёра', callback_data=f'pcmenu_rename_{partner_hash}')
        ],
        [
            types.InlineKeyboardButton(text='Назначить беседу партнёра', callback_data=f'pcmenu_setgroup_{partner_hash}'),
            types.InlineKeyboardButton(text='Очистить беседу партнёра', callback_data=f'pcmenu_cleargroup_{partner_hash}'),
        ],
        [
            types.InlineKeyboardButton(text='Привязать локации к партнёру', callback_data=f'pcmenu_setlocation_{partner_hash}'),
        ],
        [
            types.InlineKeyboardButton(text='Удалить партнёра', callback_data=f'pcmenu_dell_{partner_hash}'),
        ],
        [
            types.InlineKeyboardButton(text='Назад', callback_data='pcmenu_back')
        ],
    ]

    partner_current_menu_keyboard = types.InlineKeyboardMarkup(inline_keyboard=partner_current_menu_keyboard_buttons)
    return partner_current_menu_keyboard

async def createSendQueueMessage(message_hash):
    queue_send_buttons = [
        [
            types.InlineKeyboardButton(text='Попробовать ещё раз...', callback_data=f'queue_send_{message_hash}')
        ]
    ]
    queue_send_keyboard = types.InlineKeyboardMarkup(inline_keyboard=queue_send_buttons)
    return queue_send_keyboard

async def createCheckPhotoButton(hash_code):
    check_photo_button = [
        [
            types.InlineKeyboardButton(text='Просмотреть фотографии...', callback_data=f'check_photo_{hash_code}')
        ]
    ]
    check_photo_keyboard = types.InlineKeyboardMarkup(inline_keyboard=check_photo_button)
    return check_photo_keyboard