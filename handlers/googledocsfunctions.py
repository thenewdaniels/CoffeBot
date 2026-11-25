from datetime import datetime, timedelta
import os
import traceback
import asyncio
import random
from gspread_asyncio import AsyncioGspreadClientManager
from google.oauth2.service_account import Credentials

from handlers.functions import getIngrList, get_time_from_db, get_group_name_by_id, getLocList, check_button_status

from config import tablet_link

week_day_str = {
    1: 'пн',
    2: 'вт',
    3: 'ср',
    4: 'чт',
    5: 'пт',
    6: 'сб',
    7: 'вс',
    0: 'вс'
}

credentials_list = [
    'credentials.json',
    #'credentialsadditional1.json',
    #'credentialsadditional2.json'
]

def get_creds():
    project_dir = os.path.dirname(os.path.dirname(__file__))
    current_credential = 0#random.randint(0,2)
    cred_path = os.path.join(project_dir, 'utils', credentials_list[current_credential])
    scopes = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
    return Credentials.from_service_account_file(cred_path, scopes=scopes)


def get_gspread_client(creds):
    return AsyncioGspreadClientManager(creds)


cached_client = None
cached_sh = None


async def get_cached_client():
    global cached_client
    if cached_client is None:
        client_manager = get_gspread_client(get_creds)
        cached_client = await client_manager.authorize()
    return cached_client


async def get_cached_sheet():
    global cached_sh
    if cached_sh is None:
        client = await get_cached_client()
        cached_sh = await client.open_by_key(tablet_link)
    return cached_sh


async def add_report(location, to_value, cheki_value, week_day, current_hour):
    header_col_index_list_begin = {
        7: 'B',
        8: 'K',
        9: 'T',
        10: 'AC',
        11: 'AL',
        12: 'AU',
        13: 'BD',
        14: 'BM',
        15: 'BV'
    }
    header_col_index_list_end = {
        7: 'J',
        8: 'S',
        9: 'AB',
        10: 'AK',
        11: 'AT',
        12: 'BC',
        13: 'BL',
        14: 'BU',
        15: 'CD'
    }
    try:

        '''client_manager = get_gspread_client(get_creds)
        client = await client_manager.authorize()
        sh = await client.open_by_key(tablet_link)'''
        sh = await get_cached_sheet()

        week_day_name = week_day_str[week_day]
        current_hour_to_index = current_hour
        col_index_add = (current_hour - 7) * 9

        if current_hour == 13:
            current_hour_sheet = '16'
        elif current_hour == 14:
            current_hour_sheet = '19'
        elif current_hour == 15:
            current_hour_sheet = '22'
        else:
            current_hour_sheet = str(current_hour)

        hour_sheet, plans_sheet, previous_day_sheet, worksheet = await asyncio.gather(
            sh.worksheet(current_hour_sheet),
            sh.worksheet("планы"),
            sh.worksheet(week_day_str[week_day - 1]),
            sh.worksheet(week_day_name)
        )

        # Получаем данные для диапазонов
        hour_sheet_data, plans_data, previous_day_data = await asyncio.gather(
            hour_sheet.get_values(value_render_option='UNFORMATTED_VALUE'),
            plans_sheet.get_values(value_render_option='UNFORMATTED_VALUE'),
            previous_day_sheet.get_values(value_render_option='UNFORMATTED_VALUE')
        )


        def safe_float(value):
            try:
                return float(str(value).replace(',', '.'))
            except (ValueError, TypeError):
                return 0.0

        def find_value_by_name(data, name, col_index):
            for row in data:
                if row[0] == name:
                    return safe_float(row[col_index] if len(row) > col_index and row[col_index] != '' else 0)
            return 0.0

        '''def find_value_by_name_goal(data, name, col_index):
            ans = []
            it = 0
            for row in data:
                if row[0] == name:
                    if it == 0:
                        ans.append(safe_float(row[week_day]))
                        it += 1
                        continue
                    if it == 1:
                        ans.append(safe_float(row[col_index + 1]))
                        it += 1
                        return ans
            return [0, 0]'''

        def find_value_by_name_goal(data, name, col_index):
            filtered_rows = [row for row in data if row[0] == name]
            if len(filtered_rows) < 2:
                return [0, 0]
            first_value = safe_float(filtered_rows[0][week_day])
            second_value = safe_float(filtered_rows[1][col_index + 1])

            return [first_value, second_value]

        if int(to_value) != 0:
            to_value = safe_float(to_value)
            if not to_value:
                print(f'validate error during add_report')
                return 'validate error'
        else:
            to_value = int(to_value)
        if int(cheki_value) != 0:
            cheki_value = safe_float(cheki_value)
            if not cheki_value:
                print(f'validate error during add_report')
                return 'validate error'
        else:
            cheki_value = int(cheki_value)

        # Найти местоположение один раз
        location_cell = await worksheet.find(location)
        current_row = location_cell.row

        # Оптимизация работы с данными
        lw_value = find_value_by_name(hour_sheet_data, location, week_day)
        previous_to_value = find_value_by_name(previous_day_data, location, col_index_add + 1)

        plan_value, weight_value = find_value_by_name_goal(plans_data, location, current_hour - 7)

        f_value = round(plan_value * weight_value, -2)

        # Расчеты
        g_value = to_value / lw_value - 1 if lw_value else 0
        h_value = to_value / previous_to_value - 1 if previous_to_value else 0
        i_value = to_value / f_value if f_value else 0
        j_value = to_value / cheki_value if cheki_value else 0

        # Подготовка данных для обновления
        cells = await worksheet.range(
            f'{header_col_index_list_begin[current_hour_to_index]}{current_row}:{header_col_index_list_end[current_hour_to_index]}{current_row}')
        values = [to_value, cheki_value, lw_value, previous_to_value, f_value, g_value, h_value, i_value, j_value]
        for i, cell in enumerate(cells):
            cell.value = values[i]

        await worksheet.update_cells(cells)

        # Формирование ответа
        answer = {
            'to_value': to_value,
            'cheki_value': cheki_value,
            'goal_value': int(f_value),
            'goal_progress': round(i_value * 100),
            'atv_value': round(j_value),
            'd2d_value': round(h_value * 100),
            'w2w_value': round(g_value * 100),
        }
        return answer

    except Exception as e:
        print(f'Error during googledocsfunctions/add_report() {e}')
        print(traceback.format_exc())
        return 'unknown error'


async def asyncioRunAddReport(location, to_value, cheki_value, week_day, current_hour):
    try:
        result = await add_report(location, to_value, cheki_value, week_day, current_hour)
        return result
    except Exception as e:
        text = "asyncio run error"
        print(f"Error during asyncioRunAddReport: {e}\n{traceback.format_exc()}")
        return text


async def addIngredientsHeader(inputs):
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWZYZ'
    hours_list = ['14:00']
    ingrList = await getIngrList()
    ingredients_list = ingrList.split('#@#')
    ingredients_list.append('Комментарий')
    try:
        '''client_manager = get_gspread_client(get_creds)
        client = await client_manager.authorize()
        sh = await client.open_by_key(tablet_link)'''

        sh = await get_cached_sheet()

        worksheet = await sh.worksheet('Ингредиенты')  #

        range_to_clear = 'B1:P150'  # Задайте нужный диапазон
        if inputs:
            await worksheet.batch_clear([range_to_clear])

        current_hour = datetime.now().hour
        hour = current_hour

        if 8 <= current_hour < 10:
            hour = '8:00'
        elif 10 <= current_hour < 12:
            hour = '10:00'
        elif 12 <= current_hour < 14:
            hour = '12:00'
        elif 14 <= current_hour < 16:
            hour = '14:00'
        elif 16 <= current_hour < 18:
            hour = '16:00'
        elif 18 <= current_hour < 20:
            hour = '18:00'
        elif 20 <= current_hour or current_hour < 8:
            hour = '20:00'

        for el in range(len(hours_list)):
            text_for_header = hour
            col_index = el * len(ingredients_list) + 2
            col_merge_ingex = (el + 1) * len(ingredients_list)
            await worksheet.merge_cells(f'{alphabet[col_index - 1]}1:{alphabet[col_merge_ingex]}1')
            await worksheet.update_cell(1, col_index, text_for_header)
            for i in range(len(ingredients_list)):
                text_for_cell = str(ingredients_list[i])
                col_index_ingr = col_index + i
                await worksheet.update_cell(2, col_index_ingr, text_for_cell)
    except Exception as e:
        print(f'Error during googledocsfunctions/addIngredientsHeader() {e}\n{traceback.format_exc()}')
        return 'unknown error'


async def addIngredients(location, ingrDict):
    col_index_list = {
        1: 'A',
        2: 'B',
        3: 'C',
        4: 'D',
        5: 'E',
        6: 'F',
        7: 'G',
        8: 'H',
        9: 'I',
        10: 'J',
        11: 'K',
        12: 'L',
        13: 'M',
        14: 'N',
        15: 'O',
        16: 'P',
    }
    try:
        '''client_manager = get_gspread_client(get_creds)
        client = await client_manager.authorize()
        sh = await client.open_by_key(tablet_link)'''

        sh = await get_cached_sheet()

        worksheet = await sh.worksheet('Ингредиенты')

        location_cell = await worksheet.find(location)
        current_row = location_cell.row

        ingrList = list(ingrDict)

        cells = await worksheet.range(
            f'B{current_row}:{col_index_list[len(ingrList) + 1]}{current_row}')
        values = []
        no_comment = True
        for i in range(len(ingrList)):
            if ingrList[i] == 'Комментарий':
                values.append(ingrDict[ingrList[i]])
                no_comment = False
                continue
            values.append("✅" if ingrDict[ingrList[i]] else "❌" if ingrDict[ingrList[i]] == 0 else "null")
        if no_comment:
            values.append('ㅤ')
        while len(cells) > len(values):
            values.append(' ')

        for i, cell in enumerate(cells):
            cell.value = values[i]

        await worksheet.update_cells(cells)
        '''
        for el in range(len(ingrList)):
            current_col = el + 2 + ((hour - 1) * len(ingrList))
            if ingrList[el] == 'Комментарий':
                await worksheet.update_cell(current_row, current_col, ingrDict[ingrList[el]])
                continue
            # await worksheet.update_cell(current_row, current_col, "✅" if ingrDict[ingrList[el]] else "❌")
            await worksheet.update_cell(current_row, current_col, "✅" if ingrDict[ingrList[el]] else "❌" if ingrDict[
                                                                                                                ingrList[
                                                                                                                    el]] == 0 else "null")
        '''
    except Exception as e:
        print(f'Error during googledocsfunctions/addIngredients {e}\n{traceback.format_exc()}')
        return "unknown error"


async def should_delete_report(current_time_str, last_report_time_str):
    week_day_str = {
        1: 'пн',
        2: 'вт',
        3: 'ср',
        4: 'чт',
        5: 'пт',
        6: 'сб',
        7: 'вс',
        0: 'вс'
    }
    try:
        current_time = datetime.strptime(current_time_str, '%d.%m.%y %H:%M')
        last_report_time = datetime.strptime(last_report_time_str, '%d.%m.%y %H:%M')

        report_hours = [7, 12, 16, 19, 22]

        for i in range(len(report_hours)):
            report_time = current_time.replace(hour=report_hours[i], minute=0, second=0, microsecond=0)
            if report_hours[i] == 22:
                next_report_time = report_time + timedelta(hours=9)  # Следующий отчет в 7:00 следующего дня
            else:
                next_report_time = report_time + timedelta(
                    hours=(report_hours[(i + 1) % len(report_hours)] - report_hours[i]))

            if report_time <= current_time < next_report_time:
                previous_report_time = current_time.replace(hour=report_hours[i - 1], minute=0, second=0,
                                                            microsecond=0) if i > 0 else (
                        current_time - timedelta(hours=(24 - report_hours[-1] + report_hours[0])))

                if last_report_time < previous_report_time:
                    if report_hours[i] == 7 and current_time.hour <= 7:
                        previous_day = current_time - timedelta(days=1)
                        previous_week_day = week_day_str[previous_day.weekday() + 1]
                        return True, previous_week_day  # Отчет не был заполнен вовремя, нужно удалить
                    else:
                        return True, week_day_str[
                            current_time.weekday() + 1]  # Отчет не был заполнен вовремя, нужно удалить

                break
        return False, None  # Отчет был заполнен вовремя, не нужно удалять
    except Exception as e:
        print(f'Error during googledocsfunctions/should_delete_report {e}\n{traceback.format_exc()}')


async def check_report():
    time_report_list = {
        7: 22,
        # 8: 7,
        # 9: 8,
        # 10: 9,
        # 11: 10,
        # 12: 11,
        12: 7,
        16: 12,
        19: 16,
        22: 19,
    }
    try:
        if await check_button_status('should_delete') == 'Not':
            return
        loc_list = await getLocList()
        for el in loc_list:
            last_report_time = await get_time_from_db(el[0])
            now = datetime.now()
            formatted_now = now.strftime('%d.%m.%y %H:00')
            # formatted_now = '30.07.24 16:00'
            should_delete, week_day = await should_delete_report(formatted_now, last_report_time)
            from main import logger
            logger.warning(
                f'{datetime.now()}: CHECK_REPORT WARNING: location {el}, is should_delete: {should_delete, week_day}')
            if should_delete:
                loc_name = await get_group_name_by_id(el[0])
                hour = formatted_now.split(' ')[1].split(':')[0]
                hour = time_report_list[int(hour)]
                await delete_unfilled_report(loc_name, week_day, hour)
                logger.warning(
                    f'{datetime.now()}: CHECK_REPORT WARNING: location loc_name {loc_name} will be deleted. week_day: {week_day}, hour: {hour}')

    except Exception as e:
        print(f'error during googledocsfunctions/check_report: {e}\n{traceback.format_exc()}')
        return 'unknown error'


async def delete_unfilled_report(location, week_day, hour):
    header_col_index_list_begin = {
        7: 'B',
        8: 'K',
        9: 'T',
        10: 'AC',
        11: 'AL',
        12: 'AU',
        16: 'BD',
        19: 'BM',
        22: 'BV'
    }
    header_col_index_list_end = {
        7: 'J',
        8: 'S',
        9: 'AB',
        10: 'AK',
        11: 'AT',
        12: 'BC',
        16: 'BL',
        19: 'BU',
        22: 'CD'
    }
    try:
        '''client_manager = get_gspread_client(get_creds)
        client = await client_manager.authorize()
        sh = await client.open_by_key(tablet_link)'''

        sh = await get_cached_sheet()

        worksheet = await sh.worksheet(week_day)

        location_cell = await worksheet.find(location)
        current_row = location_cell.row
        current_col_begin = header_col_index_list_begin[hour]
        current_col_end = header_col_index_list_end[hour]

        range_to_clear = f'{current_col_begin}{current_row}:{current_col_end}{current_row}'
        await worksheet.batch_clear([range_to_clear])

    except Exception as e:
        tb_str = traceback.format_exc()
        print(f'error during googledocsfunctions/delete_unfilled_report: {e}\n{tb_str}')
        return 'unknown error'
