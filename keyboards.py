from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def get_start_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с командами для /start"""
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Добавить задачу", callback_data="cmd_add")
    builder.button(text="📋 Мои задачи", callback_data="cmd_tasks")
    builder.button(text="❓ Помощь", callback_data="cmd_help")
    builder.adjust(1)  # Одна кнопка в ряд
    return builder.as_markup() 


def get_main_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="Добавить Задачу"))  # ← должно совпадать с F.text
    builder.add(KeyboardButton(text="Мои Задачи"))        # ← должно совпадать с F.text
    builder.add(KeyboardButton(text="Помощь"))
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)

def get_inline_keyboard(tasks: dict) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for task_id, task_data in tasks.items():
        status = "✅" if task_data['done'] else "⏳"
        builder.button(
            text=f"{task_id}: {task_data['text'][:30]}... {status}",
            callback_data=f"task_{task_id}"
        )
    builder.adjust(1)
    return builder.as_markup()

def get_task_actions(task_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Выполнено", callback_data=f"done_{task_id}")
    builder.button(text="🗑️ Удалить", callback_data=f"delete_{task_id}")
    builder.button(text="🔙 Назад", callback_data=f"back_{task_id}")
    builder.adjust(2, 1)
    return builder.as_markup()