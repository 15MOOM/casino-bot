import logging
import random
import sqlite3
import asyncio
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# === НАСТРОЙКИ (ТВОИ ДАННЫЕ) ===
TOKEN = "8777072106:AAHMihqbJAS3ZoDckWvtC82CZ9mBYzTWCJM"
BOT_USERNAME = "Casino1488_Game_Bot"
ADMIN_IDS = [5157770167]

# === БАЗА ДАННЫХ ===
def init_db():
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            balance INTEGER DEFAULT 1000,
            total_bets INTEGER DEFAULT 0,
            total_wins INTEGER DEFAULT 0,
            joined_date TEXT,
            last_daily TEXT,
            is_banned INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def get_user(user_id, username=None, first_name=None):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = c.fetchone()
    
    if not user and username:
        c.execute('''
            INSERT INTO users (user_id, username, first_name, balance, joined_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, 1000, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = c.fetchone()
    
    conn.close()
    return user

def update_balance(user_id, amount):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def update_stats(user_id, won):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    if won:
        c.execute('UPDATE users SET total_bets = total_bets + 1, total_wins = total_wins + 1 WHERE user_id = ?', (user_id,))
    else:
        c.execute('UPDATE users SET total_bets = total_bets + 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

def get_top_users(limit=10):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute('SELECT first_name, balance, total_wins, total_bets FROM users WHERE is_banned = 0 ORDER BY balance DESC LIMIT ?', (limit,))
    top = c.fetchall()
    conn.close()
    return top

def get_all_users():
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("SELECT user_id, first_name, username, balance, is_banned FROM users ORDER BY balance DESC")
    users = c.fetchall()
    conn.close()
    return users

def get_user_by_username(username):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("SELECT user_id, first_name, username, balance FROM users WHERE username = ?", (username,))
    user = c.fetchone()
    conn.close()
    return user

def ban_user(user_id):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def unban_user(user_id):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_stats():
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    c.execute("SELECT SUM(total_bets) FROM users")
    total_bets = c.fetchone()[0] or 0
    c.execute("SELECT SUM(balance) FROM users")
    total_balance = c.fetchone()[0] or 0
    conn.close()
    return total_users, total_bets, total_balance

# === АНИМАЦИИ ===
async def roll_dice(update: Update, text: str, emoji: str = "🎲"):
    msg = await update.message.reply_text(text)
    await asyncio.sleep(1)
    await msg.delete()
    dice_msg = await update.message.reply_dice(emoji=emoji)
    await asyncio.sleep(2)
    return dice_msg.dice.value

# === ПРОВЕРКА БАНА ===
async def check_ban(user_id, update):
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("SELECT is_banned FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    conn.close()
    if result and result[0] == 1:
        await update.message.reply_text("🚫 Ты забанен в казино!")
        return True
    return False

# === КОМАНДЫ ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id, user.username, user.first_name)
    
    if await check_ban(user.id, update):
        return
    
    welcome = f"""
╔══════════════════════════════════╗
║      🎰 CASINO 1488 GAME 🎰      ║
╠══════════════════════════════════╣
║ Привет, {user.first_name}!              ║
╠══════════════════════════════════╣
║ 💰 Баланс: {user_data[3]} монет          ║
╠══════════════════════════════════╣
║ 🎲 /dice [ставка] - Кости        ║
║ 🎰 /slots [ставка] - Слоты       ║
║ 🎯 /darts [ставка] - Дартс       ║
║ 🏀 /basket [ставка] - Баскетбол  ║
║ 🎳 /bowling [ставка] - Боулинг   ║
║ 🪙 /flip [ставка] - Орёл/Решка   ║
╠══════════════════════════════════╣
║ 📊 /balance - Статистика         ║
║ 🏆 /top - Топ игроков            ║
║ 🎁 /daily - Бонус                ║
║ ❓ /help - Помощь                 ║
╚══════════════════════════════════╝
    """
    await update.message.reply_text(welcome)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
╔══════════════════════════════════╗
║           📋 ПОМОЩЬ 📋           ║
╠══════════════════════════════════╣
║ 🎲 КОСТИ: /dice [ставка]         ║
║    Победа: x2                    ║
╠══════════════════════════════════╣
║ 🎰 СЛОТЫ: /slots [ставка]        ║
║    Три одинаковых: x5-x10        ║
║    Два одинаковых: x2            ║
╠══════════════════════════════════╣
║ 🎯 ДАРТС: /darts [ставка]        ║
║    6 очков: x3, 4-5: x2          ║
╠══════════════════════════════════╣
║ 🏀 БАСКЕТ: /basket [ставка]      ║
║    4-5 очков: x2                 ║
╠══════════════════════════════════╣
║ 🎳 БОУЛИНГ: /bowling [ставка]    ║
║    5-6 очков: x3, 3-4: x2        ║
╠══════════════════════════════════╣
║ 🪙 ОРЁЛ/РЕШКА: /flip [ставка]    ║
║    Выигрыш: x2                   ║
╠══════════════════════════════════╣
║ 💰 /balance - Твой баланс        ║
║ 🏆 /top - Топ 10 игроков         ║
║ 🎁 /daily - 100 монет каждый день║
╚══════════════════════════════════╝
    """
    await update.message.reply_text(help_text)

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    balance = user_data[3]
    total_bets = user_data[4]
    total_wins = user_data[5]
    win_rate = (total_wins / total_bets * 100) if total_bets > 0 else 0
    
    text = f"""
╔══════════════════════════════════╗
║        💰 ТВОЙ БАЛАНС 💰         ║
╠══════════════════════════════════╣
║  Монеты: {balance}                     ║
╠══════════════════════════════════╣
║  Игр сыграно: {total_bets}               ║
║  Побед: {total_wins}                     ║
║  Процент: {win_rate:.1f}%                 ║
╚══════════════════════════════════╝
    """
    await update.message.reply_text(text)

async def daily_bonus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    last_daily = user_data[7]
    
    if last_daily:
        try:
            last_date = datetime.strptime(last_daily, "%Y-%m-%d %H:%M:%S")
            if datetime.now() - last_date < timedelta(hours=24):
                time_left = timedelta(hours=24) - (datetime.now() - last_date)
                hours = time_left.seconds // 3600
                minutes = (time_left.seconds % 3600) // 60
                await update.message.reply_text(f"⏳ Следующий бонус через {hours}ч {minutes}м")
                return
        except:
            pass
    
    bonus = 100
    update_balance(user.id, bonus)
    
    conn = sqlite3.connect('casino.db')
    c = conn.cursor()
    c.execute("UPDATE users SET last_daily = ? WHERE user_id = ?", 
              (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user.id))
    conn.commit()
    conn.close()
    
    await update.message.reply_text(f"🎁 Бонус +{bonus} монет!\n💰 Баланс: {user_data[3] + bonus}")

async def top_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
    top = get_top_users(10)
    
    if not top:
        await update.message.reply_text("😢 Пока нет игроков...")
        return
    
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    text = "╔══════════════════════════════════╗\n"
    text += "║        🏆 ТОП ИГРОКОВ 🏆        ║\n"
    text += "╠══════════════════════════════════╣\n"
    
    for i, player in enumerate(top):
        name = player[0] or "Аноним"
        balance = player[1]
        wins = player[2]
        games = player[3]
        win_rate = (wins / games * 100) if games > 0 else 0
        
        if len(name) > 10:
            name = name[:8] + ".."
        
        text += f"║ {medals[i]} {name:<10} {balance:>8}💰 ║\n"
        if i < len(top) - 1:
            text += "╟──────────────────────────────╢\n"
    
    text += "╚══════════════════════════════════╝"
    await update.message.reply_text(text)

# === ИГРЫ ===
async def dice_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ставку! Пример: /dice 50")
        return
    
    try:
        bet = int(context.args[0])
    except:
        await update.message.reply_text("❌ Ставка должна быть числом!")
        return
    
    if bet <= 0:
        await update.message.reply_text("❌ Ставка должна быть больше 0!")
        return
    
    if bet > user_data[3]:
        await update.message.reply_text(f"❌ Недостаточно монет! Баланс: {user_data[3]}")
        return
    
    player = await roll_dice(update, "🎲 Твой бросок...", "🎲")
    bot = await roll_dice(update, "🤖 Бросок бота...", "🎲")
    
    if player > bot:
        win = bet * 2
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎉 ПОБЕДА!\n\nТы: {player}\nБот: {bot}\n💰 +{win}"
    elif player < bot:
        update_balance(user.id, -bet)
        update_stats(user.id, False)
        result = f"😢 ПРОИГРЫШ\n\nТы: {player}\nБот: {bot}\n💸 -{bet}"
    else:
        result = f"🤝 НИЧЬЯ\n\nТы: {player}\nБот: {bot}"
    
    new_balance = get_user(user.id)[3]
    await update.message.reply_text(f"{result}\n💰 Баланс: {new_balance}")

async def darts_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ставку! Пример: /darts 50")
        return
    
    try:
        bet = int(context.args[0])
    except:
        await update.message.reply_text("❌ Ставка должна быть числом!")
        return
    
    if bet <= 0 or bet > user_data[3]:
        await update.message.reply_text(f"❌ Недостаточно монет! Баланс: {user_data[3]}")
        return
    
    score = await roll_dice(update, "🎯 Метаем дротики...", "🎯")
    
    if score == 6:
        win = bet * 3
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎯 ЯБЛОЧКО! x3\n\nОчки: {score}/6\n💰 +{win}"
    elif score >= 4:
        win = bet * 2
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎯 ХОРОШО! x2\n\nОчки: {score}/6\n💰 +{win}"
    else:
        update_balance(user.id, -bet)
        update_stats(user.id, False)
        result = f"😢 МИМО\n\nОчки: {score}/6\n💸 -{bet}"
    
    new_balance = get_user(user.id)[3]
    await update.message.reply_text(f"{result}\n💰 Баланс: {new_balance}")

async def basketball_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ставку! Пример: /basket 50")
        return
    
    try:
        bet = int(context.args[0])
    except:
        await update.message.reply_text("❌ Ставка должна быть числом!")
        return
    
    if bet <= 0 or bet > user_data[3]:
        await update.message.reply_text(f"❌ Недостаточно монет! Баланс: {user_data[3]}")
        return
    
    score = await roll_dice(update, "🏀 Бросок...", "🏀")
    
    if score >= 4:
        win = bet * 2
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🏀 ГОЛ! x2\n\nСчет: {score}/5\n💰 +{win}"
    else:
        update_balance(user.id, -bet)
        update_stats(user.id, False)
        result = f"😢 МИМО\n\nСчет: {score}/5\n💸 -{bet}"
    
    new_balance = get_user(user.id)[3]
    await update.message.reply_text(f"{result}\n💰 Баланс: {new_balance}")

async def bowling_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ставку! Пример: /bowling 50")
        return
    
    try:
        bet = int(context.args[0])
    except:
        await update.message.reply_text("❌ Ставка должна быть числом!")
        return
    
    if bet <= 0 or bet > user_data[3]:
        await update.message.reply_text(f"❌ Недостаточно монет! Баланс: {user_data[3]}")
        return
    
    score = await roll_dice(update, "🎳 Бросок...", "🎳")
    
    if score >= 5:
        win = bet * 3
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎳 СТРАЙК! x3\n\nСбито: {score}/6\n💰 +{win}"
    elif score >= 3:
        win = bet * 2
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎳 ХОРОШО! x2\n\nСбито: {score}/6\n💰 +{win}"
    else:
        update_balance(user.id, -bet)
        update_stats(user.id, False)
        result = f"😢 МИМО\n\nСбито: {score}/6\n💸 -{bet}"
    
    new_balance = get_user(user.id)[3]
    await update.message.reply_text(f"{result}\n💰 Баланс: {new_balance}")

async def slots_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ставку! Пример: /slots 50")
        return
    
    try:
        bet = int(context.args[0])
    except:
        await update.message.reply_text("❌ Ставка должна быть числом!")
        return
    
    if bet <= 0 or bet > user_data[3]:
        await update.message.reply_text(f"❌ Недостаточно монет! Баланс: {user_data[3]}")
        return
    
    msg = await update.message.reply_text("🎰 Крутим...")
    await asyncio.sleep(1)
    await msg.delete()
    
    slots = await update.message.reply_dice(emoji="🎰")
    await asyncio.sleep(2)
    value = slots.dice.value
    
    emojis = ["🍒", "🍋", "🍊", "🍇", "💎", "7️⃣"]
    res = [random.choice(emojis) for _ in range(3)]
    
    if value == 64:
        mult = 10
        win = bet * mult
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎊 ДЖЕКПОТ! x{mult}\n{res[0]} | {res[1]} | {res[2]}\n💰 +{win}"
    elif value >= 55:
        mult = 5
        win = bet * mult
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎉 БОЛЬШОЙ ВЫИГРЫШ! x{mult}\n{res[0]} | {res[1]} | {res[2]}\n💰 +{win}"
    elif value >= 40:
        win = bet * 2
        update_balance(user.id, win - bet)
        update_stats(user.id, True)
        result = f"🎉 ВЫИГРЫШ! x2\n{res[0]} | {res[1]} | {res[2]}\n💰 +{win}"
    else:
        update_balance(user.id, -bet)
        update_stats(user.id, False)
        result = f"😢 ПРОИГРЫШ\n{res[0]} | {res[1]} | {res[2]}\n💸 -{bet}"
    
    new_balance = get_user(user.id)[3]
    await update.message.reply_text(f"{result}\n💰 Баланс: {new_balance}")

async def flip_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_data = get_user(user.id)
    
    if await check_ban(user.id, update):
        return
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ставку! Пример: /flip 50")
        return
    
    try:
        bet = int(context.args[0])
    except:
        await update.message.reply_text("❌ Ставка должна быть числом!")
        return
    
    if bet <= 0 or bet > user_data[3]:
        await update.message.reply_text(f"❌ Недостаточно монет! Баланс: {user_data[3]}")
        return
    
    keyboard = [
        [
            InlineKeyboardButton("🦅 Орёл", callback_data=f"flip_heads_{bet}"),
            InlineKeyboardButton("🪙 Решка", callback_data=f"flip_tails_{bet}")
        ]
    ]
    await update.message.reply_text(f"💰 Ставка: {bet}\nВыбери:", reply_markup=InlineKeyboardMarkup(keyboard))

# === АДМИН КОМАНДЫ ===
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ Ты не админ!")
        return
    
    text = """
👑 **АДМИН ПАНЕЛЬ**

Команды:
/users - список игроков
/give @user сумма - выдать монеты
/ban @user - забанить
/unban @user - разбанить
/stats - статистика
    """
    await update.message.reply_text(text, parse_mode='Markdown')

async def users_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        return
    
    users = get_all_users()
    text = "👥 **ИГРОКИ**\n\n"
    for u in users[:20]:
        status = "🔴" if u[4] else "🟢"
        name = u[1] or u[2] or str(u[0])
        text += f"{status} {name[:15]}: {u[3]}💰\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def give_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        return
    
    if len(context.args) < 2:
        await update.message.reply_text("❌ /give @user сумма")
        return
    
    target = context.args[0]
    try:
        amount = int(context.args[1])
    except:
        await update.message.reply_text("❌ Сумма должна быть числом!")
        return
    
    target_id = None
    if target.startswith('@'):
        username = target[1:]
        user_data = get_user_by_username(username)
        if user_data:
            target_id = user_data[0]
    else:
        try:
            target_id = int(target)
        except:
            pass
    
    if not target_id:
        await update.message.reply_text("❌ Пользователь не найден!")
        return
    
    update_balance(target_id, amount)
    await update.message.reply_text(f"✅ Выдано {amount} монет {target}")

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        return
    
    if len(context.args) < 1:
        await update.message.reply_text("❌ /ban @user")
        return
    
    target = context.args[0]
    target_id = None
    
    if target.startswith('@'):
        username = target[1:]
        user_data = get_user_by_username(username)
        if user_data:
            target_id = user_data[0]
    else:
        try:
            target_id = int(target)
        except:
            pass
    
    if not target_id:
        await update.message.reply_text("❌ Пользователь не найден!")
        return
    
    ban_user(target_id)
    await update.message.reply_text(f"🔨 {target} забанен!")

async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        return
    
    if len(context.args) < 1:
        await update.message.reply_text("❌ /unban @user")
        return
    
    target = context.args[0]
    target_id = None
    
    if target.startswith('@'):
        username = target[1:]
        user_data = get_user_by_username(username)
        if user_data:
            target_id = user_data[0]
    else:
        try:
            target_id = int(target)
        except:
            pass
    
    if not target_id:
        await update.message.reply_text("❌ Пользователь не найден!")
        return
    
    unban_user(target_id)
    await update.message.reply_text(f"✅ {target} разбанен!")

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        return
    
    total_users, total_bets, total_balance = get_stats()
    text = f"""
📊 **СТАТИСТИКА**

👥 Игроков: {total_users}
🎲 Игр сыграно: {total_bets}
💰 Всего монет: {total_balance}
    """
    await update.message.reply_text(text, parse_mode='Markdown')

# === КНОПКИ ===
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if data.startswith('flip_'):
        parts = data.split('_')
        choice = parts[1]
        bet = int(parts[2])
        
        user = query.from_user
        user_data = get_user(user.id)
        
        if user_data[8] == 1:
            await query.edit_message_text("🚫 Ты забанен!")
            return
        
        if bet > user_data[3]:
            await query.edit_message_text("❌ Недостаточно монет!")
            return
        
        await query.edit_message_text("🪙 Подбрасываем...")
        coin = await query.message.reply_dice(emoji="🪙")
        await asyncio.sleep(2)
        
        result = 'heads' if coin.dice.value % 2 == 0 else 'tails'
        
        if choice == result:
            win = bet * 2
            update_balance(user.id, win - bet)
            update_stats(user.id, True)
            text = f"🎉 ПОБЕДА! +{win}"
        else:
            update_balance(user.id, -bet)
            update_stats(user.id, False)
            text = f"😢 ПРОИГРЫШ! -{bet}"
        
        new_balance = get_user(user.id)[3]
        await query.message.reply_text(f"{text}\n💰 Баланс: {new_balance}")

# === ЗАПУСК ===
def main():
    print("🔧 Инициализация...")
    init_db()
    
    print("🚀 Запуск бота...")
    app = Application.builder().token(TOKEN).build()
    
    # Команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("daily", daily_bonus))
    app.add_handler(CommandHandler("top", top_players))
    app.add_handler(CommandHandler("dice", dice_game))
    app.add_handler(CommandHandler("darts", darts_game))
    app.add_handler(CommandHandler("basket", basketball_game))
    app.add_handler(CommandHandler("bowling", bowling_game))
    app.add_handler(CommandHandler("slots", slots_game))
    app.add_handler(CommandHandler("flip", flip_game))
    
    # Админ команды
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("users", users_list))
    app.add_handler(CommandHandler("give", give_command))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(CommandHandler("stats", stats_command))
    
    # Кнопки
    app.add_handler(CallbackQueryHandler(button_handler))
    
    print(f"✅ Бот @{BOT_USERNAME} запущен!")
    print(f"👑 Админ ID: {ADMIN_IDS[0]}")
    app.run_polling()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        input("Нажми Enter...")