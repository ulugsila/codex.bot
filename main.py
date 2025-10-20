import asyncio
import logging
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup,
    InlineKeyboardButton, KeyboardButton, ReplyKeyboardMarkup
)
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

# 🔑 Token va admin ID
API_TOKEN = "8290407214:AAEV4oFkGfYJ46_ksQNzYh5iIgzxMWOopS4"
ADMIN_ID = 5318225634  # o‘zingning Telegram ID

# 🔧 Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# 🔧 SQLite baza
conn = sqlite3.connect("orders.db")
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT,
    contact TEXT,
    type TEXT,
    description TEXT,
    complexity TEXT,
    status TEXT,
    created_at TEXT
)
""")
conn.commit()


# 🧠 FSM holatlari
class OrderState(StatesGroup):
    name = State()
    contact = State()
    type = State()
    description = State()
    complexity = State()


# 🚀 Bot va Dispatcher
bot = Bot(token=API_TOKEN)
dp = Dispatcher()


# 📍 /start
@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🧩 Buyurtma berish")],
            [KeyboardButton(text="📦 Mening buyurtmalarim")]
        ],
        resize_keyboard=True
    )
    await message.answer("👋 Salom! Dastur, sayt yoki bot zakaz bermoqchimisiz?", reply_markup=kb)
    await state.clear()


# 🧩 Buyurtma boshlash
@dp.message(F.text == "🧩 Buyurtma berish")
async def order_start(message: Message, state: FSMContext):
    await message.answer("Ismingizni kiriting:")
    await state.set_state(OrderState.name)


# 📥 Ism olish
@dp.message(OrderState.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📞 Raqamni yuborish", request_contact=True)]
        ],
        resize_keyboard=True
    )
    await message.answer("📱 Telefon raqamingizni yuboring:", reply_markup=kb)
    await state.set_state(OrderState.contact)


# 📞 Kontakt olish
@dp.message(OrderState.contact)
async def get_contact(message: Message, state: FSMContext):
    if not message.contact:
        await message.answer("📞 Iltimos, tugma orqali raqamingizni yuboring.")
        return

    contact = message.contact.phone_number
    await state.update_data(contact=contact)

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌐 Web sayt", callback_data="type_web")],
        [InlineKeyboardButton(text="📱 Mobil ilova", callback_data="type_app")],
        [InlineKeyboardButton(text="🤖 Telegram bot", callback_data="type_bot")]
    ])
    await message.answer("Qanday turdagi dastur kerak?", reply_markup=kb)
    await state.set_state(OrderState.type)


# 💻 Turi tanlash
@dp.callback_query(OrderState.type, F.data.startswith("type_"))
async def get_type(cq: CallbackQuery, state: FSMContext):
    type_ = cq.data.split("_")[1]
    await state.update_data(type=type_)
    await cq.message.answer("📝 Dastur haqida qisqacha yozing:")
    await cq.answer()
    await state.set_state(OrderState.description)


# 📄 Tavsif
@dp.message(OrderState.description)
async def get_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔹 Oddiy (5$–50$)", callback_data="complex_easy")],
        [InlineKeyboardButton(text="🔸 O‘rta (50$–150$)", callback_data="complex_medium")],
        [InlineKeyboardButton(text="💎 Katta (150$+)", callback_data="complex_hard")]
    ])
    await message.answer("💡 Dastur murakkabligini tanlang:", reply_markup=kb)
    await state.set_state(OrderState.complexity)


# ⚙️ Murakkablik va saqlash
@dp.callback_query(OrderState.complexity, F.data.startswith("complex_"))
async def save_order(cq: CallbackQuery, state: FSMContext):
    complexity = cq.data.split("_")[1]
    data = await state.get_data()

    # 🔸 Bazaga yozish
    cur.execute("""
        INSERT INTO orders (user_id, name, contact, type, description, complexity, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        cq.from_user.id,
        data["name"],
        data["contact"],
        data["type"],
        data["description"],
        complexity,
        "new",
        datetime.utcnow().isoformat()
    ))
    conn.commit()
    order_id = cur.lastrowid

    # 🔔 Adminga xabar yuborish
    admin_text = (
        f"📩 <b>Yangi buyurtma saqlandi!</b>\n\n"
        f"🆔 <b>ID:</b> {order_id}\n"
        f"👤 <b>Ism:</b> {data['name']}\n"
        f"📞 <b>Aloqa:</b> {data['contact']}\n"
        f"📂 <b>Turi:</b> {data['type']}\n"
        f"🧾 <b>Tavsif:</b> {data['description']}\n"
        f"💡 <b>Murakkablik:</b> {complexity}"
    )
    await bot.send_message(chat_id=ADMIN_ID, text=admin_text, parse_mode="HTML")

    # 👤 Foydalanuvchiga xabar
    await cq.message.answer("✅ Buyurtmangiz qabul qilindi. Tez orada siz bilan bog‘lanamiz.")
    await state.clear()
    await cq.answer()

    logging.info(f"📥 Buyurtma saqlandi (ID: {order_id}) - {data['name']} | {data['contact']}")


# 🚀 Botni ishga tushirish
async def main():
    print("Bot ishga tushdi ✅")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
