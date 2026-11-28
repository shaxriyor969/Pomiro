import asyncio
import logging
import os
import sys
import subprocess

# Kutubxonalar mavjudligini tekshirish va avtomatik o'rnatish
def install_requirements():
    required = {'aiogram', 'yt_dlp'}
    installed = {pkg.key for pkg in __import__('pkg_resources').working_set} if hasattr(__import__('pkg_resources'), 'working_set') else set()
    # Muqobil usul: pip orqali tekshirish
    try:
        import aiogram
        import yt_dlp
    except ImportError:
        print("Kutubxonalar o'rnatilmoqda...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "aiogram", "yt_dlp"])

install_requirements()

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import yt_dlp

# --- ASOSIY SOZLAMALAR ---
TOKEN = "9285392314:AAHApZrEsFiNT8_9Ro0JijQToKVmCRoQT8U"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

class DownloaderStates(StatesGroup):
    waiting_for_link = State()

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    
    lang_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang_uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")
            ],
            [
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en")
            ]
        ]
    )
    
    await message.answer(
        "🌐 **Iltimos, tilni tanlang / Пожалуйста, выберите язык / Please select a language:**",
        reply_markup=lang_markup
    )

@dp.callback_query(F.data.startswith("lang_"))
async def process_language(callback: types.CallbackQuery, state: FSMContext):
    lang = callback.data.split("_")[1]
    await state.update_data(language=lang)
    
    texts = {
        "uz": "✅ Til tanlandi!

🔗 Endi Instagram, YouTube yoki boshqa 100+ ijtimoiy tarmoqlardan **havolani (linkni)** yuboring:",
        "ru": "✅ Язык выбран!

🔗 Теперь отправьте **ссылку** из Instagram, YouTube или более 100+ соцсетей:",
        "en": "✅ Language selected!

🔗 Now send a **link** from Instagram, YouTube, or 100+ social networks:"
    }
    
    await callback.message.edit_text(texts.get(lang, texts["uz"]))
    await state.set_state(DownloaderStates.waiting_for_link)
    await callback.answer()

@dp.message(DownloaderStates.waiting_for_link)
async def process_link(message: types.Message, state: FSMContext):
    url = message.text.strip()
    
    if not url.startswith("http"):
        await message.answer("❌ Iltimos, to'g'ri havola (link) yuboring!")
        return
    
    status_msg = await message.answer("⏳ Havola tekshirilmoqda va sifatlar aniqlanmoqda...")
    await state.update_data(video_url=url)
    
    quality_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎬 Yuqori sifat (HD)", callback_data="dl_hd"),
                InlineKeyboardButton(text="🎞️ O'rta sifat (SD)", callback_data="dl_sd")
            ],
            [
                InlineKeyboardButton(text="🎵 Faqat musiqa (MP3)", callback_data="dl_mp3")
            ]
        ]
    )
    
    await status_msg.edit_text(
        "📥 **Yuklab olish uchun formatni tanlang:**",
        reply_markup=quality_markup
    )

@dp.callback_query(F.data.startswith("dl_"))
async def download_media(callback: types.CallbackQuery, state: FSMContext):
    action = callback.data.split("_")[1]
    data = await state.get_data()
    url = data.get("video_url")
    
    if not url:
        await callback.message.edit_text("❌ Xatolik yuz berdi. Iltimos, /start ni bosing.")
        return
    
    await callback.message.edit_text("📥 **YUKLAB OLINMOQDA...✅**")
    
    ydl_opts = {}
    if action == "hd":
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s.%(ext)s'),
            'max_filesize': 50 * 1024 * 1024,
        }
    elif action == "sd":
        ydl_opts = {
            'format': 'worst[ext=mp4]/worst',
            'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s.%(ext)s'),
        }
    elif action == "mp3":
        ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s.%(ext)s'),
        }

    file_path = None
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            if action == "mp3":
                filename = os.path.splitext(filename)[0] + ".mp3"
            file_path = filename

        caption_text = "Yuklab olindi @pomirotbot dan🔵"

        if action == "mp3":
            audio_file = types.FSInputFile(file_path)
            await callback.message.answer_audio(audio=audio_file, caption=caption_text)
        else:
            video_file = types.FSInputFile(file_path)
            await callback.message.answer_video(video=video_file, caption=caption_text)
            
        await callback.message.delete()
        
    except Exception as e:
        logging.error(f"Yuklashda xatolik: {e}")
        await callback.message.edit_text("❌ Afsuski, bu havoladan yuklab bo'lmadi yoki fayl hajmi juda katta.")
    
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except:
            pass
            
    await state.clear()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
