#!/usr/bin/env python3
"""
歷史數據下載與處理腳本
說明如何獲取1個月前的數據進行回測
"""

import os
import gzip
import requests
from datetime import datetime, timedelta
import pandas as pd
import numpy as np


def download_binance_data(symbol="BTCUSDT", interval="1m", year=2024, month=11):
    """
    從 Binance 公開數據下載歷史K線數據
    
    參數:
        symbol: 交易對 (如 BTCUSDT)
        interval: 時間間隔 (1m, 5m, 1h, 1d 等)
        year: 年份
        month: 月份
    """
    print(f"\n{'='*60}")
    print(f"下載 Binance {symbol} {year}-{month:02d} 數據")
    print(f"{'='*60}")
    
    # Binance 數據下載 URL
    base_url = "https://data.binance.vision/data/spot/monthly/klines"
    filename = f"{symbol}-{interval}-{year}-{month:02d}.zip"
    url = f"{base_url}/{symbol}/{interval}/{filename}"
    
    print(f"下載URL: {url}")
    
    # 創建數據目錄
    data_dir = "historical_data"
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
    
    # 下載文件
    filepath = os.path.join(data_dir, filename)
    
    try:
        print(f"開始下載...")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        # 寫入文件
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"✅ 下載完成: {filepath}")
        print(f"文件大小: {os.path.getsize(filepath) / 1024 / 1024:.2f} MB")
        
        # 解壓並處理數據
        import zipfile
        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            zip_ref.extractall(data_dir)
        
        csv_file = filepath.replace('.zip', '.csv')
        print(f"✅ 解壓完成: {csv_file}")
        
        return csv_file
        
    except Exception as e:
        print(f"❌ 下載失敗: {str(e)}")
        return None


def process_binance_klines(csv_file):
    """
    處理 Binance K線數據
    
    Binance K線數據格式:
    [
        開盤時間,
        開盤價,
        最高價,
        最低價,
        收盤價,
        成交量,
        收盤時間,
        成交額,
        成交筆數,
        主動買入成交量,
        主動買入成交額,
        忽略
    ]
    """
    print(f"\n處理數據: {csv_file}")
    
    # 讀取CSV
    df = pd.read_csv(csv_file, header=None)
    
    # 設置列名
    df.columns = [
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 'buy_base_volume',
        'buy_quote_volume', 'ignore'
    ]
    
    # 轉換時間戳（毫秒轉為秒）
    df['timestamp'] = pd.to_datetime(df['open_time'], unit='ms')
    
    # 顯示數據統計
    print(f"\n📊 數據統計:")
    print(f"- 數據點數: {len(df):,}")
    print(f"- 時間範圍: {df['timestamp'].min()} 至 {df['timestamp'].max()}")
    print(f"- 價格範圍: ${df['low'].min():.2f} - ${df['high'].max():.2f}")
    print(f"- 平均價格: ${df['close'].mean():.2f}")
    print(f"- 總成交量: {df['volume'].sum():,.2f}")
    
    return df


def convert_to_hftbacktest_format(df):
    """
    將數據轉換為 hftbacktest 格式
    
    hftbacktest 需要的格式:
    - timestamp (納秒)
    - event_type
    - bid_price
    - bid_qty
    - ask_price
    - ask_qty
    - trade_price
    - trade_qty
    """
    print("\n轉換為 HFTBacktest 格式...")
    
    # 創建 hftbacktest 格式的數據
    hft_data = []
    
    for i, row in df.iterrows():
        timestamp = int(row['open_time'] * 1_000_000)  # 毫秒轉納秒
        
        # 使用高低價來模擬買賣價差
        spread = (row['high'] - row['low']) * 0.01  # 價差約為高低差的1%
        mid_price = (row['high'] + row['low']) / 2
        
        bid_price = mid_price - spread/2
        ask_price = mid_price + spread/2
        
        # 市場深度數據
        hft_data.append([
            timestamp,
            1,  # DEPTH_EVENT
            bid_price,
            row['volume'] / 2,  # 買量
            ask_price,
            row['volume'] / 2,  # 賣量
            row['close'],  # 成交價
            row['volume'] / 100  # 成交量
        ])
    
    hft_array = np.array(hft_data)
    print(f"✅ 轉換完成: {len(hft_array)} 條記錄")
    
    return hft_array


def calculate_data_cost():
    """
    計算使用1個月數據的成本和資源需求
    """
    print("\n" + "="*60)
    print("📊 一個月歷史數據的計算成本")
    print("="*60)
    
    # 假設參數
    print("\n基礎假設:")
    print("- 數據頻率: 1分鐘K線")
    print("- 交易對: BTC/USDT")
    print("- 時間範圍: 30天")
    
    # 計算數據量
    minutes_per_day = 24 * 60
    days = 30
    total_minutes = minutes_per_day * days
    
    print(f"\n數據量計算:")
    print(f"- 每天數據點: {minutes_per_day:,}")
    print(f"- 30天總數據點: {total_minutes:,}")
    print(f"- 預估文件大小: ~{total_minutes * 100 / 1024 / 1024:.1f} MB")
    
    # 計算處理時間
    print(f"\n處理時間估算:")
    print(f"- 下載時間: ~1-5 分鐘 (取決於網速)")
    print(f"- 數據處理: ~10-30 秒")
    print(f"- 回測運行: ~1-10 分鐘 (取決於策略複雜度)")
    
    # 計算成本
    print(f"\n成本分析:")
    print(f"- Binance 數據: 免費 ✅")
    print(f"- 存儲空間: ~100 MB")
    print(f"- CPU使用: 低-中等")
    print(f"- 內存需求: ~500 MB - 2 GB")
    
    # 不同時間粒度對比
    print(f"\n不同時間粒度的數據量對比:")
    intervals = {
        "1秒": total_minutes * 60,
        "1分鐘": total_minutes,
        "5分鐘": total_minutes / 5,
        "15分鐘": total_minutes / 15,
        "1小時": total_minutes / 60,
        "1天": days
    }
    
    for interval, count in intervals.items():
        size_mb = count * 100 / 1024 / 1024
        print(f"- {interval:8s}: {int(count):8,} 數據點, ~{size_mb:6.1f} MB")
    
    return total_minutes


def create_backtest_with_real_data():
    """
    使用真實數據創建回測範例
    """
    print("\n" + "="*60)
    print("創建真實數據回測範例")
    print("="*60)
    
    example_code = '''
# 使用真實歷史數據進行回測
import numpy as np
from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest

# 1. 下載數據（1個月前）
from datetime import datetime, timedelta
target_date = datetime.now() - timedelta(days=30)
year = target_date.year
month = target_date.month

# 下載 Binance 數據
csv_file = download_binance_data("BTCUSDT", "1m", year, month)

# 2. 處理數據
df = process_binance_klines(csv_file)
hft_data = convert_to_hftbacktest_format(df)

# 3. 創建回測資產
asset = (
    BacktestAsset()
        .data(hft_data)
        .linear_asset(1.0)
        .no_partial_fill_exchange()
        .trading_value_fee_model(-0.0001, 0.0002)  # Maker返傭, Taker費用
        .tick_size(0.01)
        .lot_size(0.001)
)

# 4. 運行回測
hbt = HashMapMarketDepthBacktest([asset])
result = market_making_algo(hbt)

# 5. 分析結果
print(f"最終PnL: ${hbt.balance(0):.2f}")
print(f"最終倉位: {hbt.position(0):.6f} BTC")
'''
    
    print("\n範例代碼:")
    print(example_code)
    
    return example_code


def main():
    """
    主函數：演示完整的數據獲取和處理流程
    """
    print("\n" + "🚀"*30)
    print("歷史數據回測完整指南")
    print("🚀"*30)
    
    # 1. 說明數據來源
    print("\n📍 可用的數據來源:")
    print("1. Binance (免費): https://data.binance.vision/")
    print("2. MEXC (需要帳號)")
    print("3. Hyperliquid (API)")
    print("4. Tardis (付費): https://tardis.dev/")
    print("5. DataBento (專業付費)")
    
    # 2. 計算成本
    calculate_data_cost()
    
    # 3. 下載範例（可選）
    print("\n" + "="*60)
    print("範例：下載上個月的 BTC/USDT 數據")
    print("="*60)
    
    # 計算上個月的年月
    now = datetime.now()
    if now.month == 1:
        year = now.year - 1
        month = 12
    else:
        year = now.year
        month = now.month - 1
    
    print(f"\n目標數據: {year}年{month}月")
    print("下載命令範例:")
    print(f"wget https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{year}-{month:02d}.zip")
    
    # 4. 創建範例代碼
    create_backtest_with_real_data()
    
    print("\n" + "="*60)
    print("✅ 完成！")
    print("="*60)
    print("\n下一步:")
    print("1. 運行 download_binance_data() 下載數據")
    print("2. 使用 process_binance_klines() 處理數據")
    print("3. 運行您的策略進行回測")
    print("4. 分析結果並優化參數")


if __name__ == "__main__":
    main()