"""
🔍 診斷腳本 - 找出為什麼獲利為 0
"""
import sys
sys.path.append(r'c:\Users\Liyuankai\Desktop\程式專題2')

from bitcoin import get_price, strategy_simple, get_signals
import pandas as pd
import numpy as np

# 取得 BTC 數據
print("📥 正在下載 BTC 數據...")
df = get_price(coin_name='bitcoin', days=30)  # 用 30 天測試

if df.empty:
    print("❌ 無法取得數據")
    exit()

print(f"✓ 數據筆數：{len(df)}")
print(f"✓ 價格範圍：{df['price'].min():.0f} - {df['price'].max():.0f}")

# 測試不同的 MA 參數
print("\n📊 測試不同參數的回測結果：")
print("-" * 60)
print(f"{'MA':<8} {'Stop Earn':<12} {'獲利':<12} {'買點數':<8} {'賣點數':<8}")
print("-" * 60)

results = []
for ma_num in [24, 48, 100, 200]:
    for stop_earn in [0, 100, 500, 1000]:
        # 運行策略
        total = strategy_simple(df, 1000000, ma_num, stop_earn, 0)
        profit = total - 1000000
        
        # 取得訊號
        buy_signals, sell_signals = get_signals(df, ma_num, stop_earn, 0)
        
        results.append({
            'MA': ma_num,
            'Stop Earn': stop_earn,
            'Profit': profit,
            'Buy Count': len(buy_signals),
            'Sell Count': len(sell_signals)
        })
        
        print(f"{ma_num:<8} {stop_earn:<12} {profit:>10,.0f}  {len(buy_signals):>6}  {len(sell_signals):>6}")

# 找出最佳結果
print("\n" + "=" * 60)
best = max(results, key=lambda x: x['Profit'])
print(f"🏆 最佳結果：")
print(f"   均線：{best['MA']} 小時")
print(f"   停利點：{best['Stop Earn']} 元")
print(f"   獲利：{best['Profit']:,.0f} 元")
print(f"   買點：{best['Buy Count']}，賣點：{best['Sell Count']}")

# 詳細分析
if best['Profit'] == 0:
    print("\n⚠️  獲利為 0，可能原因：")
    
    prices = df['price'].values
    ma_num = best['MA']
    ma = pd.Series(prices).rolling(window=ma_num).mean().values
    
    print(f"   1. 前 {ma_num} 個 MA 值 (NaN 期間)：{ma[:ma_num]}")
    print(f"   2. 有效 MA 值數量：{np.sum(~np.isnan(ma))}")
    print(f"   3. 價格變動：{prices[0]:.2f} → {prices[-1]:.2f}")
    print(f"   4. 價格波動範圍：{prices.max() - prices.min():.2f}")
    
    # 檢查是否有交叉
    signal = (prices > ma).astype(int)
    signal_change = np.diff(signal, prepend=signal[0])
    
    buy_idx = np.where(signal_change == 1)[0]
    sell_idx = np.where(signal_change == -1)[0]
    
    print(f"   5. 買進訊號數：{len(buy_idx)}")
    print(f"   6. 賣出訊號數：{len(sell_idx)}")
    
    if len(buy_idx) > 0 and len(sell_idx) > 0:
        print(f"\n   買賣配對：")
        for i, (b, s) in enumerate(zip(buy_idx[:5], sell_idx[:5])):
            buy_price = prices[b]
            sell_price = prices[s]
            trade_profit = sell_price - buy_price
            print(f"      {i+1}. 買 {buy_price:.2f} @ {b} → 賣 {sell_price:.2f} @ {s}，獲利：{trade_profit:.2f}")
