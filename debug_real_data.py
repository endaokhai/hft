#!/usr/bin/env python3
"""
調試真實數據問題
"""

import pandas as pd
import numpy as np
from numba import njit
import sys

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import (
    BacktestAsset,
    HashMapMarketDepthBacktest,
    BUY, SELL, GTX, LIMIT
)


def debug_data_processing():
    """
    調試數據處理過程
    """
    print("🔍 調試真實數據處理...")
    
    # 只讀取前100行數據進行調試
    csv_file = "data/raw/binance/spot/BTCUSDT/1m/BTCUSDT-1m-2025-08.csv"
    df = pd.read_csv(csv_file, header=None, nrows=100)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    print(f"📊 原始數據檢查:")
    print(f"- 第一個時間戳: {df['open_time'].iloc[0]}")
    print(f"- 最後時間戳: {df['open_time'].iloc[-1]}")
    print(f"- 第一個價格: {df['close'].iloc[0]}")
    print(f"- 最後價格: {df['close'].iloc[-1]}")
    print(f"- 數據行數: {len(df)}")
    
    # 轉換為浮點數
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    # 轉換時間戳為納秒
    df['timestamp_ns'] = df['open_time'] * 1000  # 微秒 -> 納秒
    
    print(f"\n🔄 轉換後檢查:")
    print(f"- 納秒時間戳: {df['timestamp_ns'].iloc[0]:,.0f}")
    print(f"- 時間間隔: {(df['timestamp_ns'].iloc[1] - df['timestamp_ns'].iloc[0]) / 1e9:.1f} 秒")
    
    # 創建HFT事件格式
    events = []
    
    for i, row in df.head(10).iterrows():  # 只用前10行
        timestamp_ns = int(row['timestamp_ns'])
        
        # 簡單的買賣價
        mid_price = row['close']
        spread = 100.0  # $100價差
        bid_price = mid_price - spread/2
        ask_price = mid_price + spread/2
        
        # 創建深度事件
        event = np.array([
            timestamp_ns,  # local_ts
            2,             # DEPTH_EVENT  
            timestamp_ns,  # exch_ts
            0,
            bid_price,     # bid_px_1
            1.0,           # bid_qty_1
            ask_price,     # ask_px_1  
            1.0,           # ask_qty_1
            0, 0
        ], dtype=np.float64)
        
        events.append(event)
        
        print(f"事件 {i}: 時間={timestamp_ns:,.0f}, 買價=${bid_price:.0f}, 賣價=${ask_price:.0f}")
    
    data = np.array(events)
    
    print(f"\n✅ HFT數據格式:")
    print(f"- 事件數量: {len(data)}")
    print(f"- 時間範圍: {(data[-1,0] - data[0,0]) / 1e9:.1f} 秒")
    
    return data


@njit
def simple_debug_algo(hbt):
    """
    簡單調試算法
    """
    asset_no = 0
    
    print("🚀 調試算法開始...")
    
    step = 0
    # 每5秒執行一次，最多執行5步
    while hbt.elapse(5_000_000_000) == 0 and step < 5:  # 5秒 = 5,000,000,000納秒
        
        depth = hbt.depth(asset_no)
        
        print("=== 步驟", step, "===")
        print("時間戳:", hbt.current_timestamp)
        print("最佳買價:", depth.best_bid) 
        print("最佳賣價:", depth.best_ask)
        
        if depth.best_bid > 0 and depth.best_ask > 0:
            mid_price = (depth.best_bid + depth.best_ask) / 2.0
            position = hbt.position(asset_no)
            
            print("中間價:", round(mid_price, 2))
            print("持倉:", position)
            
        step += 1
    
    print("調試算法完成，執行步數:", step)
    return True


def main():
    """
    主調試程序  
    """
    print("🐛 真實數據調試")
    print("="*50)
    
    try:
        # 1. 調試數據處理
        data = debug_data_processing()
        
        # 2. 創建資產
        print(f"\n⚙️ 創建回測資產...")
        asset = (
            BacktestAsset()
                .data(data)
                .linear_asset(1.0)
                .no_partial_fill_exchange()  
                .trading_value_fee_model(-0.0001, 0.0002)
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        # 3. 運行調試算法
        print(f"\n🚀 開始調試回測...")
        hbt = HashMapMarketDepthBacktest([asset])
        
        result = simple_debug_algo(hbt)
        
        if result:
            print(f"\n✅ 調試成功!")
            
            final_position = hbt.position(0)
            
            print(f"最終結果:")
            print(f"- 持倉: {final_position:.6f} BTC")
        
    except Exception as e:
        print(f"❌ 調試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()