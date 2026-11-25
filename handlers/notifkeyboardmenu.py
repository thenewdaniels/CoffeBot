import traceback
from datetime import datetime

from aiogram import Router, F, types
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from handlers.functions import outputCurrentPage, isUserInGroup, isGroupInDb, get_time_from_db, can_send_report, \
    get_next_time_from_db, editCurrentPage, save_notif_in_db_settings, sheduled_notification, get_notif_by_id, \
    change_notif_status, run_scheduled_job, delete_sheduled_job, delete_notif_by_id
from handlers.googledocsfunctions import should_delete_report
from handlers.notificationsmenu import cmd_waitingSendNow
from utils.states import notifications, currentnotif
from handlers.keyboards import pick_loc_kb, start_kb, cancel_kb, inlWeekDaySettingsKeyboard, inlNotifKeyboard, \
    inlNotifSettingsKeyboard, daOrNet

router = Router()
router.message.filter(
    F.chat.type == "private"
)


# ============================= router handlers ==============================

@router.callback_query(F.data.startswith('menu_notif_'))
async def cmd_menu_notif_btn(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        button = callback.data.split('_')[2]

        task = await get_notif_by_id(int(button))

        status = "Не настроен" if task[4] == 'empty' else (
            "🟢 Включен" if task[5] == 'on' else ("🔴 Выключен" if task[5] == 'off' else "⚠️ Ошибка"))
        answer = await format_notification_settings(task[4])
        await state.update_data(answer=answer)
        kb = await create_notif_kb(task[0])

        await callback.message.answer(f'Уведомление №{task[0]}:\n'
                                      f'{task[2]}\n\n'
                                      f'Статус: {status}\n\n'
                                      f'{answer}',
                                      reply_markup=kb)

    except Exception as e:
        print(f'error during cmd_menu_notif_btn: {e}\n{traceback.format_exc()}')


async def format_notification_settings(db_data):
    formatted_lines = []

    libWeek = {
        'monday': 'каждый Понедельник',
        'tuesday': 'каждый Вторник',
        'wednesday': 'каждую Среду',
        'thursday': 'каждый Четверг',
        'friday': 'каждую Пятницу',
        'saturday': 'каждую Субботу',
        'sunday': 'каждое Воскресенье'
    }

    entry = db_data

    if True:
        if entry.startswith("once_"):
            # Обработка одноразовой задачи
            _, date_time = entry.split("_", 1)
            formatted_lines.append(f"Однократное уведомление запланировано на: {date_time.replace('_', ' в ')}")
        elif entry == "empty":
            # Обработка пустых значений
            formatted_lines.append("Настройки не установлены.")
        elif entry.startswith("settings_hour_"):
            # Обработка настроек по часу
            hour_setting = entry.split("_")[2]
            formatted_lines.append(f"Уведомление будет отправляться каждый час в {hour_setting} минут.")
        elif entry.startswith("settings_day_"):
            # Обработка настроек по дню
            day_setting = entry.split("_")[2]
            formatted_lines.append(f"Уведомление будет отправляться каждый день в {day_setting}.")
        elif entry.startswith("settings_week_"):
            # Обработка настроек по неделе
            week_day = entry.split("_")[2]
            time_setting = entry.split("_")[3]
            formatted_lines.append(f"Уведомление будет отправляться {libWeek[week_day]} в {time_setting}.")
        elif entry.startswith("settings_month_"):
            # Обработка настроек по месяцу
            day_of_month = entry.split("_")[2]
            time_setting = entry.split("_")[3]
            formatted_lines.append(
                f"Уведомление будет отправляться {day_of_month}-го числа каждого месяца в {time_setting}.")

    return "\n".join(formatted_lines)


async def create_notif_kb(id):
    inlCurrentNotifButtons = [
        [
            types.InlineKeyboardButton(text='Отправить сейчас', callback_data=f'current_notif_now_{id}')
        ],
        [
            types.InlineKeyboardButton(text='Выключить', callback_data=f'current_notif_off_{id}'),
            types.InlineKeyboardButton(text='Включить', callback_data=f'current_notif_on_{id}')
        ],
        #[
        #    types.InlineKeyboardButton(text='Настроить', callback_data=f'current_notif_change_{id}')
        #],
        [
            types.InlineKeyboardButton(text='Удалить', callback_data=f'current_notif_dell_{id}')
        ],
    ]

    inlCurrentNotifKeyboard = types.InlineKeyboardMarkup(inline_keyboard=inlCurrentNotifButtons)

    return inlCurrentNotifKeyboard


@router.callback_query(F.data.startswith('current_notif_'))
async def cmd_current_notif_btn(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        button = callback.data.split('_')[2]
        notif_id = callback.data.split('_')[3]
        task = await get_notif_by_id(int(notif_id))
        await state.update_data(notif_id=notif_id)
        if button == 'now':
            await state.set_state(currentnotif.waitingNow)

            await state.update_data(notifName=task[2], notifText=task[3], notif_id=notif_id)
            await callback.message.answer(f'Вы уверены, что хотите отправить уведомление №{task[0]} прямо сейчас?\n'
                                          f'Название уведомления:\n*{task[2]}*\n\n'
                                          f'Текст уведомления:\n*{task[3]}*',
                                          reply_markup=daOrNet, parse_mode='MARKDOWN')

        elif button == 'off':
            new_status = 'off'
            await change_notif_status(notif_id, new_status)
            await callback.message.answer(f'Уведомление №{task[0]} отключено')
            await delete_sheduled_job(notif_id)
        elif button == 'on':
            new_status = 'on'
            await change_notif_status(notif_id, new_status)
            await callback.message.answer(f'Уведомление №{task[0]} включено')
            attempt = 0
            max_retries = 1
            while attempt < max_retries:
                await run_scheduled_job(task)
                attempt += 1
        elif button == 'change':
            await state.set_state(currentnotif.waitingChange)
            await callback.message.answer(f'Вы уверены, что хотите изменить уведомление №{task[0]}?\n'
                                          f'Название уведомления:\n*{task[2]}*\n\n'
                                          f'Текст уведомления:\n*{task[3]}*',
                                          reply_markup=daOrNet, parse_mode='MARKDOWN')
            await state.update_data(notif_id=notif_id)
        elif button == 'dell':
            await state.set_state(currentnotif.waitingDell)
            data = await state.get_data()
            await callback.message.answer(f'Вы уверены, что хотите удалить уведомление №{task[0]}?\n'
                                          f'Название уведомления:\n*{task[2]}*\n\n'
                                          f'Текст уведомления:\n*{task[3]}*\n\n'
                                          f'Настройка: {data["answer"]}',
                                          reply_markup=daOrNet, parse_mode='MARKDOWN')
            await state.update_data(notif_id=notif_id)
    except Exception as e:
        print(f'error during cmd_current_notif_btn: {e}\n{traceback.format_exc()}')


@router.message(currentnotif.waitingNow)
async def cmd_waitingNow(message: Message, state: FSMContext):
    try:
        if message.text == 'Да':
            await cmd_waitingSendNow(message, state, 1)
        elif message.text == 'Нет':
            await message.answer('Выполнен автоматический выход из меню.\n'
                                 'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet)
    except Exception as e:
        print(f'error during cmd_waitingNow: {e}\n{traceback.format_exc()}')

@router.message(currentnotif.waitingDell)
async def cmd_waitingDellNotifZ(message: Message, state: FSMContext):
    try:
        if message.text == 'Да':
            data = await state.get_data()
            await delete_notif_by_id(int(data['notif_id']))
            await delete_sheduled_job(int(data['notif_id']))
            await message.answer('Уведомление успешно удалено\n\n'
                                 'Выполнен автоматический выход из меню.\n'
                                 'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
            await state.clear()
        elif message.text == 'Нет':
            await message.answer('Выполнен автоматический выход из меню.\n'
                                 'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet)
    except Exception as e:
        print(f'error during cmd_waitingDellNotifZ: {e}\n{traceback.format_exc()}')

@router.message(currentnotif.waitingDell)
async def cmd_waitingChange(message: Message, state: FSMContext):
    try:
        if message.text == 'Да':
            await message.answer('Как ты сюда попал? Здесь ничего нет!', reply_markup=start_kb)
            await state.clear()
        elif message.text == 'Нет':
            await message.answer('Выполнен автоматический выход из меню.\n'
                                 'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet)
    except Exception as e:
        print(f'error during cmd_waitingChange: {e}\n{traceback.format_exc()}')