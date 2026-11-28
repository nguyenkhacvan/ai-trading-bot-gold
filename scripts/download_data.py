"""Tải dữ liệu cả 6 ticker và lưu cache CSV (v3).

Chạy:  .venv/bin/python -m scripts.download_data
Mặc định tải đủ 6 mã: XAUUSD (GC=F), XAGUSD (SI=F), USOIL (CL=F),
UKOIL (BZ=F), BTCUSD (BTC-USD), ETHUSD (ETH-USD).
Muốn tải riêng 1 mã: .venv/bin/python -m scripts.download_data XAUUSD
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import data_loader

ALL_KEYS = ["XAUUSD", "XAGUSD", "USOIL", "UKOIL", "BTCUSD", "ETHUSD"]


def main():
    keys = sys.argv[1:] or ALL_KEYS
    for key in keys:
        df = data_loader.download_and_cache(key)
        print(f"{key}: {len(df)} nến, {df.index.min().date()} -> "
              f"{df.index.max().date()}, cache: data/{key}.csv")


if __name__ == "__main__":
    main()
