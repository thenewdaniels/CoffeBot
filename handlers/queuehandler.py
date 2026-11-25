import traceback
import asyncio
from datetime import datetime

from aiogram import Router, F, types, exceptions
from aiogram.types import Message, InputMediaPhoto
from aiogram.fsm.context import FSMContext
from aiogram.utils.media_group import MediaGroupBuilder

from handlers.functions import getMessageFromQueue, removeMessageFromQueue, addMessageToQueue
from handlers.keyboards import createSendQueueMessage

router = Router()
router.message.filter(
    F.chat.type == "private"
)

# ---------------- router handler -----------------
@router.callback_query(F.data.startswith('queue_send_'))
async def btn_queue_send_(callback: types.CallbackQuery, state: FSMContext):
    try:
        if await state.get_state() is None:
            answer_text = 'Произошла ошибка. Попробуйте позже'
            message_hash = callback.data.split('_')[2]
            message_queue = await getMessageFromQueue(message_hash)
            print(message_queue)
            if message_queue is None:
                answer_text = (f'Отложенное сообщение не найдено в базе. Возможно истёк его срок годности и '
                               f'оно больше не существует. Если вы считаете что произошла ошибка, обратитесь '
                               f'к администратору')

            else:
                message_text = message_queue[1]
                message_isAlbum = False if message_queue == 0 else True
                message_album = message_queue[3]
                message_time = message_queue[4]
                message_group = message_queue[5]
                from main import bot

                if not message_isAlbum:
                    isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                    while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                        try:
                            await bot.send_photo(message_group, photo=message_album,
                                                 caption=message_text)
                            isMessageSentWell = True
                        except exceptions.TelegramAPIError as e:
                            print(f'Error {e} to send message in chat {message_group}, attempts: {attemptsToSend}')
                            attemptsToSend += 1
                            await asyncio.sleep(10)
                    print(f'Queue: {message_group} attempts to send a message to message_group: {attemptsToSend},'
                          f' isMessageSentWell = {isMessageSentWell}, isAlbum = {message_isAlbum}')
                    if isMessageSentWell is False:
                        await removeMessageFromQueue(message_hash)
                        message_hash = await addMessageToQueue(message_text, message_isAlbum, message_album, message_group)
                        queueMessageKeyboard = await createSendQueueMessage(message_hash)
                        await callback.message.answer(f'Не получилось отправить сообщение в чат партнёра после {attemptsToSend} '
                                             f'попыток. Можно попробовать отправить сообщение при помощи кнопки снизу 👇',
                                             reply_markup=queueMessageKeyboard)
                        return
                    else:
                        await removeMessageFromQueue(message_hash)
                        answer_text = ('Сообщение успешно отправлено. Данные будут удалены из очереди '
                                       'потерянных сообщений')
                else:
                    message_album = message_album.split('#')[1:]
                    '''media_group = MediaGroupBuilder(
                        caption=message_text
                    )
                    for msg in message_album:
                        #media_group.append(InputMediaPhoto(media=msg))
                        media_group.add_photo(media=msg)'''

                    media_group = []
                    for msg in message_album:
                        if True:
                            file_id = msg
                            media_group.append(InputMediaPhoto(media=file_id))

                    media_group[0].caption = message_text

                    isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                    while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                        try:
                            await bot.send_media_group(chat_id=message_group, media=media_group)
                            '''await bot.send_photo(message_group, photo=media_group,
                                                 caption=message_text)'''
                            isMessageSentWell = True
                        except exceptions.TelegramAPIError as e:
                            print(f'Error {e} to send message in chat {message_group}, attempts: {attemptsToSend}')
                            attemptsToSend += 1
                            await asyncio.sleep(10)
                    print(f'Queue: {message_group} attempts to send a message to message_group: {attemptsToSend},'
                          f' isMessageSentWell = {isMessageSentWell}, isAlbum = {message_isAlbum}')
                    if isMessageSentWell is False:
                        await removeMessageFromQueue(message_hash)
                        message_hash = await addMessageToQueue(message_text, message_isAlbum, message_album,
                                                               message_group)
                        queueMessageKeyboard = await createSendQueueMessage(message_hash)
                        await callback.message.answer(
                            f'Не получилось отправить сообщение в чат партнёра после {attemptsToSend} '
                            f'попыток. Можно попробовать отправить сообщение при помощи кнопки снизу 👇',
                            reply_markup=queueMessageKeyboard)
                        return
                    else:
                        await removeMessageFromQueue(message_hash)
                        answer_text = ('Сообщение успешно отправлено. Данные будут удалены из очереди '
                                       'потерянных сообщений')

    except Exception as e:
        print(f'btn_queue_send_ error {e}\n{traceback.format_exc()}')
    finally:
        await callback.answer(
            show_alert=True,
            text=answer_text
        )