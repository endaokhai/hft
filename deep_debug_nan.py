#!/usr/bin/env python3
"""
深入調試 nan 問題的根本原因
"""

import sys
import numpy as np
from numba import njit

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest
from hftbacktest.types import DEPTH_EVENT, BUY_EVENT, SELL_EVENT, event_dtype


def debug_data_creation():
    """
    詳細調試數據創建過程
    """
    print("🔍 詳細調試數據創建...")
    
    # 創建最簡單的測試數據
    events = [
        (DEPTH_EVENT | BUY_EVENT, 1000000000000000000, 1000000000000000000, 99950.0, 1.0, 0, 0, 0.0),  # 買方
        (DEPTH_EVENT | SELL_EVENT, 1000000000000000000, 1000000000000000000, 100050.0, 1.0, 0, 0, 0.0), # 賣方
    ]
    
    data = np.array(events, dtype=event_dtype)
    
    print(f"數據驗證:")
    print(f"- 事件類型: {DEPTH_EVENT} | {BUY_EVENT} = {DEPTH_EVENT | BUY_EVENT}")
    print(f"- 事件類型: {DEPTH_EVENT} | {SELL_EVENT} = {DEPTH_EVENT | SELL_EVENT}")
    print(f"- 數據形狀: {data.shape}")
    print(f"- 數據類型: {data.dtype}")
    
    for i, row in enumerate(data):
        print(f"  第{i}行: ev={row['ev']:12} ts={row['exch_ts']:20} px={row['px']:8.1f} qty={row['qty']:4.1f}")
    
    return data


def debug_asset_creation(data):
    """
    調試資產創建過程
    """
    print(f"\n🏗️ 調試資產創建...")
    
    try:
        asset = (
            BacktestAsset()
                .data(data)
                .linear_asset(1.0)
                .no_partial_fill_exchange()
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        print("✅ 資產創建成功")
        return asset
        
    except Exception as e:
        print(f"❌ 資產創建失敗: {e}")
        import traceback
        traceback.print_exc()
        return None


def debug_backtest_creation(asset):
    """
    調試回測引擎創建
    """
    print(f"\n🔧 調試回測引擎創建...")
    
    try:
        hbt = HashMapMarketDepthBacktest([asset])
        print("✅ 回測引擎創建成功")
        return hbt
        
    except Exception as e:
        print(f"❌ 回測引擎創建失敗: {e}")
        import traceback
        traceback.print_exc()
        return None


@njit
def debug_depth_reading(hbt):
    """
    詳細調試深度讀取過程
    """
    print("📊 詳細調試深度讀取...")
    
    # 獲取深度對象
    depth = hbt.depth(0)
    
    print("深度對象檢查:")
    
    # 直接訪問屬性
    bid = depth.best_bid
    ask = depth.best_ask
    bid_tick = depth.best_bid_tick
    ask_tick = depth.best_ask_tick
    tick_size = depth.tick_size
    lot_size = depth.lot_size
    
    print("  best_bid:", bid)
    print("  best_ask:", ask)
    print(f"  best_bid_tick: {bid_tick}")
    print(f"  best_ask_tick: {ask_tick}")
    print(f"  tick_size: {tick_size}")
    print(f"  lot_size: {lot_size}")
    
    # 檢查是否是真的nan
    if bid != bid:  # nan check
        print("  ❌ best_bid 是 NaN")
    else:
        print(f"  ✅ best_bid 有值: {bid}")
        
    if ask != ask:  # nan check
        print("  ❌ best_ask 是 NaN")  
    else:
        print(f"  ✅ best_ask 有值: {ask}")
        
    return bid, ask


def main():
    """
    主調試程序
    """
    print("🐛 深入調試 nan 產生原因")
    print("="*50)
    
    try:
        # 1. 調試數據創建
        data = debug_data_creation()
        
        # 2. 調試資產創建  
        asset = debug_asset_creation(data)
        if asset is None:
            return
            
        # 3. 調試回測引擎創建
        hbt = debug_backtest_creation(asset)
        if hbt is None:
            return
            
        # 4. 調試深度讀取
        print(f"\n📊 開始深度讀取調試...")
        bid, ask = debug_depth_reading(hbt)
        
        # 5. 總結
        print(f"\n📋 調試總結:")
        if bid != bid or ask != ask:  # nan check
            print("❌ 確認存在 nan 問題")
            print("❓ 可能原因:")
            print("   - 數據格式不被 HFTBacktest 識別")
            print("   - 市場深度初始化問題")
            print("   - 事件處理邏輯問題")
        else:
            print("✅ 深度數據正常")
            
    except Exception as e:
        print(f"❌ 調試過程失敗: {e}")
        import traceback  
        traceback.print_exc()


if __name__ == "__main__":
    main()