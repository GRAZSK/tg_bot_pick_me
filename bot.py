import asyncio
import logging
from aiogram import Bot, Dispatcher  
from aiogram.client.default import DefaultBotProperties  # ← было aiogram. client.defult
from aiogram.enums import ParseMode

from config import BOT_TOKEN  
import handlers

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'  
)
logger = logging.getLogger(__name__)

async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML) 
    )

    dp = Dispatcher()  # ← было Dispather

    dp.include_router(handlers.router)

    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("бот запущен")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()  

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("бот остановлен") 