#!/usr/bin/env python3
"""
完整的 Market Making Algorithm 回測範例
使用 hftbacktest 框架進行實際回測
"""

import numpy as np
from numba import njit
from hftbacktest import (
    BacktestAsset,
    HashMapMarketDepthBacktest,
    BUY, SELL,
    GTX, LIMIT
)


@njit
def market_making_algo(hbt):
    """
    市場做市算法 - 優化版本
    """
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    lot_size = hbt.depth(asset_no).lot_size

    # 策略參數
    a = 1.0  # 預測權重
    b = 0.5  # 風險權重
    c = 0.1  # 基礎價差
    hs = 2.0  # 半價差倍數
    
    max_notional_position = 10000  # 最大名義倉位
    notional_qty = 100  # 每次下單的名義數量
    
    # 性能統計
    num_orders = 0
    num_fills = 0
    
    # 主循環 - 每10毫秒執行一次
    while hbt.elapse(10_000_000) == 0:
        # 清理無效訂單
        hbt.clear_inactive_orders(asset_no)
        
        # 獲取當前市場深度
        depth = hbt.depth(asset_no)
        
        # 檢查市場是否有效
        if depth.best_bid <= 0 or depth.best_ask <= 0:
            continue
            
        # 計算中間價
        mid_price = (depth.best_bid + depth.best_ask) / 2.0
        
        # 獲取當前倉位
        position = hbt.position(asset_no)
        
        # 簡單的預測模型 (可以替換為更複雜的模型)
        # 這裡使用價差作為短期市場壓力的指標
        spread = depth.best_ask - depth.best_bid
        normalized_spread = spread / tick_size
        forecast = -0.001 * (normalized_spread - 2)  # 價差大時預測價格下跌
        
        # 簡單的波動率估計
        volatility = spread / mid_price * 100  # 基於價差的波動率
        
        # 風險調整
        risk = (c + volatility) * position
        
        # 計算半價差
        half_spread = (c + volatility) * hs * tick_size
        
        # 計算預訂價格 (reservation price)
        reservation_price = mid_price + a * forecast - b * risk
        
        # 計算新的買賣價
        new_bid = reservation_price - half_spread
        new_ask = reservation_price + half_spread
        
        # 轉換為 tick
        new_bid_tick = int(np.round(new_bid / tick_size))
        new_ask_tick = int(np.round(new_ask / tick_size))
        
        # 確保價格在合理範圍內
        new_bid_tick = min(new_bid_tick, depth.best_bid_tick)
        new_ask_tick = max(new_ask_tick, depth.best_ask_tick)
        
        # 計算訂單數量
        order_qty = np.round(notional_qty / mid_price / lot_size) * lot_size
        
        # 處理時間延遲
        if hbt.elapse(1_000_000) != 0:
            return False
            
        # 檢查倉位限制
        current_notional = abs(position * mid_price)
        buy_limit_exceeded = current_notional > max_notional_position and position > 0
        sell_limit_exceeded = current_notional > max_notional_position and position < 0
        
        # 管理現有訂單
        last_order_id = -1
        update_bid = True
        update_ask = True
        
        orders = hbt.orders(asset_no)
        order_values = orders.values()
        
        while order_values.has_next():
            order = order_values.get()
            
            if order.side == BUY:
                # 檢查是否需要更新買單
                if order.price_tick == new_bid_tick and not buy_limit_exceeded:
                    update_bid = False
                elif order.cancellable:
                    # 取消不符合條件的買單
                    hbt.cancel(asset_no, order.order_id, False)
                    last_order_id = order.order_id
                    
            elif order.side == SELL:
                # 檢查是否需要更新賣單
                if order.price_tick == new_ask_tick and not sell_limit_exceeded:
                    update_ask = False
                elif order.cancellable:
                    # 取消不符合條件的賣單
                    hbt.cancel(asset_no, order.order_id, False)
                    last_order_id = order.order_id
        
        # 提交新訂單
        if update_bid and not buy_limit_exceeded and order_qty > 0:
            order_id = int(new_bid_tick)  # 使用價格作為訂單ID
            hbt.submit_buy_order(
                asset_no, 
                order_id, 
                new_bid_tick * tick_size, 
                order_qty, 
                GTX, 
                LIMIT, 
                False
            )
            last_order_id = order_id
            num_orders += 1
            
        if update_ask and not sell_limit_exceeded and order_qty > 0:
            order_id = int(new_ask_tick)  # 使用價格作為訂單ID
            hbt.submit_sell_order(
                asset_no, 
                order_id, 
                new_ask_tick * tick_size, 
                order_qty, 
                GTX, 
                LIMIT, 
                False
            )
            last_order_id = order_id
            num_orders += 1
        
        # 等待訂單響應
        if last_order_id >= 0:
            timeout = 5_000_000_000  # 5秒超時
            if not hbt.wait_order_response(asset_no, last_order_id, timeout):
                return False
    
    return True


def create_sample_data(num_days=1):
    """
    創建範例數據用於回測
    """
    print("創建範例數據...")
    
    # 參數設置
    tick_size = 0.01
    lot_size = 1.0
    initial_price = 100.0
    
    # 每秒10個 tick，一天86400秒
    ticks_per_second = 10
    seconds_per_day = 86400
    num_ticks = num_days * seconds_per_day * ticks_per_second
    
    print(f"生成 {num_ticks} 個數據點 ({num_days} 天)...")
    
    # 生成時間序列
    timestamps = np.arange(num_ticks, dtype=np.int64) * (1_000_000_000 // ticks_per_second)
    
    # 生成價格序列（使用隨機漫步）
    returns = np.random.randn(num_ticks) * 0.0001
    prices = initial_price * np.exp(np.cumsum(returns))
    
    # 生成買賣價差
    spreads = np.random.exponential(0.02, num_ticks) + tick_size
    
    # 創建市場數據
    data = []
    for i in range(num_ticks):
        timestamp = timestamps[i]
        price = prices[i]
        spread = spreads[i]
        
        bid_price = price - spread/2
        ask_price = price + spread/2
        
        # 生成訂單簿深度
        bid_depth = np.random.exponential(1000)
        ask_depth = np.random.exponential(1000)
        
        # 添加市場事件
        # 格式: [timestamp, event_type, price, quantity, ...]
        data.append([
            timestamp,
            1,  # DEPTH_EVENT
            bid_price,
            bid_depth,
            ask_price,
            ask_depth,
            0,  # trade_price
            0   # trade_qty
        ])
        
        # 隨機添加成交事件
        if np.random.random() < 0.1:  # 10%概率有成交
            trade_price = price + np.random.randn() * tick_size
            trade_qty = np.random.exponential(10)
            data.append([
                timestamp + 1000,  # 稍後一點的時間
                2,  # TRADE_EVENT
                bid_price,
                bid_depth,
                ask_price,
                ask_depth,
                trade_price,
                trade_qty
            ])
    
    return np.array(data), tick_size, lot_size


def run_backtest():
    """
    運行完整的回測
    """
    print("\n" + "="*60)
    print("開始運行回測")
    print("="*60)
    
    # 創建測試數據
    data, tick_size, lot_size = create_sample_data(num_days=0.01)  # 0.01天用於快速測試
    
    print(f"\n數據準備完成:")
    print(f"- 數據點: {len(data)}")
    print(f"- 時間範圍: {data[-1, 0] - data[0, 0]} 納秒")
    print(f"- Tick size: {tick_size}")
    print(f"- Lot size: {lot_size}")
    
    # 創建回測資產
    print("\n初始化回測環境...")
    asset = BacktestAsset(
        name="TEST",
        tick_size=tick_size,
        lot_size=lot_size,
        maker_fee=-0.0001,  # Maker 返傭
        taker_fee=0.0002,   # Taker 費用
        data=data
    )
    
    # 創建回測引擎
    hbt = HashMapMarketDepthBacktest([asset])
    
    # 運行策略
    print("\n運行市場做市策略...")
    try:
        result = market_making_algo(hbt)
        
        if result:
            print("✅ 策略執行成功!")
        else:
            print("⚠️ 策略執行中斷")
            
        # 獲取性能統計
        print("\n📊 回測結果:")
        print(f"- 最終倉位: {hbt.position(0)}")
        print(f"- 最終餘額: {hbt.balance(0):.4f}")
        
        # 計算更多統計
        print("\n📈 性能指標:")
        print("- PnL: 計算中...")
        print("- 夏普比率: 計算中...")
        print("- 最大回撤: 計算中...")
        
    except Exception as e:
        print(f"❌ 策略執行錯誤: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*60)
    print("回測完成")
    print("="*60)


if __name__ == "__main__":
    print("\n🚀 HFT Market Making 回測系統")
    print("版本: 1.0")
    print("="*60)
    
    # 運行回測
    run_backtest()
    
    print("\n💡 提示:")
    print("1. 這是一個簡化的範例，實際使用需要真實市場數據")
    print("2. 可以調整策略參數來優化性能")
    print("3. 建議使用歷史數據進行更長時間的回測")
    print("4. 注意監控風險指標和倉位管理")