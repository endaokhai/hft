#!/usr/bin/env python3
"""
數據存儲位置指南
說明歷史數據應該存放在哪裡，以及如何組織
"""

import os
import sys
from pathlib import Path


def show_data_storage_structure():
    """
    展示推薦的數據存儲結構
    """
    print("\n" + "="*60)
    print("📁 推薦的數據存儲結構")
    print("="*60)
    
    structure = """
    您的項目目錄/
    ├── hft/                          # 主項目目錄
    │   ├── data/                     # 【主要數據目錄】
    │   │   ├── raw/                  # 原始數據
    │   │   │   ├── binance/          # Binance 數據
    │   │   │   │   ├── spot/         # 現貨數據
    │   │   │   │   │   ├── BTCUSDT/
    │   │   │   │   │   │   ├── 1m/   # 1分鐘K線
    │   │   │   │   │   │   │   ├── BTCUSDT-1m-2024-11.csv
    │   │   │   │   │   │   │   └── BTCUSDT-1m-2024-12.csv
    │   │   │   │   │   │   ├── 1h/   # 1小時K線
    │   │   │   │   │   │   └── 1d/   # 日K線
    │   │   │   │   │   └── ETHUSDT/
    │   │   │   │   └── futures/      # 期貨數據
    │   │   │   ├── mexc/             # MEXC 數據
    │   │   │   └── hyperliquid/      # Hyperliquid 數據
    │   │   │
    │   │   ├── processed/            # 處理後的數據
    │   │   │   ├── hft_format/       # HFTBacktest 格式
    │   │   │   │   ├── BTCUSDT_202411.npz
    │   │   │   │   └── BTCUSDT_202412.npz
    │   │   │   └── features/         # 特徵工程數據
    │   │   │
    │   │   ├── cache/                # 緩存數據
    │   │   │   └── temp/             # 臨時文件
    │   │   │
    │   │   └── results/              # 回測結果
    │   │       ├── backtest_20241201_143022.json
    │   │       └── performance_reports/
    │   │
    │   ├── strategies/               # 策略代碼
    │   ├── notebooks/                # Jupyter notebooks
    │   └── config/                   # 配置文件
    """
    
    print(structure)
    
    return structure


def check_current_storage():
    """
    檢查當前系統的存儲位置
    """
    print("\n" + "="*60)
    print("🔍 檢查當前系統的數據存儲位置")
    print("="*60)
    
    # 當前工作目錄
    cwd = os.getcwd()
    print(f"\n📍 當前工作目錄:")
    print(f"   {cwd}")
    
    # Home 目錄
    home = Path.home()
    print(f"\n🏠 用戶主目錄:")
    print(f"   {home}")
    
    # 推薦的數據目錄
    recommended_dirs = [
        # 項目內部
        os.path.join(cwd, "data"),
        os.path.join(cwd, "historical_data"),
        
        # 用戶目錄
        os.path.join(home, ".hftbacktest", "data"),
        os.path.join(home, "Documents", "trading_data"),
        
        # 系統級目錄（需要權限）
        "/var/lib/hftbacktest/data",
        "/opt/trading/data",
    ]
    
    print("\n📂 推薦的數據存儲位置:")
    for i, dir_path in enumerate(recommended_dirs, 1):
        exists = os.path.exists(dir_path)
        status = "✅ 存在" if exists else "❌ 不存在"
        
        if i <= 2:
            print(f"   {i}. {dir_path} [{status}] ⭐ 推薦")
        else:
            print(f"   {i}. {dir_path} [{status}]")
    
    # 檢查磁盤空間
    import shutil
    total, used, free = shutil.disk_usage("/")
    print(f"\n💾 磁盤空間:")
    print(f"   總空間: {total / (1024**3):.1f} GB")
    print(f"   已使用: {used / (1024**3):.1f} GB")
    print(f"   可用: {free / (1024**3):.1f} GB")
    
    # 建議
    if free / (1024**3) < 10:
        print(f"   ⚠️ 警告: 可用空間少於 10GB，建議清理磁盤")
    else:
        print(f"   ✅ 空間充足")
    
    return cwd


def create_data_directories():
    """
    創建標準的數據目錄結構
    """
    print("\n" + "="*60)
    print("🛠️ 創建數據目錄結構")
    print("="*60)
    
    base_dir = os.path.join(os.getcwd(), "data")
    
    # 定義目錄結構
    directories = [
        "data/raw/binance/spot/BTCUSDT/1m",
        "data/raw/binance/spot/BTCUSDT/1h",
        "data/raw/binance/spot/BTCUSDT/1d",
        "data/raw/binance/spot/ETHUSDT/1m",
        "data/raw/binance/futures",
        "data/raw/mexc",
        "data/raw/hyperliquid",
        "data/processed/hft_format",
        "data/processed/features",
        "data/cache/temp",
        "data/results/performance_reports",
    ]
    
    created = []
    for dir_path in directories:
        full_path = dir_path
        if not os.path.exists(full_path):
            os.makedirs(full_path, exist_ok=True)
            created.append(full_path)
            print(f"   ✅ 創建: {dir_path}")
        else:
            print(f"   ⏭️ 已存在: {dir_path}")
    
    # 創建 README 文件
    readme_content = """# 數據目錄說明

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
"""
    
    readme_path = os.path.join("data", "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(readme_content)
    print(f"\n   📝 創建 README: {readme_path}")
    
    print(f"\n✅ 數據目錄結構創建完成！")
    print(f"   共創建 {len(created)} 個新目錄")
    
    return base_dir


def show_data_formats():
    """
    展示不同的數據存儲格式及其優缺點
    """
    print("\n" + "="*60)
    print("📊 數據存儲格式比較")
    print("="*60)
    
    formats = {
        "CSV": {
            "優點": ["人類可讀", "通用性強", "易於編輯"],
            "缺點": ["文件較大", "讀寫較慢", "無壓縮"],
            "適用": "小量數據、初步分析",
            "例子": "BTCUSDT-1m-2024-11.csv"
        },
        "NPZ (NumPy)": {
            "優點": ["壓縮存儲", "讀寫快速", "保持數據類型"],
            "缺點": ["只能Python使用", "不可直接查看"],
            "適用": "處理後的數組數據",
            "例子": "BTCUSDT_202411.npz"
        },
        "Parquet": {
            "優點": ["列式存儲", "壓縮率高", "查詢效率高"],
            "缺點": ["需要特定庫", "修改不便"],
            "適用": "大數據集、時間序列",
            "例子": "market_data.parquet"
        },
        "HDF5": {
            "優點": ["層級結構", "支持大數據", "高效壓縮"],
            "缺點": ["複雜度高", "並發寫入問題"],
            "適用": "複雜數據結構、科學計算",
            "例子": "backtest_data.h5"
        },
        "SQLite": {
            "優點": ["SQL查詢", "事務支持", "單文件"],
            "缺點": ["寫入較慢", "大數據性能差"],
            "適用": "結構化數據、元數據",
            "例子": "trading.db"
        }
    }
    
    for fmt, info in formats.items():
        print(f"\n📁 {fmt}:")
        print(f"   ✅ 優點: {', '.join(info['優點'])}")
        print(f"   ❌ 缺點: {', '.join(info['缺點'])}")
        print(f"   🎯 適用: {info['適用']}")
        print(f"   📄 例子: {info['例子']}")
    
    print("\n" + "-"*40)
    print("💡 建議:")
    print("- 原始數據: 使用 CSV (便於檢查)")
    print("- 處理後數據: 使用 NPZ 或 Parquet")
    print("- 回測結果: 使用 JSON (易於分析)")
    print("- 大數據集: 使用 Parquet 或 HDF5")
    
    return formats


def estimate_storage_needs():
    """
    估算不同規模的存儲需求
    """
    print("\n" + "="*60)
    print("💾 存儲空間需求估算")
    print("="*60)
    
    # 基礎參數
    symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
    
    print("\n假設條件:")
    print(f"- 交易對數量: {len(symbols)}")
    print(f"- 數據格式: CSV (原始) + NPZ (處理後)")
    
    # 計算表格
    print("\n📊 存儲需求表:")
    print("-"*50)
    print(f"{'時間範圍':<15} {'1分鐘K線':<15} {'Tick數據':<15}")
    print("-"*50)
    
    periods = [
        ("1天", 1, 1440),
        ("1週", 7, 10080),
        ("1個月", 30, 43200),
        ("3個月", 90, 129600),
        ("6個月", 180, 259200),
        ("1年", 365, 525600),
    ]
    
    for period_name, days, minutes in periods:
        # 1分鐘K線
        kline_mb = minutes * 100 / 1024 / 1024 * len(symbols)
        # Tick數據（假設是1分鐘的60倍）
        tick_mb = kline_mb * 60
        
        print(f"{period_name:<15} {kline_mb:>10.1f} MB  {tick_mb:>10.1f} MB")
    
    print("-"*50)
    
    print("\n💡 存儲建議:")
    print("1. 開發階段: 準備 1-5 GB 空間")
    print("2. 測試階段: 準備 10-50 GB 空間")
    print("3. 生產環境: 準備 100+ GB 空間")
    print("4. 使用 SSD 提升讀寫性能")
    print("5. 定期壓縮和歸檔舊數據")
    
    return True


def setup_data_config():
    """
    創建數據配置文件
    """
    print("\n" + "="*60)
    print("⚙️ 創建數據配置文件")
    print("="*60)
    
    config = """# 數據存儲配置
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
    \"\"\"獲取數據文件路徑\"\"\"
    filename = f"{symbol}-{interval}-{year}-{month:02d}.csv"
    if source == "binance":
        return BINANCE_DATA_DIR / "spot" / symbol / interval / filename
    else:
        return RAW_DATA_DIR / source / filename

def get_processed_path(symbol, date_str):
    \"\"\"獲取處理後數據路徑\"\"\"
    filename = f"{symbol}_{date_str}.npz"
    return PROCESSED_DATA_DIR / "hft_format" / filename
"""
    
    # 創建配置目錄
    config_dir = "config"
    os.makedirs(config_dir, exist_ok=True)
    
    # 寫入配置文件
    config_path = os.path.join(config_dir, "data_config.py")
    with open(config_path, "w", encoding="utf-8") as f:
        f.write(config)
    
    print(f"✅ 創建配置文件: {config_path}")
    
    # 創建 .gitignore
    gitignore = """# 數據文件
data/raw/**/*.csv
data/raw/**/*.zip
data/processed/**/*.npz
data/cache/
*.pyc
__pycache__/

# 但保留目錄結構
!data/raw/**/
!data/processed/**/
!data/**/README.md

# 大文件
*.h5
*.parquet
*.db

# 臨時文件
*.tmp
*.log
"""
    
    gitignore_path = ".gitignore"
    with open(gitignore_path, "a", encoding="utf-8") as f:
        f.write(gitignore)
    
    print(f"✅ 更新 .gitignore")
    
    return config_path


def main():
    """
    主程序
    """
    print("\n" + "🗄️"*20)
    print("數據存儲位置完整指南")
    print("🗄️"*20)
    
    # 1. 展示推薦結構
    show_data_storage_structure()
    
    # 2. 檢查當前系統
    check_current_storage()
    
    # 3. 創建目錄結構
    create_data_directories()
    
    # 4. 展示數據格式
    show_data_formats()
    
    # 5. 估算存儲需求
    estimate_storage_needs()
    
    # 6. 創建配置文件
    setup_data_config()
    
    print("\n" + "="*60)
    print("✅ 完成數據存儲設置！")
    print("="*60)
    print("\n下一步:")
    print("1. 開始下載數據到 data/raw/ 目錄")
    print("2. 處理數據並保存到 data/processed/")
    print("3. 運行回測並保存結果到 data/results/")
    print("4. 定期清理 data/cache/ 目錄")


if __name__ == "__main__":
    main()