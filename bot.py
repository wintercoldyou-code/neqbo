import asyncio
import sqlite3
import json
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

# ========== НАСТРОЙКИ ==========
BOT_TOKEN = "8665543139:AAH3hhuqT5R98rObCnYMIErQwZPkKSra1Eg"  # Напиши @BotFather, создай бота и вставь сюда токен
ADMIN_USERNAME = "Neighbors_in_paradise"  # Твой админский юзернейм (без @)

# ========== БАЗА ДАННЫХ ==========
conn = sqlite3.connect("neighbors.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    reg_date TEXT,
    balance INTEGER DEFAULT 0,
    referrer_id INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS ads (
    ad_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT,
    description TEXT,
    price TEXT,
    trade TEXT,
    contact TEXT,
    photos TEXT,
    views INTEGER DEFAULT 0,
    status TEXT DEFAULT 'active',
    created_at TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS reports (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_id INTEGER,
    from_user INTEGER,
    from_username TEXT,
    reason TEXT,
    date TEXT
)
""")
conn.commit()

class CreateAd(StatesGroup):
    title = State()
    description = State()
    price = State()
    trade = State()
    contact = State()
    photos = State()

def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Объявления"), KeyboardButton(text="🔰 Создать объявление")],
            [KeyboardButton(text="💌 Мои объявления"), KeyboardButton(text="🔥 Правила")],
            [KeyboardButton(text="👑 Техподдержка"), KeyboardButton(text="⚠️ Продвижение")],
            [KeyboardButton(text="🌍 Рефералы"), KeyboardButton(text="💰 Баланс")]
        ],
        resize_keyboard=True
    )

def inline_ad_buttons(ad_id, contact):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 Связаться", callback_data=f"contact_{ad_id}_{contact}")],
        [InlineKeyboardButton(text="⚠️ Пожаловаться", callback_data=f"report_{ad_id}")]
    ])

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

@dp.message(Command("start"))
async def start(message: types.Message):
    user_id = message.from_user.id
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if cursor.fetchone():
        await message.answer("👋 С возвращением!", reply_markup=main_keyboard())
        return

    args = message.text.split()
    ref_id = None
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            ref_id = int(args[1].split("_")[1])
            if ref_id != user_id:
                cursor.execute("UPDATE users SET balance = balance + 50 WHERE user_id = ?", (ref_id,))
                conn.commit()
                await bot.send_message(ref_id, f"🎉 Пользователь @{message.from_user.username} зарегистрировался по вашей ссылке! +50₽ на баланс.")
        except:
            pass

    cursor.execute("INSERT INTO users (user_id, username, first_name, last_name, reg_date, referrer_id) VALUES (?, ?, ?, ?, ?, ?)",
                   (user_id, message.from_user.username, message.from_user.first_name, message.from_user.last_name, datetime.now().isoformat(), ref_id or 0))
    conn.commit()

    await message.answer(
        "🏘️ Добро пожаловать в «Сосед по району»!\n\n"
        "Здесь вы можете продавать вещи, предлагать услуги и общаться с соседями.\n\n"
        "✅ Вы успешно зарегистрировались!\n"
        "📌 Нажмите 🔥 Правила, чтобы ознакомиться с правилами.",
        reply_markup=main_keyboard()
    )

@dp.message(F.text == "🔥 Правила")
async def rules(message: types.Message):
    await message.answer(
        "📜 ПРАВИЛА ПЛОЩАДКИ:\n\n"
        "1. 🚫 Без спама и оскорблений\n"
        "2. 📦 Только реальные объявления\n"
        "3. 🔞 Запрещены: оружие, наркотики, алкоголь\n"
        "4. ⚠️ За нарушение — блокировка\n\n"
        f"📞 По вопросам: @{ADMIN_USERNAME}"
    )

@dp.message(F.text == "👑 Техподдержка")
async def support(message: types.Message):
    await message.answer(f"📞 Связь с техподдержкой: @{ADMIN_USERNAME}\n\nПо всем вопросам и жалобам обращайтесь сюда.")

@dp.message(F.text == "🔰 Создать объявление")
async def start_create_ad(message: types.Message, state: FSMContext):
    await state.set_state(CreateAd.title)
    await message.answer("📝 Введите ЗАГОЛОВОК объявления:")

@dp.message(CreateAd.title)
async def ad_title(message: types.Message, state: FSMContext):
    if len(message.text) > 100:
        await message.answer("❌ Слишком длинный заголовок! Максимум 100 символов.")
        return
    await state.update_data(title=message.text)
    await state.set_state(CreateAd.description)
    await message.answer("📄 Введите ОПИСАНИЕ:")

@dp.message(CreateAd.description)
async def ad_description(message: types.Message, state: FSMContext):
    if len(message.text) > 1000:
        await message.answer("❌ Слишком длинное описание! Максимум 1000 символов.")
        return
    await state.update_data(description=message.text)
    await state.set_state(CreateAd.price)
    await message.answer("💰 Введите ЦЕНУ в рублях:")

@dp.message(CreateAd.price)
async def ad_price(message: types.Message, state: FSMContext):
    await state.update_data(price=message.text)
    await state.set_state(CreateAd.trade)
    await message.answer("🔄 Торг уместен? Напишите: Да или Нет")

@dp.message(CreateAd.trade)
async def ad_trade(message: types.Message, state: FSMContext):
    if message.text.lower() not in ["да", "нет"]:
        await message.answer("❌ Напишите: Да или Нет")
        return
    await state.update_data(trade=message.text)
    await state.set_state(CreateAd.contact)
    await message.answer("📞 Контакт для связи (телефон или @username):")

@dp.message(CreateAd.contact)
async def ad_contact(message: types.Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await state.set_state(CreateAd.photos)
    await message.answer("📸 Отправьте фото (1-5 шт). После всех фото напишите /done")

@dp.message(F.photo, CreateAd.photos)
async def ad_photos(message: types.Message, state: FSMContext):
    data = await state.get_data()
    photos = data.get("photos", [])
    if len(photos) >= 5:
        await message.answer("❌ Максимум 5 фото")
        return
    photos.append(message.photo[-1].file_id)
    await state.update_data(photos=photos)
    await message.answer(f"✅ Фото {len(photos)}/5. Ещё или /done")

@dp.message(Command("done"), CreateAd.photos)
async def finish_ad(message: types.Message, state: FSMContext):
    data = await state.get_data()
    photos = data.get("photos", [])
    if not photos:
        await message.answer("❌ Добавьте хотя бы одно фото!")
        return

    cursor.execute("""
        INSERT INTO ads (user_id, title, description, price, trade, contact, photos, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (message.from_user.id, data['title'], data['description'], data['price'], data['trade'], data['contact'], json.dumps(photos), datetime.now().isoformat()))
    conn.commit()

    await message.answer("✅ Объявление опубликовано!", reply_markup=main_keyboard())
    await state.clear()

@dp.message(F.text == "✅ Объявления")
async def show_ads(message: types.Message):
    cursor.execute("SELECT * FROM ads WHERE status = 'active' ORDER BY created_at DESC LIMIT 10")
    ads = cursor.fetchall()
    if not ads:
        await message.answer("📭 Объявлений пока нет. Будьте первым!")
        return

    for ad in ads:
        photos = json.loads(ad[7])
        trade_text = "🔄 Торг уместен" if ad[4] == "Да" else "🔒 Торг не уместен"
        caption = (
            f"📌 *{ad[2]}*\n"
            f"💰 *{ad[3]} ₽*\n"
            f"📝 {ad[3][:150]}...\n"
            f"{trade_text}\n"
            f"👁️ Просмотров: {ad[8]}\n"
            f"📅 {ad[9][:10]}"
        )
        if photos:
            await bot.send_photo(message.chat.id, photos[0], caption=caption, parse_mode="Markdown", reply_markup=inline_ad_buttons(ad[0], ad[6]))
        else:
            await message.answer(caption, parse_mode="Markdown", reply_markup=inline_ad_buttons(ad[0], ad[6]))
        
        # Увеличиваем просмотры
        cursor.execute("UPDATE ads SET views = views + 1 WHERE ad_id = ?", (ad[0],))
        conn.commit()

@dp.message(F.text == "💌 Мои объявления")
async def my_ads(message: types.Message):
    cursor.execute("SELECT * FROM ads WHERE user_id = ? ORDER BY created_at DESC", (message.from_user.id,))
    ads = cursor.fetchall()
    if not ads:
        await message.answer("📭 У вас пока нет объявлений")
        return

    for ad in ads:
        await message.answer(
            f"📌 {ad[2]}\n💰 {ad[3]} ₽\n👁️ {ad[8]} просмотров\n📅 {ad[9][:10]}\n\n"
            f"❌ Чтобы удалить, отправьте: /del_{ad[0]}"
        )

@dp.message(F.text == "⚠️ Продвижение")
async def promotion(message: types.Message):
    await message.answer(
        "⭐️ *ПРОДВИЖЕНИЕ ОБЪЯВЛЕНИЙ* ⭐️\n\n"
        "1 день — 100₽\n"
        "7 дней — 500₽\n"
        "30 дней — 1000₽\n\n"
        f"📞 Для заказа: @{ADMIN_USERNAME}",
        parse_mode="Markdown"
    )

@dp.message(F.text == "🌍 Рефералы")
async def referral(message: types.Message):
    bot_info = await bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{message.from_user.id}"
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (message.from_user.id,))
    balance = cursor.fetchone()[0]

    cursor.execute("SELECT username, reg_date FROM users WHERE referrer_id = ?", (message.from_user.id,))
    refs = cursor.fetchall()
    refs_text = "\n".join([f"@{r[0]} — {r[1][:10]}" for r in refs]) if refs else "Пока никого"

    await message.answer(
        f"💰 *Ваш баланс:* {balance} ₽\n\n"
        f"🔗 *Ваша реферальная ссылка:*\n{ref_link}\n\n"
        f"👥 *Приглашённые друзья:*\n{refs_text}\n\n"
        f"🎁 За каждого друга вы получаете +50 ₽ на баланс!",
        parse_mode="Markdown"
    )

@dp.message(F.text == "💰 Баланс")
async def show_balance(message: types.Message):
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (message.from_user.id,))
    balance = cursor.fetchone()[0]
    await message.answer(f"💰 Ваш баланс: *{balance} ₽*\n\nБонусы можно потратить на продвижение объявлений.", parse_mode="Markdown")

@dp.callback_query(lambda c: c.data.startswith("contact_"))
async def contact_ad(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    contact = parts[2]
    await callback.message.answer(f"📞 Связь с продавцом: `{contact}`", parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("report_"))
async def report_ad(callback: types.CallbackQuery, state: FSMContext):
    ad_id = int(callback.data.split("_")[1])
    await state.update_data(report_ad_id=ad_id)
    await callback.message.answer("✍️ Напишите причину жалобы:")
    await state.set_state("waiting_report")
    await callback.answer()

@dp.message(F.text, StateFilter("waiting_report"))
async def submit_report(message: types.Message, state: FSMContext):
    data = await state.get_data()
    ad_id = data['report_ad_id']
    reason = message.text

    cursor.execute("INSERT INTO reports (ad_id, from_user, from_username, reason, date) VALUES (?, ?, ?, ?, ?)",
                   (ad_id, message.from_user.id, message.from_user.username, reason, datetime.now().isoformat()))
    conn.commit()

    await bot.send_message(ADMIN_USERNAME, f"⚠️ *НОВАЯ ЖАЛОБА* ⚠️\n\nОбъявление #{ad_id}\nОт: @{message.from_user.username}\nПричина: {reason}", parse_mode="Markdown")
    await message.answer("✅ Жалоба отправлена администратору")
    await state.clear()

@dp.message(lambda msg: msg.text and msg.text.startswith("/del_"))
async def delete_ad(message: types.Message):
    try:
        ad_id = int(message.text.split("_")[1])
        cursor.execute("SELECT user_id FROM ads WHERE ad_id = ?", (ad_id,))
        result = cursor.fetchone()
        if result and result[0] == message.from_user.id:
            cursor.execute("DELETE FROM ads WHERE ad_id = ?", (ad_id,))
            conn.commit()
            await message.answer("✅ Объявление удалено")
        else:
            await message.answer("❌ Это не ваше объявление")
    except:
        await message.answer("❌ Ошибка")

async def main():
    logging.basicConfig(level=logging.INFO)
    print("🤖 Бот «Сосед по району» запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
