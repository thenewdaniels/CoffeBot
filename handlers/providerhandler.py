import traceback
from datetime import datetime

from aiofiles.os import replace
from aiogram import Router, F, types, exceptions
from aiogram.types import Message, InputMediaPhoto, InputMedia, ContentType as CT
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

import asyncio

from pyasn1_modules.rfc7906 import aa_keyWrapAlgorithm

from handlers.middleware import AlbumMiddleware

from handlers.functions import getIngrList, get_exist_ingr_list, getProviderList, outputProviderPage, editProviderPage, \
    getProviderHameByHash, getPartnerGroupByLocation, addMessageToQueue
from handlers.googledocsfunctions import addIngredients
from utils.states import quizIngr, quizProvider

from handlers.keyboards import yesOrNo, daOrNet, start_kb, remove, cancel_kb, daOrNet_cancel, go_back_kb, \
    daOrNetSend_cancel, createSendQueueMessage

from config import invoices_chat_id

router = Router()
router.message.filter(
    F.chat.type == "private"
)
# ---------------- router handler -----------------
router.message.middleware(AlbumMiddleware())
async def cmd_invoice(message: Message, state: FSMContext, location):
    try:
        data = await state.get_data()
        chat_id = data['chat_id']
        await state.clear()
        await state.set_state(quizProvider.waitingToChooseProvider)
        kb = cancel_kb
        await message.answer('Загружаем поставщиков...', reply_markup=kb)
        await state.update_data(
            currentPage=0,
            pageLim=7,
            location=location,
            chat_id=chat_id
        )
        await outputProviderPage(message, state)
    except Exception as e:
        print(f"cmd_invoice error: {e}\n{traceback.format_exc()}")


@router.callback_query(F.data == 'pmenu_right')
async def process_provider_right_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() == 'quizProvider:waitingToChooseProvider':  # проверка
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
            await editProviderPage(callback.message, state)
    except Exception as e:
        print(f'process_provider_right_button error {e}\n{traceback.format_exc()}')

@router.callback_query(F.data == 'pmenu_left')
async def process_provider_left_button(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() == 'quizProvider:waitingToChooseProvider':  # проверка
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
            await editProviderPage(callback.message, state)
    except Exception as e:
        print(f'process_provider_left_button error {e}\n{traceback.format_exc()}')

@router.callback_query(F.data == 'pmenu_empty')
async def btn_menu_provider_empty(callback: types.CallbackQuery):
    try:
        await callback.answer(
            show_alert=False
        )
    except Exception as e:
        print(f"Error during btn_menu_provider_empty: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data.startswith("pmenu_location_"))
async def btn_existed_provider(callback: types.CallbackQuery, state: FSMContext):
    try:
        if await state.get_state() == 'quizProvider:waitingToChooseProvider':
            button = callback.data.split('_')[2]
            user_id = callback.from_user.id
            provider_name = await getProviderHameByHash(button)
            if True:
                from main import bot
                await state.set_state(quizProvider.waitingToChooseDate)
                '''await bot.send_message(user_id,f'Выбранный поставщик: *{provider_name}*. Что будем делать дальше?',
                                       parse_mode='Markdown',
                                       #reply_markup=pick_loc_kb
                                       )'''
                await state.update_data(provider_name=provider_name)
                await bot.send_message(user_id, f'Выбранный поставщик: *{provider_name}*.\n'
                                                f'Введите дату в формате дд.мм.гггг\n\n'
                                                f'Чтобы вернутся к списку поставщиков и изменить выбор, нажмите '
                                                f'кнопку "Назад" на клавиатуре 👇',
                                       parse_mode='Markdown',
                                       reply_markup=go_back_kb
                                       )
    except Exception as e:
        print(f'error during btn_existed_provider: {e}\n{traceback.format_exc()}')
    finally:
        await callback.answer(
            show_alert=False
        )

@router.message(quizProvider.waitingToChooseProvider)
async def cmd_providerWaitingToChooseProvider(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await state.clear()
            await message.answer('Выбор поставщика отменён.', reply_markup=start_kb)
    except Exception as e:
        print(f'error during cmd_providerWaitingToChooseProvider: {e}\n{traceback.format_exc()}')

@router.message(quizProvider.waitingToChooseDate)
async def cmd_providerWaitingToChooseDate(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        if message.text == 'Назад':
            location = data['location']
            await cmd_invoice(message, state, location)
        else:
            try:
                date = datetime.strptime(message.text, "%d.%m.%Y")
                date = date.strftime("%d.%m.%Y")
            except Exception:
                await message.answer(f'Выбранный поставщик: *{data["provider_name"]}*.\n'
                                                f'Введите дату в формате дд.мм.гггг\n\n'
                                                f'Чтобы вернутся к списку поставщиков и изменить выбор, нажмите '
                                                f'кнопку "Назад" на клавиатуре 👇',
                                       parse_mode='Markdown',
                                       reply_markup=go_back_kb
                                       )
                return
            await state.update_data(date=date,
                                    isPhotoHandled=False,
                                    media_group=[])
            await message.answer(f'Введённая дата: *{date}*\n'
                                 f'Чтобы изменить дату, используйте кнопку "Назад" на клавиатуре 👇\n'
                                 'Прикрепите фотографии накладных одним сообщением и отравьте в чат',
                                 parse_mode='Markdown',
                                 reply_markup=go_back_kb)
            await state.set_state(quizProvider.waitingToSendPhoto)
    except Exception as e:
        print(f'error during cmd_providerWaitingToChooseDate: {e}\n{traceback.format_exc()}')





@router.message(F.content_type.in_([CT.PHOTO]),
                quizProvider.waitingToSendPhoto)
async def handle_photo_provider(message: Message, state: FSMContext, album: list[Message] = []):
    try:

        if await state.get_state() != "quizProvider:waitingToSendPhoto":
            return
        data = await state.get_data()
        answer_text = (f'Итого:\n'
                       f'{data["date"]}\n'
                       f'{data["provider_name"]}\n'
                       f'{data["location"]}\n'
                       f'Фотография прикреплена')
        try:
            if message.text:

                if message.text == 'Назад':

                    await message.answer(f'Выбранный поставщик: *{data["provider_name"]}*.\n'
                                         f'Введите дату в формате дд.мм.гггг\n\n'
                                         f'Чтобы вернутся к списку поставщиков и изменить выбор, нажмите '
                                         f'кнопку "Назад" на клавиатуре 👇',
                                         parse_mode='Markdown',
                                         reply_markup=go_back_kb
                                         )
                    await state.set_state(quizProvider.waitingToChooseDate)
                    return
                else:
                    await message.answer(f'Введённая дата: *{data["date"]}*\n'
                                         f'Чтобы изменить дату, используйте кнопку "Назад" на клавиатуре 👇\n'
                                         'Прикрепите фотографии накладных одним сообщением и отравьте в чат',
                                         parse_mode='Markdown',
                                         reply_markup=go_back_kb)
                    return

        except Exception as e:
            print(e)
            pass
        media_group = []
        for msg in album:
            if msg.photo:
                file_id = msg.photo[-1].file_id
                media_group.append(InputMediaPhoto(media=file_id))
        try:
            media_group[0].caption = answer_text
        except IndexError:
            if message.content_type == 'photo':
                    photo = message.photo[-1].file_id
                    chat_id = message.from_user.id
                    answer_text = answer_text
                    from main import bot
                    await bot.send_photo(chat_id, photo=photo,
                                         caption=answer_text)
                    await state.update_data(media_group=photo,
                                            isAlbum=False)
                    await message.answer('Верно?', reply_markup=daOrNetSend_cancel)
                    await state.set_state(quizProvider.waitingIsRight)
                    return
        await state.update_data(media_group=media_group,
                                isAlbum=True)
        await message.answer_media_group(media_group)
        await message.answer('Верно?', reply_markup=daOrNetSend_cancel)
        await state.set_state(quizProvider.waitingIsRight)
    except Exception as e:
        print(f'error during handle_photo_provider: {e}\n{traceback.format_exc()}')

@router.message(quizProvider.waitingToSendPhoto)
async def waitingToSendPhotoCancel(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        if message.text:

            if message.text == 'Назад':

                await message.answer(f'Выбранный поставщик: *{data["provider_name"]}*.\n'
                                     f'Введите дату в формате дд.мм.гггг\n\n'
                                     f'Чтобы вернутся к списку поставщиков и изменить выбор, нажмите '
                                     f'кнопку "Назад" на клавиатуре 👇',
                                     parse_mode='Markdown',
                                     reply_markup=go_back_kb
                                     )
                await state.set_state(quizProvider.waitingToChooseDate)
                return
            else:
                await message.answer(f'Введённая дата: *{data["date"]}*\n'
                                     f'Чтобы изменить дату, используйте кнопку "Назад" на клавиатуре 👇\n'
                                     'Прикрепите фотографии накладных одним сообщением и отравьте в чат',
                                     parse_mode='Markdown',
                                     reply_markup=go_back_kb)
                return
    except Exception as e:
        print(f'error during waitingToSendPhotoCancel: {e}\n{traceback.format_exc()}')









@router.message(quizProvider.waitingIsRight)
async def cmd_quizProviderwaitingIsRight(message: Message, state: FSMContext):
    try:
        if message.text == 'Да, отправить':
            await state.set_state(quizProvider.awaiting)
            msg = await message.answer('Отправляем...', reply_markup=remove)
            data = await state.get_data()
            answer_text = (f'{data["date"]}\n'
                           f'{data["provider_name"]}\n'
                           f'{data["location"]}\n'
                           f'Фотография прикреплена')
            isAlbum = data['isAlbum']
            media_group = data['media_group']
            chat_id = data['chat_id']
            from main import bot
            if isAlbum:
                # ==================== альбом в чат накладнных
                media_group[0].caption = answer_text
                #await bot.answer_media_group(chat_id=invoices_chat_id, media=media_group)
                isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_media_group(chat_id=invoices_chat_id, media=media_group)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError as e:
                        print(f'Error {e} to send message in chat {invoices_chat_id}, attempts: {attemptsToSend}')
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(f'{invoices_chat_id} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(f'Не получилось отправить сообщение в чат для накладных после {attemptsToSend} '
                                         f'попыток')
                # =============== альбом в чат локации
                isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_media_group(chat_id=chat_id, media=media_group)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError as e:
                        print(f'Error {e} to send message in chat {chat_id}, attempts: {attemptsToSend}')
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(
                    f'{chat_id} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(f'Не получилось отправить сообщение в чат локации после {attemptsToSend} '
                                         f'попыток')
                # ================= альбом в чат партнёра
                group_id = chat_id
                partner_group_list = await getPartnerGroupByLocation(group_id)
                for partner_group_id in partner_group_list:
                    isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                    while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                        try:
                            await bot.send_media_group(chat_id=partner_group_id, media=media_group)
                            isMessageSentWell = True
                        except exceptions.TelegramAPIError as e:
                            print(f'Error {e} to send message in chat {partner_group_id}, attempts: {attemptsToSend}')
                            attemptsToSend += 1
                            await asyncio.sleep(10)
                    print(
                        f'{partner_group_id} attempts to send a message to partnergroup album: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')
                    if isMessageSentWell is False:
                        message_media_group = ''
                        for el in media_group:
                            message_media_group += f"#{el.media}"
                        message_hash = await addMessageToQueue(answer_text, isAlbum, message_media_group, partner_group_id)
                        queueMessageKeyboard = await createSendQueueMessage(message_hash)
                        await message.answer(f'Не получилось отправить сообщение в чат партнёра после {attemptsToSend} '
                                             f'попыток. Можно попробовать отправить сообщение при помощи кнопки снизу 👇',
                                             reply_markup=queueMessageKeyboard)

            else:
                # ========================= одна фотография в чат накладных
                isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_photo(invoices_chat_id, photo=media_group,
                                             caption=answer_text)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError as e:
                        print(f'Error {e} to send message in chat {invoices_chat_id}, attempts: {attemptsToSend}')
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(
                    f'{invoices_chat_id} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(
                        f'Не получилось отправить сообщение в чат для накладных после {attemptsToSend} '
                        f'попыток')
                # ========================= одна фотография в чат локации
                isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_photo(chat_id, photo=media_group,
                                             caption=answer_text)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError as e:
                        print(f'Error {e} to send message in chat {chat_id}, attempts: {attemptsToSend}')
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(
                    f'{chat_id} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(f'Не получилось отправить сообщение в чат локации после {attemptsToSend} '
                                         f'попыток')
                # ======================= одна фотография в чат партнера
                group_id = chat_id
                partner_group_list = await getPartnerGroupByLocation(group_id)
                for partner_group_id in partner_group_list:
                    isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                    while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                        try:
                            await bot.send_photo(partner_group_id, photo=media_group,
                                                 caption=answer_text)
                            isMessageSentWell = True
                        except exceptions.TelegramAPIError as e:
                            print(f'Error {e} to send message in chat {partner_group_id}, attempts: {attemptsToSend}')
                            attemptsToSend += 1
                            await asyncio.sleep(10)
                    print(
                        f'{partner_group_id} attempts to send a message to partnergroup: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')
                    if isMessageSentWell is False:
                        message_hash = await addMessageToQueue(answer_text, isAlbum, media_group, partner_group_id)
                        queueMessageKeyboard = await createSendQueueMessage(message_hash)
                        await message.answer(f'Не получилось отправить сообщение в чат партнёра после {attemptsToSend} '
                                             f'попыток. Можно попробовать отправить сообщение при помощи кнопки снизу 👇',
                                             reply_markup=queueMessageKeyboard)

            await bot.delete_message(chat_id=message.from_user.id, message_id=msg.message_id)
            '''await bot.edit_message_text(chat_id=message.from_user.id, message_id=msg.message_id,
                                        text='Отчёт о накладных успешно отправлен!',
                                        reply_markup=start_kb)'''
            await message.answer(text='Отчёт о накладных успешно отправлен!',
                                 reply_markup=start_kb)
            await state.clear()
            return
        elif message.text == 'Нет, изменить':
            data = await state.get_data()
            location = data['location']
            await cmd_invoice(message, state, location)
        elif message.text == 'Отмена':
            await state.clear()
            await message.answer('Отправление накладных отменено.', reply_markup=start_kb)
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNetSend_cancel)
    except Exception as e:
        print(f'error during cmd_quizProviderwaitingIsRight: {e}\n{traceback.format_exc()}')
        await message.answer('Произошла неизвестная ошибка при отправке накладных. Действие прервано',
                             reply_markup=start_kb)
        await state.clear()
