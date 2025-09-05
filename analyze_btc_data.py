#!/usr/bin/env python3
"""
最簡單的BTC數據分析 - 避免時間戳問題
"""

import pandas as pd
import numpy as np
from datetime import datetime

def analyze_btc_data():
    """
    分析BTC數據 - 重點關注價格和策略表現
    """
    print("\n" + "="*60)
    print("📊 BTC數據分析 (2025年8月)")
    print("="*60)
    
    # 讀取數據
    csv_file = "data/raw/binance/spot/BTCUSDT/1m/BTCUSDT-1m-2025-08.csv"
    
    df = pd.read_csv(csv_file, header=None)
    df.columns = ['open_time', 'open', 'high', 'low', 'close', 'volume',
                  'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                  'buy_quote_volume', 'ignore']
    
    # 轉換價格為浮點數
    price_cols = ['open', 'high', 'low', 'close']
    for col in price_cols:
        df[col] = df[col].astype(float)
    df['volume'] = df['volume'].astype(float)
    
    # 基本統計
    print(f"📈 基本統計:")
    print(f"- 數據點數: {len(df):,} 個1分鐘K線")
    print(f"- 約等於: {len(df)/1440:.1f} 天的數據")
    print(f"- 開盤價: ${df['open'].iloc[0]:,.0f}")
    print(f"- 收盤價: ${df['close'].iloc[-1]:,.0f}")
    print(f"- 最高價: ${df['high'].max():,.0f}")
    print(f"- 最低價: ${df['low'].min():,.0f}")
    print(f"- 期間漲跌: {(df['close'].iloc[-1]/df['open'].iloc[0]-1)*100:+.2f}%")
    print(f"- 平均成交量: {df['volume'].mean():.2f} BTC/分鐘")
    
    # 計算收益率
    df['returns'] = df['close'].pct_change()
    df['price_change'] = df['close'] - df['open']
    
    print(f"\n📊 波動性分析:")
    print(f"- 平均每分鐘漲跌: {df['returns'].mean()*100:.4f}%")
    print(f"- 波動率(1分鐘): {df['returns'].std()*100:.4f}%")
    print(f"- 日化波動率: {df['returns'].std()*np.sqrt(1440)*100:.2f}%")
    print(f"- 最大1分鐘漲幅: {df['returns'].max()*100:.2f}%")
    print(f"- 最大1分鐘跌幅: {df['returns'].min()*100:.2f}%")
    
    # 價差分析
    df['spread'] = df['high'] - df['low']
    df['spread_pct'] = df['spread'] / df['close'] * 100
    
    print(f"\n💱 價差分析(做市機會):")
    print(f"- 平均每分鐘價差: ${df['spread'].mean():.0f}")
    print(f"- 平均價差百分比: {df['spread_pct'].mean():.4f}%")
    print(f"- 最大價差: ${df['spread'].max():.0f} ({df['spread_pct'].max():.3f}%)")
    print(f"- 價差>$100的比例: {(df['spread']>100).mean()*100:.1f}%")
    
    return df


def simulate_simple_market_making(df):
    """
    模擬簡單的做市策略
    """
    print("\n" + "="*60)
    print("🤖 模擬做市策略")
    print("="*60)
    
    # 策略參數
    initial_capital = 10000  # $10,000初始資金
    position_limit = 0.5     # 最多持有0.5 BTC
    spread_threshold = 50    # 價差低於$50不交易
    
    print(f"📋 策略參數:")
    print(f"- 初始資金: ${initial_capital:,}")
    print(f"- 持倉限制: {position_limit} BTC")
    print(f"- 最小價差: ${spread_threshold}")
    
    # 模擬變量
    cash = initial_capital
    btc_position = 0
    trades = []
    
    for i in range(1, len(df)):
        current_price = df['close'].iloc[i]
        prev_price = df['close'].iloc[i-1]
        spread = df['spread'].iloc[i]
        
        # 只在價差足夠大時交易
        if spread < spread_threshold:
            continue
        
        # 價格下跌時買入（低買）
        if current_price < prev_price * 0.999 and cash > 200 and btc_position < position_limit:
            buy_amount = min(200, cash * 0.05)  # 最多用5%資金或$200
            btc_bought = buy_amount / current_price
            
            cash -= buy_amount
            btc_position += btc_bought
            trades.append(('BUY', i, current_price, btc_bought))
            
        # 價格上漲時賣出（高賣）
        elif current_price > prev_price * 1.001 and btc_position > 0.001:
            btc_to_sell = min(btc_position * 0.3, 0.01)  # 賣出30%持倉或0.01BTC
            cash_received = btc_to_sell * current_price
            
            cash += cash_received
            btc_position -= btc_to_sell
            trades.append(('SELL', i, current_price, btc_to_sell))
    
    # 計算最終結果
    final_price = df['close'].iloc[-1]
    position_value = btc_position * final_price
    total_value = cash + position_value
    total_return = (total_value / initial_capital - 1) * 100
    
    # 買入持有基準
    benchmark_btc = initial_capital / df['close'].iloc[0]
    benchmark_value = benchmark_btc * final_price
    benchmark_return = (benchmark_value / initial_capital - 1) * 100
    
    print(f"\n📈 策略結果:")
    print(f"- 執行交易: {len(trades)} 筆")
    print(f"- 最終現金: ${cash:.2f}")
    print(f"- 最終持倉: {btc_position:.4f} BTC")
    print(f"- 持倉價值: ${position_value:.2f}")
    print(f"- 總價值: ${total_value:.2f}")
    print(f"- 總收益率: {total_return:+.2f}%")
    
    print(f"\n📊 與基準比較:")
    print(f"- 買入持有收益: {benchmark_return:+.2f}%")
    print(f"- 超額收益: {total_return - benchmark_return:+.2f}%")
    
    if total_return > benchmark_return:
        print(f"🎉 做市策略跑贏買入持有！")
    else:
        print(f"🤔 做市策略需要優化")
    
    # 分析交易
    if trades:
        buy_trades = [t for t in trades if t[0] == 'BUY']
        sell_trades = [t for t in trades if t[0] == 'SELL']
        
        print(f"\n📋 交易分析:")
        print(f"- 買入次數: {len(buy_trades)}")
        print(f"- 賣出次數: {len(sell_trades)}")
        print(f"- 平均買入價: ${np.mean([t[2] for t in buy_trades]):,.0f}" if buy_trades else "- 無買入")
        print(f"- 平均賣出價: ${np.mean([t[2] for t in sell_trades]):,.0f}" if sell_trades else "- 無賣出")
    
    return {
        'total_return': total_return,
        'benchmark_return': benchmark_return,
        'trades_count': len(trades),
        'final_cash': cash,
        'final_position': btc_position
    }


def main():
    """
    主程序
    """
    print("\n" + "🎯"*30)
    print("BTC做市策略分析 (基於真實2025年8月數據)")
    print("🎯"*30)
    
    # 分析數據
    df = analyze_btc_data()
    
    # 模擬做市策略
    results = simulate_simple_market_making(df)
    
    print("\n" + "="*60)
    print("🏁 分析總結")
    print("="*60)
    
    print(f"\n✅ 成功分析了真實BTC數據:")
    print(f"  📊 {len(df):,}個數據點 (約{len(df)/1440:.0f}天)")
    print(f"  💰 期間BTC漲跌: {(df['close'].iloc[-1]/df['open'].iloc[0]-1)*100:+.2f}%")
    print(f"  📈 策略收益: {results['total_return']:+.2f}%")
    print(f"  🎯 執行交易: {results['trades_count']}筆")
    
    if results['total_return'] > results['benchmark_return']:
        print(f"\n🎊 恭喜！做市策略成功跑贏市場!")
        print(f"   超額收益: {results['total_return'] - results['benchmark_return']:+.2f}%")
    else:
        print(f"\n📝 策略有改進空間:")
        print(f"   - 調整交易條件")
        print(f"   - 優化倉位管理") 
        print(f"   - 考慮交易成本")
    
    print(f"\n🚀 這證明了:")
    print("  ✓ 真實數據下載成功")
    print("  ✓ 數據處理流程正常")
    print("  ✓ 策略邏輯可以執行")
    print("  ✓ 為進階HFTBacktest奠定基礎")


if __name__ == "__main__":
    main()