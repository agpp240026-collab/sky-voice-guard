import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ChatPermissions
import sqlite3
import time
import re

# زانیارییە سەرەکییەکان
TOKEN = "9065870886:AAEiBKgg1SFMwdmmpB-drfzWGT_NIKfYF2g"
MAIN_ADMIN_ID = 7691739224

bot = telebot.TeleBot(TOKEN)

# ڕێکخستنی داتابەیس (SQLite)
DB_PATH = "sky_guard.db"

def get_db():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS offenses (
        user_id INTEGER,
        chat_id INTEGER,
        count INTEGER,
        PRIMARY KEY (user_id, chat_id)
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS admins (
        user_id INTEGER PRIMARY KEY
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS bad_words (
        word TEXT PRIMARY KEY
    )''')
    cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (MAIN_ADMIN_ID,))

    INITIAL_BAD_WORDS = [
        # سووکایەتی بە دۆبلێر و کاری دۆبلاژ (کوردی)
        "دەنگی ناخۆشە", "دەنگتان ناخۆشە", "دەنگی لێ نایەت", "دەنگی زۆر خراپە",
        "دەنگی سەقەتە", "دەنگێکی بێزارکەرە", "دۆبلاژی فشە", "دۆبلاژی سەقەت",
        "دۆبلاژی خراپ", "دۆبلاژتان سەقەتە", "تێکتان داوە", "فیلمەکەتان تێکدا",
        "زنجیرەکەتان تێکدا", "دۆبلێری نەزان", "دۆبلێری فاشل", "دۆبلێری بێ ئەزموون",
        "وازی لێ بێنن", "دۆبلاژ مەکەن", "شەرمە ئەم دۆبلاژە", "بە ژێرنووس باشترە",
        "دۆبلاژەکە زۆر لاوازە", "هیچتان پێ نییە", "سەرتان لێ دەرناچێت", "دۆبلێری سەقەت",
        "بێ تامتان کردووە", "دەنگتان زۆر ناخۆشە", "شایەنی دۆبلاژ نین",
        # سووکایەتی بە دۆبلێر و کاری دۆبلاژ (لاتینی)
        "dangi naxosha", "dangtan naxosha", "dangi le nayat", "dangi zor xrapa",
        "dangi saqata", "doblazhi fsha", "doblazhi saqat", "doblazhi xrap",
        "doblazhtan saqata", "tektan dawa", "filmakatan tekda", "dobleri nazan",
        "dobleri fashl", "wazi le benn", "doblazh makan", "sharma am doblazha",
        "doblazhaka zor lawaza", "hichtan pe nya", "dobleri saqat",
        # سووکایەتی و ڕەخنەی ڕووخێنەر (ئینگلیزی)
        "bad dub", "worst dub", "terrible dub", "trash dub", "awful voice",
        "annoying voice", "ruined the movie", "ruined it", "garbage", "trash",
        "stupid", "idiot", "moron", "dumb", "loser", "pathetic", "shut up",
        "stfu", "wtf", "fuck", "fucking", "shit", "bullshit", "bitch",
        "asshole", "bastard", "dick", "pussy", "cunt", "slut", "whore",
        "son of a bitch", "motherfucker", "retard", "clown", "fake", "scam",
        "sucks", "you suck", "cringe", "worthless", "useless",
        # جنێو و وشەی نەشیاو (کوردی)
        "گوو", "گوو خواردن", "گووت خوارد", "سەگ", "سەگباب", "تووتکە سەگ",
        "کەر", "کەرە", "کەرەباب", "حیز", "قەحبە", "سۆزانی", "بێ ئەخلاق",
        "بێ شەرەف", "بێ نامووس", "بێ ڕەوشت", "گەواد", "قووندەر", "فاشل",
        "گەمژە", "نەزان", "نەفام", "دەبەنگ", "حەیوان", "ئاژەڵ", "تف", "تفوو",
        "لەعنەت", "خوێڕی", "سەرسەری", "چەپەڵ", "پیس", "ناشرین", "بێ قیمەت",
        "بێ نرخ", "درۆزن", "ساختەچی", "دز", "چەتە", "تڕ", "تڕحێو", "قۆڕ",
        # جنێو و وشەی نەشیاو (لاتینی)
        "gu", "guxwardn", "gut xward", "sag", "sagbab", "kar", "kara",
        "karabab", "hiz", "qahba", "sozani", "be axlaq", "be sharaf",
        "be namus", "be rawsht", "gawad", "qundar", "fashl", "gamzha",
        "nazan", "nafam", "dabang", "haywan", "azhal", "tf", "tfu",
        "lanat", "xweri", "sarsari", "chapal", "pis", "nashrin",
        "be qimat", "drozn", "saxtachi", "dz", "tr", "trhew", "qor"
    ]
    for w in INITIAL_BAD_WORDS:
        cursor.execute("INSERT OR IGNORE INTO bad_words (word) VALUES (?)", (w.lower(),))
    conn.commit()
    conn.close()

init_db()

def is_admin(user_id, chat_id=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,))
    res = cursor.fetchone()
    conn.close()
    if res:
        return True
    if chat_id:
        try:
            member = bot.get_chat_member(chat_id, user_id)
            if member.status in ['administrator', 'creator']:
                return True
        except:
            pass
    return False

def has_link(text):
    link_pattern = re.compile(r'(https?://\S+|www\.\S+|t\.me/\S+|@\w+)', re.IGNORECASE)
    return bool(link_pattern.search(text))

def has_bad_word(text):
    text_lower = text.lower()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT word FROM bad_words")
    words = [row[0] for row in cursor.fetchall()]
    conn.close()
    for w in words:
        if w in text_lower:
            return True
    return False

@bot.message_handler(commands=['start'])
def start_cmd(message):
    if is_admin(message.from_user.id):
        help_text = (
            "🛡️ **بەخێربێیت بۆ پانێڵی کۆنترۆڵی Sky Voice Guard**\n\n"
            "فەرمانە بەردەستەکان بۆ ئەدمینەکان:\n"
            "➕ `/addword وشە` — زیادکردنی وشەی قەدەغەکراو\n"
            "➖ `/delword وشە` — لادانی وشە لە لیست\n"
            "👤 `/addadmin ئایدی` — زیادکردنی ئەدمینی نوێ (وەک Ska)\n"
            "📊 `/stats` — بینینی ئاماری سەرپێچییەکان"
        )
        bot.reply_to(message, help_text, parse_mode="Markdown")
    else:
        bot.reply_to(message, "🛡️ ئەم بۆتە تایبەتە بە پاراستنی کەناڵ و کۆمێنتەکانی ستافی **Sky Voice**.", parse_mode="Markdown")

@bot.message_handler(commands=['addword'])
def add_word_cmd(message):
    if not is_admin(message.from_user.id):
        return
    word = message.text.replace('/addword', '').strip().lower()
    if not word:
        bot.reply_to(message, "⚠️ تکایە وشەکە بنووسە، نموونە:\n`/addword وشەی خراپ`", parse_mode="Markdown")
        return
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO bad_words (word) VALUES (?)", (word,))
    conn.commit()
    conn.close()
    bot.reply_to(message, f"✅ وشەی **({word})** زیادکرا بۆ لیستی قەدەغەکراوەکان.", parse_mode="Markdown")

@bot.message_handler(commands=['delword'])
def del_word_cmd(message):
    if not is_admin(message.from_user.id):
        return
    word = message.text.replace('/delword', '').strip().lower()
    if not word:
        bot.reply_to(message, "⚠️ تکایە وشەکە بنووسە، نموونە:\n`/delword وشەکە`", parse_mode="Markdown")
        return
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM bad_words WHERE word = ?", (word,))
    conn.commit()
    conn.close()
    bot.reply_to(message, f"🗑️ وشەی **({word})** لە لیستی قەدەغەکراوەکان لادرا.", parse_mode="Markdown")

@bot.message_handler(commands=['addadmin'])
def add_admin_cmd(message):
    if message.from_user.id != MAIN_ADMIN_ID:
        return
    try:
        new_admin_id = int(message.text.replace('/addadmin', '').strip())
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (new_admin_id,))
        conn.commit()
        conn.close()
        bot.reply_to(message, f"✅ بەکارهێنەر `{new_admin_id}` بوو بە ئەدمینی بۆتەکە و ڕاپۆرتی باندە هەمیشەییەکانی بۆ دەچێت.", parse_mode="Markdown")
    except:
        bot.reply_to(message, "⚠️ تکایە ئایدییەکە بە دروستی بنووسە، نموونە:\n`/addadmin 123456789`", parse_mode="Markdown")

@bot.message_handler(commands=['stats'])
def stats_cmd(message):
    if not is_admin(message.from_user.id):
        return
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM bad_words")
    total_words = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM offenses WHERE count = 1")
    temp_bans = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM offenses WHERE count >= 2")
    perm_bans = cursor.fetchone()[0]
    conn.close()
    bot.reply_to(
        message,
        f"📊 **ئاماری Sky Voice Guard:**\n\n"
        f"🚫 ژمارەی وشە قەدەغەکراوەکان: `{total_words}`\n"
        f"⏳ سزادراوانی ٢ ڕۆژە: `{temp_bans}`\n"
        f"⛔ باندکراوانی هەمیشەیی: `{perm_bans}`",
        parse_mode="Markdown"
    )

@bot.message_handler(func=lambda m: m.chat.type in ['group', 'supergroup'], content_types=['text', 'caption'])
def monitor_comments(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    
    if is_admin(user_id, chat_id) or (message.sender_chat and message.sender_chat.id == chat_id):
        return
    if message.from_user.id == 777000:
        return

    text = message.text or message.caption or ""
    
    if has_link(text) or has_bad_word(text):
        try:
            bot.delete_message(chat_id, message.message_id)
        except:
            pass

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT count FROM offenses WHERE user_id = ? AND chat_id = ?", (user_id, chat_id))
        row = cursor.fetchone()
        offense_count = row[0] if row else 0

        if offense_count == 0:
            cursor.execute("INSERT INTO offenses (user_id, chat_id, count) VALUES (?, ?, 1)", (user_id, chat_id))
            conn.commit()
            conn.close()
            
            until_time = int(time.time()) + (48 * 3600)
            try:
                bot.restrict_chat_member(
                    chat_id,
                    user_id,
                    until_date=until_time,
                    permissions=ChatPermissions(can_send_messages=False)
                )
            except:
                pass
        else:
            cursor.execute("UPDATE offenses SET count = count + 1 WHERE user_id = ? AND chat_id = ?", (user_id, chat_id))
            conn.commit()
            
            try:
                bot.ban_chat_member(chat_id, user_id)
            except:
                pass

            full_name = message.from_user.first_name or "بێ ناو"
            username = f"@{message.from_user.username}" if message.from_user.username else "نییە"
            chat_title = message.chat.title or "گرووپی کۆمێنت"

            report_text = (
                f"⛔ **باندی هەمیشەیی (سەرپێچی دووەم)**\n\n"
                f"👤 **ناو:** {full_name}\n"
                f"🆔 **ئایدی:** `{user_id}`\n"
                f"🔗 **یوزەرنەیم:** {username}\n"
                f"📢 **شوێن:** {chat_title}\n"
                f"💬 **کۆمێنتە قەدەغەکراوەکە:**\n`{text[:200]}`"
            )

            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("✅ لادانی باند (Unban)", callback_data=f"unban_{chat_id}_{user_id}"))

            cursor.execute("SELECT user_id FROM admins")
            admins_list = [r[0] for r in cursor.fetchall()]
            conn.close()

            for admin_id in admins_list:
                try:
                    bot.send_message(admin_id, report_text, parse_mode="Markdown", reply_markup=markup)
                except:
                    pass

@bot.callback_query_handler(func=lambda call: call.data.startswith("unban_"))
def handle_unban(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ تەنها ئەدمینەکان دەتوانن باند لاببەن!", show_alert=True)
        return

    parts = call.data.split("_")
    chat_id = int(parts[1])
    user_id = int(parts[2])

    try:
        bot.unban_chat_member(chat_id, user_id, only_if_banned=True)
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM offenses WHERE user_id = ? AND chat_id = ?", (user_id, chat_id))
        conn.commit()
        conn.close()
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=call.message.text + "\n\n✅ **باندەکە لەلایەن ئەدمینەوە لادرا.**",
            parse_mode="Markdown"
        )
        bot.answer_callback_query(call.id, "✅ باندەکە بە سەرکەوتوویی لادرا!")
    except Exception as e:
        bot.answer_callback_query(call.id, f"⚠️ کێشەیەک ڕوویدا: {e}", show_alert=True)

if __name__ == '__main__':
    bot.remove_webhook()
    print("Sky Voice Guard is running...")
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
