#!/usr/bin/env python3
"""
測試官方數據格式
"""

import sys
import gzip
import numpy as np
from numba import njit

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest
from hftbacktest.types import event_dtype


def load_official_data():
    """
    載入官方 BTCUSDT 數據
    """
    print("📁 載入官方 BTCUSDT 數據...")
    
    data_file = "hftbacktest/examples/spot/btcusdt_20240808.gz"
    
    try:
        with gzip.open(data_file, 'rb') as f:
            # 嘗試讀取為numpy數組 (需要允許pickle)
            data = np.load(f, allow_pickle=True)
            
        print(f"✅ 數據載入成功:")
        print(f"- 數據類型: {type(data)}")
        print(f"- 數據結構: {data.dtype}")
        print(f"- 數據大小: {data.shape}")
        print(f"- 前3行:")
        for i in range(min(3, len(data))):
            print(f"  {i}: {data[i]}")
            
        return data
        
    except Exception as e:
        print(f"❌ 載入失敗: {e}")
        return None


@njit
def test_official_algo(hbt):
    """
    使用官方數據測試算法
    """
    print("🚀 測試官方數據...")
    
    # 直接檢查深度
    depth = hbt.depth(0)
    print("初始檢查:")
    print("  買價:", depth.best_bid)
    print("  賣價:", depth.best_ask)
    print("  Tick size:", depth.tick_size)
    print("  Lot size:", depth.lot_size)
    
    if depth.best_bid > 0 and depth.best_ask > 0:
        spread = depth.best_ask - depth.best_bid
        print("  價差:", spread)
        print("✅ 官方數據格式正常!")
        
        # 測試運行一步
        if hbt.elapse(1000000000) == 0:  # 1秒
            depth2 = hbt.depth(0)
            print("運行後:")
            print("  新買價:", depth2.best_bid)
            print("  新賣價:", depth2.best_ask)
        
        return True
    else:
        print("❌ 官方數據也有問題")
        return False


def main():
    """
    主測試程序
    """
    print("🔍 測試官方數據格式")
    print("="*40)
    
    try:
        # 1. 載入官方數據
        data = load_official_data()
        
        if data is None:
            return
            
        # 2. 創建資產
        print(f"\n⚙️ 創建回測資產...")
        asset = (
            BacktestAsset()
                .data(data)
                .linear_asset(1.0)
                .no_partial_fill_exchange()
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        # 3. 運行測試
        hbt = HashMapMarketDepthBacktest([asset])
        print(f"\n🚀 開始測試...")
        
        result = test_official_algo(hbt)
        
        if result:
            print(f"\n🎉 官方數據格式工作正常!")
            print("現在我們知道正確格式是什麼了")
        else:
            print(f"\n🤔 需要進一步調查")
            
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()