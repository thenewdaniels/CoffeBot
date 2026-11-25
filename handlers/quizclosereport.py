import traceback

import asyncio
from aiogram import Router, F, exceptions
from aiogram.types import Message, ContentType as CT
from aiogram.fsm.context import FSMContext

from config import invoices_chat_id
from handlers.functions import organizeCloseReportAnswer, createMediaGroupFromList
from handlers.middleware import AlbumMiddleware
from utils.states import quizCloseReport

from handlers.keyboards import start_kb, cancel_kb, daOrNet_cancel

router = Router()
router.message.filter(
    F.chat.type == "private"
)
router.message.middleware(AlbumMiddleware())
# ---------------- router handler -----------------

questions_dict_global = {
    'Списания на питание и срок годности проведены?': 'приложи фото отчета по типам списаний',
    'Наличные в кассе сошлись с отчетом 048?': 'приложи фото купюр от 1000 до 5000',
    'Наличная выручка, кроме размена, убрана в сейф?': 'следующий вопрос',
    'Кассовая смена закрыта?': 'приложи фото Z отчета',
    'Все накладные в IIKO web проведены, вычерки сделаны?': 'следующий вопрос',
    'Все накладные выложены направлены через бота в базу?': 'следующий вопрос',
    'Заготовки и сырье продукты пополнены?': 'следующий вопрос',
    'Льда достаточно, чтобы отработать утро?': 'следующий вопрос',
    'Кофе, молоко, сливок, стаканов, крышек достаточно, чтобы обработать утро?': 'следующий вопрос',
    'Витрина вымыта, пергамент чистый?': 'приложи фото',
    'Кондимент пополнен?': 'приложи фото',
    'Кофейные группы, холдера, стимеры замыты?': 'приложи фото',
    'Полы и поверхности вымыты, товар разложен аккуратно?': 'приложи фото',
    'Ежедневная инвентаризация проведена?': 'приложи скрин с результатами'
}

async def cmd_closereport_start(message: Message, state: FSMContext, location):
    try:
        await state.set_state(quizCloseReport.start)
        questions_list = list(questions_dict_global)
        questions_len = len(questions_list)
        questions_current = 0
        questions_photo_list = []
        await state.update_data(questions_len=questions_len,
                                questions_list=questions_list,
                                questions_dict=questions_dict_global.copy(),
                                questions_current=questions_current,
                                questions_photo_list=questions_photo_list,
                                location=location)
        await state.set_state(quizCloseReport.process)
        await cmd_closereport_process(message, state)
    except Exception as e:
        print(f"cmd_closereport_start error: {e}\n{traceback.format_exc()}")

async def cmd_closereport_process(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        questions_len = data['questions_len']
        questions_list = data['questions_list']
        questions_current = data['questions_current']
        location = data['location']
        if questions_current >= questions_len:
            answer_text = await organizeCloseReportAnswer(data['questions_dict'], location)
            media_group, isMediaGroup = await createMediaGroupFromList(data['questions_photo_list'], answer_text)
            #media_group[0].caption += '\n\nВерно?'
            if isMediaGroup:
                media_group = media_group[:20]
                chunks = await split_list_into_chunks(media_group)
                message_id = 0
                for i in range(len(chunks)):
                    if i == 0:
                        message_id = await message.answer_media_group(chunks[i])
                    else:
                        await message.answer_media_group(chunks[i], reply_to_message_id=message_id[0].message_id)
                await message.answer('Верно?', reply_markup=daOrNet_cancel)
            else:
                await message.answer(media_group)
                await message.answer('Верно?', reply_markup=daOrNet_cancel)
            await state.update_data(media_group=media_group,
                                    isMediaGroup=isMediaGroup,)
            await state.set_state(quizCloseReport.isReportRight)
            return
        answer_text = f'{questions_list[questions_current]}'
        await message.answer(answer_text, reply_markup=daOrNet_cancel)
        await state.set_state(quizCloseReport.waitingForAnswer)
    except Exception as e:
        print(f"cmd_closereport_process error: {e}\n{traceback.format_exc()}")

@router.message(quizCloseReport.waitingForAnswer)
async def cmd_closerepost_waitingForAnswer(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        questions_len = data['questions_len']
        questions_list = data['questions_list']
        questions_dict = data['questions_dict']
        questions_current = data['questions_current']
        if questions_current >= questions_len:
            await cmd_closereport_process(message, state)
            return
        if not message.text or message.photo:
            answer_text = f'{questions_list[questions_current]}'
            await message.answer(answer_text, reply_markup=daOrNet_cancel)
            return
        if message.text.lower() == 'отмена':
            await message.answer('Заполнение отчета о закрытии отменено.', reply_markup=start_kb)
            await state.clear()
            return
        elif message.text.lower() == 'нет':
            questions_dict[questions_list[questions_current]] = 'нет'
            questions_current += 1
            await state.update_data(questions_current=questions_current,
                                    questions_dict=questions_dict)
            await cmd_closereport_process(message, state)
            return
        elif message.text.lower() == 'да':
            question_action = questions_dict[questions_list[questions_current]]
            if question_action == 'следующий вопрос':
                questions_dict[questions_list[questions_current]] = 'да'
                questions_current += 1
                await state.update_data(questions_current=questions_current,
                                        questions_dict=questions_dict)
                await cmd_closereport_process(message, state)
                return
            else:
                answer_text = question_action
                await message.answer(answer_text, reply_markup=cancel_kb)
                await state.set_state(quizCloseReport.waitingForPhoto)
                return
    except Exception as e:
        print(f"cmd_closerepost_waitingForAnswer error: {e}\n{traceback.format_exc()}")


@router.message(quizCloseReport.waitingForPhoto)
#@router.message(F.content_type.in_([CT.PHOTO]) & quizCloseReport.waitingForPhoto)
async def cmd_closereport_waitingForPhoto(message: Message, state: FSMContext, album: list[Message] = []):
    try:
        data = await state.get_data()
        questions_len = data['questions_len']
        questions_list = data['questions_list']
        questions_dict = data['questions_dict']
        questions_current = data['questions_current']
        answer_text = f'{questions_list[questions_current]}'

        if message.text:
            if message.text.lower() == 'отмена':
                await message.answer('Заполнение отчета о закрытии отменено.', reply_markup=start_kb)
                await state.clear()
                return
            else:
                await message.answer(answer_text, reply_markup=cancel_kb)
                return
        elif message.photo:
            questions_photo_list = data['questions_photo_list']
            if not album:
                questions_photo_list.append(message.photo[0].file_id)
            else:
                for photo_ in album:
                    questions_photo_list.append(photo_.photo[-1].file_id)

            questions_dict[questions_list[questions_current]] = '✅📸'
            questions_current += 1
            await state.update_data(questions_current=questions_current,
                                    questions_dict=questions_dict,
                                    questions_photo_list=questions_photo_list)

            await cmd_closereport_process(message, state)
            return
        else:
            await message.answer(answer_text, reply_markup=cancel_kb)
            return
    except Exception as e:
        print(f"cmd_closereport_waitingForPhoto error: {e}\n{traceback.format_exc()}")


@router.message(quizCloseReport.isReportRight)
async def cmd_closereport_isReportRight(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        if not message.text:
            await message.answer_media_group(data['media_group'])
            await message.answer('Верно?', reply_markup=daOrNet_cancel)
            return
        else:
            if message.text.lower() == 'отмена':
                await message.answer('Заполнение отчета о закрытии отменено.', reply_markup=start_kb)
                await state.clear()
                return
            elif message.text.lower() == 'нет':
                location = data['location']
                await cmd_closereport_start(message, state, location)
                return
            elif message.text.lower() == 'да':
                if True:
                    media_group = data['media_group']
                    isMediaGroup = data['isMediaGroup']
                    location = data['location']
                    message_id = await message.answer('Отправляем отчёт в чаты... ⏰')
                    await state.set_state(quizCloseReport.awaiting)
                    await func_send_closereport(message, media_group, isMediaGroup, location)
                    await message.answer('Заполнение отчёта о закрытии завершено.', reply_markup=start_kb)
                    if True:
                        try:
                            from main import bot
                            await bot.delete_messages(message_id=message_id.message_id, chat_id=message.chat.id)
                        except:
                            pass
                    await state.clear()
                    return
            else:
                media_group = data['media_group']
                isMediaGroup = data['isMediaGroup']
                if isMediaGroup:
                    await message.answer_media_group(media_group)
                    await message.answer('Верно?', reply_markup=daOrNet_cancel)
                else:
                    await message.answer(media_group)
                    await message.answer('Верно?', reply_markup=daOrNet_cancel)
                return

    except Exception as e:
        print(f"cmd_closereport_isReportRight error: {e}\n{traceback.format_exc()}")

async def func_send_closereport(message, media_group, isMediaGroup, location):
    try:
        from main import bot
        #отправление отчета о закрытии в чат локации
        isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
        while isMessageSentWell != True and attemptsToSend <= maxAttempts:
            message_id = 0
            try:
                '''if isMediaGroup:
                    await bot.send_media_group(chat_id=location, media=media_group)
                else:
                    await bot.send_message(chat_id=location, text=media_group)'''
                if isMediaGroup:
                    media_group = media_group[:20]
                    chunks = await split_list_into_chunks(media_group)
                    message_id = 0
                    for i in range(len(chunks)):
                        if i == 0:
                            message_id = await bot.send_media_group(chat_id=location,
                                                                    media=chunks[i])
                        else:
                            await bot.send_media_group(chat_id=location,
                                                       media=chunks[i],
                                                       reply_to_message_id=message_id[0].message_id)
                else:
                    await bot.send_message(chat_id=location, text=media_group)


                isMessageSentWell = True
            except exceptions.TelegramAPIError as e:
                try:
                    await bot.delete_messages(message_id=message_id[0].message_id, chat_id=message.chat.id)
                except:
                    pass
                print(f'SendCloseReport Error {e} to send message in chat {location}, attempts: {attemptsToSend}')
                attemptsToSend += 1
                await asyncio.sleep(10)

        if isMessageSentWell is False:
            await message.answer(f'Не получилось отправить сообщение в чат локации после {attemptsToSend} '
                                 f'попыток')

        #отправление отчета о закрытии в чат админов invoices_chat_id *config
        isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
        while isMessageSentWell != True and attemptsToSend <= maxAttempts:
            message_id = 0
            try:
                '''if isMediaGroup:
                    await bot.send_media_group(chat_id=invoices_chat_id, media=media_group)
                else:
                    await bot.send_message(chat_id=invoices_chat_id, text=media_group)'''

                if isMediaGroup:
                    media_group = media_group[:20]
                    chunks = await split_list_into_chunks(media_group)
                    message_id = 0
                    for i in range(len(chunks)):
                        if i == 0:
                            message_id = await bot.send_media_group(chat_id=invoices_chat_id,
                                                                    media=chunks[i])
                        else:
                            await bot.send_media_group(chat_id=invoices_chat_id,
                                                       media=chunks[i],
                                                       reply_to_message_id=message_id[0].message_id)
                else:
                    await bot.send_message(chat_id=invoices_chat_id, text=media_group)


                isMessageSentWell = True
            except exceptions.TelegramAPIError as e:
                try:
                    await bot.delete_messages(message_id=message_id[0].message_id, chat_id=message.chat.id)
                except:
                    pass
                print(f'SendCloseReport Error {e} to send message in chat {invoices_chat_id}, attempts: {attemptsToSend}')
                attemptsToSend += 1
                await asyncio.sleep(10)

        if isMessageSentWell is False:
            await message.answer(f'Не получилось отправить сообщение в чат менеджмента после {attemptsToSend} '
                                 f'попыток')
        return
    except Exception as e:
        print(f"func_send_closereport error: {e}\n{traceback.format_exc()}")

async def split_list_into_chunks(input_list, chunk_size=10):
    """Разбивает список на подсписки заданного размера (по умолчанию 10)."""
    return [input_list[i:i + chunk_size] for i in range(0, len(input_list), chunk_size)]