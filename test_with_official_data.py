#!/usr/bin/env python3
"""
使用官方數據測試您的交易算法
確保基礎設施工作正常
"""

import sys
import numpy as np
from numba import njit

sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest, BUY, SELL, GTX, LIMIT


@njit
def your_market_making_algo_test(hbt):
    """
    您的市場做市算法 - 使用官方數據測試
    """
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    lot_size = hbt.depth(asset_no).lot_size

    # 策略參數
    a = 1
    b = 1  
    c = 1
    hs = 1
    
    max_notional_position = 10000
    notional_qty = 100
    
    trade_count = 0
    step_count = 0
    
    print("🚀 您的算法開始執行...")
    print(f"Tick size: {tick_size}, Lot size: {lot_size}")
    
    # 主循環 - 每10秒執行一次 (用官方數據測試)
    while hbt.elapse(10 * 1e9) == 0 and step_count < 10:  # 10秒間隔，最多10步
        hbt.clear_inactive_orders(asset_no)

        # 獲取市場數據
        depth = hbt.depth(asset_no)
        if depth.best_bid <= 0 or depth.best_ask <= 0:
            print(f"步驟 {step_count}: 無效市場數據")
            step_count += 1
            continue
            
        mid_price = (depth.best_bid + depth.best_ask) / 2.0
        position = hbt.position(asset_no)
        
        print(f"步驟 {step_count}:")
        print(f"  時間: {hbt.current_timestamp}")
        print(f"  中間價: ${mid_price:.1f}")
        print(f"  持倉: {position:.6f}")
        print(f"  買價: ${depth.best_bid:.1f}")
        print(f"  賣價: ${depth.best_ask:.1f}")
        print(f"  價差: ${depth.best_ask - depth.best_bid:.1f}")
        
        # 計算風險和價差
        forecast = 0
        volatility = 0
        risk = (c + volatility) * position
        half_spread = (c + volatility) * hs
        
        # 預訂價格
        reservation_price = mid_price + a * forecast - b * risk
        new_bid = reservation_price - half_spread
        new_ask = reservation_price + half_spread

        # 轉換為tick
        new_bid_tick = min(int(new_bid / tick_size), depth.best_bid_tick)
        new_ask_tick = max(int(new_ask / tick_size), depth.best_ask_tick)
        
        # 計算訂單數量
        order_qty = max(lot_size, round(notional_qty / mid_price / lot_size) * lot_size)

        # 處理延遲 (100ms)
        if hbt.elapse(100_000_000) != 0:
            return False

        # 檢查倉位限制
        buy_limit_exceeded = position * mid_price > max_notional_position
        sell_limit_exceeded = position * mid_price < -max_notional_position

        # 簡化的訂單管理 - 只在第一步提交測試訂單
        if step_count == 0 and not buy_limit_exceeded:
            order_id = 1000
            order_price = new_bid_tick * tick_size
            
            print(f"  📥 提交買單: 價格=${order_price:.1f}, 數量={order_qty}")
            
            hbt.submit_buy_order(asset_no, order_id, order_price, order_qty, GTX, LIMIT, False)
            
            # 等待響應 (5秒超時)
            if hbt.wait_order_response(asset_no, order_id, 5_000_000_000):
                print(f"  ✅ 買單響應成功")
                trade_count += 1
            else:
                print(f"  ⚠️ 買單響應超時")
        
        step_count += 1
    
    print(f"✅ 算法執行完成，共執行 {step_count} 步，交易 {trade_count} 次")
    return True


def main():
    """
    主程序 - 使用官方數據測試
    """
    print("🎯 使用官方數據測試您的交易算法")
    print("="*50)
    
    try:
        # 載入官方數據
        print("📁 載入官方 BTCUSDT 數據...")
        btcusdt_20240809 = np.load('hftbacktest/examples/usdm/btcusdt_20240809.npz', allow_pickle=True)['data']
        btcusdt_20240808_eod = np.load('hftbacktest/examples/usdm/btcusdt_20240808_eod.npz', allow_pickle=True)['data']
        
        print(f"✅ 數據載入成功:")
        print(f"- 主數據事件: {len(btcusdt_20240809):,}")
        print(f"- 初始快照: {len(btcusdt_20240808_eod):,}")
        
        # 創建資產 (參考官方例子)
        asset = (
            BacktestAsset()
                .data([btcusdt_20240809])
                .initial_snapshot(btcusdt_20240808_eod)
                .linear_asset(1.0) 
                .constant_latency(10_000_000, 10_000_000)  # 10ms 延遲
                .risk_adverse_queue_model() 
                .no_partial_fill_exchange()
                .trading_value_fee_model(0.0002, 0.0007)   # 0.02% maker, 0.07% taker
                .tick_size(0.1)
                .lot_size(0.001)
        )
        
        # 創建回測引擎
        hbt = HashMapMarketDepthBacktest([asset])
        
        print(f"\n🚀 開始測試您的算法...")
        result = your_market_making_algo_test(hbt)
        
        if result:
            print(f"\n🎉 測試成功!")
            
            # 獲取結果
            final_position = hbt.position(0)
            state_values = hbt.state_values(0)
            
            print(f"\n📈 測試結果:")
            print(f"- 最終持倉: {final_position:.6f} BTC")
            print(f"- 最終餘額: ${state_values.balance:.2f}")
            print(f"- 費用: ${state_values.fee:.2f}")
            
            print(f"\n✅ 您的算法在 HFTBacktest 上運行正常!")
            print("現在可以用相同的邏輯處理您的真實數據")
        else:
            print(f"\n⚠️ 測試中斷")
            
        _ = hbt.close()
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()