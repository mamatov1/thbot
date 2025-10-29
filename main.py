# ==========================================
# TAXSICHI_BALA BOT (Main.py)
# Railway versiya | by Ozodbek
# ==========================================

import datetime
import sys
import stack_data
import telebot
from telebot import types
import threading
from flask import Flask, json, request
import requests
import time
import os

# Lokal fayllar
import config
from database import ( # type: ignore
    init_db, add_driver, get_all_drivers,
    delete_driver, update_driver_status,
    add_admin, remove_admin, get_admins
)

# ------------------------------------------
# 🔧 Boshlang'ich sozlamalar
# ------------------------------------------
BOT_TOKEN = config.BOT_TOKEN
MASTER_ADMIN_ID = config.MASTER_ADMIN_ID
BOT_NAME = config.BOT_NAME
PARK_NAME = config.PARK_NAME
VERSION = config.VERSION

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# ------------------------------------------
# 🗂️ Baza tayyorlash
# ------------------------------------------
init_db()

# Master adminni bazaga kiritish
try:
    add_admin(MASTER_ADMIN_ID, role='master', added_by=None)
except Exception as e:
    print("Admin bazaga yozishda xatolik:", e)

# ------------------------------------------
# 🌍 Flask server (Railway uchun)
# ------------------------------------------
@app.route('/')
def home():
    return f"{BOT_NAME} is running 🚕"

@app.route('/' + BOT_TOKEN, methods=['POST'])
def getMessage():
    bot.process_new_updates([telebot.types.Update.de_json(request.stream.read().decode("utf-8"))])
    return "!", 200

@app.route('/setwebhook', methods=['GET', 'POST'])
def set_webhook():
    s = bot.set_webhook(url='https://' + os.environ.get('RAILWAY_URL', 'example.com') + '/' + BOT_TOKEN)
    if s:
        return "Webhook set successfully!"
    else:
        return "Webhook setting failed!"

# ------------------------------------------
# 🔘 Tugma yaratish funksiyalari
# ------------------------------------------
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("🚖 Haydovchilar")
    btn2 = types.KeyboardButton("🧭 Buyurtma berish")
    btn3 = types.KeyboardButton("📊 Statistika")
    btn4 = types.KeyboardButton("⚙️ Admin panel")
    markup.add(btn1, btn2, btn3, btn4)
    return markup

def admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("➕ Haydovchi qo‘shish", "📋 Haydovchilar ro‘yxati",
               "🗑 Haydovchini o‘chirish", "✏️ Holatini o‘zgartirish",
               "👑 Admin boshqaruvi", "⬅️ Orqaga")
    return markup

def admin_control_menu():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("➕ Admin qo‘shish", callback_data='add_admin'),
               types.InlineKeyboardButton("❌ Adminni o‘chirish", callback_data='del_admin'))
    return markup

# ------------------------------------------
# 🚀 /start komandasi
# ------------------------------------------
@bot.message_handler(commands=['start'])
def start_message(message):
    user_id = message.from_user.id
    first_name = message.from_user.first_name

    # Master adminni bazaga avtomatik qo‘shish
    if user_id == MASTER_ADMIN_ID:
        add_admin(user_id, role='master', added_by=None)

    bot.send_message(
        message.chat.id,
        f"👋 Assalomu alaykum, *{first_name or 'foydalanuvchi'}!* \n"
        f"Bu {PARK_NAME} tizimi uchun yaratilgan *{BOT_NAME}* v{VERSION}.\n\n"
        f"👇 Quyidagi menyudan tanlang:",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

# ------------------------------------------
# 🚖 Haydovchilar bo‘limi
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "🚖 Haydovchilar")
def drivers_section(message):
    drivers = get_all_drivers()
    if not drivers:
        bot.send_message(message.chat.id, "🚫 Hozircha haydovchilar yo‘q.")
        return

    text = "📋 *Haydovchilar ro‘yxati:*\n\n"
    for d in drivers:
        text += f"🆔 {d[0]}\n👨‍✈️ {d[1]}\n🚘 {d[2]}\n📞 {d[3]}\n📍 Holat: {d[4]}\n\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# ------------------------------------------
# 🧭 Buyurtma berish (mijoz tomoni)
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "🧭 Buyurtma berish")
def order_start(message):
    bot.send_message(message.chat.id, "📍 Manzilingizni kiriting:")
    bot.register_next_step_handler(message, get_location)

def get_location(message):
    location = message.text
    bot.send_message(message.chat.id, "🎯 Boradigan joyni kiriting:")
    bot.register_next_step_handler(message, lambda msg: get_phone_for_order(location, msg))

def get_phone_for_order(location, message):
    phone = message.text
    bot.send_message(
        message.chat.id,
        f"✅ Buyurtma qabul qilindi!\n\n📍 Manzil: {location}\n📞 Telefon: {phone}\n\n"
        "🚖 Haydovchi siz bilan tez orada bog‘lanadi."
    )
# ==========================================
# 🧑‍💼 ADMIN PANEL FUNKSIYALARI
# ==========================================

@bot.message_handler(func=lambda m: m.text == "⚙️ Admin panel")
def open_admin_panel(message):
    user_id = message.from_user.id
    admins = [a[0] for a in get_admins()]
    if user_id not in admins:
        bot.send_message(message.chat.id, "🚫 Sizda bu bo‘limga kirish huquqi yo‘q.")
        return

    bot.send_message(
        message.chat.id,
        "👑 Admin panelga xush kelibsiz.\nQuyidagi amallardan birini tanlang:",
        reply_markup=admin_menu()
    )

# ------------------------------------------
# ➕ Haydovchi qo‘shish
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "➕ Haydovchi qo‘shish")
def add_driver_start(message):
    bot.send_message(message.chat.id, "👨‍✈️ Haydovchi ismini kiriting:")
    bot.register_next_step_handler(message, add_driver_name)

def add_driver_name(message):
    name = message.text
    bot.send_message(message.chat.id, "🚘 Mashina nomini kiriting:")
    bot.register_next_step_handler(message, lambda msg: add_driver_car(name, msg))

def add_driver_car(name, message):
    car = message.text
    bot.send_message(message.chat.id, "📞 Telefon raqamini kiriting:")
    bot.register_next_step_handler(message, lambda msg: add_driver_finish(name, car, msg))

def add_driver_finish(name, car, message):
    phone = message.text
    add_driver(name, car, phone, status="bo‘sh")
    bot.send_message(
        message.chat.id,
        f"✅ Haydovchi qo‘shildi!\n\n👨‍✈️ {name}\n🚘 {car}\n📞 {phone}\n📍 Holat: bo‘sh"
    )

# ------------------------------------------
# 📋 Haydovchilar ro‘yxati
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "📋 Haydovchilar ro‘yxati")
def show_driver_list(message):
    drivers = get_all_drivers()
    if not drivers:
        bot.send_message(message.chat.id, "🚫 Hozircha haydovchilar yo‘q.")
        return

    text = "📋 *Haydovchilar ro‘yxati:*\n\n"
    for d in drivers:
        text += f"🆔 {d[0]} | 👨‍✈️ {d[1]} | 🚘 {d[2]} | 📞 {d[3]} | 📍 {d[4]}\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# ------------------------------------------
# 🗑 Haydovchini o‘chirish
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "🗑 Haydovchini o‘chirish")
def delete_driver_start(message):
    bot.send_message(message.chat.id, "🆔 O‘chiriladigan haydovchining ID raqamini kiriting:")
    bot.register_next_step_handler(message, delete_driver_finish)

def delete_driver_finish(message):
    driver_id = message.text.strip()
    delete_driver(driver_id)
    bot.send_message(message.chat.id, f"✅ Haydovchi #{driver_id} o‘chirildi.")

# ------------------------------------------
# ✏️ Holatini o‘zgartirish
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "✏️ Holatini o‘zgartirish")
def update_status_start(message):
    bot.send_message(message.chat.id, "🆔 Haydovchi ID raqamini kiriting:")
    bot.register_next_step_handler(message, update_status_new_status)

def update_status_new_status(message):
    driver_id = message.text.strip()
    bot.send_message(message.chat.id, "✏️ Yangi holatni kiriting (bo‘sh / band):")
    bot.register_next_step_handler(message, lambda msg: update_status_finish(driver_id, msg))

def update_status_finish(driver_id, message):
    new_status = message.text.strip().lower()
    if new_status not in ["bo‘sh", "band"]:
        bot.send_message(message.chat.id, "⚠️ Faqat 'bo‘sh' yoki 'band' kiriting.")
        return
    update_driver_status(driver_id, new_status)
    bot.send_message(message.chat.id, f"✅ Haydovchi #{driver_id} holati: {new_status}")

# ------------------------------------------
# 👑 Admin boshqaruvi
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "👑 Admin boshqaruvi")
def admin_control(message):
    user_id = message.from_user.id
    admins = [a[0] for a in get_admins()]
    if user_id not in admins:
        bot.send_message(message.chat.id, "🚫 Siz admin emassiz.")
        return

    bot.send_message(message.chat.id, "👇 Admin boshqaruv menyusi:", reply_markup=admin_control_menu())

@bot.callback_query_handler(func=lambda call: call.data in ['add_admin', 'del_admin'])
def handle_admin_action(call):
    if call.data == 'add_admin':
        bot.send_message(call.message.chat.id, "🆔 Yangi admin ID raqamini kiriting:")
        bot.register_next_step_handler(call.message, process_add_admin)
    elif call.data == 'del_admin':
        bot.send_message(call.message.chat.id, "🆔 O‘chiriladigan admin ID raqamini kiriting:")
        bot.register_next_step_handler(call.message, process_del_admin)

def process_add_admin(message):
    try:
        new_admin_id = int(message.text.strip())
        add_admin(new_admin_id, role='admin', added_by=message.from_user.id)
        bot.send_message(message.chat.id, f"✅ Admin qo‘shildi: {new_admin_id}")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Xato: {e}")

def process_del_admin(message):
    try:
        admin_id = int(message.text.strip())
        remove_admin(admin_id)
        bot.send_message(message.chat.id, f"🗑 Admin #{admin_id} o‘chirildi.")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Xato: {e}")
# ==========================================
# 📊 STATISTIKA VA LOG TIZIMI
# ==========================================

def log_event(event_text):
    """Har bir muhim voqeani log faylga yozish"""
    with open("activity_log.txt", "a", encoding="utf-8") as f:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{now}] {event_text}\n")

@bot.message_handler(func=lambda m: m.text == "📊 Statistika")
def show_stats(message):
    user_id = message.from_user.id
    admins = [a[0] for a in get_admins()]
    if user_id not in admins:
        bot.send_message(message.chat.id, "🚫 Sizda ruxsat yo‘q.")
        return

    total_drivers = len(get_all_drivers())
    total_admins = len(get_admins())

    text = f"📈 *Statistika:*\n\n👨‍✈️ Haydovchilar soni: {total_drivers}\n👑 Adminlar soni: {total_admins}\n🕒 Oxirgi yangilanish: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

    log_event(f"Statistika ko‘rildi: {user_id}")

# ==========================================
# 📢 XABAR YUBORISH
# ==========================================
@bot.message_handler(func=lambda m: m.text == "📢 Xabar yuborish")
def broadcast_start(message):
    admins = [a[0] for a in get_admins()]
    if message.from_user.id not in admins:
        bot.send_message(message.chat.id, "🚫 Sizda ruxsat yo‘q.")
        return

    bot.send_message(message.chat.id, "✉️ Yubormoqchi bo‘lgan xabar matnini kiriting:")
    bot.register_next_step_handler(message, broadcast_message)

def broadcast_message(message):
    text = message.text
    drivers = get_all_drivers()
    count = 0
    for d in drivers:
        try:
            bot.send_message(d[3], text)
            count += 1
        except:
            continue

    bot.send_message(message.chat.id, f"✅ Xabar {count} ta haydovchiga yuborildi.")
    log_event(f"Admin {message.from_user.id} tomonidan {count} ta haydovchiga xabar yuborildi.")

# ==========================================
# 💾 BACKUP TIZIMI
# ==========================================
def create_backup():
    """Bazani zaxira nusxasini yaratish"""
    try:
        backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite"
        os.system(f"cp taxi.db backups/{backup_name}")
        log_event(f"📦 Backup yaratildi: {backup_name}")
    except Exception as e:
        log_event(f"❌ Backup xatosi: {e}")

def auto_backup():
    """Har 6 soatda avtomatik backup yaratish"""
    while True:
        create_backup()
        time.sleep(21600)  # 6 soat

threading.Thread(target=auto_backup, daemon=True).start()

# ==========================================
# 🔄 BOTNI QAYTA ISHGA TUSHURISH
# ==========================================
@bot.message_handler(func=lambda m: m.text == "🔄 Botni qayta ishga tushurish")
def restart_bot(message):
    admins = [a[0] for a in get_admins()]
    if message.from_user.id not in admins:
        bot.send_message(message.chat.id, "🚫 Ruxsat yo‘q.")
        return

    bot.send_message(message.chat.id, "♻️ Bot qayta ishga tushirilmoqda...")
    log_event(f"Botni qayta ishga tushurdi: {message.from_user.id}")

    threading.Thread(target=delayed_restart, daemon=True).start()

def delayed_restart():
    time.sleep(2)
    os.execv(sys.executable, ['python'] + sys.argv)

# ==========================================
# 🧰 XATOLARNI QAYD ETISH
# ==========================================
@bot.message_handler(func=lambda m: True)
def fallback_handler(message):
    try:
        bot.send_message(message.chat.id, "❓ Noma’lum buyruq. Asosiy menyuga qayting.", reply_markup=main_menu())
    except Exception as e:
        log_event(f"❌ Xato: {e}")

# ==========================================
# 🌐 FLASK SERVER (Railway uchun)
# ==========================================
from flask import Flask

server = Flask(__name__)

@server.route("/")
def home():
    return "🤖 Taxsichi Bala Bot Ishlayapti!"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    server.run(host="0.0.0.0", port=port)

threading.Thread(target=run_flask, daemon=True).start()

# ==========================================
# 🚀 BOTNI ISHGA TUSHURISH
# ==========================================
if __name__ == "__main__":
    log_event("🚀 Bot ishga tushdi.")
    bot.polling(none_stop=True)
# ==========================================
# 🚖 BUYURTMA TIZIMI
# ==========================================

@bot.message_handler(func=lambda m: m.text == "🚖 Buyurtma berish")
def order_start(message):
    bot.send_message(message.chat.id, "📍 Manzilingizni kiriting (masalan: Buxoro, G‘ijduvon yo‘li 12):")
    bot.register_next_step_handler(message, order_get_address)

def order_get_address(message):
    address = message.text
    bot.send_message(message.chat.id, "📞 Telefon raqamingizni kiriting:")
    bot.register_next_step_handler(message, lambda msg: order_get_phone(address, msg))

def order_get_phone(address, message):
    phone = message.text
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    loc_btn = types.KeyboardButton("📍 Joylashuvni yuborish", request_location=True)
    markup.add(loc_btn)
    bot.send_message(message.chat.id, "📍 Iltimos, joylashuvingizni yuboring:", reply_markup=markup)
    bot.register_next_step_handler(message, lambda msg: order_get_location(address, phone, msg))

@bot.message_handler(content_types=['location'])
def order_get_location(address=None, phone=None, message=None):
    if not message.location:
        bot.send_message(message.chat.id, "⚠️ Joylashuv yuborilmadi. Qaytadan urinib ko‘ring.")
        return

    latitude = message.location.latitude
    longitude = message.location.longitude

    # Buyurtma ID
    order_id = int(time.time())

    # Ma’lumotlar bazasiga yozish (keyin alohida jadvalda ishlatsa bo‘ladi)
    order_info = {
        "order_id": order_id,
        "user_id": message.chat.id,
        "address": address,
        "phone": phone,
        "latitude": latitude,
        "longitude": longitude,
        "status": "yangi"
    }

    with open("orders.txt", "a", encoding="utf-8") as f:
        f.write(json.dumps(order_info) + "\n")

    bot.send_message(message.chat.id, f"✅ Buyurtmangiz qabul qilindi!\n🆔 Buyurtma raqami: {order_id}\nHaydovchi tez orada siz bilan bog‘lanadi.", reply_markup=main_menu())
    notify_drivers(order_info)

# ------------------------------------------
# 🚗 Haydovchilarga buyurtmani yuborish
# ------------------------------------------
def notify_drivers(order_info):
    drivers = get_all_drivers()
    if not drivers:
        log_event("🚫 Hech qanday haydovchi topilmadi.")
        return

    text = (
        f"🚖 *Yangi buyurtma!*\n\n"
        f"📍 Manzil: {order_info['address']}\n"
        f"📞 Telefon: {order_info['phone']}\n"
        f"🌐 Joylashuv: [{order_info['latitude']}, {order_info['longitude']}]\n"
        f"🆔 Buyurtma ID: {order_info['order_id']}\n\n"
        f"💬 Agar bu buyurtmani olishni xohlasangiz, pastdagi tugmani bosing 👇"
    )

    markup = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton("✅ Buyurtmani olish", callback_data=f"take_order_{order_info['order_id']}")
    markup.add(btn)

    for d in drivers:
        try:
            bot.send_message(d[3], text, parse_mode="Markdown", reply_markup=markup)
        except:
            continue

# ------------------------------------------
# 🚗 Haydovchi buyurtmani olganda
# ------------------------------------------
@bot.callback_query_handler(func=lambda call: call.data.startswith("take_order_"))
def take_order(call):
    order_id = call.data.split("_")[2]
    driver_id = call.from_user.id

    # Buyurtmani holatini yangilash
    update_driver_status(driver_id, "band")
    log_event(f"Haydovchi {driver_id} buyurtmani oldi: {order_id}")

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"✅ Buyurtma #{order_id} sizga biriktirildi. Mijoz bilan bog‘laning!",
        reply_markup=None
    )

    # Mijozga xabar
    try:
        with open("orders.txt", "r", encoding="utf-8") as f:
            lines = f.readlines()
            for line in lines:
                data = json.loads(line)
                if str(data["order_id"]) == str(order_id):
                    user_id = data["user_id"]
                    bot.send_message(user_id, f"🚗 Haydovchi sizning buyurtmangizni oldi!\n🆔 Buyurtma raqami: {order_id}\nIltimos, telefon orqali bog‘laning: {driver_id}")
                    break
    except Exception as e:
        log_event(f"❌ Buyurtma topilmadi: {e}")

# ------------------------------------------
# 📦 Buyurtmalar ro‘yxati (Admin uchun)
# ------------------------------------------
@bot.message_handler(func=lambda m: m.text == "📦 Buyurtmalar ro‘yxati")
def show_orders(message):
    admins = [a[0] for a in get_admins()]
    if message.from_user.id not in admins:
        bot.send_message(message.chat.id, "🚫 Sizda ruxsat yo‘q.")
        return

    if not os.path.exists("orders.txt"):
        bot.send_message(message.chat.id, "📭 Hozircha buyurtmalar yo‘q.")
        return

    with open("orders.txt", "r", encoding="utf-8") as f:
        lines = f.readlines()
        if not lines:
            bot.send_message(message.chat.id, "📭 Buyurtmalar yo‘q.")
            return

        text = "📦 *Oxirgi buyurtmalar:*\n\n"
        for line in lines[-10:]:
            data = json.loads(line)
            text += (
                f"🆔 {data['order_id']}\n"
                f"📍 {data['address']}\n"
                f"📞 {data['phone']}\n"
                f"🌐 [{data['latitude']}, {data['longitude']}]\n"
                f"⚙️ Holat: {data['status']}\n\n"
            )
        bot.send_message(message.chat.id, text, parse_mode="Markdown")

# ==========================================
# 🌈 CHIROYLI TUGMALAR VA MENYULAR
# ==========================================
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("🚖 Buyurtma berish")
    markup.row("ℹ️ Yordam", "📞 Aloqa")
    return markup

def admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("➕ Haydovchi qo‘shish", "📋 Haydovchilar ro‘yxati")
    markup.row("✏️ Holatini o‘zgartirish", "🗑 Haydovchini o‘chirish")
    markup.row("📦 Buyurtmalar ro‘yxati", "📊 Statistika")
    markup.row("👑 Admin boshqaruvi", "📢 Xabar yuborish")
    markup.row("🔄 Botni qayta ishga tushurish")
    markup.row("⬅️ Orqaga")
    return markup

def admin_control_menu():
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("➕ Admin qo‘shish", callback_data="add_admin"),
        types.InlineKeyboardButton("🗑 Admin o‘chirish", callback_data="del_admin")
    )
    return markup

# ==========================================
# ℹ️ YORDAM VA ALOQA
# ==========================================
@bot.message_handler(func=lambda m: m.text == "ℹ️ Yordam")
def help_message(message):
    text = (
        "🧾 *Taxsichi Bala yordam bo‘limi*\n\n"
        "🚖 Buyurtma berish uchun — '🚖 Buyurtma berish' tugmasini bosing.\n"
        "📞 Aloqa uchun — '📞 Aloqa' tugmasini tanlang.\n"
        "💬 Qo‘shimcha savollar uchun admin bilan bog‘laning."
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "📞 Aloqa")
def contact_message(message):
    bot.send_message(message.chat.id, "📞 Aloqa: @TaxsichiBala_support\n🌐 Sayt: www.taxsichibala.uz")

# ==========================================
# 🏁 YAKUNIY
# ==========================================
log_event("✅ Buyurtma tizimi ishga tushdi.")
# === 📦 5-QISM: MASTER ADMIN FUNKSIYALARI, BACKUP, FLASK SERVER ===

import io
from flask import Flask, request

# --- Flask app (Railway uchun 24/7 online saqlaydi) ---
app = Flask(__name__)

@app.route('/')
def index():
    return "🚖 Taxsichi Bala Bot ishlayapti!", 200

@app.route(f'/{BOT_TOKEN}', methods=['POST'])
def webhook():
    update = telebot.types.Update.de_json(request.stream.read().decode("utf-8"))
    bot.process_new_updates([update])
    return "!", 200

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

# --- Master Admin komandalar ---
@bot.message_handler(commands=['backup'])
def backup_data(message):
    if message.chat.id != MASTER_ADMIN_ID:
        bot.reply_to(message, "❌ Bu buyruq faqat master admin uchun.")
        return

    try:
        with open(config.DATA_FILE, 'r', encoding='utf-8') as f:
            data = f.read()
        file = io.BytesIO(data.encode())
        file.name = "backup.json"
        bot.send_document(message.chat.id, file, caption="📦 Backup tayyor.")
    except Exception as e:
        bot.reply_to(message, f"Xatolik yuz berdi: {e}")

@bot.message_handler(commands=['log'])
def show_log(message):
    if message.chat.id != MASTER_ADMIN_ID:
        return
    text = "📊 So‘nggi buyurtmalar statistikasi:\n\n"
    with open(config.DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
        if not data["orders"]:
            bot.send_message(message.chat.id, "📭 Buyurtmalar yo‘q.")
            return
        for o in data["orders"][-10:]:
            text += f"🚗 {o['name']} | 📞 {o['phone']} | 📍 {o['location']}\n"
    bot.send_message(message.chat.id, text)

# --- Master Admin -> Admin qo‘shish/o‘chirish ---
@bot.message_handler(commands=['adminadd'])
def add_admin(message):
    if message.chat.id != MASTER_ADMIN_ID:
        return
    msg = bot.reply_to(message, "Yangi adminning Telegram ID’sini yuboring:")
    bot.register_next_step_handler(msg, process_new_admin)

def load_data():
    raise NotImplementedError

def process_new_admin(message):
    try:
        new_id = int(message.text)
        data = load_data()
        if new_id in data["admins"]:
            bot.reply_to(message, "❗ Bu foydalanuvchi allaqachon admin.")
            return
        data["admins"].append(new_id)
        stack_data(data)
        bot.reply_to(message, f"✅ Admin qo‘shildi: {new_id}")
    except ValueError:
        bot.reply_to(message, "❌ Noto‘g‘ri ID formati.")

@bot.message_handler(commands=['admindel'])
def delete_admin(message):
    if message.chat.id != MASTER_ADMIN_ID:
        return
    msg = bot.reply_to(message, "O‘chiriladigan admin ID’sini yuboring:")
    bot.register_next_step_handler(msg, process_del_admin)

def load_data():
    raise NotImplementedError

def process_del_admin(message):
    try:
        del_id = int(message.text)
        data = load_data()
        if del_id not in data["admins"]:
            bot.reply_to(message, "❌ Bu ID adminlar ro‘yxatida yo‘q.")
            return
        data["admins"].remove(del_id)
        stack_data(data)
        bot.reply_to(message, f"🗑️ Admin o‘chirildi: {del_id}")
    except Exception as e:
        bot.reply_to(message, f"Xatolik: {e}")

# --- Asosiy ishga tushirish ---
if __name__ == '__main__':
    print("🚀 Taxsichi Bala Bot ishga tushdi...")
    bot.remove_webhook()
    time.sleep(1)
    bot.set_webhook(url=f"https://{os.environ.get('RENDER_URL', '')}/{BOT_TOKEN}")
    run_flask()
