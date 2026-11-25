import traceback

from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from handlers.functions import check_bot_in_chat, add_location_to_db, dell_location_from_db, isAdmin

router = Router()
# ---------------- router handler -----------------


@router.message(Command('get_chat_id'))
async def cmd_getchatid(message: Message):
    chat_id = message.chat.id
    await message.answer(f'Уникальный идентификатор этого чата: `{chat_id}`',parse_mode='Markdown')

@router.message(F.text.startswith('/add'))
async def cmd_add_new_location(message: Message, state: FSMContext):
    try:
        if await isAdmin(message.from_user.id) and await state.get_state() is None:
            try:
                prompt = message.text.split(' ')[1]
            except:
                await message.answer('Произошла ошибка при добавлении локации. Возможно вы забыли указать параметр.')
                return
            finally:
                prompt = message.text.split(' ')[1]
            try:
                result = await check_bot_in_chat(prompt)
            except: result = False
            if not result:
                await message.answer('Чтобы добавить эту локацию, сначала добавьте меня в эту беседу.')
                return
            if result[1] is None:
                await message.answer('Произошла ошибка при добавлении локации. Проверьте правильность вписанного параметра.')
                return
            if result:
                if await add_location_to_db(result[0], result[1]):
                    await message.answer('Новая локация успешно добавлена в базу')
            else:
                await message.answer('Чтобы добавить эту локацию, сначала добавьте меня в эту беседу.')
    except Exception as e:
        print(f'Error during cmd_add_new_location: {e}\n{traceback.format_exc()}')

@router.message(F.text.startswith('/dell'))
async def cmd_dell_old_location(message: Message, state: FSMContext):
    try:
        if await isAdmin(message.from_user.id) and await state.get_state() is None:
            try:
                prompt = message.text.split(' ')[1]
            except:
                await message.answer('Произошла ошибка при удалении локации. Возможно вы забыли указать параметр.')
                return
            finally:
                prompt = message.text.split(' ')[1]
            result = prompt
            if result:
                if await dell_location_from_db(prompt):
                    await message.answer('Локация успешно удалена из базы')
    except Exception as e:
        print(f'Error during cmd_dell_old_location: {e}\n{traceback.format_exc()}')

