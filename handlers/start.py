from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from handlers.keyboards import start_kb

router = Router()
router.message.filter(
    F.chat.type == "private"
)


# ---------------- router handler -----------------

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        await message.answer('Используйте кнопку в клавиатуре для начала работы 👇', reply_markup=start_kb)
    elif current_state is not None:
        await state.clear()
        await message.answer('Предыдущее состояние было сброшено.')
        await message.answer('Используйте кнопку в клавиатуре для начала работы 👇', reply_markup=start_kb)







