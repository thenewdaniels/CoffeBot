import traceback

import aiogram.exceptions
import aiosqlite
import os
import asyncio
import random
from datetime import datetime, timedelta

from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import types
from urllib3.util.response import assert_header_parsing

from db.connect_db import get_connection, DatabaseConnection
from handlers.keyboards import start_kb

from utils.scheduler_config import scheduler
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.base import ConflictingIdError, JobLookupError


async def check_bot_in_chat(chat_id):
    try:
        from main import bot
        chat = await bot.get_chat(chat_id)
        return [chat.id, chat.title]
    except Exception as e:
        # print(f'error during check_bot_in_chat: {e}')
        return False


async def add_location_to_db(group_id, group_name):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("INSERT INTO grouplist (group_id, group_name) VALUES (?,?)", (group_id, group_name))
            await connect.commit()
        await sort_by_alphabet()
        return True
    except Exception as e:
        print(f'error during add_location_to_db: {e}\n{traceback.format_exc()}')
        return False


async def sort_by_alphabet():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute(
                "SELECT group_id, group_name, last_report_date_time, next_report_date_time FROM grouplist")
            groups = await cursor.fetchall()

            groups_with_first_elements = [
                (group_id, group_name, last_report_date_time, next_report_date_time, group_name.split()[1])
                for group_id, group_name, last_report_date_time, next_report_date_time in groups
            ]

            sorted_groups = sorted(groups_with_first_elements, key=lambda x: x[4].lower())

            updated_groups = [
                (group_id, group_name, last_report_date_time, next_report_date_time)
                for group_id, group_name, last_report_date_time, next_report_date_time, _ in sorted_groups
            ]

            await cursor.execute("DELETE FROM grouplist")
            await cursor.executemany(
                "INSERT INTO grouplist (group_id, group_name, last_report_date_time, next_report_date_time) "
                "VALUES (?, ?, ?, ?)",
                updated_groups
            )

            await connect.commit()
    except Exception as e:
        print(f'Error during sort_by_alphabet: {e}\n{traceback.format_exc()}')

async def dell_location_from_db(prompt):
    try:
        await dellCurrentGroupFromPartnerGroupList(prompt)
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM grouplist WHERE group_id = ?", (prompt,))
            await connect.commit()
        return True
    except Exception as e:
        print(f'error during dell_location_from_db: {e}\n{traceback.format_exc()}')
        return False


async def getLocList():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT group_id, group_name FROM grouplist")
            result = await cursor.fetchall()
            # from main import bot
            updated_result = []

            for el in result:
                try:
                    # chat = await bot.get_chat(el[0])
                    # updated_result.append((el[0], chat.title))
                    updated_result.append((el[0], el[1]))
                except:
                    updated_result.append((el[0], 'Неизвестная локация'))
        return updated_result
    except Exception as e:
        print(f'Error during getLocList(): {e}\n{traceback.format_exc()}')


async def getIngrList():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT structure FROM ingredientslist")
            structures = await cursor.fetchone()
            structures = structures[0]
        return structures
    except Exception as e:
        print(f'Error during getIngrList(): {e}\n{traceback.format_exc()}')


async def addNewIngr(newIngr):
    try:
        async with DatabaseConnection() as (connect, cursor):
            result = await getIngrList()
            if result == 'None':
                res = str(newIngr)
                await cursor.execute("UPDATE ingredientslist SET structure = ? WHERE id = ?", (res, 1))
                await connect.commit()
            else:
                # IList = result.split('#@#')
                result += f'#@#{newIngr}'
                await cursor.execute("UPDATE ingredientslist SET structure = ? WHERE id = ?", (result, 1))
                await connect.commit()
    except Exception as e:
        print(f'error during addNewIngr(): {e}\n{traceback.format_exc()}')


async def dellOldIngr(ingrIdToDell):
    try:
        async with DatabaseConnection() as (connect, cursor):
            ingrList = await getIngrList()
            IList = ingrList.split('#@#')
            EList = await get_exist_ingr_list()

            if IList[ingrIdToDell] in EList:
                index = EList.index(IList[ingrIdToDell])
                await dell_exist_ingr(index)
            if len(IList) == 1:
                result = 'None'
                await cursor.execute("UPDATE ingredientslist SET structure = ? WHERE id = ?", (result, 1))
                await connect.commit()
                return
            newList = []
            for el in IList:
                if el != IList[ingrIdToDell]:
                    newList.append(el)
            result = ''
            for el in newList:
                result += f'{el}#@#'
            if result[len(result) - 1] == '#':
                result = result[:-3]
            await cursor.execute("UPDATE ingredientslist SET structure = ? WHERE id = ?", (result, 1))
            await connect.commit()
    except Exception as e:
        print(f'error during dellOldIngr(): {e}\n{traceback.format_exc()}')


async def outputCurrentPage(message, state):
    try:
        locList = await getLocList()
        if not locList:
            await message.answer('Не найдено локаций в базе. Попросите администратора добавить локацию в базу.')
            return 0
        data = await state.get_data()
        pageLim = data['pageLim']
        if len(locList) <= pageLim:
            kb = await kbLocNoLim(locList)
            lastM_text = await message.answer('Список локаций:', reply_markup=kb)
        else:
            currentPage = data['currentPage']
            kb = await kbLocLim(locList, currentPage, pageLim)
            lastM_text = await message.answer('Список локаций:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                lastM_text=lastM_text.message_id)

    except Exception as e:
        print(f'error during outputCurrentPage func: {e}\n{traceback.format_exc()}')


async def editCurrentPage(message, state):
    try:
        locList = await getLocList()
        if not locList:
            await message.answer('Не найдено локаций в базе. Попросите администратора добавить локацию в базу.')
            return 0
        data = await state.get_data()
        pageLim = data['pageLim']
        if len(locList) <= pageLim:
            kb = await kbLocNoLim(locList)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_text'],
                                            text='Список локаций:', reply_markup=kb)
        else:
            currentPage = data['currentPage']
            kb = await kbLocLim(locList, currentPage, pageLim)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_text'],
                                            text='Список локаций:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                # lastM_text=lastM_text.message_id
                                )

    except Exception as e:
        print(f'error during editCurrentPage func: {e}\n{traceback.format_exc()}')


async def kbLocNoLim(locList):
    try:
        inlLocList = InlineKeyboardBuilder()
        for el in range(len(locList)):
            inlLocList.row(
                types.InlineKeyboardButton(
                    text="📍 " + locList[el][1],
                    callback_data="menu_location_" + str(locList[el][0])
                )
            )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbLocNoLim(): {e}\n{traceback.format_exc()}')


async def kbLocLim(locList, currentPage, pageLim):
    try:
        inlFlipList = InlineKeyboardBuilder()
        totalPages = (len(locList) + pageLim - 1) // pageLim  # len(locList) / pageLim
        try:
            for el in range(pageLim * currentPage, pageLim * (currentPage + 1)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="📍 " + locList[el][1],
                        callback_data="menu_location_" + str(locList[el][0])
                    )
                )
        except IndexError:
            for el in range(pageLim * totalPages - len(locList)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="-------",
                        callback_data='menu_empty'
                    )
                )
        inlFlipList.row(
            types.InlineKeyboardButton(text="<<<", callback_data="menu_left"),
            types.InlineKeyboardButton(text=f"{currentPage + 1} / {totalPages}", callback_data="menu_page"),
            types.InlineKeyboardButton(text=">>>", callback_data="menu_right"),
        )
        return inlFlipList.as_markup()

    except Exception as e:
        print(f'error during kbLocLim(): {e}\n{traceback.format_exc()}')


# ------------------------------ notification functions --------------------------------------

async def outputNotifPage(message, state):
    try:
        locList = await get_notif_list()

        data = await state.get_data()
        pageLim = data['pageLimNotif']
        if len(locList) <= pageLim:
            kb = await kbLocNoLimNotif(locList)
            lastM_textNotif = await message.answer('Список уведомлений:', reply_markup=kb)
        else:
            currentPage = data['currentPageNotif']
            kb = await kbLocLimNotif(locList, currentPage, pageLim)
            lastM_textNotif = await message.answer('Список уведомлений:', reply_markup=kb)
        await state.update_data(listLenNotif=len(locList),
                                lastM_textNotif=lastM_textNotif.message_id)

    except Exception as e:
        print(f'error during outputNotifPage func: {e}\n{traceback.format_exc()}')


async def editNotifPage(message, state):
    try:
        locList = await get_notif_list()
        data = await state.get_data()
        pageLim = data['pageLimNotif']
        if len(locList) <= pageLim:
            kb = await kbLocNoLimNotif(locList)
            # lastM_text = await message.answer('Список уведомлений:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_textNotif'],
                                            text='Список уведомлений:', reply_markup=kb)
        else:
            currentPage = data['currentPageNotif']
            kb = await kbLocLimNotif(locList, currentPage, pageLim)
            # lastM_text = await message.answer('Список уведомлений:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_textNotif'],
                                            text='Список уведомлений:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                # lastM_text=lastM_text.message_id
                                )
    except Exception as e:
        print(f'error during editNotifPage func: {e}\n{traceback.format_exc()}')


'''async def kbOnlyNewNotif():
    try:
        inlLocList = InlineKeyboardBuilder()
        inlLocList.row(
            types.InlineKeyboardButton(
                text='🆕 Создать новое уведомление',
                callback_data='menu_new'
            )
        )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbOnlyNewNotif(): {e}\n{traceback.format_exc()}')'''  # kbOnlyNew


async def kbLocNoLimNotif(locList):
    try:
        inlLocList = InlineKeyboardBuilder()
        for el in range(len(locList)):
            status = '🟢' if locList[el][2] == 'on' else '🔴'
            inlLocList.row(
                types.InlineKeyboardButton(
                    text=f"{status} " + locList[el][1],
                    callback_data="menu_notif_" + str(locList[el][0])
                )
            )
        inlLocList.row(
            types.InlineKeyboardButton(
                text='🆕 Создать новое уведомление',
                callback_data='menu_new'
            )
        )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbLocNoLimNotif(): {e}\n{traceback.format_exc()}')


async def kbLocLimNotif(locList, currentPage, pageLim):
    try:
        inlFlipList = InlineKeyboardBuilder()
        totalPages = (len(locList) + pageLim - 1) // pageLim  # len(locList) / pageLim
        try:
            for el in range(pageLim * currentPage, pageLim * (currentPage + 1)):
                status = '🟢' if locList[el][2] == 'on' else '🔴'
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text=f"{status} " + locList[el][1],
                        callback_data="menu_notif_" + str(locList[el][0])
                    )
                )
        except IndexError:
            for el in range(pageLim * totalPages - len(locList)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="-------",
                        callback_data='menu_nempty'
                    )
                )
        inlFlipList.row(
            types.InlineKeyboardButton(
                text='🆕 Создать новое уведомление',
                callback_data='menu_new'
            )
        )
        inlFlipList.row(
            types.InlineKeyboardButton(text="<<<", callback_data="menu_nleft"),
            types.InlineKeyboardButton(text=f"{currentPage + 1} / {totalPages}", callback_data="menu_npage"),
            types.InlineKeyboardButton(text=">>>", callback_data="menu_nright"),
        )
        return inlFlipList.as_markup()

    except Exception as e:
        print(f'error during kbLocLimNotif(): {e}\n{traceback.format_exc()}')


async def get_notif_list():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT id, notif_name, status FROM notiflist")
            result = await cursor.fetchall()
            # from main import bot
            updated_result = []

            for el in result:
                try:
                    # chat = await bot.get_chat(el[0])
                    # updated_result.append((el[0], chat.title))
                    updated_result.append((el[0], el[1], el[2]))
                except:
                    updated_result.append((el[0], 'Неизвестное уведомление', 'off'))
        return updated_result
    except Exception as e:
        print(f'Error during get_notif_list(): {e}\n{traceback.format_exc()}')

# --------------------------------------------------------------------------------------------

async def isGroupInDb(chat_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT 1 FROM grouplist WHERE group_id = ? LIMIT 1", (chat_id,))
            result = await cursor.fetchone()
        return result is not None
    except Exception as e:
        print(f'Error during isGroupInDb: {e}\n{traceback.format_exc()}')


async def isUserInGroup(chat_id, user_id):
    try:
        from main import bot
        result = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        if result.status not in ['left', 'kicked']:
            return True
        else:
            return False
    except Exception as e:
        return False


async def scheduled_report_message(bot):
    try:
        loc_list = await getLocList()
        for el in loc_list:
            try:
                await bot.send_message(el[0],
                                       'Уважаемые сотрудники, не забудьте, пожалуйста, отправить *промежуточный отчет*. '
                                       'Спасибо за вашу работу!', parse_mode='Markdown')
            except Exception as e:
                print(f'error during bot.send_message() in scheduled_report_message(): {e}\n{traceback.format_exc()}')
    except Exception as e:
        print(f'Error during scheduled_report_message(): {e}\n{traceback.format_exc()}')


async def scheduled_available_message(bot):
    try:
        loc_list = await getLocList()
        for el in loc_list:
            try:
                await bot.send_message(el[0],
                                       'Уважаемые сотрудники, не забудьте, пожалуйста, отправить *отчёт по наличию ингредиентов*. '
                                       'Спасибо за вашу работу!', parse_mode='Markdown')
            except Exception as e:
                print(
                    f'error during bot.send_message() in scheduled_available_message(): {e}')
    except Exception as e:
        print(f'Error during scheduled_available_message(): {e}\n{traceback.format_exc()}')


async def isAdmin(user_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT EXISTS(SELECT 1 FROM adminlist WHERE user_id = ?)", (user_id,))
            exists = await cursor.fetchone()
            exists = exists[0]

        return exists == 1
    except Exception as e:
        print(f'error during isAdmin(): {e}\n{traceback.format_exc()}')
        return False


async def getAdminList():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT user_id FROM adminlist")
            admins = await cursor.fetchall()

            admin_list = [admin[0] for admin in admins]

        return admin_list
    except Exception as e:
        print(f'error during getAdminList(): {e}\n{traceback.format_exc()}')
        return " "


async def get_username(user_id: int):
    try:
        from main import bot
        user = await bot.get_chat(user_id)
        if user.username:
            return user.username
        else:
            return ""
    except Exception as e:
        return f""


async def addAdmin(user_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("INSERT INTO adminlist (user_id) VALUES (?)", (user_id,))
            await connect.commit()
    except Exception as e:
        print(f'error during addAdmin(): {e}\n{traceback.format_exc()}')


async def dellAdmin(user_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM adminlist WHERE user_id = ?", (user_id,))
            await connect.commit()
    except Exception as e:
        print(f'error during dellAdmin(): {e}\n{traceback.format_exc()}')


async def get_time_from_db(chat_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT last_report_date_time FROM grouplist WHERE group_id = ?", (chat_id,))
            row = await cursor.fetchone()
            return row[0]
    except Exception as e:
        print(f'error during get_time_from_db(): {e}\n{traceback.format_exc()}')


async def get_group_name_by_id(chat_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT group_name FROM grouplist WHERE group_id = ?", (chat_id,))
            row = await cursor.fetchone()
            return row[0]
    except Exception as e:
        print(f'error during get_group_name_by_id(): {e}\n{traceback.format_exc()}')


async def update_last_report_time(group_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            current_time = datetime.now().strftime('%d.%m.%y %H:%M')

            await cursor.execute("UPDATE grouplist SET last_report_date_time = ? WHERE group_id = ?",
                                 (current_time, group_id))
            await connect.commit()
            print(f'last_report_time is updated on {current_time} for location {group_id}')
    except Exception as e:
        print(f'error during logging_in_db(): {e}\n{traceback.format_exc()}')


async def toggle_button_status(button_name):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute('SELECT button_status FROM buttons WHERE button_name = ?', (button_name,))
            result = await cursor.fetchone()

            if result is None:
                print("Button not found.")
                return

            current_status = result[0]
            new_status = 1 if current_status == 0 else 0
            await cursor.execute('UPDATE buttons SET button_status = ? WHERE button_name = ?',
                                 (new_status, button_name))
            await connect.commit()
            return new_status

    except aiosqlite.Error as e:
        print(f"An error occurred toggle_button_status(): {e}\n{traceback.format_exc()}")


async def check_button_status(button_name):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute('SELECT button_status FROM buttons WHERE button_name = ?', (button_name,))
            result = await cursor.fetchone()
            if result[0] == 0:
                return "Not"
    except Exception as e:
        print(f'error during check_button_status(): {e}\n{traceback.format_exc()}')


async def get_exist_ingr_list():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute('SELECT is_exist FROM ingredientslist')
            result = await cursor.fetchone()
            if result[0] == 'None':
                return 'None'
            else:
                existList = result[0]
                Elist = existList.split('#@#')
                return Elist
    except Exception as e:
        print(f'error during get_exist_ingr_list(): {e}\n{traceback.format_exc()}')


async def get_exist_ingr():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute('SELECT is_exist FROM ingredientslist')
            result = await cursor.fetchone()
            if result[0] == 'None':
                return 'None'
            else:
                existList = result[0]
                Elist = existList.split('#@#')
                answer_text = ''
                for el in range(len(Elist)):
                    answer_text += f'{el + 1}: *{Elist[el]}*\n'
                return answer_text
    except Exception as e:
        print(f'error during get_exist_ingr(): {e}\n{traceback.format_exc()}')


async def add_exist_ingr(ingr_name):
    try:
        async with DatabaseConnection() as (connect, cursor):
            result = await get_exist_ingr_list()
            if result == 'None':
                res = str(ingr_name)
                await cursor.execute("UPDATE ingredientslist SET is_exist = ? WHERE id = ?", (res, 1))
                await connect.commit()
            else:
                ans = ''
                for el in range(len(result)):
                    ans += f'{result[el]}#@#'
                result = f'{ans}{ingr_name}'
                await cursor.execute("UPDATE ingredientslist SET is_exist = ? WHERE id = ?", (result, 1))
                await connect.commit()
    except Exception as e:
        print(f'error during add_exist_ingr(): {e}\n{traceback.format_exc()}')


async def dell_exist_ingr(ingrIdToDell):
    try:
        async with DatabaseConnection() as (connect, cursor):
            IList = await get_exist_ingr_list()
            ingrList = await getIngrList()
            IList_ = ingrList.split('#@#')
            ingrIdToDell = IList.index(IList_[ingrIdToDell])
            if len(IList) == 1:
                result = 'None'
                await cursor.execute("UPDATE ingredientslist SET is_exist = ? WHERE id = ?", (result, 1))
                await connect.commit()
                return
            newList = []
            for el in IList:
                if el != IList[ingrIdToDell]:
                    newList.append(el)
            result = ''
            for el in newList:
                result += f'{el}#@#'
            if result[len(result) - 1] == '#':
                result = result[:-3]
            await cursor.execute("UPDATE ingredientslist SET is_exist = ? WHERE id = ?", (result, 1))
            await connect.commit()
    except Exception as e:
        print(f'error during dell_exist_ingr(): {e}\n{traceback.format_exc()}')


async def can_send_report(current_time, next_report_time):
    try:
        date_format = "%d.%m.%y %H:%M"

        date_next_report_time = datetime.strptime(next_report_time, date_format)
        date_current_time = datetime.strptime(current_time, date_format)
        if date_next_report_time <= date_current_time:
            return True
        else:
            return False
    except Exception as e:
        print(f'error during can_send_report(): {e}\n{traceback.format_exc()}')


async def get_next_time_from_db(chat_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT next_report_date_time FROM grouplist WHERE group_id = ?", (chat_id,))
            row = await cursor.fetchone()
            return row[0]
    except Exception as e:
        print(f'error during get_next_time_from_db(): {e}\n{traceback.format_exc()}')


async def update_next_report_time(chat_id, next_report_time):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("UPDATE grouplist SET next_report_date_time = ? WHERE group_id = ?",
                                 (next_report_time, chat_id))
            await connect.commit()
            print(f'next_report_time is updated on {next_report_time} for location {chat_id}')
    except Exception as e:
        print(f'error during update_next_report_time(): {e}\n{traceback.format_exc()}')


async def split_text(text, limit=2000):
    # Список для хранения частей
    parts = []

    # Разделение текста на части
    while len(text) > limit:
        # Найдем индекс для разделения, чтобы не разрывать слова
        split_index = text.rfind(' ', 0, limit)
        if split_index == -1:  # Если нет пробела, то просто обрежем
            split_index = limit

        # Добавляем часть в список
        parts.append(text[:split_index])
        # Удаляем часть из оригинального текста
        text = text[split_index:].lstrip()  # Удаляем пробелы в начале

    # Добавляем оставшийся текст
    if text:
        parts.append(text)

    # Форматируем результат с номерами частей
    formatted_parts = [f"{part}" for i, part in enumerate(parts)]

    return formatted_parts


async def save_notif_in_db(notif_name, notif_text, status):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("INSERT INTO notiflist (notif_name, notif_text, status) VALUES (?, ?, ?)",
                                 (notif_name, notif_text, status))
            await connect.commit()
    except Exception as e:
        print(f'error during save_notif_in_db(): {e}\n{traceback.format_exc()}')

async def save_notif_in_db_once(notif_name, notif_text, date, status = 'on'):
    try:
        async with DatabaseConnection() as (connect, cursor):
            notif_setting = f'once_{date}'
            await cursor.execute("INSERT INTO notiflist (notif_name, notif_text, notif_settings, status) VALUES (?, ?, ?, ?)",
                                 (notif_name, notif_text, notif_setting, status))
            await connect.commit()
    except Exception as e:
        print(f'error during save_notif_in_db(): {e}\n{traceback.format_exc()}')

async def save_notif_in_db_settings(notif_name, notif_text, settings, status = 'on'):
    try:
        async with DatabaseConnection() as (connect, cursor):
            notif_setting = f'settings_{settings}'
            await cursor.execute("INSERT INTO notiflist (notif_name, notif_text, notif_settings, status) VALUES (?, ?, ?, ?)",
                                 (notif_name, notif_text, notif_setting, status))
            await connect.commit()
            new_id = cursor.lastrowid  # Получаем ID последней вставленной записи
            return new_id
    except Exception as e:
        print(f'error during save_notif_in_db_settings(): {e}\n{traceback.format_exc()}')

async def get_all_notifs():
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM notiflist")
            row = await cursor.fetchall()
            return row
    except Exception as e:
        print(f'error during get_all_notifs(): {e}\n{traceback.format_exc()}')

async def sheduled_notification_once(notifText):
    try:
        locList = await getLocList()
        locLen = len(locList)

        errorList = []

        notifText = '🔔 Уведомление:\n\n' + notifText

        from main import bot

        for i in range(locLen):
            try:
                await bot.send_message(locList[i][0], notifText)
            except:
                errorList.append(locList[i][1])
        if errorList:
            print(f'Error to send scheduled message, error list:\n{errorList}')
            #setError errorList

        #disabling
    except Exception as e:
        print(f'error during sheduled_notification(): {e}\n{traceback.format_exc()}')
        #setError e

async def sheduled_notification(notifText):
    try:
        locList = await getLocList()
        locLen = len(locList)

        errorList = []

        notifText = '🔔 Уведомление:\n\n' + notifText

        from main import bot

        for i in range(locLen):
            try:
                await bot.send_message(locList[i][0], notifText)
            except:
                errorList.append(locList[i][1])
        if errorList:
            print(f'Error to send scheduled message, error list:\n{errorList}')
            # setError errorList
    except Exception as e:
        print(f'error during sheduled_notification(): {e}\n{traceback.format_exc()}')
        # setError e

async def get_notif_by_id(notif_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM notiflist WHERE id = ?", (notif_id,))
            row = await cursor.fetchone()
            return row
    except Exception as e:
        print(f'error during sheduled_notification(): {e}\n{traceback.format_exc()}')

async def delete_notif_by_id(notif_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM notiflist WHERE id = ?", (notif_id,))
            await connect.commit()
    except Exception as e:
        print(f'error during delete_notif_by_id(): {e}\n{traceback.format_exc()}')

async def change_notif_status(notif_id, new_status):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("UPDATE notiflist SET status = ? WHERE id = ?", (new_status, notif_id))
            await connect.commit()
    except Exception as e:
        print(f'error during change_notif_status(): {e}\n{traceback.format_exc()}')

async def run_scheduled_job(el):
    try:
        task = el[4]
        print(f"Проверка задачи: {el[0]}, статус: {el[5]}, задача: {task}")  # Логирование перед проверкой

        if scheduler.get_job(el[0]) is None:
            print(f"Задача {el[0]} не найдена, добавление...")  # Логируем попытку добавить задачу
        else:
            print(f'Задача {el[0]} уже существует.')
            return
        if task == 'empty':
            new_status = 'off'
            await change_notif_status(int(el[0]), new_status)
            return
        if task.startswith('once_') and el[5] == 'on':
            _, date_str = task.split('_')
            execute_time = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            scheduler.add_job(sheduled_notification_once, DateTrigger(run_date=execute_time), args=[el[3]], id=str(el[0]))
            print(f"Задача {el[0]} добавлена для одноразового выполнения на {execute_time}")
        elif task.startswith('settings'):
            prompt = task.split('_')
            if prompt[1] == 'hour':
                el_minute = int(prompt[2])
                scheduler.add_job(sheduled_notification, 'cron', minute=el_minute, args=[el[3]], id=str(el[0]))
                print(f"Задача {el[0]} добавлена для выполнения каждый час в {el_minute} минут.")

            elif prompt[1] == 'day':
                el_hour = int(prompt[2].split(':')[0])
                el_minute = int(prompt[2].split(':')[1])
                scheduler.add_job(sheduled_notification, 'cron', hour=el_hour, minute=el_minute, args=[el[3]], id=str(el[0]))
                print(f"Задача {el[0]} добавлена для выполнения каждый день в {el_hour}:{el_minute}.")

            elif prompt[1] == 'week':
                weekDay = prompt[2][:3]
                el_hour = int(prompt[3].split(":")[0])
                el_minute = int(prompt[3].split(":")[1])
                scheduler.add_job(sheduled_notification, 'cron', day_of_week=weekDay, hour=el_hour, minute=el_minute, args=[el[3]], id=str(el[0]))
                print(f"Задача {el[0]} добавлена для выполнения каждую неделю в {weekDay} в {el_hour}:{el_minute}.")

            elif prompt[1] == 'month':
                el_day = int(prompt[2])
                el_hour = int(prompt[3].split(":")[0])
                el_minute = int(prompt[3].split(":")[1])
                scheduler.add_job(sheduled_notification, 'cron', day=el_day, hour=el_hour, minute=el_minute, args=[el[3]], id=str(el[0]))
                print(f"Задача {el[0]} добавлена для выполнения {el_day}-го числа каждого месяца в {el_hour}:{el_minute}.")
    except ConflictingIdError:
        print(f'task is already scheduled')
    except Exception as e:
        print(f'error during run_scheduled_job(): {e}\n{traceback.format_exc()}')


async def delete_sheduled_job(notif_id):
    try:
        scheduler.remove_job(str(notif_id))
    except JobLookupError:
        print(f'task is not exist')
    except Exception as e:
        print(f'error during delete_sheduled_job(): {e}\n{traceback.format_exc()}')

async def getProviderList(texted = False):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM providerslist")
            row = await cursor.fetchall()
            answer_list = list(row)
            if texted is False:
                return answer_list
            answer_text = 'Номер | Поставщик \n'
            for i in range(len(answer_list)):
                answer_text += f'{i+1} | {answer_list[i][1]}\n'
            return answer_text
    except Exception as e:
        print(f'getProviderList({texted}): {e}\n{traceback.format_exc()}')

async def addProvider(text):
    try:
        psw = await generateHashCode()
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("INSERT INTO providerslist (provider_name, provider_hash) VALUES (?,?)", (text,psw))
            await connect.commit()
    except Exception as e:
        print(f'error during addProvider({text}): {e}\n{traceback.format_exc()}')

async def dellProvider(id):
    try:
        id = int(id)
        providerList = await getProviderList()

        if id <= 0 or id > len(providerList):
            return False
        provider_name = providerList[id-1][1]

        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM providerslist WHERE provider_name = ?", (provider_name,))
            await connect.commit()
        return True
    except Exception as e:
        print(f'error during dellProvider({id}): {e}\n{traceback.format_exc()}')
        return False

async def getProviderHameByHash(hash):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM providerslist WHERE provider_hash = ?", (hash,))
            row = await cursor.fetchone()
            return row[1]
    except Exception as e:
        print(f'error during getProviderHameByHash({id}): {e}\n{traceback.format_exc()}')
        return 'Поставщик не найден'
# ------------------------------------------- provider menu functions --------------------------------------------
async def outputProviderPage(message, state):
    try:
        locList = await getProviderList()
        if not locList:
            await message.answer('Не найдено поставщиков в базе. Попросите администратора добавить поставщика в базу.')
            return 0
        data = await state.get_data()
        pageLim = data['pageLim']
        if len(locList) <= pageLim:
            kb = await kbProviderNoLim(locList)
            lastM_text = await message.answer('Список поставщиков:', reply_markup=kb)
        else:
            currentPage = data['currentPage']
            kb = await kbProviderLim(locList, currentPage, pageLim)
            lastM_text = await message.answer('Список поставщиков:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                lastM_text=lastM_text.message_id)

    except Exception as e:
        print(f'error during outputProviderPage func: {e}\n{traceback.format_exc()}')


async def editProviderPage(message, state):
    try:
        locList = await getProviderList()
        if not locList:
            await message.answer('Не найдено поставщиков в базе. Попросите администратора добавить поставщика в базу.')
            return 0
        data = await state.get_data()
        pageLim = data['pageLim']
        if len(locList) <= pageLim:
            kb = await kbProviderNoLim(locList)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_text'],
                                            text='Список поставщиков:', reply_markup=kb)
        else:
            currentPage = data['currentPage']
            kb = await kbProviderLim(locList, currentPage, pageLim)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['lastM_text'],
                                            text='Список поставщиков:', reply_markup=kb)
        await state.update_data(listLen=len(locList),
                                # lastM_text=lastM_text.message_id
                                )

    except Exception as e:
        print(f'error during editProviderPage func: {e}\n{traceback.format_exc()}')


async def kbProviderNoLim(locList):
    try:
        inlLocList = InlineKeyboardBuilder()
        for el in range(len(locList)):
            inlLocList.row(
                types.InlineKeyboardButton(
                    text="💼 " + locList[el][1],
                    callback_data="pmenu_location_" + str(locList[el][2])
                )
            )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbProviderNoLim(): {e}\n{traceback.format_exc()}')


async def kbProviderLim(locList, currentPage, pageLim):
    try:
        inlFlipList = InlineKeyboardBuilder()
        totalPages = (len(locList) + pageLim - 1) // pageLim  # len(locList) / pageLim
        try:
            for el in range(pageLim * currentPage, pageLim * (currentPage + 1)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="💼 " + locList[el][1],
                        callback_data="pmenu_location_" + str(locList[el][2])
                    )
                )
        except IndexError:
            for el in range(pageLim * totalPages - len(locList)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="-------",
                        callback_data='pmenu_empty'
                    )
                )
        inlFlipList.row(
            types.InlineKeyboardButton(text="<<<", callback_data="pmenu_left"),
            types.InlineKeyboardButton(text=f"{currentPage + 1} / {totalPages}", callback_data="pmenu_page"),
            types.InlineKeyboardButton(text=">>>", callback_data="pmenu_right"),
        )
        return inlFlipList.as_markup()

    except Exception as e:
        print(f'error during kbProviderLim(): {e}\n{traceback.format_exc()}')

# ========================== partner functions ================================
async def getPartnerList(texted = False):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM partnerlist")
            row = await cursor.fetchall()
            answer_list = list(row)
            if texted is False:
                return answer_list
            answer_text = 'Номер | Поставщик \n'
            for i in range(len(answer_list)):
                answer_text += f'{i+1} | {answer_list[i][1]}\n'
            return answer_text
    except Exception as e:
        print(f'getPartnerList({texted}): {e}\n{traceback.format_exc()}')

async def addPartner(text):
    try:
        psw = await generateHashCode()
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("INSERT INTO partnerlist (partner_name, partner_hash) VALUES (?,?)", (text,psw))
            await connect.commit()
    except Exception as e:
        print(f'error during addPartner({text}): {e}\n{traceback.format_exc()}')

async def dellPartner(partner_id):
    try:
        await clearGroupList(partner_id)
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM partnerlist WHERE id = ?", (partner_id,))
            await connect.commit()
        return True
    except Exception as e:
        print(f'error during dellPartner({partner_id}): {e}\n{traceback.format_exc()}')
        return False

async def clearGroupList(partner_id):
    try:
        data = await getPartnerList()
        partner_hash = ''
        for s in data:
            if s[0] == partner_id:

                partner_hash = f'{s[2]}'
                break
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM partnergrouplist WHERE partner_hash = ?", (partner_hash,))
            await connect.commit()
    except Exception as e:
        print(f'error during clearGroupList({partner_id}): {e}\n{traceback.format_exc()}')

async def dellCurrentGroupFromPartnerGroupList(group_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM partnergrouplist WHERE group_id = ?", (group_id,))
            await connect.commit()
    except Exception as e:
        print(f'error during dellCurrentGroupFromPartnerGroupList({group_id}): {e}\n{traceback.format_exc()}')


async def renamePartnerByHash(partner_hash, new_name):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute(
                "UPDATE partnerlist SET partner_name = ? WHERE partner_hash = ?",
                (new_name, partner_hash))
            await connect.commit()
            return True
    except Exception as e:
        print(f'error during renamePartnerByHash({partner_hash}, {new_name}): {e}\n{traceback.format_exc()}')
        return False

async def updateGroupInfoByHash(hash, partner_group_name, partner_group_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute(
                "UPDATE partnerlist SET partner_group_name = ?, partner_group_id = ? WHERE partner_hash = ?",
                (partner_group_name, partner_group_id, hash))
            await connect.commit()
            return True
    except Exception as e:
        print(f'error during updateGroupInfoByHash({hash}): {e}\n{traceback.format_exc()}')
        return False

async def resetGroupInfoByHash(hash):
    try:
        async with DatabaseConnection() as (connect, cursor):
            null_constant = 'Группа не назначена'
            await cursor.execute(
                "UPDATE partnerlist SET partner_group_name = ?, partner_group_id = ? WHERE partner_hash = ?",
                (null_constant,null_constant,hash))
            await connect.commit()
            return True
    except Exception as e:
        print(f'error during resetGroupInfoByHash({hash}): {e}\n{traceback.format_exc()}')
        return False

async def getPartnerNameByHash(hash):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM partnerlist WHERE partner_hash = ?", (hash,))
            row = await cursor.fetchone()
            return row
    except Exception as e:
        print(f'error during getPartnerNameByHash({hash}): {e}\n{traceback.format_exc()}')
        return 'Партнёр не найден'


async def outputPartnerListPage(message, state):
    try:
        locList = await getPartnerList()
        #if not locList:
            #await message.answer('Не найдено партнёров в базе. Попросите администратора добавить поставщика в базу.')
            #return 0
        data = await state.get_data()
        pageLim = data['partnerPageLim']
        if len(locList) <= pageLim:
            kb = await kbPartnerNoLim(locList)
            lastM_text = await message.answer('Список партнёров:', reply_markup=kb)
        else:
            currentPage = data['partnerCurrentPage']
            kb = await kbPartnerLim(locList, currentPage, pageLim)
            lastM_text = await message.answer('Список партнёров:', reply_markup=kb)
        await state.update_data(partnerListLen=len(locList),
                                partnerLastM_text=lastM_text.message_id)

    except Exception as e:
        print(f'error during outputPartnerListPage func: {e}\n{traceback.format_exc()}')


async def editPartnerPage(message, state):
    try:
        locList = await getPartnerList()
        '''if not locList:
            await message.answer('Не найдено партнёров в базе. Попросите администратора добавить партнёра в базу.')
            return 0'''
        data = await state.get_data()
        pageLim = data['partnerPageLim']
        if len(locList) <= pageLim:
            kb = await kbPartnerNoLim(locList)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['partnerLastM_text'],
                                            text='Список партнёров:', reply_markup=kb)
        else:
            currentPage = data['partnerCurrentPage']
            kb = await kbPartnerLim(locList, currentPage, pageLim)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['partnerLastM_text'],
                                            text='Список партнёров:', reply_markup=kb)
        await state.update_data(partnerListLen=len(locList),
                                # lastM_text=lastM_text.message_id
                                )
    except aiogram.exceptions.TelegramBadRequest as t:
        print(f'error except telegrambadrequest: {t}')
    except Exception as e:
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(message, state)
        print(f'error during editPartnerPage func: {e}')


async def kbPartnerNoLim(locList):
    try:
        inlLocList = InlineKeyboardBuilder()
        for el in range(len(locList)):
            inlLocList.row(
                types.InlineKeyboardButton(
                    text="💼 " + locList[el][1],
                    callback_data="partner_current_" + str(locList[el][2])
                )
            )
        inlLocList.row(
            types.InlineKeyboardButton(
                text='Добавить партнёра',
                callback_data="partner_add"
            )
        )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbPartnerNoLim(): {e}\n{traceback.format_exc()}')


async def kbPartnerLim(locList, currentPage, pageLim):
    try:
        inlFlipList = InlineKeyboardBuilder()
        totalPages = (len(locList) + pageLim - 1) // pageLim  # len(locList) / pageLim
        try:
            for el in range(pageLim * currentPage, pageLim * (currentPage + 1)):

                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="💼 " + locList[el][1],
                        callback_data="partner_current_" + str(locList[el][2])
                    )
                )
        except IndexError:
            for el in range(pageLim * totalPages - len(locList)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="-------",
                        callback_data='partner_empty'
                    )
                )

        inlFlipList.row(
            types.InlineKeyboardButton(text="<<<", callback_data="partner_left"),
            types.InlineKeyboardButton(text=f"{currentPage + 1} / {totalPages}", callback_data="partner_page"),
            types.InlineKeyboardButton(text=">>>", callback_data="partner_right"),
        )
        inlFlipList.row(
            types.InlineKeyboardButton(text='Добавить партнёра', callback_data="partner_add"),
        )
        return inlFlipList.as_markup()

    except Exception as e:
        print(f'error during kbPartnerLim(): {e}\n{traceback.format_exc()}')


# ==================== functions to enable or disable locations for partner =========================
async def editPartnerLocationListPage(message, state):
    try:
        data = await state.get_data()
        partner_hash = data['partner_hash']

        locList = await getLocList()
        locListAdded = await getLocationsByPartnerHash(data['partner_hash'])

        smaller_set = set(locListAdded)

        # Создаем новый список, в который будем добавлять элементы
        locList = [item for item in locList if item not in smaller_set]

        updated_locList = []
        for el in locList:
            updated_locList.append((el[0], f"🤝 {el[1]}"))

        updated_locListAdded = []
        for el in locListAdded:
            updated_locListAdded.append((el[0], f'🟢 {el[1]}'))

        locList = updated_locListAdded + updated_locList

        if not locList:
            await state.clear()
            await message.answer('Не найдено локаций в базе. Попросите администратора добавить локацию в базу.',
                                 reply_markup=start_kb)
            return 0

        pageLim = data['partnerPageLim']
        if len(locList) <= pageLim:
            kb = await kbPartnerLocationListNoLim(locList, partner_hash)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['partnerLastM_text'],
                                            text='Список партнёров:', reply_markup=kb)
        else:
            currentPage = data['partnerCurrentPage']
            kb = await kbPartnerLocationListLim(locList, currentPage, pageLim, partner_hash)
            # lastM_text = await message.answer('Список локаций:', reply_markup=kb)
            if True:
                from main import bot
                await bot.edit_message_text(chat_id=message.chat.id, message_id=data['partnerLastM_text'],
                                            text='Список партнёров:', reply_markup=kb)
        await state.update_data(partnerListLen=len(locList),
                                # lastM_text=lastM_text.message_id
                                )
    except aiogram.exceptions.TelegramBadRequest as t:
        print(f'error except telegrambadrequest: {t}')
    except Exception as e:
        await state.clear()
        await state.update_data(
            partnerCurrentPage=0,
            partnerPageLim=7,
        )
        await outputPartnerListPage(message, state)
        print(f'error during editPartnerLocationListPage func: {e}\n{traceback.format_exc()}')


async def kbPartnerLocationListNoLim(locList, partner_hash):
    try:
        inlLocList = InlineKeyboardBuilder()
        for el in range(len(locList)):
            status = 0 if locList[el][1][0] == '🤝' else 1
            inlLocList.row(
                types.InlineKeyboardButton(
                    text="" + locList[el][1],
                    callback_data=f"plist_{partner_hash}_" + str(locList[el][0]) + f"_{status}"
                )
            )
        inlLocList.row(
            types.InlineKeyboardButton(
                text='Назад',
                callback_data="plist_back"
            )
        )
        return inlLocList.as_markup()
    except Exception as e:
        print(f'error during kbPartnerLocationListNoLim(): {e}\n{traceback.format_exc()}')


async def kbPartnerLocationListLim(locList, currentPage, pageLim, partner_hash):
    try:
        inlFlipList = InlineKeyboardBuilder()
        totalPages = (len(locList) + pageLim - 1) // pageLim  # len(locList) / pageLim
        try:
            for el in range(pageLim * currentPage, pageLim * (currentPage + 1)):
                status = 0 if locList[el][1][0] == '🤝' else 1
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="" + locList[el][1],
                        callback_data=f"plist_{partner_hash}_" + str(locList[el][0]) + f"_{status}"
                    )
                )
        except IndexError:
            for el in range(pageLim * totalPages - len(locList)):
                inlFlipList.row(
                    types.InlineKeyboardButton(
                        text="-------",
                        callback_data='partner_empty'
                    )
                )

        inlFlipList.row(
            types.InlineKeyboardButton(text="<<<", callback_data=f"plist_left_{partner_hash}"),
            types.InlineKeyboardButton(text=f"{currentPage + 1} / {totalPages}", callback_data="partner_page"),
            types.InlineKeyboardButton(text=">>>", callback_data=f"plist_right_{partner_hash}"),
        )
        inlFlipList.row(
            types.InlineKeyboardButton(text='Назад', callback_data="plist_back"),
        )
        return inlFlipList.as_markup()

    except Exception as e:
        print(f'error during kbPartnerLocationListLim(): {e}\n{traceback.format_exc()}')

async def getLocationsByPartnerHash(partner_hash):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("""
                SELECT g.group_id, g.group_name
                FROM partnergrouplist pg
                JOIN grouplist g ON pg.group_id = g.group_id
                WHERE pg.partner_hash = ?
            """, (partner_hash,))
            result = await cursor.fetchall()

            return result
    except Exception as e:
        print(f'Error during getLocationsByPartnerHash({partner_hash}): {e}\n{traceback.format_exc()}')
        return []

async def getLocationsTextedListByPartnerHash(partner_hash):
    try:
        locList = await getLocationsByPartnerHash(partner_hash)
        if locList == []:
            return 'К партнёру не привязано ни одной локации'
        string_limit = 5
        answer_text = ''
        for i in range(len(locList)):
            if i == string_limit:
                if len(locList) > i:
                    answer_text = f'{answer_text}' + f'И ещё {len(locList) - string_limit} других...'
                break
            answer_text = f'{answer_text}' + f'{locList[i][1]}\n'

        return answer_text

    except Exception as e:
        print(f'Error during getLocationsTextedListByPartnerHash({partner_hash}): {e}\n{traceback.format_exc()}')
        return '⚠️ Не удалось выгрузить список из базы'

async def addLocationToPartner(partner_hash, group_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("""
                INSERT OR IGNORE INTO partnergrouplist (partner_hash, group_id)
                VALUES (?, ?)
            """, (partner_hash, group_id))
            await connect.commit()
            return True
    except Exception as e:
        print(f'Error during addLocationToPartner({partner_hash}, {group_id}): {e}\n{traceback.format_exc()}')
        return False

async def getPartnerGroupByLocation(location_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute('SELECT partner_hash FROM partnergrouplist WHERE group_id = ?', (location_id,))
            partner_hash_list = await cursor.fetchall()
            partner_hash_list = partner_hash_list
            print(partner_hash_list)
            group_list = []
            for i in partner_hash_list:
                await cursor.execute('SELECT partner_group_id FROM partnerlist WHERE partner_hash = ?', (i[0],))
                partner_group_id = await cursor.fetchall()
                partner_group_id = partner_group_id[0][0]
                if partner_group_id == 'Группа не назначена':
                    partner_group_id = 0
                group_list.append(partner_group_id)
            return group_list
    except Exception as e:
        print(f'Error during getPartnerGroupByLocation({location_id}): {e}\n{traceback.format_exc()}')
        return None

async def removeLocationFromPartner(partner_hash, group_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("""
                DELETE FROM partnergrouplist
                WHERE partner_hash = ? AND group_id = ?
            """, (partner_hash, group_id))
            await connect.commit()
            return True
    except Exception as e:
        print(f'Error during removeLocationFromPartner({partner_hash}, {group_id}): {e}\n{traceback.format_exc()}')
        return False

async def generateHashCode():
    try:
        str1 = '123456789qwertyuiopasdfghjklzxcvbnmQWERTYUIOPASDFGHJKLZXCVBN'
        ls = list(str1)
        random.shuffle(ls)
        generated_hash_code = ''.join([random.choice(ls) for x in range(12)])
        return generated_hash_code
    except Exception as e:
        print(f'Error during generateHashCode(): {e}\n{traceback.format_exc()}')

async def addMessageToQueue(message_text, isAlbum, message_album, message_group):
    try:
        await deleteOldMessages()
        message_hash = await generateHashCode()
        message_time = datetime.now()
        message_time = message_time.strftime('%d.%m.%Y %H:%M:%S')
        if isAlbum:
            isAlbum = 1
        else:
            isAlbum = 0
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("INSERT INTO messagequeue (message_hash, message_text, message_isalbum, message_album, message_time,"
                                 " message_group) VALUES (?,?,?,?,?,?)",
                                 (message_hash, message_text, isAlbum, message_album, message_time, message_group))
            await connect.commit()
        return message_hash
    except Exception as e:
        print(f'Error during addMessageToQueue(): {e}\n{traceback.format_exc()}')

async def removeMessageFromQueue(message_hash):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM messagequeue WHERE message_hash = ?", (message_hash,))
            await connect.commit()
    except Exception as e:
        print(f'Error during removeMessageFromQueue({message_hash}): {e}\n{traceback.format_exc()}')

async def getMessageFromQueue(message_hash):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT * FROM messagequeue WHERE message_hash = ?", (message_hash,))
            result = await cursor.fetchone()
            return result
    except Exception as e:
        print(f'Error during getMessageFromQueue({message_hash}): {e}\n{traceback.format_exc()}')

async def deleteOldMessages():
    try:
        async with DatabaseConnection() as (connect, cursor):
            # Получаем текущую дату и время
            now = datetime.now()
            # Вычисляем дату и время 2 дня назад
            two_days_ago = now - timedelta(days=2)

            # Получаем все строки из таблицы messagequeue
            await cursor.execute("SELECT message_hash, message_time FROM messagequeue")
            rows = await cursor.fetchall()

            # Проходим по каждой строке и проверяем дату
            for row in rows:
                message_hash, message_time_str = row
                # Преобразуем строку даты и времени в объект datetime
                message_time = datetime.strptime(message_time_str, '%d.%m.%Y %H:%M:%S')

                # Проверяем, старше ли сообщение 2 дней
                if message_time < two_days_ago:
                    # Удаляем строку из таблицы
                    await cursor.execute("DELETE FROM messagequeue WHERE message_hash = ?", (message_hash,))

            # Сохраняем изменения
            await connect.commit()
    except Exception as e:
        print(f'Error during deleteOldMessages(): {e}\n{traceback.format_exc()}')

async def organizeCloseReportAnswer(closeReportDict, location):
    try:
        closeReportList = list(closeReportDict)
        closeReportLen = len(closeReportList)
        location_name = await getLocationNameById(location)
        answer_text = f'Отчёт о закрытии локации {location_name}:\n\n'
        for el in range(closeReportLen):
            current_status = closeReportDict[closeReportList[el]]
            current_status = '✅' if current_status == 'да' else '❌' if current_status == 'нет' else current_status
            current_string = f'{closeReportList[el]}: {current_status}\n'
            answer_text += current_string

        answer_text += f'\nФотографии прикреплены'
        return answer_text
    except Exception as e:
        print(f'Error during organizeCloseReportAnswer(closeReportDict, location): {e}\n{traceback.format_exc()}')

async def createMediaGroupFromList(media_list_, text = 'null'):
    try:
        media_group = []
        media_list = media_list_

        for msg in media_list:
            file_id = msg
            media_group.append(types.InputMediaPhoto(media=file_id))
        if len(media_list) == 0:
            return text, False
        if text != 'null':
            media_group[0].caption = text
        return media_group, True
    except Exception as e:
        print(f'Error during createMediaGroupFromList(): {e}\n{traceback.format_exc()}')

async def getLocationNameById(location_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("SELECT group_name FROM grouplist WHERE group_id = ?", (location_id,))
            result = await cursor.fetchone()
            result = result[0]
            return result
    except Exception as e:
        print(f'Error during getLocationNameById({location_id}): {e}\n{traceback.format_exc()}')
        return 'Локация не найдена в базе'

async def dellLocationByGroupId(group_id):
    try:
        async with DatabaseConnection() as (connect, cursor):
            await cursor.execute("DELETE FROM grouplist WHERE group_id = ?", (group_id,))
            await connect.commit()
            print(f'location {group_id} deleted')
    except Exception as e:
        print(f'Error during delLocationByGroupId({group_id}): {e}\n{traceback.format_exc()}')



