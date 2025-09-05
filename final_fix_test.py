#!/usr/bin/env python3
"""
最終修復測試 - 使用最簡單可能的工作格式
"""

import sys
import numpy as np
from numba import njit

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest
from hftbacktest.types import DEPTH_EVENT, DEPTH_SNAPSHOT_EVENT, BUY_EVENT, SELL_EVENT, event_dtype


def create_minimal_working_data():
    """
    嘗試創建最小可工作的數據
    參考 Binance 轉換工具的邏輯
    """
    print("🔧 創建最小可工作數據...")
    
    # 嘗試不同的方法
    approaches = [
        {
            "name": "方法1: 單純 DEPTH_EVENT",
            "events": [
                (DEPTH_EVENT, 1000000000000000000, 1000000000000000000, 99950.0, 1.0, 0, 0, 0.0),
                (DEPTH_EVENT, 1000000000000000000, 1000000000000000000, 100050.0, 1.0, 0, 0, 0.0),
            ]
        },
        {
            "name": "方法2: DEPTH_SNAPSHOT_EVENT",
            "events": [
                (DEPTH_SNAPSHOT_EVENT, 1000000000000000000, 1000000000000000000, 99950.0, 1.0, 0, 0, 0.0),
                (DEPTH_SNAPSHOT_EVENT, 1000000000000000000, 1000000000000000000, 100050.0, 1.0, 0, 0, 0.0),
            ]
        },
        {
            "name": "方法3: 使用 ival 區分買賣",
            "events": [
                (DEPTH_EVENT, 1000000000000000000, 1000000000000000000, 99950.0, 1.0, 0, 1, 0.0),   # ival=1 為買
                (DEPTH_EVENT, 1000000000000000000, 1000000000000000000, 100050.0, 1.0, 0, -1, 0.0),  # ival=-1 為賣
            ]
        }
    ]
    
    return approaches


@njit
def safe_test_approach(hbt):
    """
    安全測試方法 - 避免內存問題
    """
    print("🧪 安全測試深度...")
    
    depth = hbt.depth(0)
    bid = depth.best_bid  
    ask = depth.best_ask
    
    print("結果:")
    print("  買價:", bid)
    print("  賣價:", ask)
    
    # 檢查是否成功
    if bid != bid or ask != ask:  # nan check
        return False
    elif bid <= 0 or ask <= 0:
        return False 
    else:
        return True


def test_approach(approach):
    """
    測試一個方法
    """
    print(f"\n🧪 測試 {approach['name']}...")
    
    try:
        # 創建數據
        data = np.array(approach['events'], dtype=event_dtype)
        print(f"數據創建成功: {data.shape}")
        
        # 創建資產 - 使用最簡單設置
        asset = (
            BacktestAsset()
                .data(data) 
                .linear_asset(1.0)
                .no_partial_fill_exchange()
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        # 創建回測引擎
        hbt = HashMapMarketDepthBacktest([asset])
        
        # 安全測試
        success = safe_test_approach(hbt)
        
        print(f"結果: {'✅ 成功!' if success else '❌ 失敗 - 價格是nan或無效'}")
        return success
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        return False


def main():
    """
    主測試程序
    """
    print("🎯 最終修復測試")
    print("="*50)
    
    approaches = create_minimal_working_data()
    
    success_count = 0
    for approach in approaches:
        if test_approach(approach):
            success_count += 1
    
    print(f"\n📊 測試總結:")
    print(f"成功方法數: {success_count}/{len(approaches)}")
    
    if success_count > 0:
        print("🎉 找到可工作的數據格式!")
        print("現在可以用正確格式處理您的真實數據")
    else:
        print("🤔 所有方法都失敗了")
        print("可能需要查看 HFTBacktest 源代碼或文檔")


if __name__ == "__main__":
    main()