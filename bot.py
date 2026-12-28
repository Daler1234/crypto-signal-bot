import time
import requests
import telebot
from telebot import types
from tradingview_ta import TA_Handler, Interval

# БУ ЕРГА ЎЗ БОТИНГИЗ ТОКЕНИНИ ЁЗИНГ:
BOT_TOKEN = "СИЗНИНГ_БОТ_ТОКЕНИНГИЗ"

bot = telebot.TeleBot(BOT_TOKEN)

COINS = {
    "🥇 Gold (PAXG/USDT)": "PAXG/USDT",
    "₿ Bitcoin (BTC/USDT)": "BTC/USDT",
    "💎 Ethereum (ETH/USDT)": "ETH/USDT",
    "☀️ Solana (SOL/USDT)": "SOL/USDT",
    "🟡 BNB (BNB/USDT)": "BNB/USDT",
    "💧 Ripple (XRP/USDT)": "XRP/USDT",
    "🐕 Dogecoin (DOGE/USDT)": "DOGE/USDT",
    "✈️ Toncoin (TON/USDT)": "TON/USDT",
    "⚡ Avalanche (AVAX/USDT)": "AVAX/USDT",
    "🔗 Chainlink (LINK/USDT)": "LINK/USDT"
}

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(name) for name in COINS.keys()]
    markup.add(*buttons)
    return markup

def analyze_coin(symbol_pair):
    clean_symbol = symbol_pair.replace("/", "")
    dash_symbol = symbol_pair.replace("/", "-")

    # 1-ДАРАЖА: TradingView
    try:
        handler = TA_Handler(
            symbol=clean_symbol,
            screener="crypto",
            exchange="BINANCE",
            interval=Interval.INTERVAL_5_MINUTES
        )
        analysis = handler.get_analysis()
        summary = analysis.summary

        buy = summary.get("BUY", 0)
        sell = summary.get("SELL", 0)
        neutral = summary.get("NEUTRAL", 0)
        total = buy + sell + neutral or 1

        if buy > sell:
            direction = "🟢 BUY (ЮҚОРИГА)"
            strength = round((buy / total) * 100)
        elif sell > buy:
            direction = "🔴 SELL (ПАСТГА)"
            strength = round((sell / total) * 100)
        else:
            direction = "⚪ NEUTRAL (КУТИШ)"
            strength = round((neutral / total) * 100)

        blocks = round(strength / 10)
        bar = "🟩" * blocks + "⬜" * (10 - blocks)
        tv_price = f"${analysis.indicators.get('close')}"
    except Exception:
        direction = "⚠️ Маълумот олишда хатолик"
        strength = 0
        bar = "⬜" * 10
        buy = sell = neutral = 0
        tv_price = "—"

    # 2-ДАРАЖА: KuCoin
    kc_price = "—"
    try:
        res = requests.get(f"https://kucoin.com{dash_symbol}", timeout=4).json()
        if res.get("code") == "200000" and res.get("data"):
            kc_price = f"${res['data']['price']}"
    except Exception:
        pass

    # 3-ДАРАЖА: OKX
    okx_price = "—"
    try:
        res = requests.get(f"https://okx.com{dash_symbol}", timeout=4).json()
        if res.get("code") == "0" and res.get("data"):
            okx_price = f"${res['data'][0]['last']}"
    except Exception:
        pass

    return (
        f"📊 *{symbol_pair}* (5m таҳлил)\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎯 Сигнал: *{direction}*\n"
        f"⚡ Сигнал кучи: *{strength}%*\n"
        f"{bar}\n\n"
        f"📈 *TradingView (26 индикатор):*\n"
        f"• Buy: `{buy}` | Sell: `{sell}` | Neutral: `{neutral}`\n\n"
        f"💰 *Биржа нархлари:*\n"
        f"1️⃣ TradingView: `{tv_price}`\n"
        f"2️⃣ KuCoin: `{kc_price}`\n"
        f"3️⃣ OKX: `{okx_price}`"
    )

@bot.message_handler(commands=["start"])
def send_welcome(message):
    bot.send_message(
        message.chat.id,
        "⚡ *TradingView + KuCoin + OKX* жонли фоизли таҳлил ботига хуш келибсиз!\nАктивни танланг:",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@bot.message_handler(func=lambda message: message.text in COINS)
def handle_coin(message):
    symbol_pair = COINS[message.text]
    msg = bot.send_message(message.chat.id, f"⏳ *{symbol_pair}* — TradingView таҳлил қилинмоқда (1/3)...", parse_mode="Markdown")
    time.sleep(0.5)
    bot.edit_message_text(f"⏳ *{symbol_pair}* — KuCoin ва OKX текширилмоқда (2/3)...", message.chat.id, msg.message_id, parse_mode="Markdown")
    
    report = analyze_coin(symbol_pair)
    bot.edit_message_text(report, message.chat.id, msg.message_id, parse_mode="Markdown")

bot.infinity_polling()
