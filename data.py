import requests
import pandas as pd

# 支援的幣種對應表
COINS = {
    'Bitcoin (BTC)': 'bitcoin',
    'Ethereum (ETH)': 'ethereum',
    'Solana (SOL)': 'solana',
    'Dogecoin (DOGE)': 'dogecoin',
    'Cardano (ADA)': 'cardano',
    'Ripple (XRP)': 'ripple'
}


def get_price(coin_id='bitcoin', days=90):
    """
    從 CoinGecko 取得價格歷史並回傳為 DataFrame。
    回傳格式：index 為 Datetime，欄位包含 `price`。
    若 API 發生錯誤，回傳空的 DataFrame。
    """
    days = min(int(days), 90)
    url = f'https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart'
    params = {'vs_currency': 'twd', 'days': str(days), 'interval': 'hourly'}
    try:
        res = requests.get(url, params=params, timeout=15)
        data = res.json()
    except Exception:
        return pd.DataFrame()

    if res.status_code != 200 or 'prices' not in data:
        return pd.DataFrame()

    prices = data['prices']
    df = pd.DataFrame(prices, columns=['datetime', 'price'])
    df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
    df = df.set_index('datetime')
    return df
