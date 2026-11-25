import traceback
from datetime import datetime

from aiogram import Router, F, types
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from handlers.functions import outputCurrentPage, isUserInGroup, isGroupInDb, get_time_from_db, can_send_report, \
    get_next_time_from_db, editCurrentPage, save_notif_in_db_settings, sheduled_notification, run_scheduled_job
from handlers.googledocsfunctions import should_delete_report
from utils.states import notifications
from handlers.keyboards import pick_loc_kb, start_kb, cancel_kb, inlWeekDaySettingsKeyboard, inlNotifKeyboard, \
    inlNotifSettingsKeyboard

router = Router()
router.message.filter(
    F.chat.type == "private"
)

# ---------------- router handler -----------------

# ===================== settings handlers ======================
async def settings_hour(message: Message, state: FSMContext):
    try:
        await message.answer(
            'Отправьте одним сообщением минутный промежуток, в который будет отправляться уведомление каждый час.\n'
            'Например, чтобы уведомления отправлялись каждый час в 30 минут (12:30, 13:30 и т.д.),\n'
            'Напишите в чат "30" (без кавычек)\n'
            '(Для XX:01, XX:02 и т.д. напишите в чат "01", "02" и т.д.)',
            reply_markup=cancel_kb
        )
        await state.set_state(notifications.waitingSettingsHour)
    except Exception as e:
        print(f"Error during settings_hour: {e}\n{traceback.format_exc()}")


async def settings_day(message: Message, state: FSMContext):
    try:
        await message.answer(
            'Отправьте одним сообщением часы и минуты, в которое будет отправляться уведомление каждый день.\n'
            'Например, чтобы уведомления отправлялись каждый день в 12:30, напишите в чат "12:30" (без кавычек).',
            reply_markup=cancel_kb
        )
        await state.set_state(notifications.waitingSettingsDay)
    except Exception as e:
        print(f"Error during settings_day: {e}\n{traceback.format_exc()}")


async def settings_week(message: Message, state: FSMContext):
    try:
        await message.answer(
            'Выберите день недели, в который раз в неделю будет отправляться уведомление, '
            'используя кнопки снизу 👇', reply_markup=inlWeekDaySettingsKeyboard
        )
        await state.set_state(notifications.waitingSettingsWeek)
    except Exception as e:
        print(f"Error during settings_week: {e}\n{traceback.format_exc()}")


async def settings_month(message: Message, state: FSMContext):
    try:
        await message.answer(
            'Отправьте одним сообщением число месяца, в которое каждый месяц будет отправляться уведомление.\n'
            'Например, чтобы уведомления отправлялись каждый месяц 7-го числа, напишите в чат "7" (без кавычек).',
            reply_markup=cancel_kb
        )
        await state.set_state(notifications.waitingSettingsMonth)
    except Exception as e:
        print(f"Error during settings_month: {e}\n{traceback.format_exc()}")

# ==================== handlers ==========================

@router.message(notifications.waitingSettingsHour)
async def cmd_waitingSettingsHour(message: Message, state: FSMContext):
    try:
        text = message.text.strip()
        if text.lower() == 'отмена':
            await state.set_state(notifications.waitingSettings)
            await message.answer(
                'Выберите желаемый период отправления уведомлений при помощи кнопок снизу 👇',
                reply_markup=inlNotifSettingsKeyboard
            )
            return

        if text.isdigit() and 0 <= int(text) < 60:
            await state.set_state(notifications.waiting)
            await message.answer('Сохраняем...')
            data = await state.get_data()
            minute = int(text)
            settings = f'hour_{minute:02d}'

            new_id = await save_notif_in_db_settings(data['notifName'], data['notifText'], settings)

            if True:
                #scheduler.add_job(sheduled_notification, 'cron',
                #                  minute=int(f'{minute:02d}'), args=data['notifText'], id=str(new_id))
                el = [new_id, 0, data['notifName'], data['notifText'], f'settings_{settings}', 'on']
                await run_scheduled_job(el)

            await message.answer(f'Уведомления будут отправляться каждый час в {minute:02d} минут.')
            await message.answer('Выполнен автоматический выход из меню.\n'
                                 'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer(
                'Ошибка: пожалуйста, введите минутный промежуток (от 00 до 59).\n'
                'Например, для 12:30 введите "30".', reply_markup=cancel_kb
            )
    except Exception as e:
        print(f"Error during cmd_waitingSettingsHour: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingSettingsDay)
async def cmd_waitingSettingsDay(message: Message, state: FSMContext):
    try:
        text = message.text.strip()
        if text.lower() == 'отмена':
            await state.set_state(notifications.waitingSettings)
            await message.answer(
                'Выберите желаемый период отправления уведомлений при помощи кнопок снизу 👇',
                reply_markup=inlNotifSettingsKeyboard
            )
            return

        try:
            hour, minute = map(int, text.split(":"))
            if 0 <= hour < 24 and 0 <= minute < 60:
                await state.set_state(notifications.waiting)
                await message.answer('Сохраняем...')
                data = await state.get_data()
                settings = f'day_{hour:02d}:{minute:02d}'
                new_id = await save_notif_in_db_settings(data['notifName'], data['notifText'], settings)
                if True:
                    #scheduler.add_job(sheduled_notification, 'cron', hour=int(f'{hour:02d}'),
                    #                  minute=int(f'{minute:02d}'), args=data['notifText'], id=str(new_id))

                    el = [new_id, 0, data['notifName'], data['notifText'], f'settings_{settings}', 'on']
                    await run_scheduled_job(el)
                await message.answer(f'Уведомления будут отправляться каждый день в {hour:02d}:{minute:02d}.')
                await message.answer('Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()
            else:
                raise ValueError("Invalid time format")
        except (ValueError, IndexError):
            await message.answer(
                'Ошибка: пожалуйста, введите время в формате HH:MM.\n'
                'Например, для 12:30 введите "12:30".', reply_markup=cancel_kb
            )
            await state.set_state(notifications.waitingSettingsDay)
    except Exception as e:
        print(f"Error during cmd_waitingSettingsDay: {e}\n{traceback.format_exc()}")

@router.message(notifications.waitingSettingsWeek)
async def cmd_waitingSettingsWeekCancel(message: Message, state: FSMContext):
    try:
        text = message.text.strip()
        if text.lower() == 'отмена':
            await state.set_state(notifications.waitingSettings)
            await message.answer(
                'Выберите желаемый период отправления уведомлений при помощи кнопок снизу 👇',
                reply_markup=inlNotifSettingsKeyboard
            )
            return
    except Exception as e:
        print(f"Error during cmd_waitingSettingsWeekCancel: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data.startswith('week_'))
async def cmd_waitingSettingsWeek(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        button = callback.data.split('_')[1]
        #if button in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
        if await state.get_state() == 'notifications:waitingSettingsWeek':

            libWeek = {
                'monday': 'Понедельник',
                'tuesday': 'Вторник',
                'wednesday': 'Среду',
                'thursday': 'Четверг',
                'friday': 'Пятницу',
                'saturday': 'Субботу',
                'sunday': 'Воскресенье'
            }
            await state.update_data(weekDay=button)
            await state.set_state(notifications.waitingSettingsWeekTime)
            await callback.message.answer('Отправьте одним сообщением часы и минуты, в которое будет отправляться уведомление '
                                          f'раз в неделю в {libWeek[button]}.\n'
            'Например, чтобы уведомления отправлялись в 12:30, напишите в чат "12:30" (без кавычек).',
            reply_markup=cancel_kb)

    except Exception as e:
        print(f"Error during cmd_waitingSettingsWeek: {e}\n{traceback.format_exc()}")

@router.message(notifications.waitingSettingsWeekTime)
async def cmd_waitingSettingsWeekTime(message: Message, state: FSMContext):
    try:
        text = message.text.strip()
        if text.lower() == 'отмена':
            await state.set_state(notifications.waitingSettings)
            await message.answer(
                'Выберите желаемый период отправления уведомлений при помощи кнопок снизу 👇',
                reply_markup=inlNotifSettingsKeyboard
            )
            return
        try:
            libWeek = {
                'monday': 'каждый Понедельник',
                'tuesday': 'каждый Вторник',
                'wednesday': 'каждую Среду',
                'thursday': 'каждый Четверг',
                'friday': 'каждую Пятницу',
                'saturday': 'каждую Субботу',
                'sunday': 'каждое Воскресенье'
            }
            hour, minute = map(int, text.split(":"))
            if 0 <= hour < 24 and 0 <= minute < 60:
                await state.set_state(notifications.waiting)
                await message.answer('Сохраняем...')
                data = await state.get_data()

                settings = f'week_{data["weekDay"]}_{hour:02d}:{minute:02d}'
                new_id = await save_notif_in_db_settings(data['notifName'], data['notifText'], settings)

                if True:
                    #scheduler.add_job(sheduled_notification, 'cron', day_of_week=data["weekDay"][:3], hour=int(f'{hour:02d}'),
                    #                  minute=int(f'{minute:02d}'), args=data['notifText'], id=str(new_id))
                    el = [new_id, 0, data['notifName'], data['notifText'], f'settings_{settings}', 'on']
                    await run_scheduled_job(el)

                await message.answer(f'Уведомления будут отправляться {libWeek[data["weekDay"]]} в {hour:02d}:{minute:02d}.')
                await message.answer('Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()
            else:
                raise ValueError("Invalid time format")
        except (ValueError, IndexError):
            await message.answer(
                'Ошибка: пожалуйста, введите время в формате HH:MM.\n'
                'Например, для 12:30 введите "12:30".', reply_markup=cancel_kb
            )
            await state.set_state(notifications.waitingSettingsWeekTime)
    except Exception as e:
        print(f"Error during cmd_waitingSettingsWeekTime: {e}\n{traceback.format_exc()}")

@router.message(notifications.waitingSettingsMonth)
async def cmd_waitingSettingsMonth(message: Message, state: FSMContext):
    try:
        text = message.text.strip()
        if text.lower() == 'отмена':
            await state.set_state(notifications.waitingSettings)
            await message.answer(
                'Выберите желаемый период отправления уведомлений при помощи кнопок снизу 👇',
                reply_markup=inlNotifSettingsKeyboard
            )
            return

        if text.isdigit() and 1 <= int(text) <= 31:
            day = int(text)
            await state.set_state(notifications.waitingSettingsMonthTime)
            await state.update_data(monthDay=day)
            await message.answer(
                'Отправьте одним сообщением часы и минуты, в которое будет отправляться уведомление '
                f'раз в месяц в {day} день месяца.\n'
                'Например, чтобы уведомления отправлялись в 12:30, напишите в чат "12:30" (без кавычек).',
                reply_markup=cancel_kb)

        else:
            await message.answer('Ошибка: введите корректное число месяца (от 1 до 31).', reply_markup=cancel_kb)
    except Exception as e:
        print(f"Error during cmd_waitingSettingsMonth: {e}\n{traceback.format_exc()}")

@router.message(notifications.waitingSettingsMonthTime)
async def cmd_waitingSettingsMonthTime(message: Message, state: FSMContext):
    try:
        text = message.text.strip()
        if text.lower() == 'отмена':
            await state.set_state(notifications.waitingSettings)
            await message.answer(
                'Выберите желаемый период отправления уведомлений при помощи кнопок снизу 👇',
                reply_markup=inlNotifSettingsKeyboard
            )
            return
        try:
            hour, minute = map(int, text.split(":"))
            if 0 <= hour < 24 and 0 <= minute < 60:
                await state.set_state(notifications.waiting)
                await message.answer('Сохраняем...')
                data = await state.get_data()

                settings = f'month_{data["monthDay"]}_{hour:02d}:{minute:02d}'
                new_id = await save_notif_in_db_settings(data['notifName'], data['notifText'], settings)

                if True:
                    #scheduler.add_job(sheduled_notification, 'cron', day=int(data["monthDay"]), hour=int(f'{hour:02d}'),
                    #                  minute=int(f'{minute:02d}'), args=data['notifText'], id=str(new_id))
                    el = [new_id, 0, data['notifName'], data['notifText'], f'settings_{settings}', 'on']
                    await run_scheduled_job(el)


                await message.answer(f'Уведомления будут отправляться каждый месяц'
                                     f' в {data["monthDay"]} день месяца в {hour:02d}:{minute:02d}.')
                await message.answer('Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()
            else:
                raise ValueError("Invalid time format")
        except (ValueError, IndexError):
            await message.answer(
                'Ошибка: пожалуйста, введите время в формате HH:MM.\n'
                'Например, для 12:30 введите "12:30".', reply_markup=cancel_kb
            )
            await state.set_state(notifications.waitingSettingsMonthTime)
    except Exception as e:
        print(f"Error during cmd_waitingSettingsMonthTime: {e}\n{traceback.format_exc()}")