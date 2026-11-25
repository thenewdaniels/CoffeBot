import traceback

from aiogram import Router, F, types
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from handlers.functions import isAdmin, getAdminList, addAdmin, dellAdmin, getIngrList, addNewIngr, dellOldIngr, \
    toggle_button_status, get_exist_ingr, add_exist_ingr, get_exist_ingr_list, dell_exist_ingr, outputNotifPage, \
    editNotifPage, getLocList, split_text, save_notif_in_db, save_notif_in_db_once, sheduled_notification_once
from handlers.googledocsfunctions import addIngredientsHeader
from handlers.keyboards import inlAdminMenuKeyboard, cancel_kb, start_kb, ingr_menu_kb, daOrNet_cancel, remove, \
    inlNotifKeyboard, sendNowKeyboard, inlNotifSettingsKeyboard
from handlers.notifsettingshandler import settings_hour, settings_week, settings_day, settings_month
from utils.states import notifications

from datetime import datetime

router = Router()
router.message.filter(
    F.chat.type == "private"
)


async def output_notif_message(message, state):
    try:
        if await state.get_state() is None:
            await state.update_data(
                currentPageNotif=0,
                pageLimNotif=7,
            )
            await outputNotifPage(message, state)
    except Exception as e:
        print(f'Error during btn_adminmenu: {e}\n{traceback.format_exc()}')


@router.callback_query(F.data == 'menu_nright')
async def cmd_notif_right(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None:  # проверка
            data = await state.get_data()
            currentPage = data['currentPageNotif']  # + 1
            pageLim = data['pageLimNotif']
            lenList = data['listLenNotif']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage < pageCount - 1:
                currentPage += 1
            else:
                currentPage = 0

            await state.update_data(currentPageNotif=currentPage)

            await editNotifPage(callback.message, state)
    except KeyError:
        pass
    except Exception as e:
        print(f'error during cmd_notif_right: {e}\n{traceback.format_exc()}')


@router.callback_query(F.data == 'menu_nleft')
async def cmd_notif_left(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None:  # проверка
            data = await state.get_data()
            currentPage = data['currentPageNotif']
            pageLim = data['pageLimNotif']
            lenList = data['listLenNotif']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage > 0:
                currentPage -= 1
            else:
                currentPage = pageCount - 1

            await state.update_data(currentPageNotif=currentPage)

            await editNotifPage(callback.message, state)
    except KeyError:
        pass
    except Exception as e:
        print(f'cmd_notif_left error {e}\n{traceback.format_exc()}')


@router.callback_query(F.data == 'menu_nempty')
async def cmd_notif_empty(callback: types.CallbackQuery):
    try:
        await callback.answer(
            show_alert=False
        )
    except Exception as e:
        print(f"Error during cmd_notif_empty: {e}\n{traceback.format_exc()}")


@router.callback_query(F.data == 'menu_new')
async def cmd_notif_new(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            await state.set_state(notifications.waitingForText)
            if True:
                data = await state.get_data()
                from main import bot
                try:
                    await bot.delete_message(callback.message.chat.id, data['lastM_textNotif'])
                except:
                    pass
            await callback.message.answer(f'Введите текст будущего уведомления.\n'
                                          f'Текст может содержать буквы, символы, ссылки и эмодзи.',
                                          reply_markup=cancel_kb)
    except Exception as e:
        print(f"Error during cmd_notif_new: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingForText)
async def cmd_waitingForText(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await state.clear()
            await message.answer('Создание нового уведомления отменено', reply_markup=start_kb)
        elif isinstance(message.text, str):
            await state.update_data(notifText=message.text)
            await state.set_state(notifications.waitingForName)
            await message.answer('Дайте краткое название новому уведомлению. '
                                 'Оно будет отображаться только в списке уведомлений.\n'
                                 'Максимальная длина: 30 символов.', reply_markup=cancel_kb)
        else:
            await message.answer(f'Введите текст будущего уведомления.\n'
                                 f'Текст может содержать буквы, символы, ссылки и эмодзи.',
                                 reply_markup=cancel_kb)
    except Exception as e:
        print(f"Error during cmd_waitingForText: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingForName)
async def cmd_waitingForName(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await state.clear()
            await message.answer('Создание нового уведомления отменено', reply_markup=start_kb)
        elif isinstance(message.text, str):
            text = message.text
            if len(text) <= 30:
                await state.update_data(notifName=message.text)
                data = await state.get_data()
                notifName = data['notifName']
                notifText = data['notifText']
                await message.answer(f'Название уведомления:\n'
                                     f'*{notifName}*\n\n'
                                     f'Текст уведомления:\n'
                                     f'*{notifText}*\n\n'
                                     f'Верно?', parse_mode='MARKDOWN',
                                     reply_markup=daOrNet_cancel)
                await state.set_state(notifications.isNotifRight)
            else:
                await message.answer('Дайте краткое название новому уведомлению. '
                                     'Оно будет отображаться только в списке уведомлений.\n'
                                     'Максимальная длина: 30 символов.', reply_markup=cancel_kb)
        else:
            await message.answer('Дайте краткое название новому уведомлению. '
                                 'Оно будет отображаться только в списке уведомлений.\n'
                                 'Максимальная длина: 30 символов.', reply_markup=cancel_kb)

    except Exception as e:
        print(f"Error during cmd_waitingForName: {e}\n{traceback.format_exc()}")


@router.message(notifications.isNotifRight)
async def cmd_isNotifRight(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await state.clear()
            await message.answer('Создание нового уведомления отменено', reply_markup=start_kb)
        elif message.text == 'Да':
            await state.set_state(notifications.waitingPeriod)
            await message.answer('Настройте периодичность отправки уведомлений при помощи кнопок снизу 👇',
                                 reply_markup=cancel_kb)
            await message.answer('Меню:', reply_markup=inlNotifKeyboard)
        elif message.text == 'Нет':
            await state.set_state(notifications.waitingForText)
            await message.answer(f'Введите текст будущего уведомления.\n'
                                 f'Текст может содержать буквы, символы, ссылки и эмодзи.',
                                 reply_markup=cancel_kb)
        else:
            data = await state.get_data()
            notifName = data['notifName']
            notifText = data['notifText']
            await message.answer(f'Название уведомления:\n'
                                 f'*{notifName}*\n\n'
                                 f'Текст уведомления:\n'
                                 f'*{notifText}*\n\n'
                                 f'Верно?', parse_mode='MARKDOWN',
                                 reply_markup=daOrNet_cancel)
    except Exception as e:
        print(f"Error during cmd_isNotifRight: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingPeriod)
async def cmd_waitingPeriodCancel(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await state.clear()
            await message.answer('Создание нового уведомления отменено', reply_markup=start_kb)
        else:
            await message.answer('Используйте кнопки из сообщения с меню 👆', reply_markup=cancel_kb)
    except Exception as e:
        print(f"Error during cmd_waitingPeriodCancel: {e}\n{traceback.format_exc()}")


@router.callback_query(F.data.startswith('notif_'))
async def cmd_waitingPeriodCallback(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() == 'notifications:waitingPeriod':
            button = callback.data.split('_')[1]
            user_id = callback.from_user.id
            if not await isAdmin(user_id):
                await callback.message.answer('Вы больше не админ', reply_markup=start_kb)
                await state.clear()
                return
            if button == 'sendnow':
                await state.set_state(notifications.waitingSendNow)
                await callback.message.answer('Вы уверены, что хотите отправить сообщение сейчас?\n'
                                              'Оно будет отправлено во все чаты подключенных локаций.\n'
                                              'При отправке сообщения без сохранения, его придётся настраивать заново',
                                              reply_markup=sendNowKeyboard)
            if button == 'sendlater':
                await state.set_state(notifications.waitingSendLater)
                await callback.message.answer('Отправьте одним сообщением дату и время, в которое '
                                              'уведомление будет отправлено во все беседы подключенных локаций.\n\n'
                                              'Например: *01.01.2000 12:00*',
                                              reply_markup=cancel_kb, parse_mode='MARKDOWN')
            if button == 'settings':
                await state.set_state(notifications.waitingSettings)
                await callback.message.answer('Выберите желаемый период отправления уведомлений при '
                                              'помощи кнопок снизу 👇', reply_markup=cancel_kb)
                await callback.message.answer('Меню:', reply_markup=inlNotifSettingsKeyboard)
            if button == 'save':
                await state.set_state(notifications.waitingSave)
                data = await state.get_data()
                notifName = data['notifName']
                notifText = data['notifText']
                await callback.message.answer(f'Вы уверены, что хотите настроить уведомление позже?\n'
                                              f'Оно сохранится в список уведомлений и вы сможете вернуться к нему '
                                              f'позже\n\n'
                                              f'Название уведомления:\n'
                                              f'*{notifName}*\n\n'
                                              f'Текст уведомления:\n'
                                              f'*{notifText}*\n\n', reply_markup=daOrNet_cancel,
                                              parse_mode='MARKDOWN')

    except Exception as e:
        print(f"Error during cmd_waitingPeriodCallback: {e}\n{traceback.format_exc()}")


# -------------------- period settings handlers --------------------------

@router.message(notifications.waitingSendNow)
async def cmd_waitingSendNow(message: Message, state: FSMContext, usage=0):
    try:
        if usage == 1:
            text = 'Отправить без сохранения'
        else:
            text = message.text
        if text == 'Отмена':
            await state.set_state(notifications.waitingPeriod)
            await message.answer('Настройте периодичность отправки уведомлений при помощи кнопок снизу 👇',
                                 reply_markup=cancel_kb)
            await message.answer('Меню:', reply_markup=inlNotifKeyboard)
        elif text == 'Отправить с сохранением':  # ===================================================
            await state.set_state(notifications.waiting)
            await message.answer('Сохраняем...', reply_markup=remove)
            data = await state.get_data()
            await save_notif_in_db(data['notifName'], data['notifText'], 'off')
            await message.answer('Отправляем уведомления...')
            infoMessageId = await message.answer('Прогресс: *0%*',
                                                 # reply_markup=remove,
                                                 parse_mode='MARKDOWN')
            data = await state.get_data()
            result = await sendNotificationNow(data['notifText'], message.from_user.id, infoMessageId.message_id)
            if result == 'Done':
                await message.answer('Уведомления успешно отправлены во все беседы\n\n'
                                     'Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()
                return
            else:
                answer_text = 'Произошла ошибка при отправке уведомлений в определённые чаты.\n'
                'Возможно id беседы не актуальный, тогда вам нужно будет его обновить '
                'при помощи команды /add\n\n'
                'Список бесед, до которых не дошло уведомление:\n'
                for el in result:
                    answer_text += f'{el}\n'
                split_parts = await split_text(answer_text)
                for part in split_parts:
                    await message.answer(part)
                await message.answer('Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()


        elif text == 'Отправить без сохранения':  # ====================================================
            await state.set_state(notifications.waiting)
            # await message.answer('В разработке отправить без сохранения', reply_markup=start_kb)
            await message.answer('Отправляем уведомления...')
            infoMessageId = await message.answer('Прогресс: *0%*',
                                                 # reply_markup=remove,
                                                 parse_mode='MARKDOWN')
            data = await state.get_data()
            result = await sendNotificationNow(data['notifText'], message.from_user.id, infoMessageId.message_id)
            if result == 'Done':
                await message.answer('Уведомления успешно отправлены во все беседы\n\n'
                                     'Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()
                return
            else:
                answer_text = 'Произошла ошибка при отправке уведомлений в определённые чаты.\n'
                'Возможно id беседы не актуальный, тогда вам нужно будет его обновить '
                'при помощи команды /add\n\n'
                'Список бесед, до которых не дошло уведомление:\n'
                for el in result:
                    answer_text += f'{el}\n'
                split_parts = await split_text(answer_text)
                for part in split_parts:
                    await message.answer(part)
                await message.answer('Выполнен автоматический выход из меню.\n'
                                     'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                await state.clear()
    except Exception as e:
        print(f"Error during cmd_waitingSendNow: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingSendLater)
async def cmd_waitingSendLater(message: Message, state: FSMContext):
    try:
        text = message.text
        if text == 'Отмена':
            await state.set_state(notifications.waitingPeriod)
            await message.answer('Настройте периодичность отправки уведомлений при помощи кнопок снизу 👇',
                                 reply_markup=cancel_kb)
            await message.answer('Меню:', reply_markup=inlNotifKeyboard)
        else:
            right = False
            date_time = 0
            try:
                date_time = datetime.strptime(text, "%d.%m.%Y %H:%M")
                right = True
            except ValueError:
                await message.answer('Ошибка преобразования даты. Возможно вы написали дату неправильно\n'
                                     'Отправьте одним сообщением дату и время, в которое '
                                     'уведомление будет отправлено во все беседы подключенных локаций.\n\n'
                                     'Например: *01.01.2000 12:00*', reply_markup=cancel_kb, parse_mode='MARKDOWN')
            if right:
                await state.set_state(notifications.waiting)
                await message.answer('Сохраняем...')
                data = await state.get_data()
                new_id = await save_notif_in_db_once(data['notifName'], data['notifText'], date_time)
                await message.answer('Планируем задачу...')

                if True:
                    from main import scheduler
                    from apscheduler.triggers.date import DateTrigger

                    scheduler.add_job(sheduled_notification_once, DateTrigger(run_date=date_time),
                                      args=[data['notifText']], id=str(new_id))

                if True:
                    await message.answer(f'Задача успешно добавлена в планировщик и будет выполнена {date_time}\n'
                                         f'Выполнен автоматический выход из меню.\n'
                                         f'Чтобы вернуться, используйте /menu', reply_markup=start_kb)
                    await state.clear()
                    return

    except Exception as e:
        print(f"Error during cmd_waitingSendLater: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingSettings)
async def cmd_waitingSettings(message: Message, state: FSMContext):
    try:
        text = message.text
        if text == 'Отмена':
            await state.set_state(notifications.waitingPeriod)
            await message.answer('Настройте периодичность отправки уведомлений при помощи кнопок снизу 👇',
                                 reply_markup=cancel_kb)
            await message.answer('Меню:', reply_markup=inlNotifKeyboard)
    except Exception as e:
        print(f"Error during cmd_waitingSettings: {e}\n{traceback.format_exc()}")


@router.callback_query(F.data.startswith('settings_'))
async def cmd_waitingSettingsCallback(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() == 'notifications:waitingSettings':
            button = callback.data.split('_')[1]
            user_id = callback.from_user.id
            if not await isAdmin(user_id):
                await callback.message.answer('Вы больше не админ', reply_markup=start_kb)
                await state.clear()
                return
            if button == 'hour':
                await settings_hour(callback.message, state)
            if button == 'day':
                await settings_day(callback.message, state)
            if button == 'week':
                await settings_week(callback.message, state)
            if button == 'month':
                await settings_month(callback.message, state)
    except Exception as e:
        print(f"Error during cmd_waitingSettingsCallback: {e}\n{traceback.format_exc()}")


@router.message(notifications.waitingSave)
async def cmd_waitingSave(message: Message, state: FSMContext):
    try:
        text = message.text
        if text == 'Отмена':
            await state.clear()
            await message.answer('Создание нового уведомления отменено', reply_markup=start_kb)
        elif text == 'Нет':
            await state.set_state(notifications.waitingPeriod)
            await message.answer('Настройте периодичность отправки уведомлений при помощи кнопок снизу 👇',
                                 reply_markup=cancel_kb)
            await message.answer('Меню:', reply_markup=inlNotifKeyboard)
        elif text == 'Да':
            await state.set_state(notifications.waiting)
            await message.answer('Сохраняем...')
            data = await state.get_data()
            await save_notif_in_db(data['notifName'], data['notifText'], 'off')
            await message.answer(f'Уведомление сохранено, вы можете вернуться к нему и настроить позже\n'
                                 f'Выполнен автоматический выход из меню.\n'
                                 f'Чтобы вернуться, используйте /menu',
                                 reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer('Используйте кнопки на клавиатуре снизу 👇', reply_markup=daOrNet_cancel)
    except Exception as e:
        print(f"Error during cmd_waitingSave: {e}\n{traceback.format_exc()}")


async def sendNotificationNow(notifText, chatId, message_id):
    try:
        locList = await getLocList()
        locLen = len(locList)

        num_prints = 4
        interval = locLen // num_prints

        errorList = []

        notifText = '🔔 Уведомление:\n\n' + notifText

        from main import bot

        for i in range(locLen):
            if i % interval == 0 and i // interval < num_prints:
                try:
                    progress_percentage = (i // interval) * 25
                    await bot.edit_message_text(chat_id=chatId, message_id=message_id,
                                                text=f'Прогресс: *{progress_percentage}%*',
                                                parse_mode='MARKDOWN')
                except:
                    pass
            try:
                await bot.send_message(locList[i][0], notifText)
            except:
                errorList.append(locList[i][1])
        await bot.edit_message_text(chat_id=chatId, message_id=message_id,
                                    text=f'Прогресс: *{100}%*',
                                    parse_mode='MARKDOWN')
        if errorList:
            return errorList

        return 'Done'
    except Exception as e:
        print(f"Error during sendWithoutSaving: {e}\n{traceback.format_exc()}")
