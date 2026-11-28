"""Tải dữ liệu vàng và lưu cache CSV.

Chạy:  .venv/bin/python -m scripts.download_data
Mặc định chỉ tải XAUUSD (GC=F). Bạc SI=F chỉ còn cần cho QM-05 đã bị
loại (src/eliminated/) — muốn tải bạc thì chạy với tham số `silver`:
  .venv/bin/python -m scripts.download_data silver
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import data_loader


def main():
    keys = ["XAUUSD"]
    if len(sys.argv) > 1 and sys.argv[1] == "silver":
        keys.append("XAGUSD")
    for key in keys:
        df = data_loader.download_and_cache(key)
        print(f"{key}: {len(df)} nến, {df.index.min().date()} -> "
              f"{df.index.max().date()}, cache: data/{key}.csv")


if __name__ == "__main__":
    main()
