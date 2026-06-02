import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from numba import njit

# ===== 解決中文字型問題 =====
plt.rcParams['font.family'] = 'Microsoft JhengHei' # 若在 Mac 上運行，建議改為 'Arial Unicode MS'
plt.rcParams['axes.unicode_minus'] = False

# ===== 0. 多國語言與幣種設定 =====
TRANSLATIONS = {
    "繁體中文": {
        "title": "📈 加密貨幣均線策略回測系統",
        "sidebar_header": "⚙️ 參數設定",
        "lang_select": "🌐 選擇語言 / Language",
        "coin_select": "🪙 選擇幣種",
        "days_input": "抓取過去天數資料",
        "stop_loss_input": "停損金額 (0表示不停損)",
        "fee_input": "交易手續費 (%)",
        "btn_start": "開始回測",
        "btn_stop": "停止回測",
        "fetching_data": "正在抓取過去 {days} 天 {coin} 資料...",
        "api_fail": "API 請求失敗，狀態碼 {status}：{data}",
        "api_error": "API 回應異常：{data}",
        "search_rough": "正在進行第一輪粗略搜尋...",
        "search_rough_progress": "第一輪粗略搜尋... 目前測試均線: {i}",
        "search_fine": "正在進行第二輪精細搜尋...",
        "search_fine_progress": "第二輪精細搜尋... 目前測試均線: {i}",
        "stop_warning": "回測已被停止",
        "result_header": "### 📊 回測結果 (初始資金: 1,000,000)",
        "final_capital": "最終資金",
        "best_ma": "最佳均線",
        "best_stop_earn": "最佳停利點",
        "trade_count": "交易次數",
        "hours": "小時",
        "buy": "買",
        "sell": "賣",
        "plot_header": "### 📉 價格走勢與買賣點",
        "plot_title": "{coin} 價格走勢與買賣點\n獲利：{profit:,.0f} 元",
        "plot_price_label": "{coin} 價格",
        "plot_ma_label": "{best_ma}小時均線",
        "plot_buy": "買進",
        "plot_sell": "賣出",
        "plot_x": "日期",
        "plot_y": "價格（台幣）",
        "data_error": "無法取得資料，請檢查網路連線或稍後再試。",
        "expander_title": "查看所有交易明細",
        "buy_details": "**買進時間與價格**",
        "sell_details": "**賣出時間與價格**",
        "time": "時間",
        "price": "價格",
        "init_msg": "請調整左側參數，並點擊「開始回測」執行。",
        "stop_success": "已設定停止旗標，當前回測將在下次檢查時停止"
    },
    "English": {
        "title": "📈 Crypto MA Strategy Backtester",
        "sidebar_header": "⚙️ Settings",
        "lang_select": "🌐 Language / 選擇語言",
        "coin_select": "🪙 Select Cryptocurrency",
        "days_input": "Fetch past data (days)",
        "stop_loss_input": "Stop Loss (0 for none)",
        "fee_input": "Trading Fee (%)",
        "btn_start": "Start Backtest",
        "btn_stop": "Stop Backtest",
        "fetching_data": "Fetching past {days} days of {coin} data...",
        "api_fail": "API request failed, status {status}: {data}",
        "api_error": "API response error: {data}",
        "search_rough": "Running first round rough search...",
        "search_rough_progress": "Rough search... current MA: {i}",
        "search_fine": "Running second round fine search...",
        "search_fine_progress": "Fine search... current MA: {i}",
        "stop_warning": "Backtest has been stopped",
        "result_header": "### 📊 Results (Initial Capital: 1,000,000)",
        "final_capital": "Final Capital",
        "best_ma": "Best MA",
        "best_stop_earn": "Best Take Profit",
        "trade_count": "Trades",
        "hours": "hrs",
        "buy": "Buy",
        "sell": "Sell",
        "plot_header": "### 📉 Price Trend & Trade Signals",
        "plot_title": "{coin} Price & Signals\nProfit: {profit:,.0f} TWD",
        "plot_price_label": "{coin} Price",
        "plot_ma_label": "{best_ma}-hr MA",
        "plot_buy": "Buy",
        "plot_sell": "Sell",
        "plot_x": "Date",
        "plot_y": "Price (TWD)",
        "data_error": "Failed to fetch data. Please check your connection or try again.",
        "expander_title": "View Trade Details",
        "buy_details": "**Buy Signals & Prices**",
        "sell_details": "**Sell Signals & Prices**",
        "time": "Time",
        "price": "Price",
        "init_msg": "Adjust parameters on the left and click 'Start Backtest'.",
        "stop_success": "Stop flag set. Backtest will halt at next check."
    }
}

COIN_OPTIONS = {
    "Bitcoin (BTC)": "bitcoin",
    "Ethereum (ETH)": "ethereum",
    "Solana (SOL)": "solana",
    "Dogecoin (DOGE)": "dogecoin",
    "Cardano (ADA)": "cardano",
    "Ripple (XRP)": "ripple"
}

# ===== 1. 取得加密貨幣歷史價格 =====
@st.cache_data(ttl=3600)
def get_price(coin_id='bitcoin', days=90, lang_dict=TRANSLATIONS["繁體中文"]):
    days = min(days, 90)
    url = f'https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart'
    params = {
        'vs_currency': 'twd',
        'days': str(days),
        'interval': 'hourly'
    }
    res = requests.get(url, params=params)
    data = res.json()
    if res.status_code != 200:
        st.error(lang_dict["api_fail"].format(status=res.status_code, data=data))
        return pd.DataFrame()
    if 'prices' not in data:
        st.error(lang_dict["api_error"].format(data=data))
        return pd.DataFrame()
    prices = data['prices']
    df = pd.DataFrame(prices, columns=['datetime', 'twd'])
    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
    df.index = df['datetime']
    return df

# ===== 2. 交易策略 (Numba 核心高速版) =====
@njit
def fast_backtest(prices, mas, initial_total, stop_earn, stop_loss, fee_rate):
    total = initial_total
    entry_price = 0.0
    max_price = 0.0
    min_price = 0.0
    
    # 0: wait_long, 1: entry_long, 2: wait_short, 3: entry_short
    state = 0 

    for i in range(len(prices)):
        price = prices[i]
        ma = mas[i]

        if state == 0:
            if price > ma:
                max_price = price
                entry_price = price
                state = 1
        elif state == 2:
            if price < ma:
                min_price = price
                entry_price = price
                state = 3
        elif state == 1:
            if price > max_price: 
                max_price = price
            if price < max_price or (stop_earn != 0 and price - entry_price > stop_earn) or (stop_loss != 0 and entry_price - price > stop_loss):
                fee = (entry_price + price) * (fee_rate / 100)
                total += (price - entry_price) - fee
                state = 2
        elif state == 3:
            if price < min_price: 
                min_price = price
            if price > min_price or (stop_earn != 0 and entry_price - price > stop_earn) or (stop_loss != 0 and price - entry_price > stop_loss):
                fee = (entry_price + price) * (fee_rate / 100)
                total += (entry_price - price) - fee
                state = 0
                
    return total

def strategy(df, total, ma_num, stop_earn, stop_loss=0, fee_rate=0.0):
    if ma_num <= 0: return total
    ma_series = df['twd'].rolling(window=ma_num).mean()
    prices = df['twd'].values[ma_num - 1:]
    mas = ma_series.values[ma_num - 1:]
    return fast_backtest(prices, mas, total, stop_earn, stop_loss, fee_rate)

# ===== 3. 記錄買賣訊號 (回測完畢後單次執行，無性能瓶頸) =====
def get_signals(df, ma_num, stop_earn, stop_loss=0):
    if ma_num <= 0: return [], []
    df = df.copy()
    df['ma'] = df['twd'].rolling(window=ma_num).mean()
    df = df[ma_num - 1:]
    entry_price = 0; max_price = 0; min_price = 0
    state = 'wait_long'
    buy_signals = []; sell_signals = []

    for i in range(len(df)):
        price = df['twd'].iloc[i]
        ma = df['ma'].iloc[i]
        if state == 'wait_long':
            if price > ma:
                max_price = price; entry_price = price; state = 'entry_long'
                buy_signals.append((df.index[i], price))
        elif state == 'wait_short':
            if price < ma:
                min_price = price; entry_price = price; state = 'entry_short'
                sell_signals.append((df.index[i], price))
        elif state == 'entry_long':
            if price > max_price: max_price = price
            if price < max_price or (stop_earn != 0 and price - entry_price > stop_earn) or (stop_loss != 0 and entry_price - price > stop_loss):
                state = 'wait_short'; sell_signals.append((df.index[i], price))
        elif state == 'entry_short':
            if price < min_price: min_price = price
            if price > min_price or (stop_earn != 0 and entry_price - price > stop_earn) or (stop_loss != 0 and price - entry_price > stop_loss):
                state = 'wait_long'; buy_signals.append((df.index[i], price))
    return buy_signals, sell_signals

# ===== 4. 回測找最佳參數 =====
def find_best_params(df, stop_loss, fee_rate, lang_dict):
    total = 0; best_ma = 100; best_stop_earn = 100
    progress_placeholder = st.empty()
    progress_placeholder.progress(0, text=lang_dict["search_rough"])
    st.session_state.stop = False
    
    # 第一輪：粗略搜尋
    ma_range = range(100, 2000, 100)
    total_steps = len(ma_range)
    
    for idx, i in enumerate(ma_range):
        if st.session_state.get('stop', False): break
        
        # 外層計算 MA，降低重複開銷
        ma_series = df['twd'].rolling(window=i).mean()
        prices = df['twd'].values[i - 1:]
        mas = ma_series.values[i - 1:]
        
        for j in range(0, 2000, 100):
            if st.session_state.get('stop', False): break
            tmp = fast_backtest(prices, mas, 1000000, j, stop_loss, fee_rate)
            if tmp > total:
                total = tmp; best_ma = i; best_stop_earn = j
                
        progress_placeholder.progress((idx + 1) / total_steps, text=lang_dict["search_rough_progress"].format(i=i))

    # 第二輪：精細搜尋
    if not st.session_state.get('stop', False):
        progress_placeholder.progress(0, text=lang_dict["search_fine"])
        
        fine_ma_range = range(max(10, best_ma - 100), best_ma + 100, 10)
        fine_steps = len(fine_ma_range)
        
        for idx, i in enumerate(fine_ma_range):
            if st.session_state.get('stop', False): break
            
            ma_series = df['twd'].rolling(window=i).mean()
            prices = df['twd'].values[i - 1:]
            mas = ma_series.values[i - 1:]
            
            for j in range(max(0, best_stop_earn - 100), best_stop_earn + 100, 10):
                if st.session_state.get('stop', False): break
                tmp = fast_backtest(prices, mas, 1000000, j, stop_loss, fee_rate)
                if tmp > total:
                    total = tmp; best_ma = i; best_stop_earn = j
                    
            progress_placeholder.progress((idx + 1) / fine_steps, text=lang_dict["search_fine_progress"].format(i=i))
            
    progress_placeholder.empty()
    if st.session_state.get('stop', False):
        st.warning(lang_dict["stop_warning"])
        
    return total, best_ma, best_stop_earn

# ===== 5. 繪圖 =====
def plot_chart(df, coin_name, best_ma, buy_signals, sell_signals, total, lang_dict):
    df = df.copy()
    df['ma'] = df['twd'].rolling(window=best_ma).mean()
    fig, ax = plt.subplots(figsize=[12, 5])

    ax.plot(df.index, df['twd'], label=lang_dict["plot_price_label"].format(coin=coin_name), color='gray', linewidth=0.8)
    ax.plot(df.index, df['ma'], label=lang_dict["plot_ma_label"].format(best_ma=best_ma), color='orange', linewidth=1.5)

    if buy_signals:
        buy_times, buy_prices = zip(*buy_signals)
        ax.scatter(buy_times, buy_prices, marker='^', color='red', s=80, label=lang_dict["plot_buy"], zorder=5)

    if sell_signals:
        sell_times, sell_prices = zip(*sell_signals)
        ax.scatter(sell_times, sell_prices, marker='v', color='green', s=80, label=lang_dict["plot_sell"], zorder=5)

    profit = total - 1000000
    ax.set_title(lang_dict["plot_title"].format(coin=coin_name, profit=profit), fontsize=14)
    ax.set_xlabel(lang_dict["plot_x"])
    ax.set_ylabel(lang_dict["plot_y"])
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    return fig

# ===== UI 主程式 =====
st.set_page_config(page_title="Crypto Backtester", layout="wide")

# 側邊欄 - 語言選擇
selected_lang = st.sidebar.selectbox("🌐 選擇語言 / Language", options=["繁體中文", "English"])
lang = TRANSLATIONS[selected_lang]

st.title(lang["title"])
st.sidebar.header(lang["sidebar_header"])

# 側邊欄 - 幣種與參數選擇
selected_coin_name = st.sidebar.selectbox(lang["coin_select"], options=list(COIN_OPTIONS.keys()))
coin_id = COIN_OPTIONS[selected_coin_name]
coin_display = selected_coin_name.split(" (")[0]

days_input = st.sidebar.slider(lang["days_input"], min_value=30, max_value=90, value=90, step=30)
stop_loss_input = st.sidebar.number_input(lang["stop_loss_input"], min_value=0, value=0, step=100)
fee_input = st.sidebar.number_input(lang["fee_input"], min_value=0.0, max_value=5.0, value=0.1, step=0.05)

# 執行按鈕
if st.sidebar.button(lang["btn_start"]):
    with st.spinner(lang["fetching_data"].format(days=days_input, coin=coin_display)):
        crypto_data = get_price(coin_id=coin_id, days=days_input, lang_dict=lang)
    
    if not crypto_data.empty:
        total, best_ma, best_stop_earn = find_best_params(crypto_data, stop_loss_input, fee_input, lang)
        buy_signals, sell_signals = get_signals(crypto_data, best_ma, best_stop_earn)

        # 顯示指標結果
        st.markdown(lang["result_header"])
        col1, col2, col3, col4 = st.columns(4)
        profit = total - 1000000
        col1.metric(lang["final_capital"], f"{total:,.0f} 元", f"{(profit/1000000*100):.2f}%")
        col2.metric(lang["best_ma"], f"{best_ma} {lang['hours']}")
        col3.metric(lang["best_stop_earn"], f"{best_stop_earn} 元")
        col4.metric(lang["trade_count"], f"{len(buy_signals)} {lang['buy']} / {len(sell_signals)} {lang['sell']}")

        # 顯示圖表
        st.markdown(lang["plot_header"])
        fig = plot_chart(crypto_data, coin_display, best_ma, buy_signals, sell_signals, total, lang)
        st.pyplot(fig)
        
        # 顯示明細
        with st.expander(lang["expander_title"]):
            col_buy, col_sell = st.columns(2)
            with col_buy:
                st.write(lang["buy_details"])
                buy_df = pd.DataFrame(buy_signals, columns=[lang['time'], lang['price']])
                st.dataframe(buy_df, hide_index=True)
            with col_sell:
                st.write(lang["sell_details"])
                sell_df = pd.DataFrame(sell_signals, columns=[lang['time'], lang['price']])
                st.dataframe(sell_df, hide_index=True)
    else:
        st.error(lang["data_error"])
else:
    st.info(lang["init_msg"])

# 停止按鈕
if st.sidebar.button(lang["btn_stop"]):
    st.session_state.stop = True
    st.sidebar.success(lang["stop_success"])