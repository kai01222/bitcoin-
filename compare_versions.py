"""
Compare original vs optimized version
"""
import sys
sys.path.insert(0, r'c:\Users\Liyuankai\Desktop\程式專題2')

# Test with original bitcoin2.py
import importlib.util

# Load original
spec = importlib.util.spec_from_file_location("bitcoin2", r"c:\Users\Liyuankai\Desktop\程式專題2\bitcoin2.py")
bitcoin2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bitcoin2)

# Load new (current bitcoin.py)
from bitcoin import get_price, strategy_simple as strategy_new, get_signals as get_signals_new

# Get data
print("Downloading BTC data...")
df_raw = get_price(coin_name='bitcoin', days=30)

if df_raw.empty:
    print("Cannot get data")
    exit()

print(f"Data points: {len(df_raw)}")
print(f"Price range: {df_raw['price'].min():.0f} - {df_raw['price'].max():.0f}\n")

# Convert for original version (needs 'twd' column)
df_original = df_raw.copy()
df_original['twd'] = df_original['price']

print("=" * 70)
print("COMPARING ORIGINAL vs OPTIMIZED VERSION")
print("=" * 70)

# Test parameters
test_configs = [
    (24, 0),
    (48, 0),
    (100, 0),
    (200, 0),
]

print(f"\n{'Config':<15} {'Original':<20} {'Optimized':<20} {'Match':<10}")
print("-" * 70)

for ma_num, stop_earn in test_configs:
    # Original
    try:
        profit_orig = bitcoin2.strategy(df_original, 1000000, ma_num, stop_earn, 0)
        orig_result = profit_orig - 1000000
    except:
        orig_result = "ERROR"
    
    # Optimized (new)
    try:
        profit_new = strategy_new(df_raw, 1000000, ma_num, stop_earn, 0)
        new_result = profit_new - 1000000
    except:
        new_result = "ERROR"
    
    # Check if match
    if isinstance(orig_result, (int, float)) and isinstance(new_result, (int, float)):
        match = "YES" if abs(orig_result - new_result) < 1 else "NO"
    else:
        match = "ERROR"
    
    config_str = f"MA{ma_num} E{stop_earn}"
    print(f"{config_str:<15} {orig_result:>15,.0f}  {new_result:>15,.0f}  {match:<10}")

# Detailed analysis for best parameter
print("\n" + "=" * 70)
print("DETAILED ANALYSIS FOR MA=200, STOP_EARN=0")
print("=" * 70)

ma_num, stop_earn = 200, 0

# Original version signals
orig_buy, orig_sell = bitcoin2.get_signals(df_original, ma_num, stop_earn, 0)
print(f"\nOriginal version:")
print(f"  Buy signals: {len(orig_buy)}")
print(f"  Sell signals: {len(orig_sell)}")

# Optimized version signals
new_buy, new_sell = get_signals_new(df_raw, ma_num, stop_earn, 0)
print(f"\nOptimized version:")
print(f"  Buy signals: {len(new_buy)}")
print(f"  Sell signals: {len(new_sell)}")

# Show first 5 buy/sell signals from each
if orig_buy:
    print(f"\nFirst 3 buy signals (Original):")
    for i, (time, price) in enumerate(orig_buy[:3]):
        print(f"  {i+1}. {time} @ {price:,.0f}")

if new_buy:
    print(f"\nFirst 3 buy signals (Optimized):")
    for i, (time, price) in enumerate(new_buy[:3]):
        print(f"  {i+1}. {time} @ {price:,.0f}")
