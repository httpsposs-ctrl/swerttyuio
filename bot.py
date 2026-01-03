import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# --- ТВОИ ДАННЫЕ ---
TOKEN = "8294269142:AAGHqloK5XLvISPSLVCWAg6h8FP0A2z0G0A"
ADMIN_ID = 7711676235
# -------------------

# Убираем лишний мусор из логов, оставляем только важное (WARNING), чтобы не тормозить консоль
logging.basicConfig(level=logging.WARNING)

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Состояния для режима ответа
class ReplyState(StatesGroup):
    waiting_for_message = State()

# --- 1. ОБРАБОТКА СООБЩЕНИЙ ОТ ПОЛЬЗОВАТЕЛЕЙ ---
@dp.message(F.from_user.id != ADMIN_ID)
async def user_message_handler(message: types.Message):
    user_id = message.from_user.id
    username = f"@{message.from_user.username}" if message.from_user.username else "Без ника"
    
    # Кнопка для админа
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Ответить", callback_data=f"reply_{user_id}")]
    ])
    
    # Текст для админа
    info_text = (
        f"📩 <b>Новое сообщение!</b>\n"
        f"👤 <b>От:</b> {username}\n"
        f"🆔 <b>ID:</b> {user_id}\n"
        f"➖➖➖➖➖➖➖\n"
        f"{message.text if message.text else '[Файл/Медиа]'}"
    )

    try:
        # Сначала отправляем ответ пользователю (чтобы он почувствовал моментальную реакцию)
        await message.answer("сообщение доставлено!")
        
        # Параллельно отправляем админу
        await bot.send_message(chat_id=ADMIN_ID, text=info_text, reply_markup=keyboard, parse_mode="HTML")
        
        if not message.text:
            await bot.forward_message(chat_id=ADMIN_ID, from_chat_id=user_id, message_id=message.message_id)

    except Exception as e:
        print(f"Ошибка: {e}")

# --- 2. НАЖАТИЕ КНОПКИ 'ОТВЕТИТЬ' ---
@dp.callback_query(F.data.startswith("reply_"))
async def callback_reply_handler(callback: types.CallbackQuery, state: FSMContext):
    user_id = int(callback.data.split("_")[1])
    
    await state.update_data(reply_to_id=user_id)
    await state.set_state(ReplyState.waiting_for_message)
    
    await callback.message.answer(f"✍ Напиши ответ для пользователя (ID {user_id}):")
    # answer() убирает "часики" загрузки с кнопки моментально
    await callback.answer()

# --- 3. ОТПРАВКА ОТВЕТА АДМИНОМ ---
@dp.message(ReplyState.waiting_for_message)
async def admin_send_reply(message: types.Message, state: FSMContext):
    data = await state.get_data()
    target_user_id = data.get("reply_to_id")
    
    if target_user_id:
        try:
            await bot.copy_message(chat_id=target_user_id, from_chat_id=message.chat.id, message_id=message.message_id)
            await message.answer("✅ Ответ отправлен!")
        except Exception as e:
            await message.answer(f"❌ Ошибка отправки: {e}")
    
    await state.clear()

# --- 4. ЗАЩИТА ОТ ЛИШНИХ СООБЩЕНИЙ АДМИНА ---
@dp.message(F.from_user.id == ADMIN_ID)
async def admin_no_state(message: types.Message):
    await message.answer("Нажми кнопку 💬 под сообщением пользователя, чтобы ответить.")

async def main():
    print("🚀 Бот запущен в ускоренном режиме...")
    
    # Удаляем вебхук и старые сообщения
    await bot.delete_webhook(drop_pending_updates=True)
    
    # --- ОПТИМИЗАЦИЯ СЕТИ ---
    # allowed_updates=["message", "callback_query"] — бот слушает ТОЛЬКО сообщения и кнопки
    # polling_timeout=30 — держит соединение открытым дольше, уменьшая количество запросов "есть что нового?"
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"], polling_timeout=30)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен")
