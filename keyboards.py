from typing import Any, Dict

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


# Тексты кнопок.
# Импортируй их в handlers.py, чтобы текст кнопок и фильтры всегда совпадали.
MENU_ADD = "Добавить задачу"
MENU_TASKS = "Мои Задачи"
MENU_HELP = "Помощь"
MENU_CANCEL = "Отмена"

# Префиксы callback_data.
CB_TASK = "task_"
CB_DONE = "done_"
CB_DELETE = "delete_"
CB_BACK = "back_to_tasks"


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """
    Основная клавиатура, которая будет находиться под полем ввода.
    """
    builder = ReplyKeyboardBuilder()

    builder.button(text=MENU_ADD)
    builder.button(text=MENU_TASKS)
    builder.button(text=MENU_HELP)

    # 2 кнопки в первом ряду, 1 во втором.
    builder.adjust(2, 1)

    return builder.as_markup(resize_keyboard=True)


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """
    Клавиатура для отмены текущего действия.
    Например, когда пользователь добавляет задачу.
    """
    builder = ReplyKeyboardBuilder()

    builder.button(text=MENU_CANCEL)
    builder.adjust(1)

    return builder.as_markup(resize_keyboard=True)


def _trim_text(text: str, limit: int = 40) -> str:
    """
    Обрезает текст для кнопки.

    Telegram не любит слишком длинные кнопки.
    Также заменяем переносы строк на пробелы, чтобы кнопка выглядела аккуратно.
    """
    text = " ".join(text.split())

    if len(text) <= limit:
        return text

    return text[: limit - 1].rstrip() + "…"


def get_inline_tasks_keyboard(tasks: Dict[int, Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Инлайн-клавиатура со списком задач.
    """
    builder = InlineKeyboardBuilder()

    for task_id, task in tasks.items():
        status = "✅" if task["done"] else "⏳"
        button_text = f"{task_id}. {_trim_text(task['text'])} {status}"

        builder.button(
            text=button_text,
            callback_data=f"{CB_TASK}{task_id}",
        )

    builder.adjust(1)

    return builder.as_markup()


def get_task_actions_markup(task_id: int) -> InlineKeyboardMarkup:
    """
    Инлайн-кнопки для управления конкретной задачей.
    """
    builder = InlineKeyboardBuilder()

    builder.button(text="✅ Выполнено", callback_data=f"{CB_DONE}{task_id}")
    builder.button(text="🗑 Удалить", callback_data=f"{CB_DELETE}{task_id}")
    builder.button(text="⬅️ Назад к списку", callback_data=CB_BACK)

    builder.adjust(2, 1)

    return builder.as_markup()