import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt

# ===== 解決中文字型問題 =====
plt.rcParams['font.family'] = 'Microsoft JhengHei' # 若在 Mac 上運行，建議改為 'Arial Unicode MS'
plt.rcParams['axes.unicode_minus'] = False

# ===== 1. 取得比特幣歷史價格 (加入快取機制) =====
@st.cache_data(ttl=3600) # 快取 1 小時，避免頻繁呼叫 API
def get_price(days=90):
    days = min(days, 90)  # CoinGecko 免費版 hourly 資料最多 90 天
    url = 'https://api.coingecko.com/api/v3/coins/bitcoin/market_chart'
    params = {
        'vs_currency': 'twd',
        'days': str(days),
        'interval': 'hourly'
    }
    res = requests.get(url, params=params)
    data = res.json()
    if res.status_code != 200:
        st.error(f"API 請求失敗，狀態碼 {res.status_code}：{data}")
        return pd.DataFrame()
    if 'prices' not in data:
        st.error(f"API 回應異常：{data}")
        return pd.DataFrame()
    prices = data['prices']
    df = pd.DataFrame(prices, columns=['datetime', 'twd'])
    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
    df.index = df['datetime']
    return df

# ===== 2. 交易策略 =====
# (這裡的程式碼完全不用動，維持原樣)
def strategy(df, total, ma_num, stop_earn, stop_loss=0):
    if ma_num <= 0: return total
    df = df.copy()
    df['ma'] = df['twd'].rolling(window=ma_num).mean()
    df = df[ma_num - 1:]
    entry_price = 0; max_price = 0; min_price = 0
    state = 'wait_long'

    for i in range(len(df)):
        price = df['twd'].iloc[i]
        ma = df['ma'].iloc[i]

        if state == 'wait_long':
            if price > ma:
                max_price = price; entry_price = price; state = 'entry_long'
        elif state == 'wait_short':
            if price < ma:
                min_price = price; entry_price = price; state = 'entry_short'
        elif state == 'entry_long':
            if price > max_price: max_price = price
            if price < max_price or (stop_earn != 0 and price - entry_price > stop_earn) or (stop_loss != 0 and entry_price - price > stop_loss):
                total += price - entry_price; state = 'wait_short'
        elif state == 'entry_short':
            if price < min_price: min_price = price
            if price > min_price or (stop_earn != 0 and entry_price - price > stop_earn) or (stop_loss != 0 and price - entry_price > stop_loss):
                total += entry_price - price; state = 'wait_long'
    return total

# ===== 3. 記錄買賣訊號 =====
# (這裡的程式碼也完全不用動，維持原樣)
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
# (微調：加上 Streamlit 的進度條和停止功能)
def find_best_params(df, stop_loss=0):
    total = 0; best_ma = 100; best_stop_earn = 100
    
    # 使用 st.empty 作為 placeholder
    progress_placeholder = st.empty()
    progress_placeholder.progress(0, text="正在進行第一輪粗略搜尋...")
    
    st.session_state.stop = False  # 重置停止旗標
    
    for i in range(100, 2000, 100):
        if st.session_state.get('stop', False):
            break
        for j in range(0, 2000, 100):
            if st.session_state.get('stop', False):
                break
            tmp = strategy(df, 1000000, i, j, stop_loss)
            if tmp > total:
                total = tmp; best_ma = i; best_stop_earn = j
        progress_placeholder.progress(i / 2000, text=f"第一輪粗略搜尋... 目前測試均線: {i}")

    if not st.session_state.get('stop', False):
        progress_placeholder.progress(0, text="正在進行第二輪精細搜尋...")
        
        steps = len(range(max(10, best_ma - 100), best_ma + 100, 10))
        current_step = 0
        for i in range(max(10, best_ma - 100), best_ma + 100, 10):
            if st.session_state.get('stop', False):
                break
            for j in range(max(0, best_stop_earn - 100), best_stop_earn + 100, 10):
                if st.session_state.get('stop', False):
                    break
                tmp = strategy(df, 1000000, i, j, stop_loss)
                if tmp > total:
                    total = tmp; best_ma = i; best_stop_earn = j
            current_step += 1
            progress_placeholder.progress(current_step / steps, text=f"第二輪精細搜尋... 目前測試均線: {i}")
        
    progress_placeholder.empty() # 搜尋完畢清空 placeholder
    
    if st.session_state.get('stop', False):
        st.warning("回測已被停止")
    
    return total, best_ma, best_stop_earn

# ===== 6. 繪圖 (修改為回傳 fig 物件) =====
def plot_chart(df, best_ma, buy_signals, sell_signals, total):
    df = df.copy()
    df['ma'] = df['twd'].rolling(window=best_ma).mean()
    fig, ax = plt.subplots(figsize=[12, 5])

    ax.plot(df.index, df['twd'], label='比特幣價格', color='gray', linewidth=0.8)
    ax.plot(df.index, df['ma'], label=f'{best_ma}小時均線', color='orange', linewidth=1.5)

    if buy_signals:
        buy_times, buy_prices = zip(*buy_signals)
        ax.scatter(buy_times, buy_prices, marker='^', color='red', s=80, label='買進', zorder=5)

    if sell_signals:
        sell_times, sell_prices = zip(*sell_signals)
        ax.scatter(sell_times, sell_prices, marker='v', color='green', s=80, label='賣出', zorder=5)

    profit = total - 1000000
    ax.set_title(f'比特幣價格走勢與買賣點\n獲利：{profit:,.0f} 元', fontsize=14)
    ax.set_xlabel('日期')
    ax.set_ylabel('價格（台幣）')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    return fig # 改為回傳 fig，不要用 plt.show()

# ===== UI 主程式 =====
st.set_page_config(page_title="比特幣策略回測系統", layout="wide")
st.title("📈 比特幣均線策略回測系統")

# 側邊欄：讓使用者輸入參數
st.sidebar.header("⚙️ 參數設定")
days_input = st.sidebar.slider("抓取過去天數資料", min_value=30, max_value=90, value=90, step=30)
stop_loss_input = st.sidebar.number_input("停損金額 (0表示不停損)", min_value=0, value=0, step=100)



# 執行按鈕
if st.sidebar.button("開始回測"):
    with st.spinner(f"正在抓取過去 {days_input} 天比特幣資料..."):
        bitcoin = get_price(days=days_input)
    
    if not bitcoin.empty:
        total, best_ma, best_stop_earn = find_best_params(bitcoin, stop_loss=stop_loss_input)
        buy_signals, sell_signals = get_signals(bitcoin, best_ma, best_stop_earn)

        # 顯示指標結果
        st.markdown("### 📊 回測結果 (初始資金: 1,000,000)")
        col1, col2, col3, col4 = st.columns(4)
        profit = total - 1000000
        col1.metric("最終資金", f"{total:,.0f} 元", f"{(profit/1000000*100):.2f}%")
        col2.metric("最佳均線", f"{best_ma} 小時")
        col3.metric("最佳停利點", f"{best_stop_earn} 元")
        col4.metric("交易次數", f"{len(buy_signals)} 買 / {len(sell_signals)} 賣")

        # 顯示圖表
        st.markdown("### 📉 價格走勢與買賣點")
        fig = plot_chart(bitcoin, best_ma, buy_signals, sell_signals, total)
        st.pyplot(fig)
    else:
        st.error("無法取得比特幣資料，請檢查網路連線或稍後再試。")
    
    # 顯示明細
    with st.expander("查看所有交易明細"):
        col_buy, col_sell = st.columns(2)
        with col_buy:
            st.write("**買進時間與價格**")
            buy_df = pd.DataFrame(buy_signals, columns=['時間', '價格'])
            st.dataframe(buy_df, hide_index=True)
        with col_sell:
            st.write("**賣出時間與價格**")
            sell_df = pd.DataFrame(sell_signals, columns=['時間', '價格'])
            st.dataframe(sell_df, hide_index=True)
else:
    st.info("請調整左側參數，並點擊「開始回測」執行。")

# 停止按鈕
if st.sidebar.button("停止回測"):
    st.session_state.stop = True
    st.sidebar.success("已設定停止旗標，當前回測將在下次檢查時停止")