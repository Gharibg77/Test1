import telebot
import time
import os
import yt_dlp
from telebot.types import ChatPermissions
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

# =========================================================
# 🔐 منطقة الإعدادات والمفاتيح
# =========================================================
TELEGRAM_TOKEN = "7940507828:AAE1v2EfeYkSREqxr6L8_eY5ENOHDkpzeeI"
GOOGLE_API_KEY = "AIzaSyCZ-22b6mAh_F7k8IyPIFldiH6MYCp_3D0" # تأكد من أن المفتاح يعمل

MODEL_NAME = "gemini-1.5-flash"

# =========================================================
# ⚙️ تهيئة البوت والاتصال
# =========================================================
genai.configure(api_key=GOOGLE_API_KEY)

# إعدادات الأمان (للسماح بكل أنواع الكلام وتجنب الحظر)
safety_settings = {
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
}

SYSTEM_INSTRUCTION = """
أنت مساعد ذكي ومرح اسمك 'ايبو'. 
تحدث باللهجة العراقية الودودة جداً.
"""

model = genai.GenerativeModel(
    model_name=MODEL_NAME,
    system_instruction=SYSTEM_INSTRUCTION,
    safety_settings=safety_settings # تطبيق إلغاء الفلاتر
)

bot = telebot.TeleBot(TELEGRAM_TOKEN)

BOT_INFO = bot.get_me()
BOT_ID = BOT_INFO.id
BOT_NAME = "ايبو"

# ذاكرة المحادثات (بسيط جداً لتجنب الأخطاء)
# سنحفظ الذاكرة كقائمة نصوص بسيطة لكل مستخدم
chat_sessions = {}

print(f"✅ تم تشغيل البوت '{BOT_NAME}' (نسخة جيميني بدون فلاتر)...")

# =========================================================
# 🛠️ دوال مساعدة
# =========================================================
def is_user_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ['administrator', 'creator']
    except: return False

def extract_time_limit(text):
    args = text.split()
    duration = 0
    unit_text = ""
    for arg in args:
        if any(char.isdigit() for char in arg) and ("د" in arg or "س" in arg or "ي" in arg):
            num = int(''.join(filter(str.isdigit, arg)))
            if "د" in arg: duration = num * 60; unit_text = f"{num} دقائق"
            elif "س" in arg: duration = num * 3600; unit_text = f"{num} ساعات"
            elif "ي" in arg: duration = num * 86400; unit_text = f"{num} أيام"
            break
    return duration, unit_text

# =========================================================
# 🎵 قسم الموسيقى
# =========================================================
@bot.message_handler(func=lambda m: m.text and m.text.startswith("يو "))
def download_youtube_audio(message):
    chat_id = message.chat.id
    query = message.text.replace("يو ", "", 1).strip()
    if not query:
        bot.reply_to(message, "اكتب اسم الأغنية بعد 'يو'")
        return
    wait_msg = bot.reply_to(message, f"🚀 جاري البحث عن: {query} ...")
    file_path = ""
    try:
        ydl_opts = {
            'format': 'bestaudio[ext=m4a]/bestaudio/best',
            'outtmpl': 'downloads/%(id)s.%(ext)s',
            'noplaylist': True,
            'quiet': True
        }
        if not os.path.exists('downloads'): os.makedirs('downloads')
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch:{query}", download=True)
            if 'entries' in info: info = info['entries'][0]
            video_title = info.get('title', 'Audio')
            video_id = info.get('id')
            file_path = f"downloads/{video_id}.{info['ext']}"
        bot.edit_message_text(f"✅ لقيتها: {video_title}\nجاري الرفع...", chat_id, wait_msg.message_id)
        with open(file_path, 'rb') as audio:
            bot.send_audio(chat_id, audio, title=video_title, performer=BOT_NAME, caption="نسخة سريعة ⚡", timeout=120)
        if os.path.exists(file_path): os.remove(file_path)
        bot.delete_message(chat_id, wait_msg.message_id)
    except Exception as e:
        print(f"Music Error: {e}")
        bot.edit_message_text("❌ خطأ.", chat_id, wait_msg.message_id)
        if file_path and os.path.exists(file_path): os.remove(file_path)

# =========================================================
# 👮‍♂️ قسم الإدارة
# =========================================================
@bot.message_handler(func=lambda m: m.text and "الغاء كتم" in m.text and m.reply_to_message)
def unmute_member(message):
    if not is_user_admin(message.chat.id, message.from_user.id): return
    bot.restrict_chat_member(message.chat.id, message.reply_to_message.from_user.id, permissions=ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True))
    bot.reply_to(message, "تم إلغاء الكتم 🎤")

@bot.message_handler(func=lambda m: m.text and "كتم" in m.text and "الغاء" not in m.text and m.reply_to_message)
def mute_member(message):
    if not is_user_admin(message.chat.id, message.from_user.id): return
    try:
        duration, unit_text = extract_time_limit(message.text)
        until = int(time.time()) + duration if duration > 0 else None
        bot.restrict_chat_member(message.chat.id, message.reply_to_message.from_user.id, until_date=until, permissions=ChatPermissions(can_send_messages=False))
        bot.reply_to(message, "اششش 🤐")
    except: pass

@bot.message_handler(func=lambda m: m.text and "طرد" in m.text and m.reply_to_message)
def ban_member(message):
    if not is_user_admin(message.chat.id, message.from_user.id): return
    try: bot.ban_chat_member(message.chat.id, message.reply_to_message.from_user.id); bot.reply_to(message, "تم الطرد ✈️")
    except: pass

# =========================================================
# 💎 قسم الذكاء الاصطناعي (معدل لإصلاح الخطأ)
# =========================================================
@bot.message_handler(func=lambda message: True)
def handle_ai_chat(message):
    if not message.text: return
    is_name_mentioned = BOT_NAME in message.text
    is_reply_to_bot = message.reply_to_message and message.reply_to_message.from_user.id == BOT_ID

    if not (is_name_mentioned or is_reply_to_bot): return

    bot.send_chat_action(message.chat.id, 'typing')

    try:
        chat_id = message.chat.id
        user_name = message.from_user.first_name.replace(":", " ")
        full_msg = f"{user_name}: {message.text}"

        # التحقق هل توجد جلسة محادثة سابقة؟
        if chat_id not in chat_sessions:
            chat_sessions[chat_id] = model.start_chat(history=[])
        
        chat = chat_sessions[chat_id]

        # إرسال الرسالة
        response = chat.send_message(full_msg)
        
        # التأكد من وجود نص في الرد
        if response.text:
            bot.reply_to(message, response.text, parse_mode='Markdown')
        else:
            bot.reply_to(message, "مادري شجاوب 😅")

    except Exception as e:
        # طباعة الخطأ الحقيقي في الشاشة السوداء لتعرف السبب
        print(f"❌ GEMINI ERROR: {e}")
        
        # إذا كان الخطأ بسبب الإيموجي أو المحتوى
        if "finish_reason" in str(e):
             bot.reply_to(message, "جوجل ما قبل يجاوب على هذا السؤال (حماية).")
             # إعادة تشغيل الذاكرة لأنها قد تكون علقت
             chat_sessions[chat_id] = model.start_chat(history=[])
        else:
             bot.reply_to(message, f"دخت شوية (خطأ تقني).")

# تشغيل البوت
bot.infinity_polling()

