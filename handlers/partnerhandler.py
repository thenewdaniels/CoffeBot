import traceback
from cgitb import reset
from multiprocessing.connection import answer_challenge

from aiogram import Router, F, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from handlers.functions import isAdmin, outputPartnerListPage, editPartnerPage, addPartner, getPartnerNameByHash, \
    dellPartner, renamePartnerByHash, updateGroupInfoByHash, resetGroupInfoByHash, editPartnerLocationListPage, \
    addLocationToPartner, removeLocationFromPartner, getLocationsTextedListByPartnerHash
from handlers.keyboards import start_kb, partner_menu_keyboard, createPartnerCurrentMenuKeyboard, go_back_kb, \
    accept_go_back_kb
from utils.states import quizPartner

router = Router()
router.message.filter(
    F.chat.type == "private"
)

@router.callback_query(F.data.startswith('partner_settings'))
async def btn_partner_settings(callback: types.CallbackQuery, state: FSMContext):
    try:#
        await callback.answer(
            show_alert=False
        )
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            #await callback.message.answer(f'Меню настроек партнёров:', reply_markup=partner_menu_keyboard)
            await callback.message.answer('Загружаем партнёров...')
            await state.clear()
            await state.update_data(
                partnerCurrentPage=0,
                partnerPageLim=7,
            )
            await outputPartnerListPage(callback.message, state)
        else:
            await callback.message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'Error during btn_partner_settings: {e}\n{traceback.format_exc()}')

@router.callback_query(F.data == 'partner_right')
async def process_partner_right_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None and await isAdmin(callback.from_user.id):
            data = await state.get_data()
            currentPage = data['partnerCurrentPage']# + 1
            pageLim = data['partnerPageLim']
            lenList = data['partnerListLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage < pageCount - 1:
                currentPage += 1
            else:
                currentPage = 0

            await state.update_data(partnerCurrentPage=currentPage)
            try:
                await editPartnerPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)
    except Exception as e:
        print(f'process_partner_right_button error {e}')
        try:
            await state.clear()
            await state.update_data(
                partnerCurrentPage=0,
                partnerPageLim=7,
            )
            await outputPartnerListPage(callback.message, state)
        except Exception as e:
            pass


@router.callback_query(F.data == 'partner_left')
async def process_partner_left_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None and await isAdmin(callback.from_user.id):
            data = await state.get_data()
            currentPage = data['partnerCurrentPage']
            pageLim = data['partnerPageLim']
            lenList = data['partnerListLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage > 0:
                currentPage -= 1
            else:
                currentPage = pageCount - 1

            await state.update_data(partnerCurrentPage=currentPage)

            try:
                await editPartnerPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)
    except Exception as e:
        print(f'process_partner_left_button error {e}')
        try:
            await state.clear()
            await state.update_data(
                partnerCurrentPage=0,
                partnerPageLim=7,
            )
            await outputPartnerListPage(callback.message, state)
        except Exception as e:
            pass

@router.callback_query(F.data == 'partner_empty')
async def btn_menu_partner_empty(callback: types.CallbackQuery):
    try:
        await callback.answer(
            show_alert=False
        )
    except Exception as e:
        print(f"Error during btn_menu_partner_empty: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data == 'partner_add')
async def btn_menu_partner_add(callback: types.CallbackQuery, state: FSMContext):
    try:
        if await state.get_state() is None and await isAdmin(callback.from_user.id):
            await callback.answer(
                show_alert=False
            )
            await addPartner('Безымянный партнёр')

            try:
                await editPartnerPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)

    except Exception as e:
        print(f"Error during btn_menu_partner_add: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data.startswith('partner_current_'))
async def btn_menu_partner_current(callback: types.CallbackQuery, state: FSMContext):
    try:
        if await state.get_state() is None and await isAdmin(callback.from_user.id):
            hash_code = callback.data.split('_')[2]
            partner_info = await getPartnerNameByHash(hash_code)
            if partner_info == 'Партнёр не найден':
                await callback.answer(
                    show_alert=False,
                    text='Партнёр не найден'
                )
                return
            #(9, 'Безымянный партнёр', 'Ntx5SR4qma3f', 'null', 'Группа не назначена')
            partner_id = partner_info[0]
            partner_name = partner_info[1]
            partner_hash = hash_code
            partner_group_list_answer_text = await getLocationsTextedListByPartnerHash(partner_hash)
            partner_group_id = partner_info[4]
            answer_text = (f'Информация о партнёре №*{partner_id}*:\n\n'
                           f'Название партнёра: *{partner_name}*\n\n'
                           f'Беседа партнёра: *{partner_group_id}*\n\n'
                           f'Список локаций, привязанных к партнёру:\n'
                           f'*{partner_group_list_answer_text}*')
            if True:
                from main import bot
                data = await state.get_data()
                partnerLastM_text = data['partnerLastM_text']
                kb = await createPartnerCurrentMenuKeyboard(partner_hash)
                try:
                    await bot.edit_message_text(text=answer_text, chat_id=callback.from_user.id,
                                                message_id=partnerLastM_text, reply_markup=kb,
                                                parse_mode='Markdown')
                except Exception as e:
                    await state.clear()
                    await state.update_data(
                        partnerCurrentPage=0,
                        partnerPageLim=7,
                    )
                    await outputPartnerListPage(callback.message, state)
    except Exception as e:
        print(f"Error during btn_menu_partner_current: {e}")
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(callback.message, state)


@router.callback_query(F.data.startswith('pcmenu_'))
async def btn_pcmenu_router_(callback: types.CallbackQuery, state: FSMContext):
    try:
        button = callback.data.split('_')[1]
        if button == 'back':
            try:
                await editPartnerPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await callback.message.answer('Действие отменено', reply_markup=start_kb)
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)
            return
        elif button == 'dell':
            partner_hash = callback.data.split('_')[2]
            partner_info = await getPartnerNameByHash(partner_hash)
            partner_id = partner_info[0]
            result = await dellPartner(partner_id)
            if result:
                alert_answer_text = f'{partner_info[1]} успешно удалён'
            else:
                alert_answer_text = f'Произошла ошибка при удалении партнёра, обратитесь к администратору'
            await callback.answer(
                show_alert=True, text=alert_answer_text
            )
            try:
                await editPartnerPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)
            return
        elif button == 'rename':
            await btn_pcmenu_rename(callback, state)
        elif button == 'setgroup':
            await btn_pcmenu_setgroup(callback, state)
        elif button == 'cleargroup':
            await btn_pcmenu_cleargroup(callback, state)
        elif button == 'setlocation':
            await btn_pcmenu_setlocation(callback, state)
    except Exception as e:
        print(f"Error during btn_pcmenu_router_: {e}\n{traceback.format_exc()}")

async def btn_pcmenu_setlocation(callback, state):
    try:
        partner_hash = callback.data.split('_')[2]
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
            partner_hash=partner_hash,
        )
        await editPartnerLocationListPage(callback.message, state)
    except Exception as e:
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(callback.message, state)
        print(f"Error during btn_pcmenu_setlocation: {e}\n")
        return

@router.callback_query(F.data.startswith('plist_right_'))
async def process_plist_right_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None and await isAdmin(callback.from_user.id):
            data = await state.get_data()
            currentPage = data['partnerCurrentPage']# + 1
            pageLim = data['partnerPageLim']
            lenList = data['partnerListLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage < pageCount - 1:
                currentPage += 1
            else:
                currentPage = 0

            await state.update_data(partnerCurrentPage=currentPage)
            try:
                await editPartnerLocationListPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)
    except Exception as e:
        print(f'process_plist_right_button error {e}')
        try:
            await state.clear()
            await state.update_data(
                partnerCurrentPage=0,
                partnerPageLim=7,
            )
            await outputPartnerListPage(callback.message, state)
        except Exception as e:
            pass


@router.callback_query(F.data.startswith('plist_left_'))
async def process_plist_left_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() is None and await isAdmin(callback.from_user.id):
            data = await state.get_data()
            currentPage = data['partnerCurrentPage']
            pageLim = data['partnerPageLim']
            lenList = data['partnerListLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage > 0:
                currentPage -= 1
            else:
                currentPage = pageCount - 1

            await state.update_data(partnerCurrentPage=currentPage)

            try:
                await editPartnerLocationListPage(callback.message, state)
            except Exception as e:
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(callback.message, state)
    except Exception as e:
        print(f'process_plist_left_button error {e}')
        try:
            await state.clear()
            await state.update_data(
                partnerCurrentPage=0,
                partnerPageLim=7,
            )
            await outputPartnerListPage(callback.message, state)
        except Exception as e:
            pass

@router.callback_query(F.data.startswith('plist_back'))
async def btn_plist_back_router_(callback: types.CallbackQuery, state: FSMContext):
    try:
        data = await state.get_data()
        partnerLastM_text = data['partnerLastM_text']
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
            partnerLastM_text=partnerLastM_text,
        )
        await editPartnerPage(callback.message, state)
    except Exception as e:
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(callback.message, state)
        print(f"Error during btn_plist_back_router_: {e}\n{traceback.format_exc()}")
        return

@router.callback_query(F.data.startswith('plist_'))
async def cmd_plist_current_location_to_add(callback: types.CallbackQuery, state: FSMContext):
    try:
        partner_hash = callback.data.split('_')[1]
        group_id = callback.data.split('_')[2]
        status = int(callback.data.split('_')[3])
        if status:
            await removeLocationFromPartner(partner_hash, group_id)
        else:
            await addLocationToPartner(partner_hash, group_id)

        await editPartnerLocationListPage(callback.message, state)

    except Exception as e:
        await callback.message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()
        print(f"Error during cmd_plist_current_location_to_add: {e}\n{traceback.format_exc()}")
    finally:
        await callback.answer(show_alert=False)


async def btn_pcmenu_setgroup(callback, state):
    try:
        await state.set_state(quizPartner.waitingToSetGroup)
        partner_hash = callback.data.split('_')[2]
        await callback.answer(show_alert=False)
        partner_info = await getPartnerNameByHash(partner_hash)
        partner_name = partner_info[1]
        partner_group_name = partner_info[4]
        partner_group_id = partner_info[5]

        answer_text = (f'Наименование партнёра:\n\n'
                       f'*{partner_name}*\n\n'
                       f'Текущая беседа партнёра:\n'
                       f'*{partner_group_name}*\n'
                       f'*{partner_group_id}*\n\n'
                       f'Отправьте в чат *chat_id* беседы, чтобы закрепить её за партнёром. '
                       f'Чтобы узнать *chat_id* беседы, добавьте бота в беседу, затем используйте команду '
                       f'`/get_chat_id` в чате беседы. Чтобы отменить действие, используйте кнопки снизу 👇')
        await state.update_data(partner_name=partner_name,
                                partner_group_id=partner_group_id,
                                partner_group_name=partner_group_name,
                                partner_hash=partner_hash)
        await callback.message.answer(answer_text, parse_mode='Markdown', reply_markup=go_back_kb)
    except Exception as e:
        await callback.message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()
        print(f"Error during btn_pcmenu_setgroup: {e}\n{traceback.format_exc()}")

@router.message(quizPartner.waitingToSetGroup)
async def btn_pcmenu_waitingToSetGroup(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        if message.text:
            message_text = message.text
            message_to_check = message_text[1:]
            if message_text.lower() == 'назад':
                await state.clear()
                await message.answer('Действие отменено', reply_markup=start_kb)
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(message, state)
                return
            elif message_to_check.isdigit():
                message_id = await message.answer('Загружаем информацию о группе...')
                partner_group_id_new = f'-{message_to_check}'
                try:
                    from main import bot
                    chat = await bot.get_chat(partner_group_id_new)
                    partner_group_name_new = chat.title
                    data = await state.get_data()
                    result = await updateGroupInfoByHash(data['partner_hash'], partner_group_name_new, partner_group_id_new)
                    from main import bot
                    if result:
                        try:
                            await bot.delete_messages(chat.id, message_id)
                        except Exception as e:
                            pass
                        await message.answer(f'Новая беседа с названием *{partner_group_name_new}* успешно назначена '
                                             f'в качестве основной для партнёра *{data["partner_name"]}*',
                                             reply_markup=start_kb, parse_mode='Markdown')
                        await state.clear()
                        await state.update_data(
                            partnerCurrentPage=0,
                            partnerPageLim=7,
                        )
                        await outputPartnerListPage(message, state)
                        return
                    else:
                        try:
                            await bot.delete_messages(chat.id, message_id)
                        except Exception as e:
                            pass
                        await message.answer('Произошла ошибка при загрузке информации о группе в базу данных. '
                                             'Попробуйте позже или обратитесь к администратору',
                                             reply_markup=go_back_kb)
                        return
                except TelegramBadRequest as e:
                    print(f"Error during btn_pcmenu_waitingToSetGroup bot.get_chat: {e}\n message_to_check: {message_to_check}")
                    await message.answer('Произошла ошибка при загрузке информации о группе. Возможно вы забыли '
                                         'добавить бота в беседу или указали неправильный *chat_id*.',
                                         parse_mode='Markdown',
                                         reply_markup=go_back_kb)
            else:
                partner_name, partner_group_name, partner_group_id = data['partner_name'], data['partner_group_name'], data['partner_group_id']
                answer_text = (f'Наименование партнёра:\n\n'
                               f'*{partner_name}*\n\n'
                               f'Текущая беседа партнёра:\n'
                               f'*{partner_group_name}*\n'
                               f'*{partner_group_id}*\n\n'
                               f'Отправьте в чат *chat_id* беседы, чтобы закрепить её за партнёром. '
                               f'Чтобы узнать *chat_id* беседы, добавьте бота в беседу, затем используйте команду '
                               f'`/get_chat_id` в чате беседы. Чтобы отменить действие, используйте кнопки снизу 👇')
                await message.answer(answer_text, parse_mode='Markdown', reply_markup=go_back_kb)
    except Exception as e:
        await message.answer('Произошла неизвестная ошибка. Перепроверьте введённые вами данные, '
                             'попробуйте позже или обратитесь '
                             'к администратору', reply_markup=start_kb)
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(message, state)
        print(f"Error during btn_pcmenu_waitingToSetGroup: {e}\n{traceback.format_exc()}")
        return

async def btn_pcmenu_cleargroup(callback, state):
    try:
        partner_hash = callback.data.split('_')[2]
        result = await resetGroupInfoByHash(partner_hash)
        if result:
            answer_text = 'Группа партнёра успешно удалена из базы данных'
        else:
            answer_text = ('Произошла ошибка при попытке удалить группу партнёра из базы'
                           ' данных. Попробуйте позже или обратитесь к администратору.')

        await callback.answer(show_alert=True,
                              text=answer_text)
        await callback.message.answer(answer_text, reply_markup=start_kb)
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(callback.message, state)
        return
    except Exception as e:
        print(f"Error during btn_pcmenu_cleargroup: {e}\n{traceback.format_exc()}")
        await callback.message.answer('Произошла ошибка при попытке удалить группу партнёра из базы'
                                      ' данных. Попробуйте позже или обратитесь к администратору.',
                                      reply_markup=start_kb)
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(callback.message, state)

async def btn_pcmenu_rename(callback, state):
    try:
        await state.set_state(quizPartner.waitingToRename)
        partner_hash = callback.data.split('_')[2]
        await callback.answer(show_alert=False)
        partner_info = await getPartnerNameByHash(partner_hash)
        partner_name = partner_info[1]
        answer_text = (f'Текущее наименование партнёра:\n\n'
                       f'*{partner_name}*\n\n'
                       f'Отправьте в чат новое наименование партнёра одним сообщением, '
                       f'или отмените действие при помощи кнопок снизу 👇')
        await state.update_data(partner_hash=partner_hash,
                                partner_name=partner_name)
        await callback.message.answer(answer_text, parse_mode='Markdown', reply_markup=go_back_kb)
    except Exception as e:
        await callback.message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()
        print(f"Error during btn_pcmenu_rename: {e}\n{traceback.format_exc()}")

@router.message(quizPartner.waitingToRename)
async def cmd_pcmenu_waitingToRename(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        partner_name = data['partner_name']
        if message.text:
            if message.text.lower() == 'назад':
                await state.clear()
                await message.answer('Действие отменено', reply_markup=start_kb)
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(message, state)
                return
            partner_name_new = message.text
            answer_text = (f'Текущее наименование партнёра:\n'
                           f'*{partner_name}*\n\n'
                           f'Новое наименование:\n'
                           f'*{partner_name_new}*\n\n'
                           f'Подтвердите новое наименование для партнёра, или отправьте в чат новое наименование, '
                           f'или отмените действие при помощи кнопок снизу 👇')
            await state.set_state(quizPartner.isRenameRight)
            await state.update_data(partner_name_new=partner_name_new)
            await message.answer(answer_text, parse_mode='Markdown', reply_markup=accept_go_back_kb)
        else:
            answer_text = (f'Текущее наименование партнёра:\n\n'
                           f'*{partner_name}*\n\n'
                           f'Отправьте в чат новое наименование партнёра одним сообщением, '
                           f'или отмените действие при помощи кнопок снизу 👇')
            await message.answer(answer_text, parse_mode='Markdown', reply_markup=go_back_kb)
    except Exception as e:
        await message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()
        print(f"Error during cmd_pcmenu_waitingToRename: {e}\n{traceback.format_exc()}")

@router.message(quizPartner.isRenameRight)
async def cmd_pcmenu_isRenameRight(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        partner_name = data['partner_name']
        partner_name_new = data['partner_name_new']
        answer_text = (f'Текущее наименование партнёра:\n'
                       f'*{partner_name}*\n\n'
                       f'Новое наименование:\n'
                       f'*{partner_name_new}*\n\n'
                       f'Подтвердите новое наименование для партнёра, или отправьте в чат новое наименование, '
                       f'или отмените действие при помощи кнопок снизу 👇')
        if message.text:
            message_text = message.text
            if message_text.lower() == 'подтвердить':
                message_id = await message.answer('Вносим изменения в базу...')
                result = await renamePartnerByHash(data['partner_hash'], partner_name_new)
                try:
                    from main import bot
                    await bot.delete_message(chat_id=message.chat.id, message_id=message_id.message_id)
                except Exception as e:
                    pass
                if result:
                    answer_text = (f'Имя партнёра успешно изменено.\nНовое имя партнёра:\n\n'
                                   f'*{partner_name_new}*')
                else:
                    answer_text = (f'Произошла ошибка при попытке изменить имя партнёра. '
                                   f'Повторите попытку позже или обратитесь к администратору')

                await message.answer(answer_text, parse_mode='Markdown', reply_markup=start_kb)
                await state.clear()
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(message, state)
            elif message_text.lower() == 'назад':
                await state.clear()
                await message.answer('Действие отменено', reply_markup=start_kb)
                await state.update_data(
                    partnerCurrentPage=0,
                    partnerPageLim=7,
                )
                await outputPartnerListPage(message, state)
            else:
                answer_text = (f'Текущее наименование партнёра:\n'
                               f'*{partner_name}*\n\n'
                               f'Новое наименование:\n'
                               f'*{message_text}*\n\n'
                               f'Подтвердите новое наименование для партнёра, или отправьте в чат новое наименование, '
                               f'или отмените действие при помощи кнопок снизу 👇')
                await state.update_data(partner_name_new=message_text)
                await message.answer(answer_text, parse_mode='Markdown', reply_markup=accept_go_back_kb)
        else:
            await message.answer(answer_text, parse_mode='Markdown', reply_markup=accept_go_back_kb)
    except Exception as e:
        await message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()
        print(f"Error during cmd_pcmenu_isRenameRight: {e}\n{traceback.format_exc()}")


'''@router.callback_query(F.data.startswith('partner_menu_'))
async def btn_partner_menu_handler(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            button = callback.data.split('_')[2]
            if button == 'list':
                await callback.message.answer(f'В разработке')
            elif button == 'add':
                await callback.message.answer(f'В разработке')
            elif button == 'dell':
                await callback.message.answer(f'В разработке')
            elif button == 'settings':
                await callback.message.answer(f'В разработке')
        else:
            await callback.message.answer('Вы больше на админ', reply_markup=start_kb)
            await state.clear()
    except Exception as e:
        print(f'Error during btn_partner_menu_handler: {e}\n{traceback.format_exc()}')

async def btn_partner_add(message, state):
    try:
        user_id = message.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            
    except Exception as e:
        print(f'Error during btn_partner_add: {e}\n{traceback.format_exc()}')'''