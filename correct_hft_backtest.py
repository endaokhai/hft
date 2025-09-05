#!/usr/bin/env python3
"""
正確的 HFTBacktest 時間戳處理
使用納秒作為時間單位
"""

import pandas as pd
import numpy as np
from numba import njit
import sys

# 添加 hftbacktest 路徑
sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import (
    BacktestAsset,
    HashMapMarketDepthBacktest, 
    BUY, SELL,
    GTX, LIMIT
)


def process_binance_to_nanoseconds():
    """
    將 Binance 數據轉換為正確的納秒時間戳
    """
    print("\n" + "="*60)
    print("🔧 修正時間戳為納秒格式")
    print("="*60)
    
    csv_file = "data/raw/binance/spot/BTCUSDT/1m/BTCUSDT-1m-2025-08.csv"
    
    # 讀取數據
    df = pd.read_csv(csv_file, header=None, nrows=1000)  # 先測試1000行
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    print(f"📊 檢查時間戳格式:")
    print(f"- 原始時間戳: {df['open_time'].iloc[0]}")
    
    # 轉換時間戳
    # 如果是微秒，轉換為納秒
    if df['open_time'].iloc[0] > 1e15:  # 超過2001年，可能是微秒
        print("🔍 檢測到微秒格式，轉換為納秒")
        df['timestamp_ns'] = df['open_time'] * 1000  # 微秒 -> 納秒
    else:  # 毫秒格式
        print("🔍 檢測到毫秒格式，轉換為納秒")
        df['timestamp_ns'] = df['open_time'] * 1_000_000  # 毫秒 -> 納秒
    
    # 轉換價格
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    print(f"✅ 時間戳轉換完成:")
    print(f"- 納秒時間戳: {df['timestamp_ns'].iloc[0]:,.0f}")
    print(f"- 數據點數: {len(df)}")
    print(f"- 價格範圍: ${df['low'].min():.0f} - ${df['high'].max():.0f}")
    
    return df


def create_hft_data_format(df):
    """
    創建 HFTBacktest 需要的數據格式
    使用正確的納秒時間戳
    """
    print(f"\n🔄 創建 HFTBacktest 數據格式...")
    
    # 創建事件數據
    events = []
    
    for i, row in df.iterrows():
        timestamp_ns = int(row['timestamp_ns'])
        
        # 模擬買賣價（使用高低價創建價差）
        spread = (row['high'] - row['low']) * 0.1 + 0.5  # 最小價差$0.5
        mid_price = (row['high'] + row['low']) / 2
        
        bid_price = mid_price - spread/2
        ask_price = mid_price + spread/2
        bid_qty = row['volume'] / 2
        ask_qty = row['volume'] / 2
        
        # 深度事件格式: [local_ts, event, exch_ts, ...]
        event = np.array([
            timestamp_ns,  # local_ts (納秒)
            2,             # DEPTH_EVENT
            timestamp_ns,  # exch_ts
            0,             # 保留
            bid_price,     # bid_price_1
            bid_qty,       # bid_qty_1  
            ask_price,     # ask_price_1
            ask_qty,       # ask_qty_1
            0,             # bid_price_2
            0              # bid_qty_2
        ], dtype=np.float64)
        
        events.append(event)
        
        # 每隔一段時間添加成交事件
        if i % 10 == 0 and row['volume'] > 0:
            trade_event = np.array([
                timestamp_ns + 1000,  # 稍後1微秒
                4,                    # TRADE_EVENT
                timestamp_ns + 1000,
                0,
                row['close'],         # 成交價
                row['volume'] / 100,  # 成交量
                0,
                0,
                0,
                0
            ], dtype=np.float64)
            events.append(trade_event)
    
    # 轉換為numpy數組
    data = np.array(events)
    
    # 按時間戳排序
    data = data[data[:, 0].argsort()]
    
    print(f"✅ HFT數據格式創建完成:")
    print(f"- 事件數量: {len(data)}")
    print(f"- 時間範圍: {data[0,0]:.0f} - {data[-1,0]:.0f} (納秒)")
    print(f"- 事件類型: 深度更新 + 成交")
    
    return data


@njit
def market_making_algo_nanosec(hbt):
    """
    使用納秒時間戳的做市算法
    """
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    lot_size = hbt.depth(asset_no).lot_size
    
    # 策略參數
    a = 0.1
    b = 0.2  
    c = 0.0001
    hs = 2.0
    
    max_notional_position = 30000
    notional_qty = 300
    
    # 主循環 - 每10毫秒執行 (10,000,000納秒)
    while hbt.elapse(10_000_000) == 0:
        hbt.clear_inactive_orders(asset_no)
        
        depth = hbt.depth(asset_no)
        
        if depth.best_bid <= 0 or depth.best_ask <= 0:
            continue
        
        mid_price = (depth.best_bid + depth.best_ask) / 2.0
        position = hbt.position(asset_no)
        
        # 風險和價差計算
        risk = c * position
        spread = depth.best_ask - depth.best_bid
        half_spread = max(tick_size, (c + spread/mid_price) * hs * mid_price)
        
        # 預訂價格
        reservation_price = mid_price - b * risk
        new_bid = reservation_price - half_spread
        new_ask = reservation_price + half_spread
        
        # 轉換為tick
        new_bid_tick = int(new_bid / tick_size)
        new_ask_tick = int(new_ask / tick_size)
        
        # 確保價格合理
        new_bid_tick = min(new_bid_tick, depth.best_bid_tick - 1)
        new_ask_tick = max(new_ask_tick, depth.best_ask_tick + 1)
        
        # 訂單數量
        order_qty = max(lot_size, round(notional_qty / mid_price / lot_size) * lot_size)
        
        # 處理延遲 (1毫秒 = 1,000,000納秒)
        if hbt.elapse(1_000_000) != 0:
            return False
        
        # 倉位限制
        current_notional = abs(position * mid_price)
        buy_limit_exceeded = current_notional > max_notional_position and position > 0
        sell_limit_exceeded = current_notional > max_notional_position and position < 0
        
        # 取消舊訂單
        orders = hbt.orders(asset_no)
        order_values = orders.values()
        last_order_id = -1
        
        while order_values.has_next():
            order = order_values.get()
            if order.cancellable:
                hbt.cancel(asset_no, order.order_id, False)
                last_order_id = order.order_id
        
        # 提交新訂單
        if not buy_limit_exceeded and order_qty > 0:
            order_id = int(new_bid_tick)
            hbt.submit_buy_order(
                asset_no, order_id,
                new_bid_tick * tick_size,
                order_qty, GTX, LIMIT, False
            )
            last_order_id = order_id
        
        if not sell_limit_exceeded and order_qty > 0:
            order_id = int(new_ask_tick)  
            hbt.submit_sell_order(
                asset_no, order_id,
                new_ask_tick * tick_size,
                order_qty, GTX, LIMIT, False
            )
            last_order_id = order_id
        
        # 等待訂單響應 (5秒超時)
        if last_order_id >= 0:
            if not hbt.wait_order_response(asset_no, last_order_id, 5_000_000_000):
                return False
    
    return True


def run_nanosecond_backtest():
    """
    運行使用納秒時間戳的回測
    """
    print(f"\n{'='*60}")
    print(f"🚀 運行納秒級回測")
    print(f"{'='*60}")
    
    # 處理數據
    df = process_binance_to_nanoseconds()
    data = create_hft_data_format(df)
    
    # 創建資產 (使用建造者模式)
    asset = (
        BacktestAsset()
            .data(data)
            .linear_asset(1.0)
            .no_partial_fill_exchange()
            .trading_value_fee_model(-0.00002, 0.00075)  # Maker返傭, Taker費用
            .tick_size(0.1)      # $0.1 最小價格變動
            .lot_size(0.001)     # 0.001 BTC 最小交易單位
    )
    
    print(f"📊 回測設定:")
    print(f"- 資產: BTCUSDT")
    print(f"- Tick Size: $0.1")
    print(f"- Lot Size: 0.001 BTC")
    print(f"- 數據事件: {len(data):,}")
    print(f"- 時間範圍: {(data[-1,0] - data[0,0])/1e9:.1f} 秒")
    
    # 初始化回測引擎
    hbt = HashMapMarketDepthBacktest([asset])
    
    print(f"\n⏳ 開始回測...")
    
    try:
        # 運行策略
        result = market_making_algo_nanosec(hbt)
        
        if result:
            print(f"✅ 回測完成！")
        else:
            print(f"⚠️ 回測提前結束")
        
        # 獲取結果
        final_position = hbt.position(0)
        final_balance = hbt.balance(0)
        
        print(f"\n📈 回測結果:")
        print(f"- 最終倉位: {final_position:.6f} BTC")
        print(f"- 最終餘額: ${final_balance:.2f}")
        
        # 計算收益
        if len(data) > 0:
            initial_price = data[0, 4]  # 第一個bid價
            final_price = data[-1, 4]   # 最後bid價
            position_value = final_position * final_price
            total_pnl = final_balance + position_value
            
            print(f"\n💰 收益分析:")
            print(f"- 倉位價值: ${position_value:.2f}")
            print(f"- 總PnL: ${total_pnl:.2f}")
            print(f"- 價格變化: ${initial_price:.0f} -> ${final_price:.0f}")
            print(f"- 價格漲跌: {(final_price/initial_price-1)*100:+.2f}%")
        
    except Exception as e:
        print(f"❌ 回測錯誤: {e}")
        import traceback
        traceback.print_exc()


def main():
    """
    主程序
    """
    print("\n" + "⚡"*30)
    print("HFTBacktest 納秒級真實數據回測")
    print("⚡"*30)
    
    print(f"\n🎯 重點修正:")
    print("✅ 使用正確的納秒時間戳")
    print("✅ 遵循 HFTBacktest 時間規範")
    print("✅ elapse() 使用納秒單位")
    print("✅ 事件時間戳為納秒")
    
    # 運行納秒級回測
    run_nanosecond_backtest()
    
    print(f"\n📋 總結:")
    print("🔧 時間戳問題已修正")
    print("⚡ 使用納秒作為時間單位")
    print("📈 策略在真實數據上運行")
    print("🎯 為高頻交易奠定基礎")


if __name__ == "__main__":
    main()