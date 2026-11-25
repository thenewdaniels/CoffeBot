import traceback

from aiogram import Router, F, types
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from handlers.functions import isAdmin, getAdminList, addAdmin, dellAdmin, getIngrList, addNewIngr, dellOldIngr, \
    toggle_button_status, get_exist_ingr, add_exist_ingr, get_exist_ingr_list, dell_exist_ingr
from handlers.googledocsfunctions import addIngredientsHeader
from handlers.keyboards import inlAdminMenuKeyboard, cancel_kb, start_kb, ingr_menu_kb, daOrNet_cancel, remove
from handlers.locationsdell import cmd_locationsdell_start
from handlers.notificationsmenu import output_notif_message
from utils.states import adminMenu

router = Router()
router.message.filter(
    F.chat.type == "private"
)


@router.message(Command('menu'))
async def cmd_menu(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            await message.answer('Меню админа:', reply_markup=inlAdminMenuKeyboard)
    except Exception as e:
        print(f'Error during cmd_menu: {e}\n{traceback.format_exc()}')

@router.callback_query(F.data.startswith('adminmenu_'))
async def btn_adminmenu(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            button = callback.data.split('_')[1]
            if button == 'add':
                await callback.message.answer('''Укажите user ID человека, которого нужно добавить.\n
Узнать user ID можно здесь: @getmyid_bot или используя команду /get_chat_id в личных сообщениях бота.\n
Нажмите "Отмена" чтобы отменить добавление нового админа''', reply_markup=cancel_kb)
                await state.set_state(adminMenu.add)
            if button == 'dell':
                await callback.message.answer('''Укажите user ID человека, которого нужно удалить.\n
Узнать user ID можно здесь: @getmyid_bot или используя команду /get_chat_id в личных сообщениях бота.\n
Нажмите "Отмена" чтобы отменить удаление существующего админа''', reply_markup=cancel_kb)
                await state.set_state(adminMenu.dell)
            if button == 'list':
                adminlist = await getAdminList()
                answer_text = 'Cписок админов:\n'
                for el in range(len(adminlist)):
                    answer_text += f'{el+1}: {adminlist[el]}\n'
                await callback.message.answer(answer_text)
            if button == "structure":
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await callback.message.answer('Список ингредиентов пуст. '
                                                  'Используйте кнопки для редактирования списка.',
                                                  reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'

                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    answer_text += 'Используйте кнопки для редактирования списка.'
                    await callback.message.answer(answer_text, parse_mode='Markdown', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
            if button == 'shoulddelete':
                result = await toggle_button_status('should_delete')
                if result:
                    answer = 'включено'
                else:
                    answer = 'отключено'
                answer_text = f'Удаление неактуальных данных из таблицы {answer}.'
                await callback.message.answer(answer_text)
            if button == 'notifications':
                await output_notif_message(callback.message, state)
                #await state.set_state(adminMenu.notifications)
            if button == 'locdell':
                await callback.message.answer('Выберите локацию для удаления из списка:',reply_markup=cancel_kb)
                await cmd_locationsdell_start(callback.message, state)
        else:
            await callback.message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'Error during btn_adminmenu: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.add)
async def cmd_addadmin(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                await message.answer('Добавление админа отменено.',reply_markup=start_kb)
                await state.clear()
            else:
                if await isAdmin(message.text):
                    await message.answer('Этот человек ужe является админом',reply_markup=cancel_kb)
                else:
                    await addAdmin(message.text)
                    await message.answer(f'Человек с ID {message.text} добавлен в список администраторов.',
                                         reply_markup=cancel_kb)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_addadmin: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.dell)
async def cmd_delladmin(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                await message.answer('Удаление админа отменено.', reply_markup=start_kb)
                await state.clear()
            else:
                if not await isAdmin(message.text):
                    await message.answer('Этот человек не является админом', reply_markup=cancel_kb)
                else:
                    await dellAdmin(message.text)
                    await message.answer(f'Человек с ID {message.text} удалён из списка администраторов.',
                                         reply_markup=cancel_kb)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_addadmin: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.ingrWaiting)
async def cmd_ingrWaiting(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                await message.answer('Редактирование ингредиентов отменено.', reply_markup=start_kb)
                await state.clear()
            elif message.text.lower() == 'добавить ингредиент':
                await message.answer('Отправьте в чат название ингредиента без лишних символов\n'
                                     'Например:\n'
                                     'Лёд', reply_markup=cancel_kb)
                await state.set_state(adminMenu.ingrWaitToAdd)
            elif message.text.lower() == 'удалить ингредиент':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. Используйте кнопки для добавления ингредиентов')
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'
                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    await message.answer('Введите id ингредиента, который вы хотите удалить\n'
                                         f'{answer_text}', parse_mode='Markdown', reply_markup=cancel_kb)
                    await state.update_data(IList=IList)
                    await state.set_state(adminMenu.ingrWaitToDell)
            elif message.text.lower() == 'обновить таблицу ингредиентов':
                message_waiting = await message.answer('Обновляю заголовки таблицы ингредиентов...⏰',
                                                       reply_markup=remove)
                await state.set_state(adminMenu.waiting)
                result = await addIngredientsHeader(1)
                if True:
                    from main import bot
                    await bot.delete_message(chat_id=message.from_user.id, message_id=message_waiting.message_id)
                if result == 'unknown error':
                    await message.answer('Произошла неизвестная ошибка. Попробуйте позже.',reply_markup=ingr_menu_kb)
                else:
                    await message.answer('Заголовки в таблице успешно обновлены в соответствии со списком'
                                         ' ингредиентов', reply_markup=ingr_menu_kb)
                await state.set_state(adminMenu.ingrWaiting)

            elif message.text.lower() == 'предусмотренные ингредиенты':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. Используйте кнопки для добавления ингредиентов')
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'
                    is_exist_list = await get_exist_ingr()
                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    await message.answer('Введите id ингредиента, который предусмотрено спрашивать о '
                                         'существовании на локации\n'
                                         f'{answer_text}\n'
                                         f'Список спрашиваемых:\n'
                                         f'{is_exist_list}', parse_mode='Markdown', reply_markup=cancel_kb)
                    await state.update_data(IList=IList)
                    await state.set_state(adminMenu.ingrWaitToExist)
            else:
                await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=ingr_menu_kb)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_ingrWaiting: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.ingrWaitToAdd)
async def cmd_ingrWaitToAdd(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. '
                                                  'Используйте кнопки для редактирования списка.',
                                                  reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'

                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    answer_text += 'Используйте кнопки для редактирования списка.'
                    await message.answer(answer_text, parse_mode='Markdown', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
            else:
                await message.answer(f'Введённый вами ингредиент:\n'
                                     f'*{message.text}*\n'
                                     f'Верно?', parse_mode='Markdown', reply_markup=daOrNet_cancel)
                await state.update_data(newIngr=message.text)
                await state.set_state(adminMenu.ingrIsRightAdd)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_ingrWaitToAdd: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.ingrIsRightAdd)
async def cmd_ingrIsRightAdd(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. '
                                                  'Используйте кнопки для редактирования списка.',
                                                  reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'

                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    answer_text += 'Используйте кнопки для редактирования списка.'
                    await message.answer(answer_text, parse_mode='Markdown', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
            elif message.text.lower() == 'да':
                data = await state.get_data()
                newIngr = data['newIngr']
                await addNewIngr(newIngr)
                await message.answer('Новый ингредиент добавлен в список.'
                                     'Чтобы добавить ещё, отправьте в чат название ингредиента без лишних символов\n'
                                     'Например:\n'
                                     'Лёд', reply_markup = cancel_kb)
                await state.set_state(adminMenu.ingrWaitToAdd)
            elif message.text.lower() == 'Нет':
                await message.answer('Отправьте в чат название ингредиента без лишних символов\n'
                                     'Например:\n'
                                     'Лёд', reply_markup=cancel_kb)
                await state.set_state(adminMenu.ingrWaitToAdd)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_ingrIsRightAdd {e}\n{traceback.format_exc()}')

@router.message(adminMenu.ingrWaitToDell)
async def cmd_ingrWaitToDell(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. '
                                                  'Используйте кнопки для редактирования списка.',
                                                  reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'

                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    answer_text += 'Используйте кнопки для редактирования списка.'
                    await message.answer(answer_text, parse_mode='Markdown', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
            else:
                ingrIdToDell = int(message.text)
                ingrList = await getIngrList()
                IList = ingrList.split('#@#')
                await message.answer(f'Вы действительно хотите удалить этот ингредиент?\n'
                                     f'{ingrIdToDell}: *{IList[ingrIdToDell-1]}*',
                                     parse_mode='Markdown', reply_markup=daOrNet_cancel)
                await state.update_data(ingrIdToDell=ingrIdToDell)
                await state.set_state(adminMenu.ingrIsRightToDell)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_ingrWaitToDell: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.ingrIsRightToDell)
async def cmd_ingrIsRightToDell(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. '
                                                  'Используйте кнопки для редактирования списка.',
                                                  reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'

                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    answer_text += 'Используйте кнопки для редактирования списка.'
                    await message.answer(answer_text, parse_mode='Markdown', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
            elif message.text.lower() == 'да':
                data = await state.get_data()
                ingrIdToDell = data['ingrIdToDell']
                await dellOldIngr(ingrIdToDell-1)
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. Используйте кнопки для добавления ингредиентов',
                                         reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'
                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    await message.answer('Введите id ингредиента, который вы хотите удалить\n'
                                         f'{answer_text}', parse_mode='Markdown', reply_markup=cancel_kb)
                    await state.update_data(IList=IList)
                    await state.set_state(adminMenu.ingrWaitToDell)
            elif message.text.lower() == 'нет':
                ingrList = await getIngrList()
                IList = ingrList.split('#@#')
                answer_text = 'Список ингредиентов:\n'
                for el in range(len(IList)):
                    answer_text += f'{el + 1}: *{IList[el]}*\n'
                await message.answer('Введите id ингредиента, который вы хотите удалить\n'
                                     f'{answer_text}', parse_mode='Markdown', reply_markup=cancel_kb)
                await state.update_data(IList=IList)
                await state.set_state(adminMenu.ingrWaitToDell)
        else:
            await message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'error during cmd_ingrIsRightToDell: {e}\n{traceback.format_exc()}')

@router.message(adminMenu.ingrWaitToExist)
async def cmd_ingrWaitToExist(message: Message, state: FSMContext):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id):
            if message.text.lower() == 'отмена':
                ingrList = await getIngrList()
                if ingrList == 'None':
                    await message.answer('Список ингредиентов пуст. Используйте кнопки для редактирования списка.', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
                else:
                    IList = ingrList.split('#@#')
                    answer_text = 'Список ингредиентов:\n'
                    for el in range(len(IList)):
                        answer_text += f'{el + 1}: *{IList[el]}*\n'
                    answer_text += 'Используйте кнопки для редактирования списка.'
                    await message.answer(answer_text, parse_mode='Markdown', reply_markup=ingr_menu_kb)
                    await state.set_state(adminMenu.ingrWaiting)
            else:
                try:
                    ingr_id = int(message.text) - 1
                    ingrList = await getIngrList()
                    IList = ingrList.split('#@#')
                    if ingr_id >= 0 and ingr_id < len(IList):
                        Elist = await get_exist_ingr_list()
                        if IList[ingr_id] in Elist:
                            await dell_exist_ingr(ingr_id)
                            await message.answer(f'Ингредиент *{IList[ingr_id]}* удалён из списка предусмотренных.',
                                                 parse_mode='Markdown', reply_markup=ingr_menu_kb)
                            await state.set_state(adminMenu.ingrWaiting)
                        else:
                            await add_exist_ingr(IList[ingr_id])
                            await message.answer(f'Ингредиент *{IList[ingr_id]}* теперь предусмотрен.', parse_mode='Markdown', reply_markup=ingr_menu_kb)
                            await state.set_state(adminMenu.ingrWaiting)
                    else:
                        await message.answer('Неверный ID ингредиента. Пожалуйста, попробуйте снова.', reply_markup=cancel_kb)
                except ValueError:
                    await message.answer('Пожалуйста, введите корректный числовой ID ингредиента.', reply_markup=cancel_kb)
        else:
            await message.answer('Вы больше не админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'Error during cmd_ingrWaitToExist: {e}\n{traceback.format_exc()}')