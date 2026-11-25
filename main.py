import asyncio
import logging
import traceback
from logging.handlers import RotatingFileHandler
import pytz
import sys
from aiogram import Bot, Dispatcher


from datetime import datetime

from utils.scheduler_config import scheduler
from apscheduler.triggers.date import DateTrigger

from handlers import start, quizavailable, quizreport, getchatid, chatfunc, locationsfunc, adminmenu, notificationsmenu, \
    notifsettingshandler, notifkeyboardmenu, providersettings, providerhandler, partnerhandler, queuehandler, \
    quizclosereport, locationsdell
from handlers.functions import scheduled_report_message, scheduled_available_message, get_all_notifs, \
    sheduled_notification_once, sheduled_notification
from handlers.googledocsfunctions import addIngredientsHeader, check_report
from utils.states import quizCloseReport

file_handler = RotatingFileHandler(
    'app.log',  # Имя файла лога
    maxBytes=50 * 1024 * 1024,  # Максимальный размер файла (5 MB)
    backupCount=5,  # Количество резервных файлов
    encoding='utf-8'
)
file_handler.setLevel(logging.INFO)  # Уровень логирования для файла
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)  # Уровень логирования для консоли
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

# Настройка корневого логгера
logging.basicConfig(
    level=logging.INFO,  # Уровень логирования
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',  # Формат сообщений
    handlers=[file_handler, console_handler]  # Обработчики
)

# Примеры использования
logger = logging.getLogger(__name__)


class StreamToLogger(object):
    def __init__(self, logger):
        self.logger = logger
        self.terminal = sys.stdout

    def write(self, message):
        if message != '\n':  # игнорировать пустые строки
            self.logger.info(message.strip())

    def flush(self):
        pass  # необходим для совместимости с Python 3


# Перенаправление stdout и stderr
sys.stdout = StreamToLogger(logging.getLogger('stdout'))
sys.stderr = StreamToLogger(logging.getLogger('stderr'))


def log_exception(exc_type, exc_value, exc_traceback):
    logging.getLogger().warning(
        "Произошло исключение",
        exc_info=(exc_type, exc_value, exc_traceback)
    )


sys.excepthook = log_exception


def log_exception(exc_type, exc_value, exc_traceback):
    logging.getLogger().warning(
        "Произошло исключение",
        exc_info=(exc_type, exc_value, exc_traceback)
    )

from aiogram.client.session.aiohttp import AiohttpSession
from config import TOKEN, is_run_with_proxy, proxy_url_str

if is_run_with_proxy:
    proxy_url = proxy_url_str
    session = AiohttpSession(proxy=proxy_url)

    bot = Bot(token=TOKEN, session=session)
    dp = Dispatcher()
else:
    bot = Bot(token=TOKEN)
    dp = Dispatcher()


# ------------------------ main handlers ---------------------------------


# ------------------------ main functions ---------------------------------
async def time_manager():
    try:
        scheduler.start()

        time_list_report = [7, 12, 16, 19, 22]
        time_list_available = [8, 10, 12, 14, 16, 18, 20]
        time_list_refill_header = [8, 10, 12, 14, 16, 18, 20]
        time_list_to_check_report = [7, 12, 16, 19, 22]

        await notif_manager()

        for el in time_list_report:
            scheduler.add_job(scheduled_report_message, 'cron', hour=el, minute=0, args=[bot])
        for el in time_list_available:
            scheduler.add_job(scheduled_available_message, 'cron', hour=el, minute=0, args=[bot])
        for el in time_list_refill_header:
            scheduler.add_job(addIngredientsHeader, 'cron', hour=el, minute=0, args=[1])
        for el in time_list_to_check_report:
            scheduler.add_job(check_report, 'cron', hour=el, minute=0)


    except Exception as e:
        print(f'Error during time_manager(): {e}')


async def notif_manager():
    try:
        notifs = await get_all_notifs()
        for el in notifs:
            task = el[4]
            if task.startswith('once_') and el[5] == 'on':
                _, date_str = task.split('_')
                moscow_tz = pytz.timezone('Europe/Moscow')

                execute_time = moscow_tz.localize(
                    datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                )
                #execute_time = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                scheduler.add_job(sheduled_notification_once, DateTrigger(run_date=execute_time), args=[el[3]], id=str(el[0]))
            elif task.startswith('settings') and el[5] == 'on':
                prompt = task.split('_')
                if prompt[1] == 'hour':
                    el_minute = int(prompt[2])
                    scheduler.add_job(sheduled_notification, 'cron', minute=el_minute, args=[el[3]], id=str(el[0]))
                elif prompt[1] == 'day':
                    el_hour = int(prompt[2].split(':')[0])
                    el_minute = int(prompt[2].split(':')[1])
                    scheduler.add_job(sheduled_notification, 'cron', hour=el_hour, minute=el_minute, args=[el[3]],
                                      id=str(el[0]))
                elif prompt[1] == 'week':
                    weekDay = prompt[2][:3]
                    el_hour = int(prompt[3].split(":")[0])
                    el_minute = int(prompt[3].split(":")[1])
                    scheduler.add_job(sheduled_notification, 'cron', day_of_week=weekDay, hour=el_hour,
                                      minute=el_minute, args=[el[3]], id=str(el[0]))
                elif prompt[1] == 'month':
                    el_day = int(prompt[2])
                    el_hour = int(prompt[3].split(":")[0])
                    el_minute = int(prompt[3].split(":")[1])
                    scheduler.add_job(sheduled_notification, 'cron', day=el_day, hour=el_hour, minute=el_minute,
                                      args=[el[3]], id=str(el[0]))

    except Exception as e:
        print(f'Error during notif_manager: {e}\n{traceback.format_exc()}')


# ------------------------ start polling ---------------------------------
async def main():

    dp.include_routers(
        start.router,
        quizavailable.router,
        quizreport.router,
        getchatid.router,
        chatfunc.router,
        locationsfunc.router,
        adminmenu.router,
        notificationsmenu.router,
        notifsettingshandler.router,
        notifkeyboardmenu.router,
        providersettings.router,
        providerhandler.router,
        partnerhandler.router,
        queuehandler.router,
        quizclosereport.router,
        locationsdell.router,
    )

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


import asyncio
import logging
import sys
import traceback

def handle_exception(loop, context):
    logging.error(f"UNHANDLED LOOP ERROR: {context}")
    if "exception" in context:
        logging.error("".join(traceback.format_exception(
            type(context["exception"]),
            context["exception"],
            context["exception"].__traceback__
        )))

async def runner():
    try:
        logging.info("=== BOT STARTING ===")

        logging.info("Bot created successfully")

        # запускаем scheduler отдельно и логируем
        logging.info("Starting scheduler task...")
        asyncio.create_task(time_manager())

        dp.include_routers(
            start.router,
            quizavailable.router,
            quizreport.router,
            getchatid.router,
            chatfunc.router,
            locationsfunc.router,
            adminmenu.router,
            notificationsmenu.router,
            notifsettingshandler.router,
            notifkeyboardmenu.router,
            providersettings.router,
            providerhandler.router,
            partnerhandler.router,
            queuehandler.router,
            quizclosereport.router,
            locationsdell.router,
        )

        logging.info("Routers loaded")

        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("Webhook cleared")

        logging.info("START POLLING...")
        await dp.start_polling(bot)

    except Exception as e:
        logging.error("🔥 FATAL ERROR IN BOT STARTUP")
        logging.error(traceback.format_exc())

if __name__ == "__main__":
    logging.getLogger().setLevel(logging.DEBUG)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    loop.set_exception_handler(handle_exception)

    try:
        loop.run_until_complete(runner())
    except Exception as e:
        logging.error("💥 CRITICAL FAILURE (loop crashed)")
        logging.error(traceback.format_exc())
    finally:
        logging.info("EVENT LOOP CLOSED")
