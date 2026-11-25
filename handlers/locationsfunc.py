import traceback
from datetime import datetime

from aiogram import Router, F, types
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from handlers.functions import outputCurrentPage, isUserInGroup, isGroupInDb, get_time_from_db, can_send_report, \
    get_next_time_from_db, editCurrentPage, isAdmin, dell_location_from_db
from handlers.googledocsfunctions import should_delete_report
from handlers.providerhandler import cmd_invoice
from handlers.quizclosereport import cmd_closereport_start
from utils.states import locationPick
from handlers.keyboards import pick_loc_kb, start_kb, pick_loc_kb_admin, daOrNet

router = Router()
router.message.filter(
    F.chat.type == "private"
)

# ---------------- router handler -----------------
@router.message(F.text == '📌 Список локаций')
async def cmd_loc_list(message: Message, state: FSMContext):
    try:
        if await state.get_state() is None:
            await state.update_data(
                currentPage=0,
                pageLim=7,
            )
            await outputCurrentPage(message, state)
    except Exception as e:
        print(f'error during cmd_loc_list: {e}\n{traceback.format_exc()}')

@router.callback_query(F.data == 'menu_right')
async def process_loc_right_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None:  # проверка
            data = await state.get_data()
            currentPage = data['currentPage']# + 1
            pageLim = data['pageLim']
            lenList = data['listLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage < pageCount - 1:
                currentPage += 1
            else:
                currentPage = 0

            await state.update_data(currentPage=currentPage)
            #if True:
                #from main import bot
                #await bot.delete_message(callback.message.chat.id, data['lastM_text'])
            #await outputCurrentPage(callback.message, state)
            await editCurrentPage(callback.message, state)
    except Exception as e:
        await state.update_data(
            currentPage=0,
            pageLim=7,
        )
        await outputCurrentPage(callback.message, state)
        print(f'process_loc_right_button error {e}\n{traceback.format_exc()}')

@router.callback_query(F.data == 'menu_left')
async def process_loc_left_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None:  # проверка
            data = await state.get_data()
            currentPage = data['currentPage']
            pageLim = data['pageLim']
            lenList = data['listLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage > 0:
                currentPage -= 1
            else:
                currentPage = pageCount - 1

            await state.update_data(currentPage=currentPage)

            #if True:
                #from main import bot
                #await bot.delete_message(callback.message.chat.id, data['lastM_text'])
            #await outputCurrentPage(callback.message, state)
            await editCurrentPage(callback.message, state)
    except Exception as e:
        await state.update_data(
            currentPage=0,
            pageLim=7,
        )
        await outputCurrentPage(callback.message, state)
        print(f'process_loc_left_button error {e}\n{traceback.format_exc()}')

@router.callback_query(F.data == 'menu_empty')
async def btn_menu_empty(callback: types.CallbackQuery):
    try:
        await callback.answer(
            show_alert=False
        )
    except Exception as e:
        print(f"Error during btn_menu_empty: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data.startswith("menu_location_"))
async def btn_existed_location(callback: types.CallbackQuery, state: FSMContext):
    try:
        if await state.get_state() is None:
            button = callback.data.split('_')[2]
            user_id = callback.from_user.id
            from main import bot
            answer = await isUserInGroup(int(button), user_id)
            if answer is False:
                await callback.answer(
                    show_alert=True,
                    text='Доступ к локации ограничен. Вы не состоите в беседе соответствующей локации.'
                )
            elif await isGroupInDb(button) is False:
                await callback.answer(
                    show_alert=True,
                    text='Локация не найдена в базе. Попросите администратора добавить локацию в базу.'
                )
            else:
                await callback.answer(
                    show_alert=False
                )
                await state.set_state(locationPick.start)
                chat = await bot.get_chat(button)
                chat_title = chat.title
                keyboard = pick_loc_kb
                '''if await isAdmin(user_id):
                    keyboard = pick_loc_kb_admin'''
                await state.update_data(chat_id=button, callback=callback,
                                        location=chat_title, chat_title=chat_title)
                await bot.send_message(user_id,f'Локация *{chat_title}*. Что будем делать дальше?',
                                       parse_mode='Markdown',
                                       reply_markup=keyboard)
            if await isAdmin(user_id):
                await bot.send_message(user_id, f'Прошёл доступ в локацию по правам Админа.')
                await state.set_state(locationPick.start)
                chat = await bot.get_chat(button)
                chat_title = chat.title
                keyboard = pick_loc_kb
                await state.update_data(chat_id=button, callback=callback,
                                        location=chat_title, chat_title=chat_title)
                await bot.send_message(user_id, f'Локация *{chat_title}*. Что будем делать дальше?',
                                       parse_mode='Markdown',
                                       reply_markup=keyboard)
    except Exception as e:
        await state.update_data(
            currentPage=0,
            pageLim=7,
        )
        await outputCurrentPage(callback.message, state)
        print(f'error during btn_existed_location: {e}\n{traceback.format_exc()}')

@router.message(locationPick.start)
async def process_loc_pic(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'наличие ингредиентов':
            from handlers.quizavailable import cmd_ingredients
            data = await state.get_data()
            location = data['location']
            await cmd_ingredients(message, state, location)
        elif message.text.lower() == 'промежуточный отчёт':
            data = await state.get_data()
            chat_id = data['chat_id']
            next_report_time = await get_next_time_from_db(chat_id)
            now = datetime.now()
            formatted_now = now.strftime('%d.%m.%y %H:00')
            if await can_send_report(formatted_now, next_report_time):
                from handlers.quizreport import cmd_report
                await cmd_report(message, state, data['chat_id'])
            else:
                await message.answer(f'Отчёт уже заполнен. Вы сможете отправить отчёт не ранее {next_report_time}', reply_markup=pick_loc_kb)
        elif message.text.lower() == 'накладные':
            data = await state.get_data()
            location = data['location']
            await cmd_invoice(message, state, location)
        elif message.text.lower() == 'отчёт о закрытии':
            data = await state.get_data()
            location = data['chat_id']
            await cmd_closereport_start(message, state, location)
        # elif message.text.lower() == 'удалить локацию':
        #     if not await isAdmin(message.from_user.id):
        #         await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=pick_loc_kb)
        #         return
        #     data = await state.get_data()
        #     location = data['location']
        #     await state.set_state(locationPick.isRightToDell)
        #     answer_text = (f'Вы уверены, что хотите удалить локацию *{location}*?\n'
        #                    f'Айди беседы: *{data["chat_id"]}*')
        #     await message.answer(answer_text, parse_mode='Markdown', reply_markup=daOrNet)

        elif message.text.lower() == 'отмена':
            await state.clear()
            await message.answer('Действие отменено.',reply_markup=start_kb)
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=pick_loc_kb)
    except Exception as e:
        print(f'error during process_loc_pic {e}\n{traceback.format_exc()}')


@router.message(locationPick.isRightToDell)
async def process_loc_isRightToDell(message: Message, state: FSMContext):
    try:
        if message.text:
            text = message.text
            if text.lower() == 'да':
                data = await state.get_data()
                message_id = await message.answer('Удаляем локацию...')
                result = await dell_location_from_db(data['chat_id'])
                try:
                    from main import bot
                    await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
                except Exception as e:
                    pass
                if result:
                    await message.answer(f'Локация *{data["location"]}* успешно удалена из базы',
                                         reply_markup=start_kb, parse_mode='Markdown')
                else:
                    await message.answer(f'Произошла ошибка при удалении локации *{data["location"]}*. '
                                         f'Попробуйте позже или обратитесь к администратору',
                                         reply_markup=start_kb, parse_mode='Markdown')
                await state.clear()
                await state.update_data(
                    currentPage=0,
                    pageLim=7,
                )
                await outputCurrentPage(message, state)
                return
            elif text.lower() == 'нет':
                await state.clear()
                await state.update_data(
                    currentPage=0,
                    pageLim=7,
                )
                await outputCurrentPage(message, state)
                return
        else:
            data = await state.get_data()
            await message.answer(f'Вы уверены, что хотите удалить локацию *{data["location"]}*?\n'
                                 f'Айди chat_id беседы: *{data["chat_id"]}*',
                                 reply_markup=daOrNet, parse_mode='Markdown')
    except Exception as e:
        await message.answer(f'Произошла ошибка при удалении локации. '
                             f'Попробуйте позже или обратитесь к администратору',
                             reply_markup=start_kb, parse_mode='Markdown')
        print(f'error during process_loc_isRightToDell: {e}\n{traceback.format_exc()}')