#!/usr/bin/env python3
"""
使用已下載的真實數據進行回測測試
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


def prepare_real_data():
    """
    準備真實數據用於回測
    """
    print("\n" + "="*60)
    print("📁 準備真實數據")
    print("="*60)
    
    # 讀取已下載的數據
    csv_file = "data/raw/binance/spot/BTCUSDT/1m/BTCUSDT-1m-2025-08.csv"
    
    print(f"📖 讀取數據: {csv_file}")
    
    # 只讀取前2000行來快速測試
    df = pd.read_csv(csv_file, header=None, nrows=2000)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    # 轉換數據類型
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    print(f"📊 數據概覽:")
    print(f"- 數據點數: {len(df)} (約 {len(df)/60:.1f} 小時)")
    print(f"- 價格範圍: ${df['low'].min():,.0f} - ${df['high'].max():,.0f}")
    print(f"- 開盤價: ${df['open'].iloc[0]:,.0f}")
    print(f"- 收盤價: ${df['close'].iloc[-1]:,.0f}")
    print(f"- 期間漲跌: {(df['close'].iloc[-1]/df['open'].iloc[0]-1)*100:+.2f}%")
    
    return df


def convert_to_hft_format(df):
    """
    轉換為HFTBacktest格式 (納秒時間戳)
    """
    print(f"\n🔄 轉換為HFT格式...")
    
    events = []
    
    for i, row in df.iterrows():
        # 處理時間戳：假設原始是微秒，轉為納秒
        if row['open_time'] > 1e15:  # 可能是微秒
            timestamp_ns = int(row['open_time'] * 1000)  # 微秒 -> 納秒
        else:  # 毫秒
            timestamp_ns = int(row['open_time'] * 1_000_000)  # 毫秒 -> 納秒
        
        # 創建買賣價差
        spread = max(1.0, (row['high'] - row['low']) * 0.1)  # 最小$1價差
        mid_price = (row['high'] + row['low']) / 2
        
        bid_price = mid_price - spread/2
        ask_price = mid_price + spread/2
        bid_qty = row['volume'] / 2
        ask_qty = row['volume'] / 2
        
        # HFTBacktest事件格式: [local_ts, event_type, exch_ts, ...]
        # 深度更新事件
        event = np.array([
            timestamp_ns,  # local_ts
            2,             # DEPTH_EVENT
            timestamp_ns,  # exch_ts
            0,             # 保留
            bid_price,
            bid_qty,
            ask_price,
            ask_qty,
            0,  # 第二檔價格
            0   # 第二檔數量
        ], dtype=np.float64)
        
        events.append(event)
    
    # 轉換為numpy數組並排序
    data = np.array(events)
    data = data[data[:, 0].argsort()]  # 按時間戳排序
    
    print(f"✅ 格式轉換完成:")
    print(f"- 事件數量: {len(data)}")
    print(f"- 時間範圍: {data[-1,0] - data[0,0]:,.0f} 納秒")
    print(f"- 約等於: {(data[-1,0] - data[0,0])/1e9/60:.1f} 分鐘")
    
    return data


@njit
def your_market_making_algo(hbt):
    """
    您的市場做市算法 - 使用納秒時間
    """
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    lot_size = hbt.depth(asset_no).lot_size

    # 策略參數
    a = 1
    b = 1  
    c = 1
    hs = 1
    
    max_notional_position = 10000  # 降低到$10k便於測試
    notional_qty = 100
    
    trade_count = 0
    
    # 主循環 - 每10毫秒執行一次
    while hbt.elapse(10_000_000) == 0:  # 10ms = 10,000,000ns
        hbt.clear_inactive_orders(asset_no)

        # 獲取市場數據
        depth = hbt.depth(asset_no)
        if depth.best_bid <= 0 or depth.best_ask <= 0:
            continue
            
        mid_price = (depth.best_bid + depth.best_ask) / 2.0
        position = hbt.position(asset_no)
        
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

        # 處理延遲 (1ms)
        if hbt.elapse(1_000_000) != 0:
            return False

        # 檢查倉位限制
        buy_limit_exceeded = position * mid_price > max_notional_position
        sell_limit_exceeded = position * mid_price < -max_notional_position

        # 管理現有訂單
        orders = hbt.orders(asset_no)
        order_values = orders.values()
        last_order_id = -1
        update_bid = True
        update_ask = True
        
        while order_values.has_next():
            order = order_values.get()
            if order.side == BUY:
                if order.price_tick == new_bid_tick or buy_limit_exceeded:
                    update_bid = False
                if order.cancellable and (update_bid or buy_limit_exceeded):
                    hbt.cancel(asset_no, order.order_id, False)
                    last_order_id = order.order_id
            elif order.side == SELL:
                if order.price_tick == new_ask_tick or sell_limit_exceeded:
                    update_ask = False
                if order.cancellable and (update_ask or sell_limit_exceeded):
                    hbt.cancel(asset_no, order.order_id, False)
                    last_order_id = order.order_id

        # 提交新訂單
        if update_bid and not buy_limit_exceeded:
            order_id = new_bid_tick
            hbt.submit_buy_order(asset_no, order_id, new_bid_tick * tick_size, order_qty, GTX, LIMIT, False)
            last_order_id = order_id
            trade_count += 1
            
        if update_ask and not sell_limit_exceeded:
            order_id = new_ask_tick
            hbt.submit_sell_order(asset_no, order_id, new_ask_tick * tick_size, order_qty, GTX, LIMIT, False)
            last_order_id = order_id
            trade_count += 1

        # 等待訂單響應
        if last_order_id >= 0:
            timeout = 5_000_000_000  # 5秒
            if not hbt.wait_order_response(asset_no, last_order_id, timeout):
                return False

    return True


def run_backtest():
    """
    運行回測
    """
    print(f"\n{'='*60}")
    print(f"🚀 運行回測測試")
    print(f"{'='*60}")
    
    # 1. 準備數據
    df = prepare_real_data()
    data = convert_to_hft_format(df)
    
    # 2. 創建資產
    print(f"\n📊 設定回測參數...")
    asset = (
        BacktestAsset()
            .data(data)
            .linear_asset(1.0)
            .no_partial_fill_exchange()
            .trading_value_fee_model(-0.0001, 0.0002)  # Maker返傭, Taker費用
            .tick_size(0.1)      # $0.1 tick
            .lot_size(0.001)     # 0.001 BTC
    )
    
    print(f"✅ 資產設定完成:")
    print(f"- Tick Size: $0.1")
    print(f"- Lot Size: 0.001 BTC")
    print(f"- Maker Fee: -0.01% (返傭)")
    print(f"- Taker Fee: 0.02%")
    
    # 3. 初始化回測引擎
    hbt = HashMapMarketDepthBacktest([asset])
    
    print(f"\n⏳ 開始執行策略...")
    
    try:
        # 運行您的策略
        result = your_market_making_algo(hbt)
        
        if result:
            print(f"✅ 策略執行完成！")
        else:
            print(f"⚠️ 策略提前結束")
        
        # 獲取結果
        final_position = hbt.position(0)
        final_balance = hbt.balance(0)
        
        print(f"\n📈 回測結果:")
        print(f"- 最終現金餘額: ${final_balance:,.2f}")
        print(f"- 最終BTC持倉: {final_position:.6f} BTC")
        
        # 計算總價值
        if len(data) > 0:
            final_price = data[-1, 6]  # ask價格
            position_value = final_position * final_price
            total_value = final_balance + position_value
            
            print(f"- 持倉市值: ${position_value:,.2f}")
            print(f"- 總資產價值: ${total_value:,.2f}")
            
            # 與市場表現比較
            initial_price = data[0, 4]  # 初始bid價格
            market_return = (final_price / initial_price - 1) * 100
            
            print(f"\n📊 績效分析:")
            print(f"- 市場漲跌: {market_return:+.2f}%")
            print(f"- 策略總收益: ${total_value:.2f}")
            
            if total_value > 0:
                print(f"🎉 策略在真實數據上運行成功！")
            else:
                print(f"🤔 策略需要調整參數")
        
    except Exception as e:
        print(f"❌ 回測錯誤: {e}")
        import traceback
        traceback.print_exc()


def main():
    """
    主程序
    """
    print("\n" + "🎯"*30)
    print("真實數據回測測試")
    print("🎯"*30)
    
    print(f"\n📋 測試計劃:")
    print("1. ✅ 使用已下載的2025年8月BTC數據")
    print("2. ✅ 轉換為HFTBacktest納秒格式")
    print("3. ✅ 運行您的market_making_algo")
    print("4. ✅ 分析策略表現")
    
    # 運行回測
    run_backtest()
    
    print(f"\n🏁 測試完成！")
    print(f"\n💡 如果成功，您就可以:")
    print("- 調整策略參數優化收益")
    print("- 增加數據量進行長期測試")
    print("- 添加更多技術指標")
    print("- 實現更複雜的風險管理")


if __name__ == "__main__":
    main()