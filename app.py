import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams['font.family'] = 'Microsoft JhengHei'
plt.rcParams['axes.unicode_minus'] = False

COINS = {
    '比特幣 (BTC)': 'bitcoin',
    '以太幣 (ETH)': 'ethereum',
    '索拉納 (SOL)': 'solana',
    '瑞波幣 (XRP)': 'ripple',
    '卡達諾 (ADA)': 'cardano',
    '幣安幣 (BNB)': 'binancecoin',
}

@st.cache_data(ttl=3600)
def get_price(coin_name='bitcoin', days=90):
    url = f'https://api.coingecko.com/api/v3/coins/{coin_name}/market_chart'
    params = {
        'vs_currency': 'twd',
        'days': str(days),
        'interval': 'hourly'
    }

    res = requests.get(url, params=params, timeout=30)

    if res.status_code != 200:
        return pd.DataFrame()

    data = res.json()

    if 'prices' not in data:
        return pd.DataFrame()

    df = pd.DataFrame(data['prices'], columns=['datetime', 'price'])
    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
    df.set_index('datetime', inplace=True)

    return df


def strategy_ma_cross(df, ma_num=50, initial_cash=1000000, fee=0.001):

    df = df.copy()
    df["ma"] = df["price"].rolling(ma_num).mean()

    cash = initial_cash
    coin = 0

    buy_signals = []
    sell_signals = []

    for i in range(ma_num, len(df)):

        prev_price = df["price"].iloc[i - 1]
        prev_ma = df["ma"].iloc[i - 1]

        price = df["price"].iloc[i]
        ma = df["ma"].iloc[i]

        if pd.isna(prev_ma) or pd.isna(ma):
            continue

        # 黃金交叉
        if prev_price < prev_ma and price > ma and cash > 0:

            coin = cash * (1 - fee) / price
            cash = 0

            buy_signals.append((df.index[i], price))

        # 死亡交叉
        elif prev_price > prev_ma and price < ma and coin > 0:

            cash = coin * price * (1 - fee)
            coin = 0

            sell_signals.append((df.index[i], price))

    final_asset = cash + coin * df["price"].iloc[-1]

    return final_asset, buy_signals, sell_signals


def find_best_ma(df):

    best_asset = 0
    best_ma = 20

    progress = st.progress(0, text="搜尋最佳均線中...")

    candidates = list(range(10, 201, 5))

    for idx, ma in enumerate(candidates):

        asset, _, _ = strategy_ma_cross(df, ma)

        if asset > best_asset:
            best_asset = asset
            best_ma = ma

        progress.progress(
            (idx + 1) / len(candidates),
            text=f"測試 MA={ma}"
        )

    progress.empty()

    return best_asset, best_ma


def plot_chart(df, ma_num, buy_signals, sell_signals):

    df = df.copy()
    df["ma"] = df["price"].rolling(ma_num).mean()

    fig, ax = plt.subplots(figsize=(12, 5))

    ax.plot(df.index, df["price"], label="價格")
    ax.plot(df.index, df["ma"], label=f"MA{ma_num}")

    if buy_signals:
        bt, bp = zip(*buy_signals)
        ax.scatter(bt, bp, marker="^", s=80, label="買進")

    if sell_signals:
        stime, sp = zip(*sell_signals)
        ax.scatter(stime, sp, marker="v", s=80, label="賣出")

    ax.legend()
    ax.grid(True)
    plt.tight_layout()

    return fig


st.set_page_config(page_title="加密貨幣均線回測 V2", layout="wide")

st.title("📈 加密貨幣均線回測 V2")

coin_display = st.sidebar.selectbox(
    "選擇幣種",
    list(COINS.keys())
)

days = st.sidebar.slider(
    "資料天數",
    30,
    90,
    90
)

if st.sidebar.button("開始回測"):

    with st.spinner("下載資料中..."):
        df = get_price(COINS[coin_display], days)

    if df.empty:
        st.error("無法取得資料")
        st.stop()

    best_asset, best_ma = find_best_ma(df)

    final_asset, buy_signals, sell_signals = strategy_ma_cross(
        df,
        best_ma
    )

    profit = final_asset - 1000000

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("初始資金", "1,000,000")
    col2.metric("最終資產", f"{final_asset:,.0f}")
    col3.metric("獲利", f"{profit:,.0f}")
    col4.metric("最佳 MA", str(best_ma))

    st.metric(
        "報酬率",
        f"{profit / 1000000 * 100:.2f}%"
    )

    st.metric(
        "交易次數",
        str(len(buy_signals))
    )

    fig = plot_chart(
        df,
        best_ma,
        buy_signals,
        sell_signals
    )

    st.pyplot(fig)

    if buy_signals:
        st.subheader("買進訊號")

        st.dataframe(
            pd.DataFrame(
                [(t, p) for t, p in buy_signals],
                columns=["時間", "價格"]
            )
        )

    if sell_signals:
        st.subheader("賣出訊號")

        st.dataframe(
            pd.DataFrame(
                [(t, p) for t, p in sell_signals],
                columns=["時間", "價格"]
            )
        )
