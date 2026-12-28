import time
import requests
import telebot
from telebot import types
from tradingview_ta import TA_Handler, Interval

# @BotFather берган янги токенингизни шу ерга қўйинг:
BOT_TOKEN = "9168431994:AAE00XZdAHHbCZrRnDnd6JlCktCoSN-p3Zo"

bot = telebot.TeleBot(BOT_TOKEN)

# Валюталар (Forex) ва Крипто рўйхати
ASSETS = {
    # Forex валюталар ва Олтин
    "🇪🇺 EUR/USD": ("EURUSD", "forex", "FX_IDC"),
    "🇬🇧 GBP/USD": ("GBPUSD", "forex", "FX_IDC"),
    "🇯🇵 USD/JPY": ("USDJPY", "forex", "FX_IDC"),
    "🇨🇭 USD/CHF": ("USDCHF", "forex", "FX_IDC"),
    "🇦🇺 AUD/USD": ("AUDUSD", "forex", "FX_IDC"),
    "🇨🇦 USD/CAD": ("USDCAD", "forex", "FX_IDC"),
    "🥇 XAU/USD (Gold)": ("XAUUSD", "cfd", "OANDA"),
    
    # Криптовалюталар
    "₿ BTC/USDT": ("BTCUSDT", "crypto", "BINANCE"),
    "💎 ETH/USDT": ("ETHUSDT", "crypto", "BINANCE"),
    "☀️ SOL/USDT": ("SOLUSDT", "crypto", "BINANCE"),
    "🟡 BNB/USDT": ("BNBUSDT", "crypto", "BINANCE"),
    "💧 XRP/USDT": ("XRPUSDT", "crypto", "BINANCE"),
    "🐕 DOGE/USDT": ("DOGEUSDT", "crypto", "BINANCE"),
    "✈️ TON/USDT": ("TONUSDT", "crypto", "OKX"),
    "⚡ AVAX/USDT": ("AVAXUSDT", "crypto", "BINANCE"),
    "🔗 LINK/USDT": ("LINKUSDT", "crypto", "BINANCE"),
    "🔵 ADA/USDT": ("ADAUSDT", "crypto", "BINANCE"),
    "🟣 DOT/USDT": ("DOTUSDT", "crypto", "BINANCE"),
    "⚪ LTC/USDT": ("LTCUSDT", "crypto", "BINANCE"),
    "🌐 NEAR/USDT": ("NEARUSDT", "crypto", "BINANCE"),
}

TIMEFRAMES = {
    "1m": ("1 дақиқа", Interval.INTERVAL_1_MINUTE),
    "5m": ("5 дақиқа", Interval.INTERVAL_5_MINUTES),
    "15m": ("15 дақиқа", Interval.INTERVAL_15_MINUTES),
    "1h": ("1 соат", Interval.INTERVAL_1_HOUR),
}

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(name) for name in ASSETS.keys()]
    markup.add(*buttons)
    return markup

def timeframe_keyboard(asset_name):
    markup = types.InlineKeyboardMarkup(row_width=4)
    btns = [
        types.InlineKeyboardButton(text=tf, callback_data=f"tf|{asset_name}|{tf}")
        for tf in TIMEFRAMES.keys()
    ]
    markup.add(*btns)
    return markup

def run_multi_analysis(asset_name, tf_key):
    symbol, screener, exchange = ASSETS[asset_name]
    tf_label, tv_interval = TIMEFRAMES[tf_key]
    
    # 1-ДАРАЖА: TradingView (26 индикатор бўйича фоиз)
    try:
        handler = TA_Handler(
            symbol=symbol,
            screener=screener,
            exchange=exchange,
            interval=tv_interval
        )
        analysis = handler.get_analysis()
        summary = analysis.summary
        
        buy = summary.get("BUY", 0)
        sell = summary.get("SELL", 0)
        neutral = summary.get("NEUTRAL", 0)
        total = buy + sell + neutral or 1
        
        if buy > sell:
            signal = "🟢 LONG (BUY / ЮҚОРИГА)"
            strength = round((buy / total) * 100)
        elif sell > buy:
            signal = "🔴 SELL (SHORT / ПАСТГА)"
            strength = round((sell / total) * 100)
        else:
            signal = "⚪ NEUTRAL (КУТИШ)"
            strength = round((neutral / total) * 100)
            
        blocks = round(strength / 10)
        bar = "🟩" * blocks + "⬜" * (10 - blocks) if buy >= sell else "🟥" * blocks + "⬜" * (10 - blocks)
        tv_price = analysis.indicators.get("close", "—")
        rsi = round(analysis.indicators.get("RSI", 0), 1)
    except Exception:
        return f"❌ *{asset_name}* учун TradingView таҳлилида вақтинчалик узилиш бўлди. Бошқа таймфреймни синаб кўринг."

    extra_sources = ""
    
    # Агар Крипто бўлса -> 2. KuCoin, 3. OKX, 4. CoinGecko
    if screener == "crypto":
        dash_pair = symbol.replace("USDT", "-USDT")
        
        # 2-даража: KuCoin
        kc_price = "—"
        try:
            r = requests.get(f"https://kucoin.com{dash_pair}", timeout=4).json()
            if r.get("code") == "200000" and r.get("data"):
                kc_price = f"${r['data']['price']}"
        except Exception:
            pass
            
        # 3-даража: OKX
        okx_price = "—"
        try:
            r = requests.get(f"https://okx.com{dash_pair}", timeout=4).json()
            if r.get("code") == "0" and r.get("data"):
                okx_price = f"${r['data'][0]['last']}"
        except Exception:
            pass

        extra_sources = (
            f"1️⃣ *TradingView:* `${tv_price}`\n"
            f"2️⃣ *KuCoin:* `{kc_price}`\n"
            f"3️⃣ *OKX:* `{okx_price}`\n"
        )
    else:
        # Агар Forex валюта бўлса -> 2. ExchangeRate API
        fx_rate = "—"
        try:
            base, quote = symbol[:3], symbol[3:]
            if base != "XAU":
                r = requests.get(f"https://er-api.com{base}", timeout=4).json()
                if r.get("result") == "success":
                    fx_rate = r["rates"].get(quote, "—")
        except Exception:
            pass
            
        extra_sources = (
            f"1️⃣ *TradingView ({exchange}):* `{tv_price}`\n"
            f"2️⃣ *Forex Spot API:* `{fx_rate}`\n"
        )

    return (
        f"🤖 *AI SIGNAL ANALYZER*\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📌 Актив: *{asset_name}*\n"
        f"⏱ Вақт оралиғи: *{tf_label} ({tf_key})*\n\n"
        f"🎯 Йўналиш: *{signal}*\n"
        f"⚡ Сигнал кучи: *{strength}%*\n"
        f"{bar}\n\n"
        f"📊 *Техник кўрсаткичлар (26 индикатор):*\n"
        f"• Long (Buy): `{buy}` | Sell: `{sell}` | Neutral: `{neutral}`\n"
        f"• RSI (14): `{rsi}`\n\n"
        f"🌐 *Манбалар нархи:*\n"
        f"{extra_sources}"
    )

@bot.message_handler(commands=["start"])
def start_cmd(message):
    bot.send_message(
        message.chat.id,
        "⚡ *Forex + Crypto AI Таҳлил Ботига хуш келибсиз!*\n\n"
        "Пастдаги рўйхатдан валюта ёки криптовалютани танланг:",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@bot.message_handler(func=lambda m: m.text in ASSETS)
def select_asset(message):
    asset_name = message.text
    bot.send_message(
        message.chat.id,
        f"📌 Танланди: *{asset_name}*\n⏱ Экспирация / таҳлил вақтини танланг:",
        parse_mode="Markdown",
        reply_markup=timeframe_keyboard(asset_name)
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("tf|"))
def handle_timeframe(call):
    _, asset_name, tf_key = call.data.split("|")
    msg_id = call.message.message_id
    chat_id = call.message.chat.id
    
    # Расмдагидек босқичма-босқич таҳлил анимацияси
    bot.edit_message_text(f"⏳ *{asset_name}* ({tf_key})\n🔍 1/4 — TradingView индикаторлари текширилмоқда...", chat_id, msg_id, parse_mode="Markdown")
    time.sleep(0.5)
    bot.edit_message_text(f"⏳ *{asset_name}* ({tf_key})\n📡 2/4 — Бозор импульси ва биржалар солиштирилмоқда...", chat_id, msg_id, parse_mode="Markdown")
    
    result = run_multi_analysis(asset_name, tf_key)
    bot.edit_message_text(result, chat_id, msg_id, parse_mode="Markdown", reply_markup=timeframe_keyboard(asset_name))

bot.infinity_polling()
