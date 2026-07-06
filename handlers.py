from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
import keyboards as kb

router = Router()

user_tasks = {}

class TaskStates(StatesGroup):
    waiting_for_task_name = State()

@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    
    if user_id not in user_tasks:
        user_tasks[user_id] = {}
    
    await message.answer(
        f"Приветик, {message.from_user.first_name}! Я PickMe бот \n\n"
        "Вот что я могу:\n"
        " <b>/add</b> - создать новое задание\n"
        " <b>/tasks</b> - посмотреть мои задачи\n"
        " <b>/help</b> - показать справку\n\n"
        "Выбери действие ниже 👇",
        parse_mode="HTML",
        reply_markup=kb.get_start_keyboard()  # ← Добавляем клавиатуру с кнопками
    )
  

@router.message(Command("help"))
@router.message(F.text == "Помощь")
async def cmd_help(message: Message):
    help_text = (
        "<b>Это всё, что я могу сделать:</b>\n\n"
        "<b>/start</b> - начать работу с ботом\n"
        "<b>/help</b> - показать эту справку\n"
        "<b>/add</b> - создать новое задание\n\n"
        "trala leylo"
    )
    await message.answer(help_text, parse_mode="HTML")



@router.message(Command("add"))
@router.message(F.text == "Добавить Задачу")
async def add_task_start(message: Message, state: FSMContext):
    await state.set_state(TaskStates.waiting_for_task_name)
    await message.answer(
        "send me text : \n\n"
        "<i>for exempel : buy femboy futa house</i>",
        parse_mode="HTML"
    )

@router.message(TaskStates.waiting_for_task_name)  
async def add_task_finish(message: Message, state: FSMContext):
    user_id = message.from_user.id
    task_text = message.text

    if user_tasks[user_id]:
        task_id = max(user_tasks[user_id].keys()) + 1  
    else:
        task_id = 1

    user_tasks[user_id][task_id] = {
        "text": task_text,
        "done": False
    }

    await state.clear()
    await message.answer(
        f"task complete\n\n"
        f"{task_text}",
        reply_markup=kb.get_main_keyboard()  
    )

@router.message(F.text == "Мои Задачи")  
async def show_tasks(message: Message):
    user_id = message.from_user.id

    if not user_tasks.get(user_id):
        await message.answer(
            "пока нету задач \n\n"
            "нажми на плюсик чтобы создать первую задачу!"
        )
        return
    
    total = len(user_tasks[user_id])
    done = sum(1 for t in user_tasks[user_id].values() if t["done"])

    await message.answer(
        f"<b>your tasks</b> ({done}/{total} done) : \n\n"
        "<i>push on task</i>",
        reply_markup=kb.get_inline_keyboard(user_tasks[user_id]),  
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("task_"))
async def task_actions(callback: CallbackQuery):
    task_id = int(callback.data.split("_")[1])
    user_id = callback.from_user.id

    task = user_tasks.get(user_id, {}).get(task_id)
    if not task:
        await callback.answer("ну и где задача?", show_alert=True)
        return
    
    status = "complete" if task["done"] else "not done"

    await callback.message.edit_text(
        f"<b>задача #{task_id}</b>\n\n"
        f"{task['text']}\n\n"
        f"статус: {status}",
        reply_markup=kb.get_task_actions(task_id),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("done_"))
async def mark_done(callback: CallbackQuery):
    task_id = int(callback.data.split("_")[1])
    user_id = callback.from_user.id
    user_tasks[user_id][task_id]["done"] = True

    await callback.message.edit_text(
        f"task complete!\n\n"
        f"{user_tasks[user_id][task_id]['text']}",
        reply_markup=kb.get_task_actions(task_id),
        parse_mode="HTML"
    )
    await callback.answer("well done!")

@router.callback_query(F.data.startswith("delete_"))
async def delete_task(callback: CallbackQuery):
    task_id = int(callback.data.split("_")[1])
    user_id = callback.from_user.id

    del user_tasks[user_id][task_id]

    await callback.message.edit_text("задача удалена")
    await callback.answer()

@router.callback_query(F.data.startswith("back_"))
async def back_to_tasks(callback: CallbackQuery):
    user_id = callback.from_user.id

    total = len(user_tasks.get(user_id, {}))
    done = sum(1 for t in user_tasks.get(user_id, {}).values() if t["done"])
    
    await callback.message.edit_text(
        f"<b>your tasks</b> ({done}/{total} done) : \n\n"
        "<i>push on task</i>",
        reply_markup=kb.get_inline_keyboard(user_tasks.get(user_id, {})),  # ← без s!
        parse_mode="HTML"
    )
    await callback.answer()