import traceback

from aiogram import Router, F, types
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from handlers.functions import isAdmin, getAdminList, addAdmin, dellAdmin, getIngrList, addNewIngr, dellOldIngr, \
    toggle_button_status, get_exist_ingr, add_exist_ingr, get_exist_ingr_list, dell_exist_ingr, getProviderList, \
    addProvider, dellProvider
from handlers.googledocsfunctions import addIngredientsHeader
from handlers.keyboards import inlAdminMenuKeyboard, cancel_kb, start_kb, ingr_menu_kb, daOrNet_cancel, remove, \
    inlProvideMenuKeyboard
from handlers.notificationsmenu import output_notif_message
from utils.states import adminMenu, providerMenu

router = Router()
router.message.filter(
    F.chat.type == "private"
)

# ==================== handlers ==========================

@router.callback_query(F.data == 'provider_settings')
async def data_provider_settings(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            await callback.answer(
                show_alert=False
            )
            answer_text = await getProviderList(True)
            kb = inlProvideMenuKeyboard
            await callback.message.answer(answer_text, reply_markup=kb)
    except Exception as e:
        print(f"Error during data_provider_settings: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data == 'provider_add')
async def data_provider_add(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            await callback.answer(
                show_alert=False
            )
            await state.set_state(providerMenu.waitingToAdd)
            await callback.message.answer(f'Последовательно отправляйте наименования поставщиков в чат. '
                                          f'Каждое сообщение добавит нового поставщика в базу. '
                                          f'Чтобы прервать добавление, используйте кнопку "Отмена" снизу 👇',
                                          reply_markup=cancel_kb)
    except Exception as e:
        print(f"Error during data_provider_add: {e}\n{traceback.format_exc()}")

@router.message(providerMenu.waitingToAdd)
async def provider_waitingToAdd(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await message.answer('Добавление поставщика отменено.', reply_markup=start_kb)
            await state.clear()
            return
        text = message.text
        await addProvider(text)
        await message.answer(f'Поставщик "{text}" успешно добавлен в базу. '
                                  f'Продолжайте отправлять наименования поставщиков в чат или,'
                                  f'чтобы прервать добавление, используйте кнопку "Отмена" снизу 👇',
                                  reply_markup=cancel_kb)

    except Exception as e:
        print(f"Error during provider_waitingToAdd: {e}\n{traceback.format_exc()}")

@router.callback_query(F.data == 'provider_delete')
async def data_provider_add(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        if await isAdmin(user_id) and await state.get_state() is None:
            await callback.answer(
                show_alert=False
            )
            await state.set_state(providerMenu.waitingToDell)
            answer_text = await getProviderList(True)
            await callback.message.answer(f'Последовательно отправляйте id поставщиков, которых хотите удалить '
                                          f'из базы. Например, чтобы удалить 1-го поставщика из списка, отправьте в '
                                          f'чат "1" без кавычек. Чтобы прервать добавление, используйте кнопку '
                                          f'"Отмена" снизу 👇\n\n'
                                          f'{answer_text}',
                                          reply_markup=cancel_kb)
    except Exception as e:
        print(f"Error during data_provider_add: {e}\n{traceback.format_exc()}")

@router.message(providerMenu.waitingToDell)
async def provider_waitingToDell(message: Message, state: FSMContext):
    try:
        if message.text == 'Отмена':
            await message.answer('Удаление поставщика отменено.', reply_markup=start_kb)
            await state.clear()
            return
        text = message.text
        if not text.isdigit():
            answer_text = await getProviderList(True)
            await message.answer(f'Отправленный вами текст не похож на id или число.\n'
                                 f'Последовательно отправляйте id поставщиков, которых хотите удалить '
                                          f'из базы. Например, чтобы удалить 1-го поставщика из списка, отправьте в '
                                          f'чат "1" без кавычек. Чтобы прервать добавление, используйте кнопку '
                                          f'"Отмена" снизу 👇\n\n'
                                          f'{answer_text}',
                                          reply_markup=cancel_kb)
        else:
            if await dellProvider(int(text)):
                answer_text = await getProviderList(True)
                await message.answer(f'Поставщик {text} успешно удалён из базы\n'
                                     f'Последовательно отправляйте id поставщиков, которых хотите удалить '
                                              f'из базы. Например, чтобы удалить 1-го поставщика из списка, отправьте в '
                                              f'чат "1" без кавычек. Чтобы прервать добавление, используйте кнопку '
                                              f'"Отмена" снизу 👇\n\n'
                                              f'{answer_text}',
                                              reply_markup=cancel_kb)
            else:
                answer_text = await getProviderList(True)
                await message.answer(f'Поставщик {text} не найден в базе\n'
                                     f'Последовательно отправляйте id поставщиков, которых хотите удалить '
                                              f'из базы. Например, чтобы удалить 1-го поставщика из списка, отправьте в '
                                              f'чат "1" без кавычек. Чтобы прервать добавление, используйте кнопку '
                                              f'"Отмена" снизу 👇\n\n'
                                              f'{answer_text}',
                                              reply_markup=cancel_kb)


    except Exception as e:
        print(f"Error during provider_waitingToAdd: {e}\n{traceback.format_exc()}")