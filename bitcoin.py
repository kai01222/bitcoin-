import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime

# ===== 解決中文字型問題 =====
plt.rcParams['font.family'] = 'Microsoft JhengHei'
plt.rcParams['axes.unicode_minus'] = False

# ===== 支援的幣種對應表 =====
COINS = {
    '比特幣 (BTC)': 'bitcoin',
    '以太幣 (ETH)': 'ethereum',
    '索拉納 (SOL)': 'solana',
    '瑞波幣 (XRP)': 'ripple',
    '卡達諾 (ADA)': 'cardano',
    '多邊形 (MATIC)': 'matic-network',
    '幣安幣 (BNB)': 'binancecoin',
}

# ===== 1. 取得歷史價格 (支援多幣種 + 快取機制) =====
@st.cache_data(ttl=3600)
def get_price(coin_name='bitcoin', days=90):
    """
    從 CoinGecko API 取得歷史價格資料
    支援多幣種，返回 DataFrame
    """
    days = min(days, 90)
    url = f'https://api.coingecko.com/api/v3/coins/{coin_name}/market_chart'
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
    df = pd.DataFrame(prices, columns=['datetime', 'price'])
    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
    df.index = df['datetime']
    return df

# ===== 2. 交易策略（修正版：引入真實複利與標準交叉邏輯） =====
def strategy_simple(df, initial_capital, ma_num, stop_earn_pct=0, stop_loss_pct=0):
    """
    標準均線交叉策略（支援做多與做空）
    stop_earn_pct: 停利百分比 (例如 5 代表 5%)
    stop_loss_pct: 停損百分比 (例如 3 代表 3%)
    """
    if ma_num <= 0 or len(df) < ma_num: 
        return initial_capital
    
    df = df.copy()
    df['ma'] = df['price'].rolling(window=ma_num).mean()
    df = df.dropna()
    
    total = initial_capital
    state = 'empty' # 狀態可為: empty, long, short
    entry_price = 0
    shares = 0
    
    prices = df['price'].values
    mas = df['ma'].values
    
    for i in range(1, len(df)):
        price = prices[i]
        price_prev = prices[i-1]
        ma = mas[i]
        ma_prev = mas[i-1]
        
        # ---- A. 檢查出場條件 ----
        if state == 'long':
            earn_condition = (stop_earn_pct > 0) and ((price - entry_price) / entry_price >= stop_earn_pct / 100)
            loss_condition = (stop_loss_pct > 0) and ((entry_price - price) / entry_price >= stop_loss_pct / 100)
            ma_cross_under = (price_prev >= ma_prev and price < ma) # 跌破均線
            
            if ma_cross_under or earn_condition or loss_condition:
                total = shares * price
                state = 'empty'
                
        elif state == 'short':
            earn_condition = (stop_earn_pct > 0) and ((entry_price - price) / entry_price >= stop_earn_pct / 100)
            loss_condition = (stop_loss_pct > 0) and ((price - entry_price) / entry_price >= stop_loss_pct / 100)
            ma_cross_over = (price_prev <= ma_prev and price > ma) # 突破均線
            
            if ma_cross_over or earn_condition or loss_condition:
                profit = shares * (entry_price - price)
                total = total + profit
                state = 'empty'
        
        # ---- B. 檢查進場條件 (當前處於空手狀態時) ----
        if state == 'empty':
            if price_prev <= ma_prev and price > ma: # 黃金交叉 -> 做多
                state = 'long'
                entry_price = price
                shares = total / price
            elif price_prev >= ma_prev and price < ma: # 死亡交叉 -> 做空
                state = 'short'
                entry_price = price
                shares = total / price
                
    # 最後一筆數據強制平倉以計算最終總資產
    if state == 'long':
        total = shares * prices[-1]
    elif state == 'short':
        total = total + shares * (entry_price - prices[-1])
        
    return total

# ===== 3. 記錄買賣訊號（同步修正邏輯） =====
def get_signals(df, ma_num, stop_earn_pct=0, stop_loss_pct=0):
    """
    與 strategy_simple 邏輯完全同步，用來獲取買賣點的時間與價格
    """
    if ma_num <= 0 or len(df) < ma_num: 
        return [], []
    
    df = df.copy()
    df['ma'] = df['price'].rolling(window=ma_num).mean()
    df = df.dropna()
    
    buy_signals = []
    sell_signals = []
    
    state = 'empty'
    entry_price = 0
    
    prices = df['price'].values
    mas = df['ma'].values
    timestamps = df.index
    
    for i in range(1, len(df)):
        price = prices[i]
        price_prev = prices[i-1]
        ma = mas[i]
        ma_prev = mas[i-1]
        t = timestamps[i]
        
        if state == 'long':
            earn_condition = (stop_earn_pct > 0) and ((price - entry_price) / entry_price >= stop_earn_pct / 100)
            loss_condition = (stop_loss_pct > 0) and ((entry_price - price) / entry_price >= stop_loss_pct / 100)
            ma_cross_under = (price_prev >= ma_prev and price < ma)
            
            if ma_cross_under or earn_condition or loss_condition:
                sell_signals.append((t, price))
                state = 'empty'
                
        elif state == 'short':
            earn_condition = (stop_earn_pct > 0) and ((entry_price - price) / entry_price >= stop_earn_pct / 100)
            loss_condition = (stop_loss_pct > 0) and ((price - entry_price) / entry_price >= stop_loss_pct / 100)
            ma_cross_over = (price_prev <= ma_prev and price > ma)
            
            if ma_cross_over or earn_condition or loss_condition:
                buy_signals.append((t, price))
                state = 'empty'
        
        if state == 'empty':
            if price_prev <= ma_prev and price > ma:
                state = 'long'
                entry_price = price
                buy_signals.append((t, price))
            elif price_prev >= ma_prev and price < ma:
                state = 'short'
                entry_price = price
                sell_signals.append((t, price))
                
    return buy_signals, sell_signals

# ===== 4. 回測找最佳參數（優化調整搜尋區間） =====
def find_best_params(df, stop_loss_pct=0):
    best_total = 1000000
    best_ma = 24
    best_stop_earn = 0
    
    if 'stop' not in st.session_state:
        st.session_state.stop = False
    st.session_state.stop = False
    
    # ===== 第一輪：粗略搜尋 (適合小時線的範圍) =====
    progress_placeholder = st.empty()
    progress_placeholder.progress(0, text="第一輪粗略搜尋中... 請稍候")
    
    ma_candidates = np.arange(10, 210, 10)          # 均線 10 到 200 小時
    stop_earn_candidates = np.arange(0, 21, 2)       # 停利 0% 到 20%
    
    for idx, ma_num in enumerate(ma_candidates):
        if st.session_state.get('stop', False):
            break
        
        for stop_earn in stop_earn_candidates:
            if st.session_state.get('stop', False):
                break
            
            tmp = strategy_simple(df, 1000000, ma_num, stop_earn, stop_loss_pct)
            if tmp > best_total:
                best_total = tmp
                best_ma = ma_num
                best_stop_earn = stop_earn
        
        progress_value = (idx + 1) / len(ma_candidates) * 0.5
        progress_placeholder.progress(progress_value, 
                                      text=f"第一輪搜尋... 均線: {ma_num}h | 最佳資產: {best_total:,.0f}")
    
    if not st.session_state.get('stop', False):
        # ===== 第二輪：精細搜尋 =====
        progress_placeholder.progress(0.5, text="第二輪精細搜尋中... 請稍候")
        
        ma_candidates_fine = np.arange(max(5, best_ma - 10), best_ma + 10, 2)
        stop_earn_candidates_fine = np.arange(max(0, best_stop_earn - 2), best_stop_earn + 2, 0.5)
        
        for idx, ma_num in enumerate(ma_candidates_fine):
            if st.session_state.get('stop', False):
                break
            
            for stop_earn in stop_earn_candidates_fine:
                if st.session_state.get('stop', False):
                    break
                
                tmp = strategy_simple(df, 1000000, ma_num, stop_earn, stop_loss_pct)
                if tmp > best_total:
                    best_total = tmp
                    best_ma = ma_num
                    best_stop_earn = stop_earn
            
            progress_value = 0.5 + (idx + 1) / len(ma_candidates_fine) * 0.5
            progress_placeholder.progress(min(progress_value, 0.99), 
                                          text=f"第二輪精細搜尋... 均線: {ma_num}h | 最佳資產: {best_total:,.0f}")
    
    progress_placeholder.empty()
    if st.session_state.get('stop', False):
        st.warning("回測已被使用者停止")
    
    return best_total, best_ma, best_stop_earn

# ===== 5. 繪圖 =====
def plot_chart(df, coin_display_name, best_ma, buy_signals, sell_signals, total):
    df = df.copy()
    prices = df['price'].values
    ma = pd.Series(prices).rolling(window=best_ma).mean().values
    
    fig, ax = plt.subplots(figsize=[12, 5])
    ax.plot(df.index, prices, label=f'{coin_display_name} 價格', color='gray', linewidth=0.8)
    ax.plot(df.index, ma, label=f'{best_ma} 小時均線', color='orange', linewidth=1.5)

    if buy_signals:
        buy_times, buy_prices = zip(*buy_signals)
        ax.scatter(buy_times, buy_prices, marker='^', color='red', s=80, label='買入訊號 (做多/平空)', zorder=5)

    if sell_signals:
        sell_times, sell_prices = zip(*sell_signals)
        ax.scatter(sell_times, sell_prices, marker='v', color='green', s=80, label='賣出訊號 (做空/平多)', zorder=5)

    profit = total - 1000000
    ax.set_title(f'{coin_display_name} 價格走勢與策略訊號點\n最終資產：{total:,.0f} 元 (獲利：{profit:+.0f} 元)', fontsize=14)
    ax.set_xlabel('日期')
    ax.set_ylabel('價格（台幣）')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    return fig

# ===== 6. UI 主程式 =====
st.set_page_config(page_title="多幣種均線複利策略回測系統", layout="wide")
st.title("📈 多幣種均線複利策略回測系統")
st.markdown("""
**⚙️ 策略邏輯優化說明：**
- **資產複利計算**：全面改為真實部位計算（資產 ➡️ 換算幣數 ➡️ 換回資產），不再是固定的 1 顆幣。
- **百分比停利損**：解決了不同幣種價格不同導致的參數失真問題。
- **標準交叉訊號**：不再強制單純的一多一空交替，改用真實的 K 線交叉與百分比閥值判定。
""")

# 側邊欄：參數設定
st.sidebar.header("⚙️ 參數設定")
coin_display = st.sidebar.selectbox("🪙 選擇加密貨幣", list(COINS.keys()), index=0)
coin_name = COINS[coin_display]

days_input = st.sidebar.slider("抓取過去天數資料", min_value=30, max_value=90, value=90, step=30)
stop_loss_pct_input = st.sidebar.slider("固定停損比例 (%, 0表示不停損)", min_value=0.0, max_value=15.0, value=3.0, step=0.5)

# 推薦參數按鈕
st.sidebar.markdown("---")
st.sidebar.markdown("💡 **快速推薦**")
if st.sidebar.button("✨ 用通用推薦參數回測 (MA=24, 止盈=5%)"):
    with st.spinner(f"正在抓取 {coin_display} 資料..."):
        price_data = get_price(coin_name=coin_name, days=days_input)
    
    if not price_data.empty:
        best_ma = 24
        best_stop_earn = 5.0
        total = strategy_simple(price_data, 1000000, best_ma, best_stop_earn, stop_loss_pct=stop_loss_pct_input)
        buy_signals, sell_signals = get_signals(price_data, best_ma, best_stop_earn, stop_loss_pct=stop_loss_pct_input)

        st.markdown("### 📊 回測結果 (使用推薦參數)")
        col1, col2, col3, col4 = st.columns(4)
        profit = total - 1000000
        col1.metric("最終資金", f"{total:,.0f} 元", f"{(profit/1000000*100):+.2f}%")
        col2.metric("均線參數", f"{best_ma} 小時")
        col3.metric("止盈點", f"{best_stop_earn} %")
        col4.metric("訊號觸發次數", f"{len(buy_signals)} 次買入 / {len(sell_signals)} 次賣出")

        fig = plot_chart(price_data, coin_display, best_ma, buy_signals, sell_signals, total)
        st.pyplot(fig)

# 自動優化按鈕
if st.sidebar.button("🎯 開始回測（自動優化參數）"):
    with st.spinner(f"正在抓取 {coin_display} 資料..."):
        price_data = get_price(coin_name=coin_name, days=days_input)
    
    if not price_data.empty:
        with st.spinner("正在優化搜尋最佳參數組合（均線 & 百分比停利）..."):
            total, best_ma, best_stop_earn = find_best_params(price_data, stop_loss_pct=stop_loss_pct_input)
        
        buy_signals, sell_signals = get_signals(price_data, best_ma, best_stop_earn, stop_loss_pct=stop_loss_pct_input)

        st.markdown("### 📊 自動優化回測結果 (初始本金: 1,000,000 元)")
        col1, col2, col3, col4 = st.columns(4)
        profit = total - 1000000
        col1.metric("最終資產", f"{total:,.0f} 元", f"{(profit/1000000*100):+.2f}%")
        col2.metric("最佳均線 (MA)", f"{best_ma} 小時")
        col3.metric("最佳停利點", f"{best_stop_earn:.1f} %")
        col4.metric("總交易次數", f"{len(buy_signals)} 買入 / {len(sell_signals)} 賣出")

        st.markdown("### 📉 價格走勢與買賣訊號點")
        fig = plot_chart(price_data, coin_display, best_ma, buy_signals, sell_signals, total)
        st.pyplot(fig)
        
        # 顯示明細
        if buy_signals or sell_signals:
            st.markdown("### 📋 訊號時間點明細")
            col_buy, col_sell = st.columns(2)
            with col_buy:
                if buy_signals:
                    st.write("**買入/做多/平空 點：**")
                    buy_df = pd.DataFrame([(t.strftime('%Y-%m-%d %H:%M'), f"{p:,.2f}") for t, p in buy_signals], columns=['時間', '價格'])
                    st.dataframe(buy_df, use_container_width=True, hide_index=True)
            with col_sell:
                if sell_signals:
                    st.write("**賣出/做空/平多 點：**")
                    sell_df = pd.DataFrame([(t.strftime('%Y-%m-%d %H:%M'), f"{p:,.2f}") for t, p in sell_signals], columns=['時間', '價格'])
                    st.dataframe(sell_df, use_container_width=True, hide_index=True)
    else:
        st.error("❌ 無法取得資料，請檢查網路連線或 CoinGecko API 限制。")

if st.sidebar.button("⏹️ 停止回測"):
    st.session_state.stop = True
    st.sidebar.success("已發送停止指令")

# 使用說明
st.sidebar.markdown("---")
st.sidebar.markdown("""
### 📚 回測新邏輯說明
1. **買入訊號**：當小時收盤價「向上突破」MA 均線，系統會把所有台幣資產換成對應數量的加密貨幣部位。
2. **賣出訊號**：當價格「跌破」MA 均線，或是觸發了你設定的百分比停損損，系統會將部位全部變現換回台幣。
3. **優化運算**：自動搜尋在過去時間內，哪一種均線長度 (MA) 搭配哪一種停利百分比能讓這 100 萬本金翻最多倍。
""")