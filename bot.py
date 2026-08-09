import asyncio
import logging
from aiogram import Bot, Dispatcher  
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN  
import handlers
import database as db  

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'  
)
logger = logging.getLogger(__name__)

async def main():
    # 1. СНАЧАЛА инициализируем базу данных (создаем таблицы, если их нет)
    await db.init_db()
    logger.info("База данных успешно инициализирована")

    # 2. Создаем бота с настройками по умолчанию (HTML-разметка)
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML) 
    )

    # 3. Создаем диспетчер и подключаем роутер из handlers.py
    dp = Dispatcher()  
    dp.include_router(handlers.router)

    # 4. Удаляем вебхук (чтобы не было конфликтов) и запускаем поллинг
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Бот запущен и готов к работе!")

    try:
        await dp.start_polling(bot)
    finally:
        # 5. Корректно закрываем сессию при остановке бота
        await bot.session.close()
        logger.info("Сессия бота закрыта")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен вручную (Ctrl+C)")