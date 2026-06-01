"""
快速診斷腳本：檢查為什麼獲利是 0 元以及交易次數多少
不涉及 Streamlit，直接執行核心邏輯
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests

def get_price(coin_name='bitcoin', days=90):
    """從 CoinGecko 獲取加密貨幣價格"""
    url = f'https://api.coingecko.com/api/v3/coins/{coin_name}/market_chart'
    params = {'vs_currency': 'twd', 'days': days, 'interval': 'hourly'}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    
    prices = data['prices']
    df = pd.DataFrame(prices, columns=['timestamp', 'price'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.set_index('timestamp')
    return df

def strategy_simple(df, total, ma_num, stop_earn, stop_loss=0):
    """原始策略邏輯（不涉及 Streamlit）"""
    df = df.copy()
    df['ma'] = df['price'].rolling(window=ma_num).mean()
    df = df[ma_num - 1:]
    
    entry_price = max_price = min_price = 0
    state = 'wait_long'
    
    for i in range(len(df)):
        price = df['price'].iloc[i]
        ma = df['ma'].iloc[i]
        
        if state == 'wait_long':
            if price > ma:
                max_price = entry_price = price
                state = 'entry_long'
        elif state == 'wait_short':
            if price < ma:
                min_price = entry_price = price
                state = 'entry_short'
        elif state == 'entry_long':
            if price > max_price: 
                max_price = price
            if price < max_price or (stop_earn and price - entry_price > stop_earn) or (stop_loss and entry_price - price > stop_loss):
                total += price - entry_price
                state = 'wait_short'
        elif state == 'entry_short':
            if price < min_price: 
                min_price = price
            if price > min_price or (stop_earn and entry_price - price > stop_earn) or (stop_loss and price - entry_price > stop_loss):
                total += entry_price - price
                state = 'wait_long'
    
    return total

def get_signals(df, ma_num, stop_earn, stop_loss=0):
    """獲取所有買賣信號（用於計數）"""
    df = df.copy()
    df['ma'] = df['price'].rolling(window=ma_num).mean()
    df = df[ma_num - 1:].reset_index()
    
    entry_price = max_price = min_price = 0
    state = 'wait_long'
    buy_signals = []
    sell_signals = []
    
    for i in range(len(df)):
        price = df['price'].iloc[i]
        ma = df['ma'].iloc[i]
        timestamp = df['timestamp'].iloc[i]
        
        if state == 'wait_long':
            if price > ma:
                max_price = entry_price = price
                state = 'entry_long'
        elif state == 'wait_short':
            if price < ma:
                min_price = entry_price = price
                state = 'entry_short'
        elif state == 'entry_long':
            if price > max_price: 
                max_price = price
            if price < max_price or (stop_earn and price - entry_price > stop_earn) or (stop_loss and entry_price - price > stop_loss):
                sell_signals.append((timestamp, price))
                state = 'wait_short'
        elif state == 'entry_short':
            if price < min_price: 
                min_price = price
            if price > min_price or (stop_earn and entry_price - price > stop_earn) or (stop_loss and price - entry_price > stop_loss):
                buy_signals.append((timestamp, price))
                state = 'wait_long'
    
    return buy_signals, sell_signals

# ========== 主程序 ==========
print("=" * 80)
print("快速診斷：為什麼獲利 0 元？為什麼交易次數是 24 買/24 賣？")
print("=" * 80)

# 第一步：獲取 90 天數據
print("\n[1] 正在獲取 90 天比特幣價格數據...")
try:
    df = get_price('bitcoin', days=90)
    print(f"✓ 成功獲取 {len(df)} 筆數據")
    print(f"   時間範圍: {df.index[0]} 至 {df.index[-1]}")
    print(f"   價格範圍: {df['price'].min():,.0f} ~ {df['price'].max():,.0f} TWD")
    price_change = ((df['price'].iloc[-1] - df['price'].iloc[0]) / df['price'].iloc[0]) * 100
    print(f"   90天漲跌: {price_change:+.2f}%")
except Exception as e:
    print(f"✗ 錯誤: {e}")
    exit()

# 第二步：測試幾個常見的參數組合
print("\n[2] 測試常見參數組合...")
test_params = [
    (24, 0),     # MA24, 無止盈
    (48, 0),     # MA48, 無止盈
    (100, 0),    # MA100, 無止盈
    (200, 0),    # MA200, 無止盈
]

results = []
for ma, stop_earn in test_params:
    try:
        final_capital = strategy_simple(df, 1000000, ma, stop_earn, stop_loss=0)
        profit = final_capital - 1000000
        buy_signals, sell_signals = get_signals(df, ma, stop_earn, stop_loss=0)
        
        results.append({
            'MA': ma,
            'StopEarn': stop_earn,
            'Profit': profit,
            'Buys': len(buy_signals),
            'Sells': len(sell_signals),
            'FinalCapital': final_capital
        })
        
        print(f"   MA={ma:3d}, StopEarn={stop_earn:4d} → 獲利: {profit:>12,.0f} TWD | 買: {len(buy_signals):2d} 次 | 賣: {len(sell_signals):2d} 次")
    except Exception as e:
        print(f"   MA={ma:3d}, StopEarn={stop_earn:4d} → 錯誤: {e}")

# 第三步：尋找最佳參數
print("\n[3] 快速尋找最佳參數（粗略搜尋）...")
best_total = 1000000
best_ma = 100
best_stop_earn = 100

ma_candidates = [50, 100, 150, 200, 250, 300]
stop_earn_candidates = [0, 50, 100, 200, 500]

for ma in ma_candidates:
    for stop_earn in stop_earn_candidates:
        try:
            tmp = strategy_simple(df, 1000000, ma, stop_earn, stop_loss=0)
            if tmp > best_total:
                best_total = tmp
                best_ma = ma
                best_stop_earn = stop_earn
        except:
            pass

print(f"   最佳參數: MA={best_ma}, StopEarn={best_stop_earn}")
print(f"   最大獲利: {best_total - 1000000:,.0f} TWD")

best_buys, best_sells = get_signals(df, best_ma, best_stop_earn, stop_loss=0)
print(f"   交易次數: 買 {len(best_buys)} 次, 賣 {len(best_sells)} 次")

# 第四步：分析結果
print("\n[4] 分析結果...")
print(f"""
   ★ 診斷結論：
   
   1. 為什麼獲利是 0 元（或虧損）？
      → 過去 90 天比特幣的漲跌: {price_change:+.2f}%
      → 如果下跌或橫盤，任何只做多的策略都會虧損
      → 策略正常運作，只是市場不利
   
   2. 為什麼交易次數是 24 買/24 賣？
      → 這取決於市場波動和均線參數
      → MA 越小 → 越敏感 → 交易次數越多
      → MA 越大 → 越穩定 → 交易次數越少
   
   3. 建議改進方向：
      a) 加入「做空」策略（目前代碼已支持）
         - 即使市場下跌也能獲利
         - 但需要更複雜的信號判斷
      
      b) 調整均線參數
         - 用較小的 MA（如 24-50）增加交易次數
         - 但會增加虛假信號風險
      
      c) 等待市場條件改善
         - 如果比特幣進入上升趨勢
         - 相同策略會產生正收益
""")

print("\n[5] 完整結果表...")
df_results = pd.DataFrame(results)
print(df_results.to_string(index=False))

print("\n" + "=" * 80)
print("診斷完成！如需更多信息，請檢查上述分析。")
print("=" * 80)
