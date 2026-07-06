from os import getenv
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is not set in the enviroment variables. Please set it in the .env file.")
ADMIN_ID = getenv("ADMIN_ID", "XUI_202i")