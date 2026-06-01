"""
Diagnostic Script - Find why profit is 0
"""
import sys
sys.path.append(r'c:\Users\Liyuankai\Desktop\程式專題2')

from bitcoin import get_price, strategy_simple, get_signals
import pandas as pd
import numpy as np

# Get BTC data
print("Download BTC data...")
df = get_price(coin_name='bitcoin', days=30)  # Test with 30 days

if df.empty:
    print("Cannot get data")
    exit()

print(f"Data points: {len(df)}")
print(f"Price range: {df['price'].min():.0f} - {df['price'].max():.0f}")

# Test different MA parameters
print("\nTest backtest results:")
print("-" * 60)
print(f"{'MA':<8} {'Stop Earn':<12} {'Profit':<12} {'Buy':<8} {'Sell':<8}")
print("-" * 60)

results = []
for ma_num in [24, 48, 100, 200]:
    for stop_earn in [0, 100, 500, 1000]:
        # Run strategy
        total = strategy_simple(df, 1000000, ma_num, stop_earn, 0)
        profit = total - 1000000
        
        # Get signals
        buy_signals, sell_signals = get_signals(df, ma_num, stop_earn, 0)
        
        results.append({
            'MA': ma_num,
            'Stop Earn': stop_earn,
            'Profit': profit,
            'Buy Count': len(buy_signals),
            'Sell Count': len(sell_signals)
        })
        
        print(f"{ma_num:<8} {stop_earn:<12} {profit:>10,.0f}  {len(buy_signals):>6}  {len(sell_signals):>6}")

# Find best result
print("\n" + "=" * 60)
best = max(results, key=lambda x: x['Profit'])
print(f"Best result:")
print(f"   MA: {best['MA']} hours")
print(f"   Stop Earn: {best['Stop Earn']} TWD")
print(f"   Profit: {best['Profit']:,.0f} TWD")
print(f"   Buy: {best['Buy Count']}, Sell: {best['Sell Count']}")

# Detailed analysis
if best['Profit'] == 0:
    print("\nWarning: Profit is 0, possible reasons:")
    
    prices = df['price'].values
    ma_num = best['MA']
    ma = pd.Series(prices).rolling(window=ma_num).mean().values
    
    print(f"   1. First {ma_num} MA values (NaN period): may have NaN")
    print(f"   2. Valid MA values: {np.sum(~np.isnan(ma))}")
    print(f"   3. Price change: {prices[0]:.2f} -> {prices[-1]:.2f}")
    print(f"   4. Price range: {prices.max() - prices.min():.2f}")
