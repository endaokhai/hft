#!/usr/bin/env python3
"""
簡化的真實數據測試 - 避免時間戳問題
"""

import pandas as pd
import numpy as np
from numba import njit

# 使用我們下載的數據
csv_file = "data/raw/binance/spot/BTCUSDT/1m/BTCUSDT-1m-2025-08.csv"

def analyze_real_data():
    """
    分析我們下載的真實BTC數據
    """
    print("\n" + "="*60)
    print("📊 分析真實BTC數據")
    print("="*60)
    
    # 讀取數據
    df = pd.read_csv(csv_file, header=None)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    # 轉換數據類型
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    print(f"📈 數據統計:")
    print(f"- 數據點數: {len(df):,} (約{len(df)/1440:.1f}天)")
    print(f"- 時間戳範圍: {df['open_time'].iloc[0]} 至 {df['open_time'].iloc[-1]}")
    print(f"- 價格範圍: ${df['low'].min():,.0f} - ${df['high'].max():,.0f}")
    print(f"- 開盤價: ${df['open'].iloc[0]:,.0f}")
    print(f"- 收盤價: ${df['close'].iloc[-1]:,.0f}")
    print(f"- 期間漲跌: {(df['close'].iloc[-1]/df['open'].iloc[0]-1)*100:+.2f}%")
    
    # 計算日度統計
    df['date'] = pd.to_datetime(df['open_time'], unit='ms').dt.date
    daily_stats = df.groupby('date').agg({
        'high': 'max',
        'low': 'min', 
        'close': 'last',
        'volume': 'sum'
    })
    
    daily_stats['daily_return'] = daily_stats['close'].pct_change()
    
    print(f"\n📊 每日統計 (共{len(daily_stats)}天):")
    print(f"- 平均每日成交量: {daily_stats['volume'].mean():,.0f} BTC")
    print(f"- 最大單日漲幅: {daily_stats['daily_return'].max()*100:.2f}%")
    print(f"- 最大單日跌幅: {daily_stats['daily_return'].min()*100:.2f}%")
    print(f"- 日度波動率: {daily_stats['daily_return'].std()*100:.2f}%")
    
    # 計算價差統計
    df['spread'] = df['high'] - df['low']
    df['spread_pct'] = df['spread'] / df['close'] * 100
    
    print(f"\n💱 價差分析:")
    print(f"- 平均價差: ${df['spread'].mean():.0f}")
    print(f"- 平均價差%: {df['spread_pct'].mean():.4f}%")
    print(f"- 最大價差: ${df['spread'].max():.0f}")
    print(f"- 最小價差: ${df['spread'].min():.0f}")
    
    return df


@njit
def simple_strategy_backtest(prices, volumes):
    """
    簡化的策略回測（不依賴HFTBacktest框架）
    """
    n = len(prices)
    if n < 100:
        return 0, 0, []
    
    balance = 10000  # 初始$10,000
    position = 0     # BTC持倉
    trades = []
    
    for i in range(1, n-1):
        price = prices[i]
        
        # 簡單的做市策略
        # 當價格下跌時買入，上漲時賣出
        price_change = (prices[i] - prices[i-1]) / prices[i-1]
        
        # 設定交易條件
        if price_change < -0.001 and balance > 100:  # 價格跌0.1%以上且有現金
            # 買入
            buy_amount = min(100, balance * 0.1)  # 最多用10%資金或$100
            quantity = buy_amount / price
            
            balance -= buy_amount
            position += quantity
            trades.append(('BUY', i, price, quantity, balance, position))
            
        elif price_change > 0.001 and position > 0.001:  # 價格漲0.1%以上且有持倉
            # 賣出
            sell_quantity = min(position * 0.5, 0.01)  # 賣出一半持倉或0.01BTC
            
            balance += sell_quantity * price
            position -= sell_quantity
            trades.append(('SELL', i, price, sell_quantity, balance, position))
    
    # 計算最終價值
    final_price = prices[-1]
    total_value = balance + position * final_price
    
    return balance, position, trades


def run_simple_backtest():
    """
    運行簡化的回測
    """
    print("\n" + "="*60)
    print("🚀 運行簡化策略回測")
    print("="*60)
    
    # 讀取價格數據
    df = pd.read_csv(csv_file, header=None)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    prices = df['close'].astype(float).values
    volumes = df['volume'].astype(float).values
    
    initial_capital = 10000
    initial_price = prices[0]
    
    print(f"📊 回測參數:")
    print(f"- 初始資金: ${initial_capital:,}")
    print(f"- 初始價格: ${initial_price:,.0f}")
    print(f"- 數據期間: {len(prices):,}個1分鐘K線")
    
    # 運行回測
    print(f"\n⏳ 運行策略...")
    final_balance, final_position, trades = simple_strategy_backtest(prices, volumes)
    
    final_price = prices[-1]
    position_value = final_position * final_price
    total_value = final_balance + position_value
    total_return = (total_value / initial_capital - 1) * 100
    
    # 基準收益（買入持有）
    benchmark_return = (final_price / initial_price - 1) * 100
    
    print(f"\n📈 回測結果:")
    print(f"- 交易次數: {len(trades)}")
    print(f"- 最終現金: ${final_balance:,.2f}")
    print(f"- 最終持倉: {final_position:.6f} BTC")
    print(f"- 持倉價值: ${position_value:,.2f}")
    print(f"- 總價值: ${total_value:,.2f}")
    print(f"- 總收益: {total_return:+.2f}%")
    print(f"- 基準收益: {benchmark_return:+.2f}%")
    print(f"- 超額收益: {total_return - benchmark_return:+.2f}%")
    
    # 分析交易
    if trades:
        buy_trades = [t for t in trades if t[0] == 'BUY']
        sell_trades = [t for t in trades if t[0] == 'SELL']
        
        print(f"\n📊 交易分析:")
        print(f"- 買入次數: {len(buy_trades)}")
        print(f"- 賣出次數: {len(sell_trades)}")
        
        if buy_trades:
            avg_buy_price = np.mean([t[2] for t in buy_trades])
            print(f"- 平均買入價: ${avg_buy_price:,.0f}")
        
        if sell_trades:
            avg_sell_price = np.mean([t[2] for t in sell_trades])
            print(f"- 平均賣出價: ${avg_sell_price:,.0f}")
    
    return {
        'total_return': total_return,
        'benchmark_return': benchmark_return,
        'trades': len(trades),
        'final_balance': final_balance,
        'final_position': final_position
    }


def main():
    """
    主程序
    """
    print("\n" + "🎯"*30)
    print("真實BTC數據分析和簡化回測")
    print("🎯"*30)
    
    # 分析數據
    df = analyze_real_data()
    
    # 運行簡化回測
    results = run_simple_backtest()
    
    print("\n" + "="*60)
    print("🎉 分析完成！")
    print("="*60)
    
    print(f"\n💡 主要發現:")
    print(f"✅ 成功分析了 {len(df):,} 個真實BTC數據點")
    print(f"✅ 策略收益: {results['total_return']:+.2f}%")
    print(f"✅ 執行了 {results['trades']} 筆交易")
    
    if results['total_return'] > results['benchmark_return']:
        print(f"🎊 策略跑贏了買入持有策略！")
    else:
        print(f"📝 策略需要進一步優化")
    
    print(f"\n📋 下一步建議:")
    print("- 調整交易信號參數")
    print("- 加入止損機制") 
    print("- 考慮交易成本")
    print("- 使用更複雜的技術指標")


if __name__ == "__main__":
    main()