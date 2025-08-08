import telebot
from telebot import types
from geopy.distance import geodesic

TOKEN = "8208220787:AAHqucbdnXLeKFX5N5w-0bXbDna8kRA187Q"
bot = telebot.TeleBot(TOKEN)

drivers = {}
users = {}
orders = {}
car_types = ["Nexia", "Cobalt", "Spark"]

def location_button():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    location_btn = types.KeyboardButton("📍 Lokatsiyani yuborish", request_location=True)
    markup.add(location_btn)
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🚖 Men haydovchiman", "🧍 Men yo'lovchiman")
    bot.send_message(message.chat.id, "Assalomu alaykum!\nO'zingizni tanlang:", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "🚖 Men haydovchiman")
def driver_step1(message):
    users.pop(message.chat.id, None)
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(*car_types)
    bot.send_message(message.chat.id, "Mashina rusumingizni tanlang:", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text in car_types and m.chat.id not in users)
def driver_step2(message):
    drivers[message.chat.id] = {"car": message.text, "location": None}
    bot.send_message(message.chat.id, "Lokatsiyangizni yuboring:", reply_markup=location_button())

@bot.message_handler(func=lambda m: m.text == "🧍 Men yo'lovchiman")
def user_step1(message):
    drivers.pop(message.chat.id, None)
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(*car_types)
    bot.send_message(message.chat.id, "Qaysi rusumdagi mashinani xohlaysiz?", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text in car_types and m.chat.id not in drivers)
def user_step2(message):
    users[message.chat.id] = {"car": message.text, "location": None}
    bot.send_message(message.chat.id, "Lokatsiyangizni yuboring:", reply_markup=location_button())

@bot.message_handler(content_types=['location'])
def handle_location(message):
    loc = (message.location.latitude, message.location.longitude)
    cid = message.chat.id

    if cid in drivers:
        drivers[cid]["location"] = loc
        bot.send_message(cid, "Lokatsiya saqlandi. Buyurtma kuting.")
    elif cid in users:
        users[cid]["location"] = loc
        bot.send_message(cid, "Mashina qidirilmoqda...")
        find_driver(cid)

def find_driver(user_id):
    user = users[user_id]
    found = False
    for driver_id, info in drivers.items():
        if info["car"] == user["car"] and info["location"]:
            distance = geodesic(user["location"], info["location"]).km
            if distance <= 5:
                bot.send_message(driver_id,
                    f"🚨 Yangi buyurtma!\nFoydalanuvchi sizdan {round(distance,1)} km uzoqlikda.\n"
                    f"Rusum: {info['car']}",
                    reply_markup=accept_button(user_id))
                found = True
    if found:
        orders[user_id] = {"driver_id": None, "locked": False, "hired": False}
        bot.send_message(user_id, "Haydovchilarga xabar yuborildi.")
    else:
        bot.send_message(user_id, "Afsuski, yaqin atrofda mos mashina topilmadi.")

def accept_button(user_id):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ Qabul qilish", callback_data=f"accept_{user_id}"))
    return markup

@bot.callback_query_handler(func=lambda call: call.data.startswith("accept_"))
def accept_order(call):
    user_id = int(call.data.split("_")[1])
    driver_id = call.from_user.id

    if orders.get(user_id, {}).get("locked"):
        bot.answer_callback_query(call.id, "Buyurtma allaqachon band.")
        return

    orders[user_id] = {"driver_id": driver_id, "locked": True, "hired": False}
    bot.send_message(driver_id, "Buyurtma qabul qilindi!")
    bot.send_message(user_id,
        f"Haydovchi: @{call.from_user.username or 'Ism mavjud emas'}",
        reply_markup=hire_button(driver_id))
    bot.answer_callback_query(call.id, "Buyurtma muvaffaqiyatli!")

def hire_button(driver_id):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🚗 Ishga olish", callback_data=f"hire_{driver_id}"))
    return markup

@bot.callback_query_handler(func=lambda call: call.data.startswith("hire_"))
def hire_driver(call):
    driver_id = int(call.data.split("_")[1])
    user_id = call.from_user.id

    if orders.get(user_id, {}).get("driver_id") != driver_id:
        bot.answer_callback_query(call.id, "Noto'g'ri haydovchi.")
        return

    orders[user_id]["hired"] = True
    bot.send_message(driver_id, "Tabriklaymiz! Foydalanuvchi sizni tanladi.")
    bot.send_message(user_id, "Siz haydovchini tanladingiz. Yaxshi safar!")
    bot.answer_callback_query(call.id, "Haydovchi ishga olindi!")

@bot.message_handler(func=lambda m: True, content_types=['text'])
def unknown(message):
    bot.send_message(message.chat.id, "Noma'lum buyruq. Iltimos /start buyrug'idan foydalaning.")

print("Bot ishga tushdi...")
bot.infinity_polling()
