"""
Test with 90 days data
"""
import sys
sys.path.insert(0, r'c:\Users\Liyuankai\Desktop\程式專題2')

from bitcoin import get_price, strategy_simple, get_signals, find_best_params

# Get 90 days BTC data
print("Downloading BTC data (90 days)...")
df = get_price(coin_name='bitcoin', days=90)

if df.empty:
    print("Cannot get data")
    exit()

print(f"Data points: {len(df)}")
print(f"Price range: {df['price'].min():,.0f} - {df['price'].max():,.0f}")
print(f"Price change: {df['price'].iloc[-1] - df['price'].iloc[0]:,.0f}\n")

# Run parameter optimization
print("Running parameter optimization (two-stage search)...")
print("This may take 30-60 seconds...\n")

total, best_ma, best_stop_earn = find_best_params(df, stop_loss=0)

print(f"\n{'=' * 60}")
print(f"OPTIMIZATION RESULT")
print(f"{'=' * 60}")
print(f"Final capital: {total:,.0f} TWD")
print(f"Profit: {total - 1000000:,.0f} TWD ({(total-1000000)/1000000*100:.2f}%)")
print(f"Best MA: {best_ma} hours")
print(f"Best stop earn: {best_stop_earn} TWD\n")

# Get buy/sell signals for best parameters
buy_signals, sell_signals = get_signals(df, best_ma, best_stop_earn, 0)
print(f"Buy signals: {len(buy_signals)}")
print(f"Sell signals: {len(sell_signals)}")

if buy_signals:
    print(f"\nFirst 3 buy signals:")
    for i, (time, price) in enumerate(buy_signals[:3]):
        print(f"  {i+1}. {time} @ {price:,.0f}")

if sell_signals:
    print(f"\nFirst 3 sell signals:")
    for i, (time, price) in enumerate(sell_signals[:3]):
        print(f"  {i+1}. {time} @ {price:,.0f}")

# Calculate profit per trade
print(f"\n{'=' * 60}")
print(f"TRADE ANALYSIS")
print(f"{'=' * 60}")

if len(buy_signals) > 0 and len(sell_signals) > 0:
    min_trades = min(len(buy_signals), len(sell_signals))
    total_profit = 0
    for i in range(min_trades):
        buy_price = buy_signals[i][1]
        sell_price = sell_signals[i][1]
        trade_profit = sell_price - buy_price
        total_profit += trade_profit
        
        if i < 5:  # Show first 5 trades
            status = "GAIN" if trade_profit > 0 else "LOSS"
            print(f"Trade {i+1}: Buy @ {buy_price:,.0f} -> Sell @ {sell_price:,.0f} = {trade_profit:>10,.0f} ({status})")
    
    print(f"\nTotal from {min_trades} trades: {total_profit:,.0f}")
    print(f"Average per trade: {total_profit/min_trades:,.0f}")
