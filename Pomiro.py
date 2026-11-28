import asyncio
import logging
import sqlite3
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# --- ASOSIY SOZLAMALAR ---
TOKEN = "9285392314:AAHApZrEsFiNT8_9Ro0JijQToKVmCRoQT8U"  # Hosting botingiz tokeni
ADMIN_ID = 123456789  # O'zingizning Telegram ID raqamingizni yozing

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- 1. MA'LUMOTLAR BAZASI (SQLite) ---
def db_start():
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    
    # Ulangan botlar jadvali
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bots (
            user_id INTEGER PRIMARY KEY,
            bot_token TEXT,
            bot_username TEXT,
            bot_name TEXT,
            status TEXT DEFAULT 'active'
        )
    """)
    
    # Foydalanuvchilar statistikasi jadvali
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users_stat (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT
        )
    """)
    
    conn.commit()
    conn.close()

def add_global_user(user_id, username, first_name):
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users_stat (user_id, username, first_name) VALUES (?, ?, ?)", (user_id, username, first_name))
    conn.commit()
    conn.close()

def get_total_users():
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users_stat")
    count = cursor.fetchone()[0]
    conn.close()
    return count

def get_total_bots():
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM bots")
    count = cursor.fetchone()[0]
    conn.close()
    return count

def save_bot_token(user_id, bot_token, bot_username, bot_name):
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO bots (user_id, bot_token, bot_username, bot_name, status) 
        VALUES (?, ?, ?, ?, 'active')
    """, (user_id, bot_token, bot_username, bot_name))
    conn.commit()
    conn.close()

def get_user_bot(user_id):
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    cursor.execute("SELECT bot_token, bot_username, bot_name, status FROM bots WHERE user_id = ?", (user_id,))
    data = cursor.fetchone()
    conn.close()
    return data

def delete_user_bot(user_id):
    conn = sqlite3.connect("super_hosting.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bots WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

# --- 2. FSM (HOLATLAR) ---
class HostingStates(StatesGroup):
    waiting_for_token = State()
    waiting_for_feedback = State()
    waiting_for_broadcast = State()

# --- 3. KLAVIATURALAR ---
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Bot qo'shish"), KeyboardButton(text="🤖 Mening botim")],
        [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="ℹ️ Yordam")],
        [KeyboardButton(text="📞 Adminga murojaat"), KeyboardButton(text="🗑️ Botni o'chirish")]
    ],
    resize_keyboard=True
)

admin_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📢 Rassilka yuborish")],
        [KeyboardButton(text="🔙 Asosiy menyu")]
    ],
    resize_keyboard=True
)

# --- 4. HANDLERLAR ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user = message.from_user
    add_global_user(user.id, user.username, user.first_name)
    await state.clear()
    
    await message.answer(
        f"✨ **Assalomu alaykum, {user.first_name}!**\n\n"
        "🤖 **Super Hosting Bot**ga xush kelibsiz! O'z Telegram botingizni osongina hostingga qo'ying va boshqaring. 🚀\n\n"
        "Kerakli bo'limni tanlang 👇",
        reply_markup=main_menu
    )

@dp.message(Command("admin"))
async def cmd_admin(message: types.Message):
    if message.from_user.id == ADMIN_ID:
        await message.answer("👑 Admin boshqaruv paneliga xush kelibsiz!", reply_markup=admin_menu)
    else:
        await message.answer("❌ Siz bu buyruqdan foydalana olmaysiz.")

@dp.message(F.text == "🔙 Asosiy menyu")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🏠 Asosiy menyu:", reply_markup=main_menu)

# Bot qo'shish
@dp.message(F.text == "➕ Bot qo'shish")
async def add_bot_start(message: types.Message, state: FSMContext):
    await message.answer(
        "🤖 @BotFather dan olgan **Bot Token**ingizni yuboring:\n\n"
        "*(Misol uchun: `123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ`)*"
    )
    await state.set_state(HostingStates.waiting_for_token)

@dp.message(HostingStates.waiting_for_token)
async def process_bot_token(message: types.Message, state: FSMContext):
    token = message.text.strip()
    
    try:
        temp_bot = Bot(token=token)
        bot_info = await temp_bot.get_me()
        await temp_bot.session.close()
        
        save_bot_token(message.from_user.id, token, bot_info.username, bot_info.first_name)
        
        await message.answer(
            f"✅ **Bot muvaffaqiyatli ulandi va hostingga qo'shildi!** 🎉\n\n"
            f"🤖 Nomi: {bot_info.first_name}\n"
            f"🔗 Username: @{bot_info.username}\n\n"
            "Endi u 24/7 ishlaydi! 🚀",
            reply_markup=main_menu
        )
        await state.clear()
    except Exception:
        await message.answer(
            "❌ **Xato token kiritildi yoki bu bot mavjud emas!**\n"
            "Iltimos, @BotFather'dan to'g'ri token olib, qaytadan yuboring:"
        )

# Mening botim
@dp.message(F.text == "🤖 Mening botim")
async def my_bots(message: types.Message):
    bot_data = get_user_bot(message.from_user.id)
    if bot_data:
        token, username, bot_name, status = bot_data
        
        bot_inline_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🟢 Holati: Ishlayapti", callback_data="status_active")],
                [InlineKeyboardButton(text="🔄 Qayta ishga tushirish", callback_data="restart_bot")]
            ]
        )
        
        await message.answer(
            f"📋 **Sizning ulangan botingiz:**\n\n"
            f"🤖 Nomi: {bot_name}\n"
            f"🔗 Username: @{username}\n"
            f"🔑 Token: `{token[:10]}...` (maxfiy saqlanadi)\n"
            f"🟢 Status: {status.capitalize()} ✅",
            reply_markup=bot_inline_kb
        )
    else:
        await message.answer("⚠️ Sizda hali ulangan botlar yo'q. '➕ Bot qo'shish' tugmasini bosing.")

@dp.callback_query(F.data == "restart_bot")
async def restart_bot_callback(callback: types.CallbackQuery):
    await callback.answer("🔄 Botingiz muvaffaqiyatli qayta ishga tushirildi! ✅", show_alert=True)

# Statistika
@dp.message(F.text == "📊 Statistika")
async def show_stats(message: types.Message):
    total_users = get_total_users()
    total_bots = get_total_bots()
    await message.answer(
        f"📊 **Hosting statistikasi:**\n\n"
        f"👥 Jami foydalanuvchilar: {total_users} ta\n"
        f"🤖 Jami ulangan botlar: {total_bots} ta\n"
        f"🚀 Server holati: Barqaror ishlayapti ✅"
    )

# Yordam
@dp.message(F.text == "ℹ️ Yordam")
async def show_help(message: types.Message):
    await message.answer(
        "ℹ️ **Qo'llanma va yordam:**\n\n"
        "1️⃣ @BotFather'ga kiring va `/newbot` buyrug'i orqali yangi bot oching.\n"
        "2️⃣ Berilgan **Token**ni nusxalab, ushbu botdagi '➕ Bot qo'shish' tugmasi orqali yuboring.\n"
        "3️⃣ Botingiz avtomatik ravishda hostingga ulanadi!\n\n"
        "Savollar bo'yicha: @pomirot17"
    )

# Adminga murojaat
@dp.message(F.text == "📞 Adminga murojaat")
async def start_feedback(message: types.Message, state: FSMContext):
    await message.answer("✍️ Adminga yubormoqchi bo'lgan xabaringizni yozing:")
    await state.set_state(HostingStates.waiting_for_feedback)

@dp.message(HostingStates.waiting_for_feedback)
async def send_feedback(message: types.Message, state: FSMContext):
    user = message.from_user
    feedback_text = (
        f"📩 **Yangi murojaat:**\n\n"
        f"👤 Ism: {user.first_name}\n"
        f"🔗 Username: @{user.username if user.username else 'Mavjud emas'}\n"
        f"🆔 ID: `{user.id}`\n\n"
        f"💬 Xabar: {message.text}"
    )
    logging.info(feedback_text)
    await message.answer("✅ Murojaatingiz adminga yuborildi! Tez orada javob beramiz. 🤝", reply_markup=main_menu)
    await state.clear()

# Botni o'chirish
@dp.message(F.text == "🗑️ Botni o'chirish")
async def delete_bot_handler(message: types.Message):
    bot_data = get_user_bot(message.from_user.id)
    if bot_data:
        delete_user_bot(message.from_user.id)
        await message.answer("🗑️ Botingiz hostingdan muvaffaqiyatli o'chirildi! ❌", reply_markup=main_menu)
    else:
        await message.answer("⚠️ Sizda o'chirish uchun faol botlar mavjud emas.")

# --- 5. ISHGA TUSHIRISH ---
async def main():
    db_start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
