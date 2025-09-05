#!/usr/bin/env python3
"""
實際下載並使用1個月前的真實數據
"""

import os
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def download_last_month_data():
    """
    下載上個月的 BTC/USDT 數據
    """
    # 計算上個月的日期
    today = datetime.now()
    last_month = today - timedelta(days=30)
    year = last_month.year
    month = last_month.month
    
    print(f"\n📅 下載 {year}年{month}月 的數據")
    print("="*50)
    
    # Binance 數據 URL
    symbol = "BTCUSDT"
    interval = "1m"  # 1分鐘K線
    filename = f"{symbol}-{interval}-{year}-{month:02d}.zip"
    url = f"https://data.binance.vision/data/spot/monthly/klines/{symbol}/{interval}/{filename}"
    
    print(f"📍 數據來源: Binance")
    print(f"📊 交易對: {symbol}")
    print(f"⏱️ 時間粒度: {interval}")
    print(f"📦 文件: {filename}")
    print(f"🔗 URL: {url[:50]}...")
    
    # 創建數據目錄
    os.makedirs("data", exist_ok=True)
    filepath = f"data/{filename}"
    
    # 檢查是否已下載
    if os.path.exists(filepath):
        print(f"✅ 文件已存在: {filepath}")
        return filepath
    
    print(f"\n⬇️ 開始下載...")
    try:
        response = requests.get(url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        
        with open(filepath, 'wb') as f:
            downloaded = 0
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"\r進度: {percent:.1f}% ({downloaded/1024/1024:.1f}MB/{total_size/1024/1024:.1f}MB)", end="")
        
        print(f"\n✅ 下載完成！")
        
        # 解壓文件
        import zipfile
        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            zip_ref.extractall("data")
        print(f"✅ 解壓完成！")
        
        csv_file = filepath.replace('.zip', '.csv')
        return csv_file
        
    except Exception as e:
        print(f"❌ 錯誤: {e}")
        return None


def analyze_real_data(csv_file):
    """
    分析真實數據
    """
    print(f"\n📊 分析數據: {csv_file}")
    print("="*50)
    
    # 讀取數據
    df = pd.read_csv(csv_file, header=None)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    # 轉換時間
    df['timestamp'] = pd.to_datetime(df['open_time'], unit='ms')
    df['date'] = df['timestamp'].dt.date
    
    # 計算統計
    print(f"\n📈 數據統計:")
    print(f"- 時間範圍: {df['timestamp'].min()} 至 {df['timestamp'].max()}")
    print(f"- 天數: {df['date'].nunique()} 天")
    print(f"- 數據點: {len(df):,} 條")
    print(f"- 價格範圍: ${df['low'].min():,.2f} - ${df['high'].max():,.2f}")
    print(f"- 平均價格: ${df['close'].mean():,.2f}")
    print(f"- 價格標準差: ${df['close'].std():,.2f}")
    print(f"- 總成交量: {df['volume'].sum():,.2f} BTC")
    print(f"- 平均每分鐘成交量: {df['volume'].mean():,.4f} BTC")
    
    # 計算價格變化
    df['returns'] = df['close'].pct_change()
    
    print(f"\n📊 收益率分析:")
    print(f"- 月度收益: {(df['close'].iloc[-1] / df['close'].iloc[0] - 1) * 100:.2f}%")
    print(f"- 最大日收益: {df.groupby('date')['returns'].sum().max() * 100:.2f}%")
    print(f"- 最大日虧損: {df.groupby('date')['returns'].sum().min() * 100:.2f}%")
    print(f"- 波動率(日): {df['returns'].std() * np.sqrt(1440) * 100:.2f}%")
    
    # 計算買賣價差
    df['spread'] = df['high'] - df['low']
    df['spread_pct'] = df['spread'] / df['close'] * 100
    
    print(f"\n💱 價差分析:")
    print(f"- 平均價差: ${df['spread'].mean():.2f}")
    print(f"- 平均價差%: {df['spread_pct'].mean():.4f}%")
    print(f"- 最大價差: ${df['spread'].max():.2f}")
    print(f"- 最小價差: ${df['spread'].min():.2f}")
    
    return df


def calculate_backtest_metrics(df):
    """
    計算回測相關指標
    """
    print(f"\n💰 回測成本計算:")
    print("="*50)
    
    # 假設參數
    initial_capital = 10000  # 初始資金 $10,000
    position_size = 0.1  # 每次交易 0.1 BTC
    maker_fee = -0.0001  # Maker 返傭 0.01%
    taker_fee = 0.0004   # Taker 費用 0.04%
    
    print(f"\n初始設置:")
    print(f"- 初始資金: ${initial_capital:,}")
    print(f"- 每單大小: {position_size} BTC")
    print(f"- Maker費用: {maker_fee*100:.3f}% (返傭)")
    print(f"- Taker費用: {taker_fee*100:.3f}%")
    
    # 估算交易次數（假設每小時交易10次）
    trading_hours = len(df) / 60
    trades_per_hour = 10
    total_trades = int(trading_hours * trades_per_hour)
    
    print(f"\n交易估算:")
    print(f"- 交易時間: {trading_hours:.1f} 小時")
    print(f"- 預估交易次數: {total_trades:,}")
    print(f"- 平均每天: {total_trades / (len(df) / 1440):.0f} 次")
    
    # 計算費用
    avg_price = df['close'].mean()
    trade_value = position_size * avg_price
    
    # 假設 80% 是 Maker 訂單
    maker_trades = total_trades * 0.8
    taker_trades = total_trades * 0.2
    
    maker_rebate = maker_trades * trade_value * abs(maker_fee)
    taker_cost = taker_trades * trade_value * taker_fee
    net_fees = maker_rebate - taker_cost
    
    print(f"\n費用計算:")
    print(f"- Maker返傭: +${maker_rebate:.2f}")
    print(f"- Taker費用: -${taker_cost:.2f}")
    print(f"- 淨費用收益: ${net_fees:.2f}")
    
    # 潛在收益（假設每筆交易賺取0.05%價差）
    avg_spread_capture = 0.0005  # 0.05%
    gross_profit = total_trades * trade_value * avg_spread_capture
    net_profit = gross_profit + net_fees
    
    print(f"\n收益估算:")
    print(f"- 毛利潤: ${gross_profit:.2f}")
    print(f"- 淨利潤: ${net_profit:.2f}")
    print(f"- 收益率: {(net_profit / initial_capital) * 100:.2f}%")
    print(f"- 年化收益率: {(net_profit / initial_capital) * 12 * 100:.2f}%")
    
    # 風險指標
    print(f"\n⚠️ 風險提示:")
    print(f"- 最大可能虧損: ${initial_capital * 0.1:.2f} (10%止損)")
    print(f"- 需要勝率: >{50 + (taker_fee / avg_spread_capture) * 100:.1f}% 才能盈利")
    print(f"- 建議最小資金: ${trade_value * 20:,.0f} (20倍儲備)")
    
    return {
        'total_trades': total_trades,
        'net_profit': net_profit,
        'roi': (net_profit / initial_capital) * 100,
        'net_fees': net_fees
    }


def main():
    """
    主程序：下載並分析一個月前的數據
    """
    print("\n" + "🚀"*20)
    print("真實歷史數據下載與分析")
    print("🚀"*20)
    
    # 1. 下載數據
    csv_file = download_last_month_data()
    
    if csv_file and os.path.exists(csv_file):
        # 2. 分析數據
        df = analyze_real_data(csv_file)
        
        # 3. 計算回測指標
        metrics = calculate_backtest_metrics(df)
        
        # 4. 總結
        print("\n" + "="*50)
        print("📋 總結")
        print("="*50)
        print(f"\n使用1個月歷史數據回測：")
        print(f"✅ 數據免費獲取（Binance）")
        print(f"✅ 文件大小約 4-5 MB")
        print(f"✅ 包含 {len(df):,} 個數據點")
        print(f"✅ 預估月收益率: {metrics['roi']:.2f}%")
        print(f"\n⚠️ 注意：")
        print("- 實際結果會因策略參數而異")
        print("- 歷史表現不代表未來收益")
        print("- 需考慮滑點和實際執行差異")
        
    else:
        print("❌ 無法下載數據，請檢查網絡連接")


if __name__ == "__main__":
    main()