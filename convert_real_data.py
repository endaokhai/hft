#!/usr/bin/env python3
"""
使用官方工具轉換真實 Binance 數據
解決 nan 問題
"""

import sys
import pandas as pd
import json
import gzip
import tempfile
import os

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest.data.utils import binancefutures
from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest
from numba import njit


def convert_csv_to_binance_stream_format():
    """
    將我們的 CSV 數據轉換為 Binance stream 格式
    """
    print("🔄 轉換 CSV 數據為 Binance stream 格式...")
    
    # 讀取我們的真實數據
    csv_file = "data/raw/binance/spot/BTCUSDT/1m/BTCUSDT-1m-2025-08.csv"
    df = pd.read_csv(csv_file, header=None, nrows=100)  # 先測試100行
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    print(f"📊 CSV 數據:")
    print(f"- 行數: {len(df)}")
    print(f"- 價格範圍: ${df['low'].min():.0f} - ${df['high'].max():.0f}")
    
    # 創建臨時 .gz 文件模擬 Binance stream 格式
    temp_gz_file = tempfile.NamedTemporaryFile(mode='wb', suffix='.gz', delete=False)
    
    with gzip.open(temp_gz_file.name, 'wt') as f:
        for i, row in df.iterrows():
            # 轉換時間戳 (毫秒 -> 納秒)
            timestamp_ns = int(row['open_time'] * 1_000_000)  # 假設原始是毫秒
            
            # 模擬 Binance depthUpdate 事件
            spread = max(1.0, (row['high'] - row['low']) * 0.1)
            mid_price = (row['high'] + row['low']) / 2
            bid_price = mid_price - spread/2
            ask_price = mid_price + spread/2
            
            # 創建 Binance 格式的 JSON
            depth_event = {
                "stream": "btcusdt@depth@0ms",
                "data": {
                    "e": "depthUpdate",
                    "E": int(row['close_time']),
                    "T": int(row['close_time']),
                    "s": "BTCUSDT",
                    "U": 5123107832000 + i,
                    "u": 5123107832000 + i + 1,
                    "pu": 5123107832000 + i - 1,
                    "b": [[str(bid_price), str(row['volume']/2)]],  # 買方深度
                    "a": [[str(ask_price), str(row['volume']/2)]]   # 賣方深度
                }
            }
            
            # 寫入格式: timestamp + space + json
            line = f"{timestamp_ns} {json.dumps(depth_event)}\n"
            f.write(line)
    
    print(f"✅ 創建臨時 Binance 格式文件: {temp_gz_file.name}")
    return temp_gz_file.name


def test_official_conversion(gz_file):
    """
    使用官方 binancefutures.convert 轉換數據
    """
    print(f"\n🔧 使用官方工具轉換數據...")
    
    try:
        # 使用官方轉換工具
        data = binancefutures.convert(
            gz_file,
            combined_stream=True
        )
        
        print(f"✅ 轉換成功:")
        print(f"- 事件數量: {len(data)}")
        print(f"- 數據類型: {data.dtype}")
        print(f"- 前3行:")
        for i in range(min(3, len(data))):
            print(f"  {i}: ev={data[i]['ev']:12} px={data[i]['px']:8.1f} qty={data[i]['qty']:6.3f}")
        
        return data
        
    except Exception as e:
        print(f"❌ 轉換失敗: {e}")
        import traceback
        traceback.print_exc()
        return None


@njit
def test_converted_data(hbt):
    """
    測試轉換後的數據
    """
    print("🧪 測試轉換後的數據...")
    
    # 檢查初始深度
    depth = hbt.depth(0)
    print("初始深度:")
    print("  買價:", depth.best_bid)
    print("  賣價:", depth.best_ask)
    print("  價差:", depth.best_ask - depth.best_bid if depth.best_ask > 0 and depth.best_bid > 0 else "nan")
    
    if depth.best_bid > 0 and depth.best_ask > 0:
        print("✅ 深度數據正常!")
        
        # 測試運行幾步
        step = 0
        while hbt.elapse(60_000_000_000) == 0 and step < 3:  # 每60秒
            depth = hbt.depth(0)
            print(f"步驟 {step}:")
            print(f"  時間: {hbt.current_timestamp}")
            print(f"  買價: {depth.best_bid:.1f}")
            print(f"  賣價: {depth.best_ask:.1f}")
            step += 1
            
        return True
    else:
        print("❌ 深度數據仍然是 nan")
        return False


def main():
    """
    主程序
    """
    print("🚀 使用官方工具解決 nan 問題")
    print("="*50)
    
    temp_file = None
    try:
        # 1. 轉換 CSV 為 Binance 格式
        temp_file = convert_csv_to_binance_stream_format()
        
        # 2. 使用官方工具轉換
        data = test_official_conversion(temp_file)
        
        if data is None:
            return
            
        # 3. 測試轉換後的數據
        print(f"\n🧪 測試轉換後的數據...")
        asset = (
            BacktestAsset()
                .data(data)
                .linear_asset(1.0)
                .no_partial_fill_exchange()
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        hbt = HashMapMarketDepthBacktest([asset])
        success = test_converted_data(hbt)
        
        if success:
            print(f"\n🎉 成功解決 nan 問題!")
            print("現在可以用這個方法處理您的完整真實數據")
        else:
            print(f"\n🤔 還需要進一步調整")
            
        _ = hbt.close()
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # 清理臨時文件
        if temp_file and os.path.exists(temp_file):
            os.unlink(temp_file)
            print(f"🗑️ 清理臨時文件")


if __name__ == "__main__":
    main()