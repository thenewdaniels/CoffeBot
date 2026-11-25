import asyncio
import traceback

from aiogram import Router, F, exceptions
from aiogram.types import Message, InputMediaPhoto, InputMedia, ContentType as CT
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime, timedelta

from handlers.functions import update_last_report_time, update_next_report_time
from handlers.googledocsfunctions import add_report
from handlers.keyboards import cancel_kb, daOrNet, start_kb, remove, daOrNetSend_cancel

from utils.states import quizReport

router = Router()
router.message.filter(F.chat.type == "private")

from handlers.middleware import AlbumMiddleware
router.message.middleware(AlbumMiddleware())

list_report = {
    'Сколько должно быть сотрудников на локации?': 0,
    'Сколько фактически сотрудников на локации?': 0,
    'Укажите фактическую выручку': 0,
    'Укажите фактические чеки': 0,
    'Прикрепите фотографию витрины': 0
}
list_names = list(list_report)
list_len = len(list_names)

async def cmd_report(message: Message, state: FSMContext, loc_id):
    try:
        await state.set_state(quizReport.start)
        await state.update_data(
            list_report=list_report.copy(),
            list_names=list_names.copy(),
            list_len=list_len,
            task_photo='0',
            currentEl=0,
            chat_id=loc_id,
            isComment=0,
            commentText=''
        )
        await ask_report(message, state)
    except Exception as e:
        print(f"cmd_report error: {e}\n{traceback.format_exc()}")

async def ask_report(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        rList = data['list_report']
        names = data['list_names']
        currentEl = data['currentEl']
        await message.answer(f'{names[currentEl]}', reply_markup=cancel_kb)
        await state.set_state(quizReport.waitingForAnswer)
    except Exception as e:
        print(f'ask_report error: {e}\n{traceback.format_exc()}')

@router.message(quizReport.waitingForAnswer,
                F.content_type.in_([CT.PHOTO]))
async def cmd_quizReportAlbumHandler(message: Message, state: FSMContext, album: list[Message] = []):
    try:

        data = await state.get_data()
        rList = data['list_report']
        names = data['list_names']
        currentEl = data['currentEl']
        task_photo = data['task_photo']
        isComment = data['isComment']

        if names[currentEl] != 'Прикрепите фотографию витрины':
            return

        comment = data['commentText']
        answer_text = 'Имеем следующие данные:\n'
        answer_text += f'Должно быть сотрудников на локации: {rList[list_names[0]]}\n' \
                       f'Фактически сотрудников на локации: {rList[list_names[1]]}\n'
        if comment:
            answer_text += 'Комментарий: ' + str(comment) + '\n'
        answer_text += f'Фактическая выручка: {rList[list_names[2]]}\n' \
                       f'Фактических чеков: {rList[list_names[3]]}\n' \
                       f'Фотография прикреплена\n'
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
                await state.set_state(quizReport.isRight)
                return
        await state.update_data(media_group=media_group,
                                isAlbum=True)
        await message.answer_media_group(media_group)
        await message.answer('Верно?', reply_markup=daOrNetSend_cancel)
        await state.set_state(quizReport.isRight)
    except Exception as e:
        print(f'cmd_quizReportAlbumHandler error: {e}\n{traceback.format_exc()}')

@router.message(quizReport.waitingForAnswer)
                #F.content_type.in_([CT.PHOTO]))
async def cmd_waitingForAnswer(message: Message, state: FSMContext):
    try:
        if message.text:
            if message.text.lower() == 'отмена':
                await state.clear()
                await message.answer('Вы вышли из меню заполнения промежуточного отчёта.', reply_markup=start_kb)
                return

        data = await state.get_data()
        rList = data['list_report']
        names = data['list_names']
        currentEl = data['currentEl']
        task_photo = data['task_photo']
        isComment = data['isComment']



        '''if names[currentEl] == 'Прикрепите фотографию витрины':
            if message.content_type == 'photo':
                task_photo = message.photo[-1].file_id
                rList[names[currentEl]] = 'Фото прикреплено'
                currentEl += 1
                await state.update_data(task_photo=task_photo, currentEl=currentEl, list_report=rList)
            else:
                await message.answer('Нужно отправить фотографию 📸')
                return
        elif currentEl == 1 and isComment == 0:'''
        if currentEl == 1 and isComment == 0:
            if int(rList[names[0]]) >= int(message.text):
                rList[names[1]] = int(message.text)
                currentEl += 1
                await state.update_data(isComment=1, currentEl=currentEl)
                await ask_report(message, state)
                return
            else:
                rList[names[1]] = int(message.text)
                await state.update_data(isComment=1)
                await state.set_state(quizReport.waitingForComment)
                await message.answer('Почему фактических сотрудников на локации больше?\nОтправьте комментарий в свободной форме.', reply_markup=cancel_kb)
                return
        else:
            rList[names[currentEl]] = message.text
            currentEl += 1
            await state.update_data(currentEl=currentEl, list_report=rList)

        '''if currentEl >= len(rList):
            comment = data['commentText']
            answer_text = 'Имеем следующие данные:\n'
            answer_text += f'Должно быть сотрудников на локации: {rList[list_names[0]]}\n' \
                           f'Фактически сотрудников на локации: {rList[list_names[1]]}\n'
            if comment:
                answer_text += 'Комментарий: ' + str(comment) + '\n'
            answer_text += f'Фактическая выручка: {rList[list_names[2]]}\n' \
                           f'Фактических чеков: {rList[list_names[3]]}\n' \
                           f'Фотография прикреплена\n' \
                           f'Верно?'
            await message.answer(answer_text, reply_markup=daOrNet)
            if task_photo != '0':
                from main import bot
                await bot.send_photo(message.chat.id, task_photo)
            await state.set_state(quizReport.isRight)
        else:
            await ask_report(message, state)'''
        if currentEl < len(rList):
            await ask_report(message, state)
    except Exception as e:
        print(f'cmd_waitingForAnswer error: {e}\n{traceback.format_exc()}')
        await message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()

'''@router.message(QuizReportStates.waitingForAnswer)
async def cmd_waitingForAnswer(message: Message, state: FSMContext):
    try:
        if message.text and message.text.lower() == 'отмена':
            await state.clear()
            await message.answer('Вы вышли из меню заполнения промежуточного отчёта.', reply_markup=start_kb)
            return

        data = await state.get_data()
        rList = data['list_report']
        names = data['list_names']
        currentEl = data['currentEl']
        task_photo = data['task_photo']
        isComment = data['isComment']

        if names[currentEl] == 'Прикрепите фотографию витрины':
            if message.content_type == 'photo':
                task_photo = message.photo[-1].file_id
                rList[names[currentEl]] = 'Фото прикреплено'
                currentEl += 1
                await state.update_data(task_photo=task_photo, currentEl=currentEl, list_report=rList)
            else:
                await message.answer('Нужно отправить фотографию 📸')
                return
        elif currentEl == 1 and isComment == 0:
            if int(rList[names[0]]) >= int(message.text):
                rList[names[1]] = int(message.text)
                currentEl += 1
                await state.update_data(isComment=1, currentEl=currentEl)
                await ask_report(message, state)
                return
            else:
                rList[names[1]] = int(message.text)
                await state.update_data(isComment=1)
                await state.set_state(QuizReportStates.waitingForComment)
                await message.answer('Почему фактических сотрудников на локации больше?\nОтправьте комментарий в свободной форме.', reply_markup=cancel_kb)
                return
        else:
            rList[names[currentEl]] = message.text
            currentEl += 1
            await state.update_data(currentEl=currentEl, list_report=rList)

        if currentEl >= len(rList):
            comment = data['commentText']
            answer_text = 'Имеем следующие данные:\n'
            answer_text += f'Должно быть сотрудников на локации: {rList[list_names[0]]}\n' \
                           f'Фактически сотрудников на локации: {rList[list_names[1]]}\n'
            if comment:
                answer_text += 'Комментарий: ' + str(comment) + '\n'
            answer_text += f'Фактическая выручка: {rList[list_names[2]]}\n' \
                           f'Фактических чеков: {rList[list_names[3]]}\n' \
                           f'Фотография прикреплена\n' \
                           f'Верно?'
            await message.answer(answer_text, reply_markup=daOrNet)
            if task_photo != '0':
                from main import bot
                await bot.send_photo(message.chat.id, task_photo)
            await state.set_state(QuizReportStates.isRight)
        else:
            await ask_report(message, state)
    except Exception as e:
        print(f'cmd_waitingForAnswer error: {e}\n{traceback.format_exc()}')
        await message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()'''

@router.message(quizReport.waitingForComment)
async def cmd_waitingForComment(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'отмена':
            await state.clear()
            await message.answer('Вы вышли из меню заполнения промежуточного отчёта.', reply_markup=start_kb)
            return
        else:
            await message.answer(f'Ваш ответ:\n\n*{message.text}*\n\nВерно?', parse_mode='markdown', reply_markup=daOrNet)
            await state.update_data(commentText=message.text)
            await state.set_state(quizReport.commentIsRight)
    except Exception as e:
        print(f'error during cmd_waitingForComment: {e}\n{traceback.format_exc()}')
        await message.answer('Произошла неизвестная ошибка. Процесс прерван', reply_markup=start_kb)
        await state.clear()

@router.message(quizReport.commentIsRight)
async def cmd_commentIsRight(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'да':
            await state.set_state(quizReport.waitingForAnswer)
            data = await state.get_data()
            await state.update_data(currentEl=data['currentEl'] + 1)
            await ask_report(message, state)
        elif message.text.lower() == 'нет':
            await state.set_state(quizReport.waitingForComment)
            await message.answer('Почему фактических сотрудников на локации больше?\nОтправьте комментарий в свободной форме.', reply_markup=cancel_kb)
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet)
    except Exception as e:
        print(f'error during cmd_commentIsRight: {e}\n{traceback.format_exc()}')

@router.message(quizReport.isRight)
async def cmd_isRightReport(message: Message, state: FSMContext):
    try:
        if not message.text:
            return
        if message.text.lower() == 'да, отправить':
            data = await state.get_data()
            rList = data['list_report']
            task_photo = data['task_photo']
            chat_id = data['chat_id']
            chat_title = data['chat_title']
            commentText = data['commentText']
            await state.set_state(quizReport.awaiting)
            message_id = await message.answer('Внесение изменений в таблицу... ⏰', reply_markup=remove)
            from main import bot
            today = datetime.now()
            week_day = today.weekday() + 1
            current_hour = datetime.now().hour
            hour = current_hour
            report_hour = current_hour
            need_to_add_day = False
            next_time_report_hour = 0
            if 7 <= current_hour < 12:
                hour = 7
                report_hour = 7
                next_time_report_hour = 12
            elif 12 <= current_hour < 16:
                hour = 12
                report_hour = 12
                next_time_report_hour = 16
            elif 16 <= current_hour < 19:
                hour = 13
                report_hour = 16
                next_time_report_hour = 19
            elif 19 <= current_hour < 22:
                hour = 14
                report_hour = 19
                next_time_report_hour = 22
            elif 22 <= current_hour or current_hour < 7:
                hour = 15
                report_hour = 22
                next_time_report_hour = 7
                need_to_add_day = True
                if current_hour < 7:
                    week_day -= 1
                    need_to_add_day = False





            result = await add_report(chat_title, rList[list_names[2]], rList[list_names[3]], week_day, hour)
            await state.set_state(quizReport.isRight)
            if result == 429:
                await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
                await message.answer("Произошла ошибка: Отчёт записан в таблицу некорректно. Таблица заполняется слишком часто. Попробуйте ещё раз.", reply_markup=start_kb)
                await state.clear()
                return
            elif result == 'unknown def error':
                await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
                await message.answer("Произошла неизвестная ошибка. Отчёт записан в таблицу некорректно. Попробуйте отправить отчёт ещё раз.", reply_markup=start_kb)
                await state.clear()
                return
            elif result == 'unknown API error':
                await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
                await message.answer("Произошла неизвестная API ошибка. Отчёт записан в таблицу некорректно. Возможно данные в таблице некорректны. Уведомите администратора или попробуйте отправить отчёт ещё раз.", reply_markup=start_kb)
                await state.clear()
                return
            elif result == 'validate error':
                await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
                await message.answer("Произошла ошибка при проверке данных. Перепроверьте указанные вами входные данные", reply_markup=start_kb)
                await state.clear()
                return
            elif result == 'unknown error':
                await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
                await message.answer("Произошла неизвестная ошибка при заполнении таблицы. Отчёт не записан в таблицу или записан некорректно. Попробуйте ещё раз", reply_markup=start_kb)
                await state.clear()
                return
            await update_last_report_time(chat_id)


            answer_text = f'{chat_title}:\n' \
                          f'Отчёт: {report_hour}:00\n' \
                          f'Сотрудники: {rList[list_names[1]]}/{rList[list_names[0]]}\n'
            if commentText:
                answer_text += f'Комментарий: {commentText}\n'
            answer_text += f'План: {result["goal_value"]}\n' \
                           f'Факт: {rList[list_names[2]]}\n' \
                           f'Выполнение плана: {result["goal_progress"]}%\n' \
                           f'Чеков: {rList[list_names[3]]}\n' \
                           f'Atv(средний чек): {result["atv_value"]}\n' \
                           f'D2d: {result["d2d_value"]}%\n' \
                           f'W2w: {result["w2w_value"]}%\n'


            # ---------------------------- отправление по беседам
            isAlbum = data['isAlbum']
            media_group = data['media_group']
            from main import bot
            if isAlbum:
                media_group[0].caption = answer_text
                isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_media_group(chat_id=-1002248031932, media=media_group)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError as e:
                        print(f'Error {e} to send message in chat {-1002248031932}, attempts: {attemptsToSend}')
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(
                    f'{-1002248031932} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(
                        f'Не получилось отправить сообщение в чат менеджмента для отчётов после {attemptsToSend} '
                        f'попыток')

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
                    f'{chat_title} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(f'Не получилось отправить сообщение в чат локации после {attemptsToSend} '
                                         f'попыток')
            else:

                isMessageSentWell, attemptsToSend, maxAttempts = False, 1, 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_photo(-1002248031932, photo=media_group,
                                             caption=answer_text)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError as e:
                        print(f'Error {e} to send message in chat {-1002248031932}, attempts: {attemptsToSend}')
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(
                    f'{-1002248031932} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(
                        f'Не получилось отправить сообщение в чат менеджмента для отчётов после {attemptsToSend} '
                        f'попыток')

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
                    f'{chat_title} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}\n')

                if isMessageSentWell is False:
                    await message.answer(f'Не получилось отправить сообщение в чат локации после {attemptsToSend} '
                                         f'попыток')

            await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)

            await message.answer(f'Отчёт отправлен в беседу *{chat_title}*', reply_markup=start_kb, parse_mode='Markdown')
            # ---------------- отправление по беседам окончено


            '''await bot.send_message(chat_id, answer_text) # отправление текста в беседу локации
            if task_photo != '0':
                await bot.send_photo(chat.id, task_photo) # отправление фотографии в беседу локации
            if True:
                #await bot.send_message(-1002248031932, answer_text) # отправление текста в беседу менеджемента
                #await bot.send_photo(-1002248031932, task_photo) # отправление фотографии в беседу менеджмента
                isMessageSentWell = False
                attemptsToSend = 1
                maxAttempts = 4
                while isMessageSentWell != True and attemptsToSend <= maxAttempts:
                    try:
                        await bot.send_photo(-1002248031932, photo=task_photo, caption=answer_text)
                        isMessageSentWell = True
                    except exceptions.TelegramAPIError:
                        attemptsToSend += 1
                        await asyncio.sleep(10)
                print(f'{titleChat} attempts to send a message to group: {attemptsToSend}, isMessageSentWell = {isMessageSentWell}')
            await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)
            await message.answer(f'Отчёт отправлен в беседу *{chat.title}*', reply_markup=start_kb, parse_mode='Markdown')'''

            current_datetime = datetime.now()
            modified_datetime = current_datetime.replace(hour=next_time_report_hour, minute=0, second=0, microsecond=0)
            if need_to_add_day:
                one_day = timedelta(days=1)
                modified_datetime = modified_datetime + one_day
            next_report_time = modified_datetime.strftime("%d.%m.%y %H:%M")
            await update_next_report_time(chat_id, next_report_time)

            await state.clear()
        elif message.text.lower() == 'нет, изменить':
            await state.set_state(quizReport.start)
            await state.update_data(
                list_report=list_report.copy(),
                list_names=list_names.copy(),
                list_len=list_len,
                task_photo='0',
                currentEl=0,
                isComment=0,
                commentText=''
            )
            await ask_report(message, state)
        elif message.text.lower() == 'отмена':
            await state.clear()
            await message.answer('Вы вышли из меню заполнения промежуточного отчёта.', reply_markup=start_kb)
            return
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNetSend_cancel)
    except Exception as e:
        tb_str = traceback.format_exc()
        print(f'error during cmd_isRightReport: {e}\n{tb_str}')
        await message.answer(f'Произошла неизвестная ошибка. Процесс прерван\n{e}', reply_markup=start_kb)
        await state.clear()
