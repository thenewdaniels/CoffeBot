import traceback

from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.types import ChatMemberUpdated

from handlers.functions import isGroupInDb


router = Router()
router.message.filter(
    F.chat.type == "group"
)

chats_variants = {
    "group": "группу",
    "supergroup": "супергруппу"
}

@router.my_chat_member()
async def handle_chat_member_update(event: ChatMemberUpdated):
    from main import bot
    if event.new_chat_member.user.id == bot.id:
        if event.new_chat_member.status in ['member', 'administrator']:
            await bot_added_as_member(event)
        elif event.new_chat_member.status in ['left', 'banned']:
            await bot_removed_from_group(event)

async def bot_added_as_member(event: ChatMemberUpdated):
    from main import bot
    chat_info = await bot.get_chat(event.chat.id)
    if chat_info.permissions.can_send_messages:
        await event.answer(
            text=f"Привет! Спасибо, что добавили меня в "
                 f'{chats_variants[event.chat.type]} "{event.chat.title}".'
                 f" ID чата: `{event.chat.id}`\n", parse_mode='Markdown'
        )
    else:
        print("No permission to send message in group")


async def bot_removed_from_group(event: ChatMemberUpdated):
    print(f"Бот был удален из {chats_variants.get(event.chat.type, 'группы')} \"{event.chat.title}\" (ID: {event.chat.id}).")


@router.callback_query(F.data.startswith('connect_'))
async def process_task_dell_inline(callback: types.CallbackQuery, state: FSMContext):
    try:
        chat_id = callback.data.split('_')[1]
        print(chat_id)
        if not await isGroupInDb(chat_id):
            await callback.answer(
                show_alert=True,
                text='Локация не найдена в базе. Попросите администратора добавить её.'
            )
        else:
            if True:
                await callback.answer(
                    show_alert=True,
                    text='Подключение к локации прошло успешно.'
                )
        print(f'Chat id = {callback.message.chat.id}'
              f'user id = {callback.from_user.id}')
    except Exception as e:
        print(f'process_task_dell_inline error: {e}\n{traceback.format_exc()}')
