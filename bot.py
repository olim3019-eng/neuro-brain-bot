import telebot
import requests
import urllib.parse
from telebot import types
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# --- НАСТРОЙКИ ---
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8640045679:AAEwTy12PaTqsZyHgcT1s_VEFgT7iktLxs4')
ADMINS = [5259144331]
CHANNELS = ["@NeuroBraiin"]

bot = telebot.TeleBot(TOKEN)

# Временные базы данных
users = set()
banned_users = set()
user_languages = {} 
user_states = {}

# --- ТЕКСТЫ ---
strings = {
    'ru': {
        'welcome': "🤖 Добро пожаловать! Выберите действие:",
        'sub_req': "❗ Для работы бота нужно подписаться на канал:",
        'check': "✅ Проверить подписку",
        'btn_ques': "📝 Вопрос",
        'btn_draw': "🎨 Нарисовать",
        'btn_tts': "🔊 Озвучить",
        'btn_admin': "🔔 Админка",
        'draw_info': "Чтобы я нарисовал, напиши: `рисуй [описание]`",
        'tts_info': "Введите текст, который нужно превратить в аудио:",
        'error_ai': "Ошибка связи с ИИ.",
        'access_ok': "🚀 Доступ открыт!"
    },
    'tj': {
        'welcome': "🤖 Хуш омадед! Амалро интихоб кунед:",
        'sub_req': "❗ Барои истифодаи бот ба канал обуна шавед:",
        'check': "✅ Санҷиши обуна",
        'btn_ques': "📝 Савол",
        'btn_draw': "🎨 Расми кашидан",
        'btn_tts': "🔊 Овоз додан",
        'btn_admin': "🔔 Админка",
        'draw_info': "Барои расм нависед: `рисуй [тавсиф]`",
        'tts_info': "Матнеро ворид кунед, ки мехоҳед ба аудио табдил диҳед:",
        'error_ai': "Хатогии пайваст бо ИИ.",
        'access_ok': "🚀 Иҷозат дода шуд!"
    }
}

# --- ПРОВЕРКА ПОДПИСКИ ---
def check_sub(user_id):
    for channel in CHANNELS:
        try:
            member = bot.get_chat_member(channel, user_id)
            if member.status in ['left', 'kicked']: 
                return False
        except: 
            return True 
    return True

# --- КЛАВИАТУРЫ ---
def lang_kb():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("Русский 🇷🇺", callback_data="set_lang_ru"))
    kb.add(types.InlineKeyboardButton("Тоҷикӣ 🇹🇯", callback_data="set_lang_tj"))
    return kb

def main_kb(user_id):
    lang = user_languages.get(user_id, 'ru')
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(strings[lang]['btn_ques'], strings[lang]['btn_draw'])
    kb.row(strings[lang]['btn_tts'])
    if user_id in ADMINS:
        kb.add(strings[lang]['btn_admin'])
    return kb

# --- ОБРАБОТКА КОМАНД ---
@bot.message_handler(commands=['start'])
def start(message):
    users.add(message.from_user.id)
    bot.send_message(message.chat.id, "Выберите язык / Забонро интихоб кунед:", reply_markup=lang_kb())

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_lang_"))
def set_language(call):
    lang = call.data.split("_")[-1]
    user_id = call.from_user.id
    user_languages[user_id] = lang
    bot.delete_message(call.message.chat.id, call.message.message_id)
    if not check_sub(user_id):
        send_sub_request(call.message, user_id)
    else:
        bot.send_message(call.message.chat.id, strings[lang]['welcome'], reply_markup=main_kb(user_id))

def send_sub_request(message, user_id):
    lang = user_languages.get(user_id, 'ru')
    markup = types.InlineKeyboardMarkup()
    for ch in CHANNELS:
        markup.add(types.InlineKeyboardButton(f"📢 Канал {ch}", url=f"https://t.me/{ch[1:]}"))
    markup.add(types.InlineKeyboardButton(strings[lang]['check'], callback_data="check_sub"))
    bot.send_message(message.chat.id, strings[lang]['sub_req'], reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub_callback(call):
    user_id = call.from_user.id
    lang = user_languages.get(user_id, 'ru')
    if check_sub(user_id):
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.send_message(call.message.chat.id, strings[lang]['access_ok'], reply_markup=main_kb(user_id))
    else:
        bot.answer_callback_query(call.id, "❌", show_alert=True)

@bot.message_handler(func=lambda message: True)
def handle_all(message):
    user_id = message.from_user.id
    if user_id in banned_users or user_id not in user_languages: 
        return
    if not check_sub(user_id): 
        send_sub_request(message, user_id)
        return

    lang = user_languages[user_id]
    text = message.text

    # Кнопка Озвучки
    if text in [strings['ru']['btn_tts'], strings['tj']['btn_tts']]:
        user_states[user_id] = 'waiting_tts'
        bot.reply_to(message, strings[lang]['tts_info'])
        return

    # Если пользователь прислал текст для озвучки
    if user_states.get(user_id) == 'waiting_tts':
        user_states[user_id] = None
        bot.send_chat_action(message.chat.id, 'record_audio')
        encoded_text = urllib.parse.quote(text)
        tts_url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={{encoded_text}}&tl={{lang}}&client=tw-ob"
        try:
            bot.send_voice(message.chat.id, tts_url)
        except:
            bot.reply_to(message, "Ошибка при создании аудио.")
        return

    # Рисование
    if text.lower().startswith("рисуй "):
        prompt = text[6:].strip()
        bot.send_chat_action(message.chat.id, 'upload_photo')
        bot.send_photo(message.chat.id, f"https://pollinations.ai/p/{{urllib.parse.quote(prompt)}}", caption=f"🎨: {{prompt}}")
        return

    # ИИ Текст
    if text not in [strings['ru']['btn_ques'], strings['tj']['btn_ques']]:
        try:
            bot.send_chat_action(message.chat.id, 'typing')
            res = requests.get(f"https://text.pollinations.ai/{{urllib.parse.quote(text)}}", timeout=25)
            bot.reply_to(message, res.text)
        except:
            bot.reply_to(message, strings[lang]['error_ai'])

if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling()