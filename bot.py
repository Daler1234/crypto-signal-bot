import telebot
from telebot import types
import requests
import pandas as pd
import os
from threading import Thread
from http.server import HTTPServer, BaseHTTPRequestHandler

API_TOKEN = os.environ.get('BOT_TOKEN', '')

bot = telebot.TeleBot(API_TOKEN)

BINANCE_PAIRS = {
    '🥇 Gold (PAXG/USDT)': 'PAXGUSDT',
    '₿ Bitcoin (BTC/USDT)': 'BTCUSDT',
    '💎 Ethereum (ETH/USDT)': 'ETHUSDT',
    '☀️ Solana (SOL/USDT)': 'SOLUSDT',
    '🟡 BNB (BNB/USDT)': 'BNBUSDT',
    '💧 Ripple (XRP/USDT)': 'XRPUSDT',
    '🐕 Dogecoin (DOGE/USDT)': 'DOGEUSDT',
    '✈️ Toncoin (TON/USDT)': 'TONUSDT',
    '⚡️ Avalanche (AVAX/USDT)': 'AVAXUSDT',
    '🔗 Chainlink (LINK/USDT)': 'LINKUSDT'
}

def get_binance_klines(symbol, interval='5m', limit=200):
    host = "https://binance.com"
    path = f"/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    url = "https://" + host + path
    response = requests.get(url, timeout=10)
    if response.status_code != 200:
        return None
    data = response.json()
    df = pd.DataFrame(data, columns=[
        'open_time', 'Open', 'High', 'Low', 'Close', 'Volume',
        'close_time', 'qav', 'num_trades', 'taker_base_vol', 'taker_quote_vol', 'ignore'
    ])
    for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
        df[col] = df[col].astype(float)
    return df

def analyze_binance(symbol):
    try:
        df = get_binance_klines(symbol, interval='5m', limit=200)
        if df is None or len(df) < 50:
            return "❌ Binance серверидан маълумот олишда хатолик."

        # 1. RSI (14)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # 2. EMA (20) ва EMA (50) тренд чизиқлари
        df['EMA20'] = df['Close'].ewm(span=20, adjust=False).mean()
        df['EMA50'] = df['Close'].ewm(span=50, adjust=False).mean()

        # 3. MACD (12, 26, 9)
        ema12 = df['Close'].ewm(span=12, adjust=False).mean()
        ema26 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = ema12 - ema26
        df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()

        # Тарихий натижа
        df['Next_Up'] = (df['Close'].shift(-1) > df['Close']).astype(int)

        curr_price = df['Close'].iloc[-1]
        curr_rsi = df['RSI'].iloc[-1]
        curr_ema20 = df['EMA20'].iloc[-1]
        curr_ema50 = df['EMA50'].iloc[-1]
        curr_macd = df['MACD'].iloc[-1]
        curr_sig = df['Signal_Line'].iloc[-1]

        similar = df[(df['RSI'] >= curr_rsi - 6) & (df['RSI'] <= curr_rsi + 6)].iloc[:-1]
        up_prob = (similar['Next_Up'].mean() * 100) if len(similar) >= 10 else 50.0

        score = 0
        if curr_price > curr_ema20 > curr_ema50:
            score += 4.0
            trend = "Кучли Ўсиш (Bullish) 📈"
        elif curr_price < curr_ema20 < curr_ema50:
            score -= 4.0
            trend = "Кучли Пасайиш (Bearish) 📉"
        else:
            trend = "Ёнлама ҳаракат (Флэт) ↔️"

        if curr_macd > curr_sig:
            score += 3.0
            macd_text = "Юқорига импульс 🟢"
        else:
            score -= 3.0
            macd_text = "Пастга импульс 🔴"

        up_prob = max(15.0, min(88.0, up_prob + score))
        down_prob = 100 - up_prob

        if up_prob >= 56:
            direction = "🟢 ЮҚОРИГА (CALL / BUY)"
            prob = up_prob
        elif down_prob >= 56:
            direction = "🔴 ПАСТГА (PUT / SELL)"
            prob = down_prob
        else:
            direction = "⚪️ КУТИШ (Аниқ сигнал йўқ)"
            prob = max(up_prob, down_prob)

        price_fmt = f"{curr_price:.2f}" if curr_price > 10 else f"{curr_price:.4f}"

        return (
            f"⚡️ **Binance Жонли Таҳлил (M5):**\n\n"
            f"💰 Жорий нарх: `${price_fmt}`\n"
            f"📈 RSI (14): `{curr_rsi:.1f}`\n"
            f"🧭 Тренд (EMA 20/50): {trend}\n"
            f"📊 MACD: {macd_text}\n"
            f"🎯 Сигнал: **{direction}**\n"
            f"🎲 Эҳтимоллик: **{prob:.1f}%**\n\n"
            f"⚠️ *Эслатма: Математик индикаторлар таҳлили, молиявий кафолат эмас.*"
        )
    except Exception as e:
        return f"⚠️ Хатолик: {str(e)}"

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(name) for name in BINANCE_PAIRS.keys()]
    markup.add(*buttons)
    bot.send_message(
        message.chat.id,
        "⚡️ **Binance API** орқали жонли таҳлил ботига хуш келибсиз! Активни танланг:",
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.message_handler(func=lambda message: message.text in BINANCE_PAIRS)
def handle_pair(message):
    pair_name = message.text
    symbol = BINANCE_PAIRS[pair_name]
    wait_msg = bot.send_message(message.chat.id, f"⏳ Binance'дан {pair_name} маълумотлари олинмоқда...")
    result = analyze_binance(symbol)
    bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=wait_msg.message_id,
        text=f"**{pair_name}**\n{result}",
        parse_mode='Markdown'
    )

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    server.serve_forever()

if __name__ == '__main__':
    Thread(target=run_web_server, daemon=True).start()
    print("Binance бот ишга тушди...")
    bot.infinity_polling()
