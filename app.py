import streamlit as st
import matplotlib.pyplot as plt
from data import get_price, COINS
from core import find_best_params, get_signals

st.set_page_config(page_title="Crypto Backtester", layout="wide")

st.title("📈 加密貨幣均線策略回測系統（模組化版）")

st.sidebar.header("⚙️ 參數設定")
coin_display = st.sidebar.selectbox("🪙 選擇加密貨幣", options=list(COINS.keys()))
coin_id = COINS[coin_display]
days = st.sidebar.slider("抓取過去天數資料", min_value=30, max_value=90, value=90, step=30)
stop_loss = st.sidebar.number_input("停損金額 (0=不適用)", min_value=0, value=0, step=100)

if st.sidebar.button("🎯 開始回測"):
    with st.spinner(f"正在抓取過去 {days} 天 {coin_display} 資料..."):
        df = get_price(coin_id, days)

    if df.empty:
        st.error("無法取得資料，請稍後再試。")
    else:
        with st.spinner("正在進行參數搜尋與回測..."):
            total, best_ma, best_stop = find_best_params(df, stop_loss)

        st.markdown("### 回測結果")
        st.write(f"最終資金：{total:,.0f}")
        st.write(f"最佳均線 (hours)：{best_ma}")

        buy_signals, sell_signals = get_signals(df, best_ma)

        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(df.index, df['price'], label='price')
        ax.set_title(f"{coin_display} 價格走勢")
        ax.set_xlabel('時間')
        ax.set_ylabel('價格 (TWD)')
        if buy_signals:
            bx = [b[0] for b in buy_signals]
            by = [b[1] for b in buy_signals]
            ax.scatter(bx, by, marker='^', color='g', label='buy')
        if sell_signals:
            sx = [s[0] for s in sell_signals]
            sy = [s[1] for s in sell_signals]
            ax.scatter(sx, sy, marker='v', color='r', label='sell')
        ax.legend()
        st.pyplot(fig)
