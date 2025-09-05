# 數據存儲配置
import os
from pathlib import Path

# 基礎路徑
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"

# 數據子目錄
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
CACHE_DIR = DATA_DIR / "cache"
RESULTS_DIR = DATA_DIR / "results"

# 數據源配置
BINANCE_DATA_DIR = RAW_DATA_DIR / "binance"
MEXC_DATA_DIR = RAW_DATA_DIR / "mexc"

# 文件格式
DEFAULT_CSV_ENCODING = "utf-8"
DEFAULT_COMPRESSION = "gzip"

# 緩存設置
CACHE_SIZE_MB = 1000  # 最大緩存 1GB
CACHE_TTL_HOURS = 24  # 緩存有效期 24小時

# 自動創建目錄
for dir_path in [RAW_DATA_DIR, PROCESSED_DATA_DIR, CACHE_DIR, RESULTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

def get_data_path(symbol, interval, year, month, source="binance"):
    """獲取數據文件路徑"""
    filename = f"{symbol}-{interval}-{year}-{month:02d}.csv"
    if source == "binance":
        return BINANCE_DATA_DIR / "spot" / symbol / interval / filename
    else:
        return RAW_DATA_DIR / source / filename

def get_processed_path(symbol, date_str):
    """獲取處理後數據路徑"""
    filename = f"{symbol}_{date_str}.npz"
    return PROCESSED_DATA_DIR / "hft_format" / filename
