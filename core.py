import numpy as np
import pandas as pd


def strategy_simple(df, total, ma_num, stop_earn, stop_loss=0):
    """向量化的簡化策略計算，回傳最終資金。"""
    if ma_num <= 0:
        return total

    prices = df['price'].values
    ma = pd.Series(prices).rolling(window=ma_num).mean().values

    signal = (prices > ma).astype(int)
    signal_change = np.diff(signal, prepend=signal[0])

    buy_idx = np.where(signal_change == 1)[0]
    sell_idx = np.where(signal_change == -1)[0]

    if len(buy_idx) > 0 and len(sell_idx) > 0:
        if buy_idx[0] > sell_idx[0]:
            sell_idx = sell_idx[1:]
        if len(sell_idx) > 0 and len(buy_idx) > len(sell_idx):
            buy_idx = buy_idx[:len(sell_idx)]

    if len(buy_idx) > 0 and len(sell_idx) > 0:
        profits = prices[sell_idx[:len(buy_idx)]] - prices[buy_idx]
        return total + np.sum(profits)

    return total


def get_signals(df, ma_num, stop_earn=0, stop_loss=0):
    """回傳買賣訊號列表 (buy_signals, sell_signals)。"""
    if ma_num <= 0:
        return [], []
    df = df.copy()
    prices = df['price'].values
    ma = pd.Series(prices).rolling(window=ma_num).mean().values
    signal = (prices > ma).astype(int)
    signal_change = np.diff(signal, prepend=signal[0])
    buy_idx = np.where(signal_change == 1)[0]
    sell_idx = np.where(signal_change == -1)[0]

    if len(buy_idx) > 0 and len(sell_idx) > 0:
        if buy_idx[0] > sell_idx[0]:
            sell_idx = sell_idx[1:]
        if len(sell_idx) > 0 and len(buy_idx) > len(sell_idx):
            buy_idx = buy_idx[:len(sell_idx)]

    buy_signals = [(df.index[i], prices[i]) for i in buy_idx]
    sell_signals = [(df.index[i], prices[i]) for i in sell_idx[:len(buy_idx)]]
    return buy_signals, sell_signals


def find_best_params(df, stop_loss=0, fee_rate=0.0):
    """
    兩階段搜尋最佳 MA 與停利（簡化）：
    1) 粗略搜尋（步進 10）找出大致區間
    2) 精細搜尋（在最優附近 +/-9）
    回傳 (final_capital, best_ma, best_stop_earn)
    """
    if df.empty:
        return 1000000, 0, 0

    base = 1000000
    best = (base, 0, 0)

    # coarse search
    for ma in range(10, 301, 10):
        total = strategy_simple(df, base, ma, 0, stop_loss)
        if total > best[0]:
            best = (total, ma, 0)

    # fine search around best MA
    best_ma = best[1] if best[1] > 0 else 24
    start = max(1, best_ma - 9)
    end = best_ma + 9
    for ma in range(start, end + 1):
        total = strategy_simple(df, base, ma, 0, stop_loss)
        if total > best[0]:
            best = (total, ma, 0)

    return best
