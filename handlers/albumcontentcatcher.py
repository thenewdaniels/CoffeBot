'''import traceback
from datetime import datetime

from aiofiles.os import replace
from aiogram import Router, F, types, exceptions
from aiogram.types import Message, InputMediaPhoto, InputMedia, ContentType as CT
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

import asyncio

from handlers.middleware import AlbumMiddleware

from handlers.functions import getIngrList, get_exist_ingr_list, getProviderList, outputProviderPage, editProviderPage, \
    getProviderHameByHash
from handlers.googledocsfunctions import addIngredients
from utils.states import quizIngr, quizProvider

from handlers.keyboards import yesOrNo, daOrNet, start_kb, remove, cancel_kb, daOrNet_cancel, go_back_kb, \
    daOrNetSend_cancel

from config import invoices_chat_id

router = Router()
router.message.filter(
    F.chat.type == "private"
)

@router.message(F.content_type.in_([CT.PHOTO]))
async def universal_album_catcher(message: Message, state: FSMContext, album: list[Message] = []):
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
        print(f'error during handle_photo_provider: {e}\n{traceback.format_exc()}')'''