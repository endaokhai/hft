#!/usr/bin/env python3
"""
市場做市算法詳解 - 完整中文註釋版本
這是一個高頻交易(HFT)的做市商策略實現
"""

import numpy as np
from numba import njit
from hftbacktest import BacktestAsset, HashMapMarketDepthBacktest, BUY, SELL, GTX, LIMIT


@njit  # 使用 Numba 的 JIT 編譯器加速執行，這對高頻交易非常重要
def market_making_algo(hbt):
    """
    市場做市算法的核心實現
    
    做市商策略的基本原理：
    1. 同時在買賣兩側掛單，賺取買賣價差（spread）
    2. 通過快速調整報價來管理庫存風險
    3. 使用預測模型和風險調整來優化報價
    
    參數:
        hbt: 回測引擎對象，用於訪問市場數據和提交訂單
    """
    
    # ==================== 初始化設置 ====================
    asset_no = 0  # 資產編號（如果交易多個資產，這裡可以選擇）
    
    # 從市場深度數據中獲取交易規則
    tick_size = hbt.depth(asset_no).tick_size  # 最小價格變動單位（例如：0.01美元）
    lot_size = hbt.depth(asset_no).lot_size    # 最小交易數量單位（例如：1股）

    # ==================== 主交易循環 ====================
    # elapse(10_000_000) 表示每10毫秒（10,000,000納秒）執行一次
    # 返回0表示成功，繼續循環；非0表示結束
    while hbt.elapse(10_000_000) == 0:
        
        # 清理所有已經無效的訂單（已成交、已取消、已過期等）
        hbt.clear_inactive_orders(asset_no)

        # ==================== 策略參數設置 ====================
        """
        這些參數決定了策略的行為特徵：
        - a: 預測信號的權重，越大表示越相信預測
        - b: 風險懲罰的權重，越大表示越厭惡風險
        - c: 基礎成本係數，包括手續費、滑點等
        - hs: 半價差（half spread）的倍數，決定報價的寬度
        """
        a = 1  # 預測權重係數
        b = 1  # 風險調整係數
        c = 1  # 成本係數
        hs = 1 # 半價差倍數

        # ==================== 市場信號計算 ====================
        
        # Alpha（預測信號）：預測未來短期價格走勢
        # 實際應用中，這裡可以是：
        # - 技術指標（如動量、均值回歸）
        # - 訂單流不平衡
        # - 跨市場套利信號
        # - 機器學習模型的預測
        forecast = 0  # 這裡簡化為0，實際應該是複雜的預測模型
        
        # 波動率（Volatility）：衡量市場的不確定性
        # 可以使用：
        # - 歷史波動率（如過去X分鐘的高低價差）
        # - 隱含波動率
        # - GARCH模型等
        volatility = 0  # 這裡簡化為0，實際應該動態計算
        
        # ==================== 風險管理計算 ====================
        
        # 獲取當前持倉量（正數為多頭，負數為空頭）
        position = hbt.position(asset_no)
        
        # 計算庫存風險（inventory risk）
        # 持倉越大，風險越大，需要調整報價來減少持倉
        risk = (c + volatility) * position
        
        # 計算報價的半價差
        # 波動率越大，價差應該越寬，以補償風險
        half_spread = (c + volatility) * hs

        # ==================== 倉位限制設置 ====================
        
        max_notional_position = 1000  # 最大名義倉位（美元）
        notional_qty = 100            # 每個訂單的名義金額（美元）

        # ==================== 獲取市場數據 ====================
        
        # 獲取當前市場深度（訂單簿）
        depth = hbt.depth(asset_no)
        
        # 計算當前市場中間價
        # 中間價 = (最佳買價 + 最佳賣價) / 2
        mid_price = (depth.best_bid + depth.best_ask) / 2.0

        # ==================== 核心定價模型 ====================
        """
        這是做市商策略的核心：如何定價
        
        1. 公允價值定價（Fair Value Pricing）:
           = 市場中間價 + 預測調整
           或者
           = 相關資產價格 + 基差調整 + 預測調整
        
        2. 風險偏斜（Risk Skewing）:
           = -b * risk
           當持有多頭時，降低價格以鼓勵賣出
           當持有空頭時，提高價格以鼓勵買入
        """
        
        # 計算預訂價格（reservation price）
        # 這是做市商認為的"真實"價格
        reservation_price = mid_price + a * forecast - b * risk
        
        # 基於預訂價格計算買賣報價
        new_bid = reservation_price - half_spread  # 買價 = 預訂價 - 半價差
        new_ask = reservation_price + half_spread  # 賣價 = 預訂價 + 半價差

        # ==================== 價格轉換為tick ====================
        
        # 將價格轉換為tick數（交易所使用tick作為價格單位）
        new_bid_tick = min(
            np.round(new_bid / tick_size),  # 四捨五入到最近的tick
            depth.best_bid_tick              # 但不能超過當前最佳買價
        )
        new_ask_tick = max(
            np.round(new_ask / tick_size),  # 四捨五入到最近的tick
            depth.best_ask_tick              # 但不能低於當前最佳賣價
        )

        # ==================== 計算訂單數量 ====================
        
        # 根據名義金額計算實際下單數量
        # 確保數量是lot_size的整數倍
        order_qty = np.round(notional_qty / mid_price / lot_size) * lot_size

        # ==================== 處理延遲 ====================
        
        # 模擬1毫秒的處理時間（計算延遲）
        if not hbt.elapse(1_000_000) != 0:
            return False  # 如果時間流逝失敗，退出

        # ==================== 訂單管理邏輯 ====================
        
        last_order_id = -1  # 記錄最後一個訂單ID
        update_bid = True   # 是否需要更新買單
        update_ask = True   # 是否需要更新賣單
        
        # 檢查倉位限制
        # 如果當前倉位超過限制，停止在該方向增加倉位
        buy_limit_exceeded = position * mid_price > max_notional_position   # 多頭超限
        sell_limit_exceeded = position * mid_price < -max_notional_position  # 空頭超限
        
        # ==================== 處理現有訂單 ====================
        
        # 獲取所有活躍訂單
        orders = hbt.orders(asset_no)
        order_values = orders.values()
        
        # 遍歷所有現有訂單
        while order_values.has_next():
            order = order_values.get()
            
            # 處理買單
            if order.side == BUY:
                # 如果現有買單價格正確且未超限，保留它
                if order.price_tick == new_bid_tick or buy_limit_exceeded:
                    update_bid = False  # 不需要更新
                # 否則，如果訂單可取消，就取消它
                if order.cancellable and (update_bid or buy_limit_exceeded):
                    hbt.cancel(asset_no, order.order_id, False)
                    last_order_id = order.order_id
                    
            # 處理賣單（邏輯類似）
            elif order.side == SELL:
                if order.price_tick == new_ask_tick or sell_limit_exceeded:
                    update_ask = False
                if order.cancellable and (update_ask or sell_limit_exceeded):
                    hbt.cancel(asset_no, order.order_id, False)
                    last_order_id = order.order_id

        # ==================== 提交新訂單 ====================
        """
        網格交易策略擴展：
        這裡可以結合網格交易策略，在多個價格層級掛單
        這樣可以：
        1. 獲得更好的價差
        2. 在訂單簿中獲得更好的排隊位置
        3. 但需要更複雜的訂單管理邏輯
        """
        
        # 提交新的買單
        if update_bid:  # 如果需要更新買單
            # 使用價格tick作為訂單ID（簡化的ID生成策略）
            order_id = new_bid_tick
            hbt.submit_buy_order(
                asset_no,                    # 資產編號
                order_id,                    # 訂單ID
                new_bid_tick * tick_size,   # 訂單價格
                order_qty,                   # 訂單數量
                GTX,                         # 訂單類型（GTX = Post-Only，只做Maker）
                LIMIT,                       # 限價單
                False                        # 不要等待響應
            )
            last_order_id = order_id
            
        # 提交新的賣單（邏輯類似）
        if update_ask:
            order_id = new_ask_tick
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

        # ==================== 等待訂單響應 ====================
        """
        重要：所有訂單請求被視為同時發出
        這裡等待至少一個訂單的響應，確認訂單已被交易所接收
        """
        if last_order_id >= 0:
            timeout = 5_000_000_000  # 5秒超時（5,000,000,000納秒）
            # 等待訂單響應，如果超時則退出
            if not hbt.wait_order_response(asset_no, last_order_id, timeout):
                return False

    return True  # 策略執行成功


"""
================== 策略總結 ==================

這個做市商策略的核心思想：

1. **雙邊報價**：同時提供買賣報價，賺取價差

2. **庫存管理**：通過調整價格來控制持倉
   - 持有多頭時，降低報價鼓勵賣出
   - 持有空頭時，提高報價鼓勵買入

3. **風險控制**：
   - 倉位限制（max_notional_position）
   - 動態調整價差（基於波動率）
   - 取消過時訂單

4. **優化執行**：
   - 使用GTX訂單類型（只做Maker，獲得返傭）
   - 快速響應市場變化（10毫秒更新）
   - JIT編譯優化性能

5. **可改進方向**：
   - 實現真實的預測模型（forecast）
   - 動態計算波動率
   - 多層級掛單（網格策略）
   - 更複雜的風險管理
   - 加入止損邏輯
   - 優化參數（a, b, c, hs）通過歷史數據
"""