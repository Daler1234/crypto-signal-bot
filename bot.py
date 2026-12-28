import time
import requests
from tradingview_ta import TA_Handler, Interval

def get_signal_with_percentage(symbol_pair, timeframe="5m"):
    clean_symbol = symbol_pair.replace("/", "")   # BTCUSDT
    dash_symbol = symbol_pair.replace("/", "-")    # BTC-USDT
    
    # Таймфреймни танлаш
    tf_map = {
        "1m": Interval.INTERVAL_1_MINUTE,
        "5m": Interval.INTERVAL_5_MINUTES,
        "15m": Interval.INTERVAL_15_MINUTES,
        "1h": Interval.INTERVAL_1_HOUR
    }
    selected_tf = tf_map.get(timeframe, Interval.INTERVAL_5_MINUTES)

    # 1-ДАРАЖА: TradingView (26 та индикатор бўйича фоиз ҳисоблаш)
    try:
        handler = TA_Handler(
            symbol=clean_symbol,
            screener="crypto",
            exchange="BINANCE",
            interval=selected_tf
        )
        analysis = handler.get_analysis()
        summary = analysis.summary
        
        buy_count = summary.get("BUY", 0)
        sell_count = summary.get("SELL", 0)
        neutral_count = summary.get("NEUTRAL", 0)
        total_indicators = buy_count + sell_count + neutral_count
        
        # Сигнал йўналиши ва фоизини ҳисоблаш
        if buy_count > sell_count:
            direction = "🟢 BUY (ЮҚОРИГА)"
            strength = round((buy_count / total_indicators) * 100)
        elif sell_count > buy_count:
            direction = "🔴 SELL (ПАСТГА)"
            strength = round((sell_count / total_indicators) * 100)
        else:
            direction = "⚪ NEUTRAL (КУТИШ)"
            strength = round((neutral_count / total_indicators) * 100)

        # Визуал фоиз шкаласи (масалан: 🟩🟩🟩🟩⬜)
        filled_blocks = round(strength / 10)
        bar = "🟩" * filled_blocks + "⬜" * (10 - filled_blocks)
        tv_price = analysis.indicators.get("close")

    except Exception as e:
        return f"❌ {symbol_pair} бўйича TradingView таҳлилида хатолик: {e}"

    # 2-ДАРАЖА: KuCoin (Жонли нархни текшириш)
    kc_price = "—"
    try:
        kc_res = requests.get(f"https://kucoin.com{dash_symbol}", timeout=4).json()
        if kc_res.get("code") == "200000" and kc_res.get("data"):
            kc_price = f"${kc_res['data']['price']}"
    except Exception:
        pass

    # 3-ДАРАЖА: OKX (Жонли нархни текшириш)
    okx_price = "—"
    try:
        okx_res = requests.get(f"https://okx.com{dash_symbol}", timeout=4).json()
        if okx_res.get("code") == "0" and okx_res.get("data"):
            okx_price = f"${okx_res['data'][0]['last']}"
    except Exception:
        pass

    # Натижа матни
    report = (
        f"📊 *{symbol_pair}* ({timeframe})\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎯 Сигнал: *{direction}*\n"
        f"⚡ Сигнал кучи: *{strength}%*\n"
        f"{bar}\n\n"
        f"📈 Индикаторлар (TradingView):\n"
        f"• Сотиб олиш (Buy): `{buy_count}`\n"
        f"• Сотиш (Sell): `{sell_count}`\n"
        f"• Нейтрал: `{neutral_count}`\n\n"
        f"💰 *Биржа нархлари:*\n"
        f"1️⃣ TradingView: `${tv_price}`\n"
        f"2️⃣ KuCoin: `{kc_price}`\n"
        f"3️⃣ OKX: `{okx_price}`"
    )
    return report
