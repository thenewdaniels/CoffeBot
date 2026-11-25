import traceback
from datetime import datetime

import asyncio
from aiogram import Router, F, types
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import invoices_chat_id
from handlers.functions import getIngrList, get_exist_ingr_list, organizeCloseReportAnswer, generateHashCode, \
    createMediaGroupFromList, getLocList, isUserInGroup, isGroupInDb, getLocationNameById, dellLocationByGroupId
from handlers.googledocsfunctions import addIngredients
from utils.states import quizCloseReport, locationDell

from handlers.keyboards import yesOrNo, daOrNet, start_kb, remove, cancel_kb, daOrNet_cancel, createCheckPhotoButton

router = Router()
router.message.filter(
    F.chat.type == "private"
)
# ---------------- router handler -----------------

@router.message(locationDell.start)
async def cmd_locationDell_start_any_text(message: Message, state: FSMContext):
    try:
        if message.text.lower() == 'отмена':
            await state.clear()
            await message.answer('Вы вышли из меню удаления локаций.', reply_markup=start_kb)
            return
        else:
            await message.answer('Выберите локацию для удаления из списка:',reply_markup=cancel_kb)
    except Exception as e:
        print(f'error during cmd_locationDell_start_any_text: {e}\n{traceback.format_exc()}')
        await state.clear()
        await message.answer('Возникла ошибка при удалении локации', reply_markup=start_kb)

async def cmd_locationsdell_start(message: Message, state: FSMContext):
    try:
        if True:
            await state.update_data(
                currentPage=0,
                pageLim=7,
            )
            await state.set_state(locationDell.start)
            await outputCurrentPageDell(message, state)
    except Exception as e:
        print(f'error during cmd_locationsdell_start: {e}\n{traceback.format_exc()}')


@router.callback_query(F.data == 'dellmenu_right')
async def process_loc_right_buttondell(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() == 'locationDell:start':  # проверка
            data = await state.get_data()
            currentPage = data['currentPage']  # + 1
            pageLim = data['pageLim']
            lenList = data['listLen']

            pageCount = (lenList + pageLim - 1) // pageLim
            if currentPage < pageCount - 1:
                currentPage += 1
            else:
                currentPage = 0

            await state.update_data(currentPage=currentPage)
            await editCurrentPageDell(callback.message, state)
    except Exception as e:
        await state.update_data(
            currentPage=0,
            pageLim=7,
        )
        await outputCurrentPageDell(callback.message, state)
        print(f'process_loc_right_buttondell error {e}\n{traceback.format_exc()}')


@router.callback_query(F.data == 'dellmenu_left')
async def process_loc_left_buttondell(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer(
            show_alert=False
        )
        if await state.get_state() == 'locationDell:start':  # проверка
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

            # if True:
            # from main import bot
            # await bot.delete_message(callback.message.chat.id, data['lastM_text'])
            # await outputCurrentPage(callback.message, state)
            await editCurrentPageDell(callback.message, state)
    except Exception as e:
        await state.update_data(
            currentPage=0,
            pageLim=7,
        )
        await outputCurrentPageDell(callback.message, state)
        print(f'process_loc_left_buttondell error {e}\n{traceback.format_exc()}')


@router.callback_query(F.data == 'dellmenu_empty')
async def btn_menu_emptydell(callback: types.CallbackQuery):
    try:
        await callback.answer(
            show_alert=False
        )
    except Exception as e:
        print(f"Error during btn_menu_emptydell: {e}\n{traceback.format_exc()}")


@router.callback_query(F.data.startswith("dellmenu_location_"))
async def btn_existed_locationdell(callback: types.CallbackQuery, state: FSMContext):
    try:
        if await state.get_state() == 'locationDell:start':
            button = callback.data.split('_')[2]
            user_id = callback.from_user.id
            location_name = await getLocationNameById(button)
            await state.set_state(locationDell.isRightToDell)
            await state.update_data(location_id=button, location_name=location_name, callback=callback)
            await callback.message.answer(f'Вы уверены, что хотите удалить локацию *{location_name}*?',
                                          parse_mode='MARKDOWN', reply_markup=daOrNet_cancel)
    except Exception as e:
        await state.update_data(
            currentPage=0,
            pageLim=7,
        )
        await outputCurrentPageDell(callback.message, state)
        print(f'error during btn_existed_locationdell: {e}\n{traceback.format_exc()}')

@router.message(locationDell.isRightToDell)
async def cmd_locationDell_isRightToDell(message: Message, state: FSMContext):
    try:
        if not message.text:
            data = await state.get_data()
            location_name = data['location_name']
            await message.answer(f'Вы уверены, что хотите удалить локацию *{location_name}*?',
                                          parse_mode='MARKDOWN', reply_markup=daOrNet_cancel)
            return
        else:
            if message.text.lower() == 'отмена':
                await state.clear()
                await message.answer('Вы вышли из меню удаления локаций.', reply_markup=start_kb)
                return
            elif message.text.lower() == 'нет':
                await message.answer('Выберите локацию для удаления из списка:', reply_markup=cancel_kb)
                await cmd_locationsdell_start(message, state)
                return
            elif message.text.lower() == 'да':
                data = await state.get_data()
                location_name = data['location_name']
                location_id = data['location_id']
                await dellLocationByGroupId(location_id)
                callback_ = data['callback']
                answer_text = f'Локация {location_name} успешно удалена из базы.'
                try:
                    await callback_.answer(
                        show_alert=True,
                        text=answer_text
                    )
                except:
                    await message.answer(answer_text)
                await state.clear()
                await message.answer('Выберите локацию для удаления из списка:', reply_markup=cancel_kb)
                await cmd_locationsdell_start(message, state)
                return
            else:
                data = await state.get_data()
                location_name = data['location_name']
                await message.answer(f'Вы уверены, что хотите удалить локацию *{location_name}*?',
                                     parse_mode='MARKDOWN', reply_markup=daOrNet_cancel)
                return

    except Exception as e:
        print(f'error during cmd_locationDell_isRightToDell: {e}\n{traceback.format_exc()}')



async def outputCurrentPageDell(message, state):
    try:
        locList = await getLocList()
        if not locList:
            await message.answer('Не найдено локаций в базе. Попросите администратора добавить локацию в базу.',
                                 reply_markup=start_kb)
            await state.clear()
            return 0
        data = await state.get_data()
        pageLim = data['pageLim']
        if len(locList) <= pageLim:
            kb = await kbLocNoLimDell(locList)
            lastM_text = await message.answer('Список локаций:', reply_markup=kb)
        else:
            currentPage = data['currentPage']
            kb = await kbLocLimDell(locList, currentPage, pageLim)
            lastM_text = await message.answer('Список локаций:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                lastM_text=lastM_text.message_id)

    except Exception as e:
        print(f'error during outputCurrentPageDell func: {e}\n{traceback.format_exc()}')


async def editCurrentPageDell(message, state):
    try:
        locList = await getLocList()
        if not locList:
            await state.clear()
            await message.answer('Не найдено локаций в базе. Попросите администратора добавить локацию в базу.',
                                 reply_markup=start_kb)
            return 0
        data = await state.get_data()
        pageLim = data['pageLim']
        if len(locList) <= pageLim:
            kb = await kbLocNoLimDell(locList)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_text'],
                                            text='Список локаций:', reply_markup=kb)
        else:
            currentPage = data['currentPage']
            kb = await kbLocLimDell(locList, currentPage, pageLim)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_text'],
                                            text='Список локаций:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                # lastM_text=lastM_text.message_id
                                )

    except Exception as e:
        print(f'error during editCurrentPageDell func: {e}\n{traceback.format_exc()}')


async def kbLocNoLimDell(locList):
    try:
        inlLocList = InlineKeyboardBuilder()
        for el in range(len(locList)):
            inlLocList.row(
                types.InlineKeyboardButton(
                    text="❌ " + locList[el][1],
                    callback_data="dellmenu_location_" + str(locList[el][0])
                )
            )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbLocNoLimDell(): {e}\n{traceback.format_exc()}')


async def kbLocLimDell(locList, currentPage, pageLim):
    try:
        inlFlipList = InlineKeyboardBuilder()
        totalPages = (len(locList) + pageLim - 1) // pageLim  # len(locList) / pageLim
        try:
            for el in range(pageLim * currentPage, pageLim * (currentPage + 1)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="❌ " + locList[el][1],
                        callback_data="dellmenu_location_" + str(locList[el][0])
                    )
                )
        except IndexError:
            for el in range(pageLim * totalPages - len(locList)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="-------",
                        callback_data='dellmenu_empty'
                    )
                )
        inlFlipList.row(
            types.InlineKeyboardButton(text="<<<", callback_data="dellmenu_left"),
            types.InlineKeyboardButton(text=f"{currentPage + 1} / {totalPages}", callback_data="dellmenu_page"),
            types.InlineKeyboardButton(text=">>>", callback_data="dellmenu_right"),
        )
        return inlFlipList.as_markup()

    except Exception as e:
        print(f'error during kbLocLimDell(): {e}\n{traceback.format_exc()}')

