# 數據目錄說明

## 目錄結構

- `raw/`: 原始數據文件（CSV, JSON, 壓縮文件等）
- `processed/`: 處理後的數據（NPZ, Parquet, HDF5等）
- `cache/`: 臨時緩存文件
- `results/`: 回測結果和報告

## 數據來源

1. **Binance**: https://data.binance.vision/
2. **MEXC**: 需要API或爬蟲
3. **Hyperliquid**: API訪問

## 文件命名規範

- K線數據: `{SYMBOL}-{INTERVAL}-{YEAR}-{MONTH}.csv`
- 處理後數據: `{SYMBOL}_{YYYYMMDD}.npz`
- 回測結果: `backtest_{YYYYMMDD}_{HHMMSS}.json`

## 注意事項

- 定期清理 cache/ 目錄
- 重要數據請備份
- 大文件考慮使用壓縮格式
