import traceback
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from handlers.functions import getIngrList, get_exist_ingr_list
from handlers.googledocsfunctions import addIngredients
from utils.states import quizIngr

from handlers.keyboards import yesOrNo, daOrNet, start_kb, remove, cancel_kb, daOrNet_cancel

router = Router()
router.message.filter(
    F.chat.type == "private"
)
# ---------------- router handler -----------------

list_ingredient = {'Стаканы': 0, 'Лёд': 0, 'Джусболы': 0}
list_names = list(list_ingredient)


async def cmd_ingredients(message: Message, state: FSMContext, location):
    try:
        await state.set_state(quizIngr.start)
        ingrList = await getIngrList()
        if ingrList == 'None':
            await message.answer('В списке отсутствуют ингредиенты. '
                                 'Попросите администратора добавить новые ингредиенты в список',
                                 reply_markup=start_kb)
            await state.clear()
            return
        IList = ingrList.split("#@#")
        IDict = {key: None for key in IList}
        EList = await get_exist_ingr_list()
        await state.update_data(list_ingredient=IDict.copy(),
                                list_names=IList.copy(),
                                listLen=len(IList),
                                currentEl=0,
                                location=location,
                                existing_ingredients=EList.copy())
        await ask_quiz(message, state)
    except Exception as e:
        print(f"cmd_ingredients error: {e}\n{traceback.format_exc()}")


async def ask_quiz(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        iList = data['list_ingredient']
        names = data['list_names']
        currentEl = data['currentEl']
        existing_ingredients = data['existing_ingredients']

        if names[currentEl] in existing_ingredients:
            await message.answer(f'Предусмотрена ли позиция "*{names[currentEl]}*" на вашей локации?',
                                 parse_mode='Markdown', reply_markup=daOrNet_cancel)
            await state.set_state(quizIngr.waitingExist)
        else:
            await message.answer(f'Имеется ли позиция "*{names[currentEl]}*"?',
                                 parse_mode='Markdown', reply_markup=yesOrNo)
            await state.set_state(quizIngr.waitingForAnswer)
    except Exception as e:
        print(f'ask_quiz error: {e}\n{traceback.format_exc()}')

@router.message(quizIngr.waitingExist)
async def cmd_waitingExist(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        iList = data['list_ingredient']
        names = data['list_names']
        currentEl = data['currentEl']

        if message.text.lower() == 'да':
            await message.answer(f'Имеется ли позиция "*{names[currentEl]}*"?',
                                 parse_mode='Markdown', reply_markup=yesOrNo)
            await state.set_state(quizIngr.waitingForAnswer)
        elif message.text.lower() == 'нет':
            iList[names[currentEl]] = None
            await update_and_continue(message, state)
        elif message.text.lower() == 'отмена':
            await message.answer('Действие отменено', reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet_cancel)
    except Exception as e:
        print(f'Error during cmd_waitingExist: {e}\n{traceback.format_exc()}')

@router.message(quizIngr.waitingForAnswer)
async def cmd_waitingForAnswer(message: Message, state: FSMContext):
    try:
        if message.text != '✅ㅤ' and message.text != '❌ㅤ' and message.text.lower() != 'отмена':
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=yesOrNo)
        elif message.text.lower() == 'отмена':
            await message.answer('Действие отменено', reply_markup=start_kb)
            await state.clear()
        else:
            data = await state.get_data()
            iList = data['list_ingredient']
            names = data['list_names']
            currentEl = data['currentEl']
            if currentEl >= len(iList):
                answer_text = 'Имеем следующие данные:\n'
                for el in list(iList):
                    result = "✅" if iList[names[el]] == 1 else "❌"
                    answer_text += f'{names[el]}: {result}\n'
                answer_text += 'Верно?'
                await message.answer(answer_text, reply_markup=yesOrNo)
                await state.set_state(quizIngr.isRight)
            else:
                if message.text == '✅ㅤ':
                    iList[names[currentEl]] = 1
                else:
                    iList[names[currentEl]] = 0
                currentEl += 1
                await state.update_data(currentEl=currentEl)
                if currentEl < len(names):
                    EList = await get_exist_ingr_list()
                    if EList != None:
                        if names[currentEl] in EList:
                            await message.answer(f'Предусмотрена ли позиция "*{names[currentEl]}*" на вашей локации?'
                                                 , parse_mode='Markdown', reply_markup=daOrNet)
                            await state.set_state(quizIngr.waitingExist)
                        else:
                            await message.answer(f'Имеется ли позиция "*{names[currentEl]}*"?', parse_mode='Markdown',
                                                 reply_markup=yesOrNo)
                            await state.set_state(quizIngr.waitingForAnswer)
                else:
                    answer_text = 'Имеем следующие данные:\n'
                    need_to_comment = 0
                    for el in range(len(iList)):
                        #result = "✅" if iList[names[el]] == 1 else "❌"
                        result = "✅" if iList[names[el]] == 1 else "❌" if iList[names[el]] == 0 else "null"
                        if iList[names[el]] == 0:
                            need_to_comment = 1
                        answer_text += f'{names[el]}: {result}\n'
                    await state.update_data(answer_text=answer_text)
                    if need_to_comment == 1:
                        await cmd_addComment(message, state)
                    else:
                        answer_text += 'Верно?'
                        await message.answer(answer_text, reply_markup=daOrNet)
                        await state.set_state(quizIngr.isRight)
    except Exception as e:
        print(f'cmd_waitingForAnswer error: {e}\n{traceback.format_exc()}')

async def update_and_continue(message: Message, state: FSMContext):
    try:
        data = await state.get_data()
        currentEl = data['currentEl'] + 1
        listLen = data['listLen']

        if currentEl < listLen:
            await state.update_data(currentEl=currentEl)
            await ask_quiz(message, state)
        else:
            iList = data['list_ingredient']
            names = data['list_names']
            answer_text = 'Имеем следующие данные:\n'
            need_to_comment = 0
            for el in range(len(iList)):
                #result = "✅" if iList[names[el]] == 1 else "❌"
                result = "✅" if iList[names[el]] == 1 else "❌" if iList[names[el]] == 0 else "null"
                if iList[names[el]] == 0:
                    need_to_comment = 1
                answer_text += f'{names[el]}: {result}\n'
            await state.update_data(answer_text=answer_text)
            if need_to_comment == 1:
                await cmd_addComment(message, state)
            else:
                answer_text += 'Верно?'
                await message.answer(answer_text, reply_markup=daOrNet)
                await state.set_state(quizIngr.isRight)
    except Exception as e:
        print(f'update_and_continue error: {e}\n{traceback.format_exc()}')


async def cmd_addComment(message, state):
    try:
        await state.set_state(quizIngr.waitingForComment)
        await message.answer('Оставьте комментарий по отсутствующим позициям.', reply_markup=cancel_kb)
    except Exception as e:
        print(f'error during cmd_addComment: {e}\n{traceback.format_exc()}')


@router.message(quizIngr.waitingForComment)
async def cmd_waitingForComment(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'отмена':
            await message.answer('Заполнение наличия ингредиентов отменено', reply_markup=start_kb)
            await state.clear()
        else:
            await message.answer(f'Ваш комментарий по отсутствующим позициям:\n'
                                 f'*{message.text}*\n'
                                 f'Верно?', reply_markup=daOrNet_cancel, parse_mode='Markdown')
            await state.update_data(comment=message.text)
            await state.set_state(quizIngr.isRightComment)
    except Exception as e:
        print(f'error during cmd_waitingForComment: {e}\n{traceback.format_exc()}')


@router.message(quizIngr.isRightComment)
async def cmd_isRightComment(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'отмена':
            await message.answer('Заполнение наличия ингредиентов отменено', reply_markup=start_kb)
            await state.clear()
        elif message.text.lower() == 'нет':
            await state.set_state(quizIngr.waitingForComment)
            await message.answer('Оставьте новый комментарий по отсутствующим позициям.', reply_markup=cancel_kb)
        elif message.text.lower() == 'да':
            data = await state.get_data()
            answer_text = data['answer_text'] + f'Комментарий: {data["comment"]}\nВерно?'
            await message.answer(answer_text, reply_markup=daOrNet)
            await state.update_data(answer_text=answer_text)
            await state.set_state(quizIngr.isRight)
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet_cancel)
    except Exception as e:
        print(f'error during cmd_isRightComment: {e}\n{traceback.format_exc()}')


@router.message(quizIngr.isRight)
async def cmd_isRight(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'да':
            await state.set_state(quizIngr.waiting)
            message_id = await message.answer('Вносим данные в таблицу...⏰', reply_markup=remove)
            data = await state.get_data()
            location = data['location']
            ingrDict = data['list_ingredient']
            answer_text = data['answer_text']
            group_id = data['chat_id']
            try:
                comment = data["comment"]
                ingrDict['Комментарий'] = comment
            except:
                pass

            result = await addIngredients(location, ingrDict)
            if result == 'unknown error':
                answer = 'Произошла неизвестная ошибка. Таблица заполнена некорректно'
            else:
                answer = f'Отчёт отправлен в беседу *{location}*'
            from main import bot
            await bot.delete_message(chat_id=message.from_user.id, message_id=message_id.message_id)

            current_hour = datetime.now().hour

            if 8 <= current_hour < 10:
                hour = 8
            elif 10 <= current_hour < 12:
                hour = 10
            elif 12 <= current_hour < 14:
                hour = 12
            elif 14 <= current_hour < 16:
                hour = 14
            elif 16 <= current_hour < 18:
                hour = 16
            elif 18 <= current_hour < 20:
                hour = 18
            else:
                hour = 20

            lines = answer_text.split('\n')
            lines[0] = f'Наличие ингредиентов за *{hour}:00*:'
            lines = lines[:-1]
            answer_text = '\n'.join(lines)

            await bot.send_message(chat_id=group_id, text=answer_text, parse_mode='Markdown')
            await message.answer(answer, parse_mode='Markdown', reply_markup=start_kb)
            await state.clear()
        elif message.text.lower() == 'нет':
            await state.set_state(quizIngr.start)
            ingrList = await getIngrList()
            if ingrList == 'None':
                await message.answer('В списке отсутствуют ингредиенты. '
                                     'Попросите администратора добавить новые ингредиенты в список',
                                     reply_markup=start_kb)
                await state.clear()
                return
            IList = ingrList.split("#@#")
            IDict = {key: '0' for key in IList}
            await state.update_data(list_ingredient=IDict.copy(),
                                    list_names=IList.copy(),
                                    listLen=len(IList),
                                    currentEl=0)
            await ask_quiz(message, state)
            await state.set_state(quizIngr.waitingForAnswer)
        else:
            await message.answer('Используйте кнопки из меню для взаимодействия 👇', reply_markup=daOrNet)
    except Exception as e:
        print(f'error during cmd_isRight: {e}')
        print(traceback.format_exc())