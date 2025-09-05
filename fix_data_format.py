#!/usr/bin/env python3
"""
修復數據格式問題
使用正確的 HFTBacktest 格式
"""

import sys
import numpy as np
from numba import njit

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest
from hftbacktest.types import DEPTH_SNAPSHOT_EVENT, event_dtype


def create_working_data():
    """
    創建可工作的測試數據 - 使用快照格式
    """
    print("🔧 創建可工作的測試數據...")
    
    # 使用 DEPTH_SNAPSHOT_EVENT 而不是 DEPTH_EVENT
    # 快照事件應該能提供完整的市場深度
    
    base_time = 1000000000000000000  # 納秒時間戳
    
    data = np.array([
        # 市場深度快照
        (DEPTH_SNAPSHOT_EVENT, base_time, base_time, 99950.0, 1.0, 0, 1, 100050.0),  # bid
        (DEPTH_SNAPSHOT_EVENT, base_time, base_time, 99960.0, 2.0, 0, 2, 100040.0),  # bid
        (DEPTH_SNAPSHOT_EVENT, base_time, base_time, 100050.0, 1.0, 0, -1, 99950.0), # ask
        (DEPTH_SNAPSHOT_EVENT, base_time, base_time, 100040.0, 2.0, 0, -2, 99960.0), # ask
    ], dtype=event_dtype)
    
    print(f"DEPTH_SNAPSHOT_EVENT 值: {DEPTH_SNAPSHOT_EVENT}")
    print(f"數據形狀: {data.shape}")
    print(f"第一行: {data[0]}")
    
    return data


@njit  
def test_working_algo(hbt):
    """
    測試算法
    """
    print("🚀 測試算法開始...")
    
    depth = hbt.depth(0)
    print("初始檢查:")
    print("  買價:", depth.best_bid)
    print("  賣價:", depth.best_ask)
    
    if depth.best_bid > 0 and depth.best_ask > 0:
        print("  價差:", depth.best_ask - depth.best_bid)
        print("✅ 數據格式正確!")
        return True
    else:
        print("❌ 數據格式仍有問題")
        return False


def main():
    """
    主測試程序
    """
    print("🔧 修復數據格式測試")
    print("="*40)
    
    try:
        # 創建測試數據
        data = create_working_data()
        
        # 創建資產
        asset = (
            BacktestAsset()
                .data(data)
                .linear_asset(1.0)
                .no_partial_fill_exchange()
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        # 運行測試
        hbt = HashMapMarketDepthBacktest([asset])
        print("\n🚀 開始測試...")
        
        result = test_working_algo(hbt)
        
        if result:
            print("\n🎉 數據格式修復成功!")
            print("現在可以使用這個格式處理真實數據")
        else:
            print("\n❌ 仍需要調整格式")
            
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()