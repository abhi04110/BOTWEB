import os
import time
import threading
from flask import Flask, render_template_string, request, redirect
import telebot
from groq import Groq

app = Flask(__name__)

# --- CONFIGURATION ---
# Aap environment variables mein apni GROQ_API_KEY dalenge
GROQ_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_KEY)

# Bots ko manage karne ke liye dictionary
running_bots = {}
# Chat memory store karne ke liye (Last 20 messages)
chat_memory = {}

# --- CSS & HTML INTERFACE ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>TECHY ABHI | Bot Creator</title>
    <style>
        body { background-color: #0a0e14; color: #00d4ff; font-family: 'Segoe UI', sans-serif; text-align: center; }
        .container { border: 2px solid #00d4ff; border-radius: 15px; width: 50%; margin: 50px auto; padding: 20px; box-shadow: 0 0 20px #00d4ff; }
        h1 { color: #fff; text-shadow: 0 0 10px #00d4ff; }
        input, select, textarea { width: 80%; padding: 10px; margin: 10px 0; border-radius: 5px; border: 1px solid #00d4ff; background: #161b22; color: white; }
        .btn { background: #00d4ff; color: #000; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; }
        .footer { margin-top: 20px; font-size: 14px; color: #888; }
        .dev { color: #ff0055; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔱 TECHY ABHI</h1>
        <p>Create Your Human-Like AI Bot</p>
        <form method="POST" action="/start_bot">
            <input type="text" name="token" placeholder="Telegram Bot Token" required><br>
            <input type="text" name="admin_id" placeholder="Admin Telegram ID (Numeric)" required><br>
            <input type="text" name="bot_name" placeholder="Bot Name"><br>
            <input type="text" name="dev_name" placeholder="Developer Name (Abhi or Yours)"><br>
            <select name="gender">
                <option value="Male">Boy (Larka)</option>
                <option value="Female">Girl (Larki)</option>
            </select><br>
            <textarea name="behavior" placeholder="Bot ka swabhav kaisa ho? (e.g. Friendly, Naughty, Rude)"></textarea><br>
            <button type="submit" class="btn">🚀 ACTIVATE GOD MODE</button>
        </form>
        <br>
        <a href="https://t.me/abhi0w0"><button class="btn" style="background:#24a1de;">Join Telegram: @abhi0w0</button></a>
        <div class="footer">
            Developer: <span class="dev">Abhi</span> | Design by 🔱 TECHY ABHI
        </div>
    </div>
</body>
</html>
"""

# --- BOT ENGINE ---
def start_telegram_bot(token, admin_id, bot_name, dev_name, gender, behavior):
    bot = telebot.TeleBot(token)
    
    # Spam control variable
    spam_status = {}

    def get_ai_response(user_id, user_text):
        # Memory Management (Last 15-20 msgs)
        if user_id not in chat_memory: chat_memory[user_id] = []
        chat_memory[user_id].append({"role": "user", "content": user_text})
        if len(chat_memory[user_id]) > 20: chat_memory[user_id].pop(0)

        system_prompt = f"Your name is {bot_name}. Created by {dev_name}. Gender: {gender}. Behavior: {behavior}. " \
                        f"Talk in Hinglish like a real human. Don't act like a robot. Help others."
        
        messages = [{"role": "system", "content": system_prompt}] + chat_memory[user_id]
        
        try:
            completion = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=messages)
            ai_msg = completion.choices[0].message.content
            chat_memory[user_id].append({"role": "assistant", "content": ai_msg})
            return ai_msg
        except: return "Net slow hai thoda, firse bolna?"

    # COMMANDS
    @bot.message_handler(commands=['help'])
    def help_cmd(m):
        msg = "🔱 TECHY ABHI BOT COMMANDS:\n\n" \
              "/help - Show this list\n/kick - Ban user\n/unban - Unban\n" \
              "/mute - Mute\n/unmute - Unmute\n/spam [text] - Start spamming\n" \
              "/stop - Stop spam\n/clear - Wipe memory\n/me - About Dev\n/rules - Group Rules"
        bot.reply_to(m, msg)

    @bot.message_handler(commands=['kick'])
    def kick_user(m):
        if str(m.from_user.id) == admin_id:
            if m.reply_to_message:
                bot.ban_chat_member(m.chat.id, m.reply_to_message.from_user.id)
                bot.send_message(m.chat.id, "Banda uda diya! ✅")
        else: bot.reply_to(m, "Sirf Admin (Abhi) ye kar sakta hai!")

    @bot.message_handler(commands=['spam'])
    def start_spam(m):
        if str(m.from_user.id) == admin_id:
            text = m.text.replace("/spam", "").strip()
            if not text: return bot.reply_to(m, "Kuch likho to sahi!")
            spam_status[m.chat.id] = True
            while spam_status.get(m.chat.id):
                bot.send_message(m.chat.id, text)
                time.sleep(0.5)
        else: bot.reply_to(m, "Spamming allowed nahi hai aapko!")

    @bot.message_handler(commands=['stop'])
    def stop_spam(m):
        spam_status[m.chat.id] = False
        bot.reply_to(m, "Spam Stopped. 🛑")

    @bot.message_handler(commands=['me'])
    def about_me(m):
        info = f"I am {bot_name}\nDeveloper: {dev_name if dev_name else '@a6h1ii'}\nPower by: TECHY ABHI"
        bot.reply_to(m, info)

    @bot.message_handler(commands=['clear'])
    def clear_mem(m):
        chat_memory[m.from_user.id] = []
        bot.reply_to(m, "Memory clear kar di! Nayi shuruat karte hain.")

    # HUMAN CHAT LOGIC
    @bot.message_handler(func=lambda m: True)
    def handle_all_msgs(m):
        if m.text.startswith('/'): return
        response = get_ai_response(m.from_user.id, m.text)
        bot.reply_to(m, response)

    bot.polling(none_stop=True)

# --- FLASK ROUTES ---
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/start_bot', methods=['POST'])
def start_bot():
    data = request.form
    t = threading.Thread(target=start_telegram_bot, args=(
        data['token'], data['admin_id'], data['bot_name'], 
        data['dev_name'], data['gender'], data['behavior']
    ))
    t.start()
    return "<h1>Bot Successfully Activated!</h1><p>Go to Telegram and check.</p><a href='/'>Back</a>"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
          
