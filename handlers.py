import html
from typing import Any, Dict, Optional, Tuple

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import keyboards as kb
import database as db  # ← ВАЖНО: добавили импорт базы данных
from keyboards import (
    CB_BACK,
    CB_DELETE,
    CB_DONE,
    CB_TASK,
    MENU_ADD,
    MENU_CANCEL,
    MENU_HELP,
    MENU_TASKS,
)

router = Router()


class TaskStates(StatesGroup):
    waiting_for_task_name = State()


HELP_TEXT = (
    "<b>Справка</b>\n\n"
    "<b>/start</b> - начать работу с ботом\n"
    "<b>/add</b> - создать новое задание\n"
    "<b>/tasks</b> - посмотреть мои задачи\n"
    "<b>/help</b> - показать эту справку\n\n"
    "Также можно пользоваться кнопками внизу."
)

START_TEXT = (
    "Привет, {name}! Я PickMe бот.\n\n"
    "Вот что я могу:\n"
    "<b>/add</b> - создать новое задание\n"
    "<b>/tasks</b> - посмотреть мои задачи\n"
    "<b>/help</b> - показать справку\n\n"
    "Выбери действие ниже 👇"
)


# --------------------------------------------------
# Вспомогательные функции
# --------------------------------------------------

def escape_html(text: str) -> str:
    """Экранирует HTML-символы."""
    return html.escape(text or "")


def tasks_list_text(tasks: Dict[int, Dict[str, Any]]) -> str:
    """Текст для сообщения со списком задач."""
    done = sum(1 for task in tasks.values() if task["done"])
    total = len(tasks)

    return (
        f"<b>Мои задачи</b> ({done}/{total} выполнено)\n\n"
        "Нажми на задачу, чтобы открыть её."
    )


def task_detail_text(task_id: int, task: Dict[str, Any]) -> str:
    """Текст карточки конкретной задачи."""
    status = "выполнена" if task["done"] else "не выполнена"

    return (
        f"<b>Задача №{task_id}</b>\n\n"
        f"{escape_html(task['text'])}\n\n"
        f"<b>Статус:</b> {status}"
    )


async def get_tasks_view(user_id: int) -> Tuple[str, Any]:
    """
    Возвращает текст и клавиатуру для списка задач.
    Теперь эта функция асинхронная, так как обращается к БД.
    """
    tasks = await db.get_tasks(user_id)  # ← Получаем задачи из SQLite

    if not tasks:
        return (
            "Пока нет задач.\nНажми «Добавить задачу», чтобы создать первую.",
            kb.get_main_keyboard(),
        )

    return tasks_list_text(tasks), kb.get_inline_tasks_keyboard(tasks)


def parse_task_id(callback_data: str, prefix: str) -> Optional[int]:
    """Безопасно получает task_id из callback_data."""
    if not callback_data.startswith(prefix):
        return None

    try:
        return int(callback_data[len(prefix):])
    except ValueError:
        return None


async def edit_callback_message(
    callback: CallbackQuery,
    text: str,
    reply_markup: Optional[Any] = None,
) -> bool:
    """Редактирует сообщение, из которого пришёл callback."""
    if callback.message is None:
        await callback.answer("Сообщение недоступно. Открой бота заново.", show_alert=True)
        return False

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=reply_markup,
    )

    return True


# --------------------------------------------------
# Основные команды
# --------------------------------------------------

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()

    if message.from_user is None:
        return

    # get_user_data больше не нужен, база создаст пользователя сама при первой задаче
    
    await message.answer(
        START_TEXT.format(name=escape_html(message.from_user.first_name)),
        parse_mode="HTML",
        reply_markup=kb.get_main_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == MENU_HELP)
async def cmd_help(message: Message):
    await message.answer(HELP_TEXT, parse_mode="HTML")


@router.message(Command("add"))
@router.message(F.text == MENU_ADD)
async def add_task_start(message: Message, state: FSMContext):
    await state.set_state(TaskStates.waiting_for_task_name)

    await message.answer(
        "Отправь мне текст задачи.\n\n"
        "<i>Пример: Купить молоко</i>",
        parse_mode="HTML",
        reply_markup=kb.get_cancel_keyboard(),
    )


@router.message(Command("tasks"))
@router.message(F.text == MENU_TASKS)
async def show_tasks(message: Message, state: FSMContext):
    await state.clear()

    # Добавили await, так как get_tasks_view теперь асинхронная
    text, markup = await get_tasks_view(message.from_user.id)

    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=markup,
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()

    if current_state is None:
        await message.answer("Сейчас нечего отменять.")
        return

    await state.clear()

    await message.answer(
        "Действие отменено.",
        reply_markup=kb.get_main_keyboard(),
    )


# --------------------------------------------------
# FSM: добавление задачи
# --------------------------------------------------

@router.message(TaskStates.waiting_for_task_name, F.text == MENU_CANCEL)
async def cancel_add_task(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Добавление задачи отменено.",
        reply_markup=kb.get_main_keyboard(),
    )


@router.message(
    TaskStates.waiting_for_task_name,
    F.text,
    ~F.text.startswith("/"),
)
async def add_task_finish(message: Message, state: FSMContext):
    text = (message.text or "").strip()

    if not text:
        await message.answer(
            "Текст задачи не может быть пустым.\n"
            "Попробуй ещё раз или нажми «Отмена».",
            reply_markup=kb.get_cancel_keyboard(),
        )
        return

    # ← ГЛАВНОЕ ИЗМЕНЕНИЕ: сохраняем задачу в БД
    task_id = await db.add_task(message.from_user.id, text)

    await state.clear()

    await message.answer(
        f"<b>Задача добавлена!</b>\n\n"
        f"Текст: {escape_html(text)}",
        parse_mode="HTML",
        reply_markup=kb.get_main_keyboard(),
    )


@router.message(TaskStates.waiting_for_task_name)
async def add_task_invalid(message: Message):
    await message.answer(
        "Пожалуйста, отправь задачу текстом или нажми «Отмена».",
        reply_markup=kb.get_cancel_keyboard(),
    )


# --------------------------------------------------
# Callback-обработчики задач
# --------------------------------------------------

@router.callback_query(F.data.startswith(CB_TASK))
async def open_task(callback: CallbackQuery):
    task_id = parse_task_id(callback.data, CB_TASK)

    if task_id is None:
        await callback.answer("Некорректный формат задачи.", show_alert=True)
        return

    # ← Получаем одну задачу из БД
    task = await db.get_task(callback.from_user.id, task_id)

    if task is None:
        await callback.answer("Задача не найдена.", show_alert=True)
        return

    if not await edit_callback_message(
        callback,
        task_detail_text(task_id, task),
        kb.get_task_actions_markup(task_id),
    ):
        return

    await callback.answer()


@router.callback_query(F.data.startswith(CB_DONE))
async def mark_done(callback: CallbackQuery):
    task_id = parse_task_id(callback.data, CB_DONE)

    if task_id is None:
        await callback.answer("Некорректный формат задачи.", show_alert=True)
        return

    # ← Отмечаем задачу выполненной в БД
    task = await db.mark_task_done(callback.from_user.id, task_id)

    if task is None:
        await callback.answer("Задача не найдена.", show_alert=True)
        return

    if not await edit_callback_message(
        callback,
        task_detail_text(task_id, task),
        kb.get_task_actions_markup(task_id),
    ):
        return

    await callback.answer("Задача выполнена!")


@router.callback_query(F.data.startswith(CB_DELETE))
async def delete_task(callback: CallbackQuery):
    task_id = parse_task_id(callback.data, CB_DELETE)

    if task_id is None:
        await callback.answer("Некорректный формат задачи.", show_alert=True)
        return

    # ← Удаляем задачу из БД
    deleted = await db.delete_task(callback.from_user.id, task_id)

    if not deleted:
        await callback.answer("Задача не найдена.", show_alert=True)
        return

    text, markup = await get_tasks_view(callback.from_user.id)

    if not await edit_callback_message(callback, text, markup):
        return

    await callback.answer("Задача удалена.")


@router.callback_query(F.data == CB_BACK)
async def back_to_tasks(callback: CallbackQuery):
    text, markup = await get_tasks_view(callback.from_user.id)

    if not await edit_callback_message(callback, text, markup):
        return

    await callback.answer()