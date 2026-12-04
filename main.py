import asyncio
import logging
import os
import random

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")              # токен бота (додаєш у Render → Environment)
PORT = int(os.getenv("PORT", 10000))        # Render сам дає порт
SELF_URL = os.getenv("RENDER_EXTERNAL_URL")  # Render сам дає адресу сервісу
PING_EVERY = 10 * 60                         # пінг кожні 10 хв (Render засинає після 15)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ---------- Кнопки ----------
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👋 Привіт"), KeyboardButton(text="ℹ️ Інфо")],
        [KeyboardButton(text="🎲 Кубик"), KeyboardButton(text="📋 Меню")],
    ],
    resize_keyboard=True,
)

menu_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="🔢 Випадкове число", callback_data="rand")],
        [InlineKeyboardButton(text="😂 Жарт", callback_data="joke")],
        [InlineKeyboardButton(text="🌐 Google", url="https://google.com")],
    ]
)

JOKES = [
    "Програміст ставить на ніч дві склянки: одну з водою — якщо захоче пити, другу порожню — якщо не захоче.",
    "Працює — не чіпай.",
    "Є 10 типів людей: ті, хто розуміє двійкову систему, і ті, хто ні.",
]


# ---------- Обробники ----------
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        f"Привіт, {message.from_user.first_name}! 👋\nОбирай кнопку нижче:",
        reply_markup=main_kb,
    )


@dp.message(F.text == "👋 Привіт")
async def hello(message: Message):
    await message.answer("Привіт-привіт! 😄")


@dp.message(F.text == "ℹ️ Інфо")
async def info(message: Message):
    await message.answer("Я простий бот з кнопками, працюю на Render 🚀")


@dp.message(F.text == "🎲 Кубик")
async def dice(message: Message):
    await message.answer_dice()


@dp.message(F.text == "📋 Меню")
async def menu(message: Message):
    await message.answer("Обери дію:", reply_markup=menu_kb)


@dp.callback_query(F.data == "rand")
async def rand(call: CallbackQuery):
    await call.message.answer(f"🔢 Твоє число: {random.randint(1, 100)}")
    await call.answer()


@dp.callback_query(F.data == "joke")
async def joke(call: CallbackQuery):
    await call.message.answer(random.choice(JOKES))
    await call.answer()


@dp.message()
async def other(message: Message):
    await message.answer("Не розумію 🤔 Натисни кнопку або /start")


# ---------- Вебсервер для Render ----------
async def health(request):
    return web.Response(text="Bot is alive ✅")


async def start_web():
    app = web.Application()
    app.router.add_get("/", health)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    logging.info(f"Web server on port {PORT}")


# ---------- Самопінг, щоб не засинав ----------
async def keep_alive():
    if not SELF_URL:
        logging.warning("RENDER_EXTERNAL_URL не задано — пінг вимкнено")
        return
    async with aiohttp.ClientSession() as session:
        while True:
            await asyncio.sleep(PING_EVERY)
            try:
                async with session.get(SELF_URL) as r:
                    logging.info(f"Ping {SELF_URL} -> {r.status}")
            except Exception as e:
                logging.warning(f"Ping error: {e}")


async def main():
    await start_web()
    asyncio.create_task(keep_alive())
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
