"""Đối chiếu hai báo cáo từng ô: bản cũ và bản mới có khớp không, lệch ở đâu.

Nối theo KHOÁ, không theo thứ tự dòng: hai cách dựng có thể xếp dòng khác nhau.
Ba câu trả lời: cặp nào chỉ có ở một bên, và trên các cặp chung thì cột nào lệch.

Chạy:  python reconcile.py                                  (mặc định: bản cũ vs bản mới)
       python reconcile.py <file_cu.csv> <file_moi.csv>
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from overlap import DATA_DIR, OUTPUT_DIR, use_utf8_console

KEY = ["restaurant_id", "store_id"]
NUMERIC_TOLERANCE = 1e-6  # bản cũ lưu số làm tròn 6 chữ số


@dataclass
class Reconciliation:
    common: int
    only_old: pd.DataFrame
    only_new: pd.DataFrame
    mismatches: dict[str, int] = field(default_factory=dict)

    @property
    def common_match(self) -> bool:
        return not any(self.mismatches.values())


def reconcile(old: pd.DataFrame, new: pd.DataFrame, key: list[str] = KEY) -> Reconciliation:
    """So hai bảng cùng cấu trúc theo khoá. Khoá trùng là lỗi, không đoán."""
    for name, table in (("cũ", old), ("mới", new)):
        if table.duplicated(key).any():
            raise ValueError(f"Bản {name} có khoá trùng, không đối chiếu được")

    merged = old.merge(new, on=key, how="outer", suffixes=("_old", "_new"), indicator=True)
    compare_cols = [c for c in old.columns if c not in key and c in new.columns]
    common = merged[merged["_merge"] == "both"]

    mismatches = {}
    for col in compare_cols:
        a, b = common[f"{col}_old"], common[f"{col}_new"]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            differs = ~np.isclose(a, b, atol=NUMERIC_TOLERANCE, rtol=0, equal_nan=True)
        else:
            differs = a.astype(str) != b.astype(str)
        mismatches[col] = int(differs.sum())

    return Reconciliation(
        common=len(common),
        only_old=old.merge(merged.loc[merged["_merge"] == "left_only", key], on=key),
        only_new=new.merge(merged.loc[merged["_merge"] == "right_only", key], on=key),
        mismatches=mismatches,
    )


def main(argv: list[str]) -> int:
    use_utf8_console()
    old_path = Path(argv[0]) if argv else DATA_DIR / "old_report_pairs.csv"
    new_path = Path(argv[1]) if len(argv) > 1 else OUTPUT_DIR / "report_pairs.csv"
    ids = {k: str for k in KEY}
    old, new = pd.read_csv(old_path, dtype=ids), pd.read_csv(new_path, dtype=ids)

    result = reconcile(old, new)
    print(f"Bản cũ {len(old)} cặp · bản mới {len(new)} cặp · chung {result.common} cặp")
    print("Cặp chung: " + ("KHỚP mọi cột" if result.common_match else "LỆCH"))
    for col, n in result.mismatches.items():
        if n:
            print(f"  {col}: {n} ô lệch")
    print(f"Chỉ có ở bản cũ: {len(result.only_old)} cặp")
    print(f"Chỉ có ở bản mới: {len(result.only_new)} cặp")

    if not result.only_new.empty:
        extra = result.only_new
        inside = (extra["distance_km"] <= extra["restaurant_radius_km"]).sum()
        print(f"  Trong đó {inside}/{len(extra)} cặp có tâm cửa hàng nằm TRONG vòng nhà hàng:")
        cols = ["restaurant_id", "store_id", "distance_km", "restaurant_radius_km", "pct_cani_store"]
        print(extra[cols].round(3).to_string(index=False))
    return 0 if result.common_match else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
