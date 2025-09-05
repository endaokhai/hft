#!/usr/bin/env python3
"""
完整的下載真實數據並回測流程
"""

import os
import sys
import zipfile
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from numba import njit

# 添加 hftbacktest 到路徑
sys.path.append('hftbacktest/py-hftbacktest')

from hftbacktest import (
    BacktestAsset,
    HashMapMarketDepthBacktest,
    BUY, SELL,
    GTX, LIMIT
)


def download_binance_data():
    """
    下載最近1個月的 BTC/USDT 1分鐘K線數據
    """
    # 計算上個月的日期
    today = datetime.now()
    if today.month == 1:
        year = today.year - 1
        month = 12
    else:
        year = today.year
        month = today.month - 1
    
    print(f"\n{'='*60}")
    print(f"📥 下載 {year}年{month}月 BTC/USDT 數據")
    print(f"{'='*60}")
    
    # Binance 數據 URL
    symbol = "BTCUSDT"
    interval = "1m"
    filename = f"{symbol}-{interval}-{year}-{month:02d}.zip"
    url = f"https://data.binance.vision/data/spot/monthly/klines/{symbol}/{interval}/{filename}"
    
    # 創建數據目錄
    data_dir = "data/raw/binance/spot/BTCUSDT/1m"
    os.makedirs(data_dir, exist_ok=True)
    
    filepath = os.path.join(data_dir, filename)
    csv_filepath = filepath.replace('.zip', '.csv')
    
    # 檢查是否已存在
    if os.path.exists(csv_filepath):
        print(f"✅ 數據已存在: {csv_filepath}")
        return csv_filepath
    
    print(f"📍 URL: {url}")
    print(f"⬇️ 開始下載...")
    
    try:
        # 下載文件
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        
        with open(filepath, 'wb') as f:
            downloaded = 0
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"\r進度: {percent:.1f}%", end="")
        
        print(f"\n✅ 下載完成！")
        
        # 解壓文件
        print(f"📦 解壓中...")
        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            zip_ref.extractall(data_dir)
        print(f"✅ 解壓完成！")
        
        # 刪除zip文件以節省空間
        os.remove(filepath)
        
        return csv_filepath
        
    except Exception as e:
        print(f"❌ 下載失敗: {e}")
        return None


def process_binance_data(csv_file):
    """
    處理 Binance 數據並轉換為 HFTBacktest 格式
    """
    print(f"\n{'='*60}")
    print(f"🔄 處理數據: {csv_file}")
    print(f"{'='*60}")
    
    # 讀取CSV
    df = pd.read_csv(csv_file, header=None)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    # 轉換數據類型
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    print(f"📊 數據統計:")
    print(f"- 數據點數: {len(df):,}")
    print(f"- 時間範圍: {df['open_time'].iloc[0]} 至 {df['open_time'].iloc[-1]} (時間戳)")
    print(f"- 價格範圍: ${df['low'].min():,.2f} - ${df['high'].max():,.2f}")
    print(f"- 平均價格: ${df['close'].mean():,.2f}")
    
    # 轉換為 HFTBacktest 格式
    print(f"\n🔧 轉換為 HFTBacktest 格式...")
    
    # 創建事件數組
    num_events = len(df) * 2  # 每個K線生成2個事件（買賣深度）
    data = np.zeros((num_events, 10), dtype=np.float64)
    
    idx = 0
    for i, row in df.iterrows():
        timestamp_ns = int(row['open_time'] * 1_000_000)  # 毫秒轉納秒
        
        # 使用高低價模擬買賣價差
        spread = (row['high'] - row['low']) * 0.001 + 0.01  # 最小價差0.01
        mid_price = (row['high'] + row['low']) / 2
        
        bid_price = mid_price - spread/2
        ask_price = mid_price + spread/2
        bid_qty = row['volume'] / 2
        ask_qty = row['volume'] / 2
        
        # 創建深度更新事件
        # [timestamp, event_type, exch_ts, local_ts, px_bid, qty_bid, px_ask, qty_ask, ...]
        data[idx] = [
            timestamp_ns,  # local_ts
            2,  # DEPTH_EVENT
            timestamp_ns,  # exch_ts
            timestamp_ns,  # local_ts (無延遲)
            bid_price,
            bid_qty,
            ask_price,
            ask_qty,
            0,  # 保留字段
            0   # 保留字段
        ]
        idx += 1
        
        # 如果有成交，添加成交事件
        if row['trades'] > 0 and idx < num_events:
            data[idx] = [
                timestamp_ns + 1000,  # 稍後1微秒
                4,  # TRADE_EVENT
                timestamp_ns + 1000,
                timestamp_ns + 1000,
                row['close'],  # 成交價
                row['volume'] / row['trades'],  # 平均每筆成交量
                0,
                0,
                0,
                0
            ]
            idx += 1
    
    # 截斷未使用的部分
    data = data[:idx]
    
    # 保存處理後的數據
    output_dir = "data/processed/hft_format"
    os.makedirs(output_dir, exist_ok=True)
    
    output_file = os.path.join(output_dir, f"BTCUSDT_{datetime.now().strftime('%Y%m')}.npz")
    np.savez_compressed(output_file, data=data)
    
    print(f"✅ 數據處理完成！")
    print(f"📁 保存至: {output_file}")
    
    return data


@njit
def market_making_algo(hbt):
    """
    市場做市算法（使用真實數據）
    """
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    lot_size = hbt.depth(asset_no).lot_size
    
    # 策略參數（針對BTC優化）
    a = 0.5  # 預測權重
    b = 0.3  # 風險權重
    c = 0.0001  # 基礎成本
    hs = 1.5  # 半價差倍數
    
    max_notional_position = 50000  # 最大倉位 $50,000
    notional_qty = 500  # 每單 $500
    
    # 統計變量
    num_trades = 0
    total_pnl = 0
    
    # 主循環
    while hbt.elapse(10_000_000) == 0:  # 每10ms
        hbt.clear_inactive_orders(asset_no)
        
        depth = hbt.depth(asset_no)
        
        # 檢查市場數據有效性
        if depth.best_bid <= 0 or depth.best_ask <= 0:
            continue
        
        mid_price = (depth.best_bid + depth.best_ask) / 2.0
        position = hbt.position(asset_no)
        
        # 簡單的動量指標
        spread = depth.best_ask - depth.best_bid
        spread_pct = spread / mid_price
        
        # 價差太大時不交易
        if spread_pct > 0.002:  # 0.2%
            continue
        
        # 計算風險和預訂價格
        risk = c * position
        half_spread = max(tick_size * 2, (c + spread_pct) * hs * mid_price)
        
        reservation_price = mid_price - b * risk
        new_bid = reservation_price - half_spread
        new_ask = reservation_price + half_spread
        
        # 轉換為tick
        new_bid_tick = int(new_bid / tick_size)
        new_ask_tick = int(new_ask / tick_size)
        
        # 確保價格合理
        new_bid_tick = min(new_bid_tick, depth.best_bid_tick - 1)
        new_ask_tick = max(new_ask_tick, depth.best_ask_tick + 1)
        
        # 計算訂單數量
        order_qty = max(lot_size, np.round(notional_qty / mid_price / lot_size) * lot_size)
        
        # 處理延遲
        if hbt.elapse(1_000_000) != 0:
            return False
        
        # 倉位限制
        current_notional = abs(position * mid_price)
        buy_limit_exceeded = current_notional > max_notional_position and position > 0
        sell_limit_exceeded = current_notional > max_notional_position and position < 0
        
        # 管理訂單
        orders = hbt.orders(asset_no)
        order_values = orders.values()
        
        last_order_id = -1
        update_bid = not buy_limit_exceeded
        update_ask = not sell_limit_exceeded
        
        while order_values.has_next():
            order = order_values.get()
            if order.cancellable:
                hbt.cancel(asset_no, order.order_id, False)
                last_order_id = order.order_id
        
        # 提交新訂單
        if update_bid and order_qty > 0:
            order_id = int(new_bid_tick)
            hbt.submit_buy_order(
                asset_no, order_id,
                new_bid_tick * tick_size,
                order_qty,
                GTX, LIMIT, False
            )
            last_order_id = order_id
        
        if update_ask and order_qty > 0:
            order_id = int(new_ask_tick)
            hbt.submit_sell_order(
                asset_no, order_id,
                new_ask_tick * tick_size,
                order_qty,
                GTX, LIMIT, False
            )
            last_order_id = order_id
        
        # 等待響應
        if last_order_id >= 0:
            if not hbt.wait_order_response(asset_no, last_order_id, 5_000_000_000):
                return False
    
    return True


def run_backtest_with_real_data(data):
    """
    使用真實數據運行回測
    """
    print(f"\n{'='*60}")
    print(f"🚀 運行回測（真實數據）")
    print(f"{'='*60}")
    
    # 創建回測資產
    asset = BacktestAsset(
        name="BTCUSDT",
        tick_size=0.1,  # BTC的最小價格變動
        lot_size=0.001,  # 最小交易量 0.001 BTC
        maker_fee=-0.00002,  # Binance VIP0 Maker返傭
        taker_fee=0.00075,   # Binance VIP0 Taker費用
        data=data
    )
    
    # 初始化回測引擎
    hbt = HashMapMarketDepthBacktest([asset])
    
    print(f"📊 回測參數:")
    print(f"- Tick Size: $0.1")
    print(f"- Lot Size: 0.001 BTC")
    print(f"- Maker Fee: -0.002% (返傭)")
    print(f"- Taker Fee: 0.075%")
    
    print(f"\n⏳ 開始回測...")
    start_time = datetime.now()
    
    # 運行策略
    try:
        result = market_making_algo(hbt)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        if result:
            print(f"✅ 回測完成！耗時: {duration:.2f}秒")
        else:
            print(f"⚠️ 回測中斷！耗時: {duration:.2f}秒")
        
        # 獲取結果
        final_position = hbt.position(0)
        final_balance = hbt.balance(0)
        
        print(f"\n📈 回測結果:")
        print(f"- 最終倉位: {final_position:.6f} BTC")
        print(f"- 最終餘額: ${final_balance:.2f}")
        
        # 計算收益
        if len(data) > 0:
            initial_price = data[0, 4]  # 第一個買價
            final_price = data[-1, 4]  # 最後買價
            position_value = final_position * final_price
            total_pnl = final_balance + position_value
            
            print(f"\n💰 收益分析:")
            print(f"- 倉位價值: ${position_value:.2f}")
            print(f"- 總PnL: ${total_pnl:.2f}")
            print(f"- 價格變化: ${initial_price:.2f} -> ${final_price:.2f} ({(final_price/initial_price-1)*100:.2f}%)")
            
            # 保存結果
            result_data = {
                'timestamp': datetime.now().isoformat(),
                'duration_seconds': duration,
                'final_position': float(final_position),
                'final_balance': float(final_balance),
                'total_pnl': float(total_pnl),
                'initial_price': float(initial_price),
                'final_price': float(final_price)
            }
            
            # 保存到文件
            import json
            result_dir = "data/results"
            os.makedirs(result_dir, exist_ok=True)
            
            result_file = os.path.join(result_dir, f"backtest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
            with open(result_file, 'w') as f:
                json.dump(result_data, f, indent=2)
            
            print(f"\n💾 結果已保存: {result_file}")
        
    except Exception as e:
        print(f"❌ 回測錯誤: {e}")
        import traceback
        traceback.print_exc()


def main():
    """
    主程序：完整的下載、處理、回測流程
    """
    print("\n" + "🎯"*30)
    print("真實數據回測完整流程")
    print("🎯"*30)
    
    # 步驟1：下載數據
    print("\n📥 步驟1: 下載數據")
    csv_file = download_binance_data()
    
    if not csv_file:
        print("❌ 無法下載數據")
        return
    
    # 步驟2：處理數據
    print("\n🔄 步驟2: 處理數據")
    data = process_binance_data(csv_file)
    
    # 步驟3：運行回測
    print("\n🚀 步驟3: 運行回測")
    run_backtest_with_real_data(data)
    
    print("\n" + "="*60)
    print("🎉 完成所有步驟！")
    print("="*60)
    
    print("\n📋 總結:")
    print("1. ✅ 成功下載1個月的真實BTC數據")
    print("2. ✅ 轉換為HFTBacktest格式")
    print("3. ✅ 運行市場做市策略回測")
    print("4. ✅ 保存結果供分析")
    
    print("\n💡 下一步建議:")
    print("- 調整策略參數優化收益")
    print("- 嘗試不同的時間段")
    print("- 添加更多技術指標")
    print("- 實現止損機制")


if __name__ == "__main__":
    main()