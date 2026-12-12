"""Phép kiểm biết trước đáp án, và phép kiểm phải KÊU khi cài lỗi vào.

Một phép kiểm không thể trượt thì không phải phép kiểm: nó báo sạch cho kết quả sai.
Nên ngoài các ca đúng, file này cài sẵn lỗi vào báo cáo và đòi reconcile bắt được.

Chạy:  python test_overlap.py      (không cần pytest)
"""

from __future__ import annotations

import doctest
import sys

import numpy as np
import pandas as pd

import overlap
from overlap import build_report, cani_rate, count_orders_in_overlap, haversine_km
from reconcile import reconcile


def _offset(lat, lon, dx_km, dy_km):
    """Dời một điểm dx km về phía đông, dy km về phía bắc."""
    return lat + dy_km / 111.2, lon + dx_km / (111.2 * np.cos(np.radians(lat)))


def test_one_degree_latitude():
    assert abs(float(haversine_km(0, 0, 1, 0)) - 111.19) < 0.01


def test_combined_rate_is_ratio_of_sums_not_mean():
    # cửa hàng nhỏ 10/10 đơn và cửa hàng lớn 0/990 đơn
    assert cani_rate(10 + 0, 10 + 990) == 0.005
    assert np.mean([cani_rate(10, 10), cani_rate(0, 990)]) == 0.25  # sai nếu lấy trung bình


def test_count_known_answer():
    """Tay đếm được: 3 đơn của S, 2 đơn nằm trong cả hai vòng."""
    lat0, lon0 = 10.0, 106.0
    lat_s, lon_s = _offset(lat0, lon0, 1.0, 0.0)
    pts = [_offset(lat0, lon0, dx, 0.0) for dx in (0.5, 0.9, 2.5)]
    pairs = pd.DataFrame({
        "restaurant_id": ["R"], "store_id": ["S"],
        "lat_res": [lat0], "lon_res": [lon0], "lat_store": [lat_s], "lon_store": [lon_s],
        "restaurant_radius_km": [1.0], "store_radius_km": [1.0],
    })
    orders = pd.DataFrame({
        "store_id": ["S"] * 3,
        "delivery_lat": [p[0] for p in pts], "delivery_lon": [p[1] for p in pts],
    })
    assert int(count_orders_in_overlap(pairs, orders)[("R", "S")]) == 2


def test_store_inside_restaurant_circle_is_kept():
    """Luật bản cũ loại cặp này. Bản mới phải giữ."""
    lat0, lon0 = 10.0, 106.0
    lat_s, lon_s = _offset(lat0, lon0, 0.3, 0.0)
    n = 20
    orders = pd.DataFrame({
        "order_id": [f"o{i}" for i in range(n)], "store_id": "S", "status": "done",
        "type": "DELI", "delivery_lat": lat_s, "delivery_lon": lon_s,
        "shop_distance_km": np.linspace(0.2, 1.0, n),
    })
    report = build_report(
        orders,
        pd.DataFrame({"restaurant_id": ["R"], "lat": [lat0], "lon": [lon0], "region_key": ["K"]}),
        pd.DataFrame({"store_id": ["S"], "lat": [lat_s], "lon": [lon_s]}),
        pd.DataFrame({"region_key": ["K"], "restaurant_radius_km": [2.0]}),
    )
    assert len(report["pairs"]) == 1 and report["non_cani"].empty


def test_reconcile_catches_planted_errors():
    """Cài 3 lỗi vào bản mới: đổi 1 ô, xoá 1 cặp, thêm 1 cặp. Phải bắt đủ cả 3."""
    base = pd.DataFrame({
        "restaurant_id": ["R1", "R1", "R2"], "store_id": ["S1", "S2", "S1"],
        "in_both": [5, 3, 0], "pct_cani_store": [0.10, 0.05, 0.0],
    })
    assert reconcile(base, base.copy()).common_match  # bản sạch: không báo nhầm

    planted = base.copy()
    planted.loc[0, "in_both"] = 6
    planted = pd.concat([planted.iloc[:2], pd.DataFrame({
        "restaurant_id": ["R3"], "store_id": ["S9"], "in_both": [1], "pct_cani_store": [0.01],
    })], ignore_index=True)
    result = reconcile(base, planted)
    assert result.mismatches["in_both"] == 1
    assert len(result.only_old) == 1 and len(result.only_new) == 1


def test_reconcile_refuses_duplicate_keys():
    dup = pd.DataFrame({"restaurant_id": ["R1", "R1"], "store_id": ["S1", "S1"], "v": [1, 2]})
    try:
        reconcile(dup, dup)
    except ValueError:
        return
    raise AssertionError("khoá trùng phải bị từ chối")


def main() -> int:
    overlap.use_utf8_console()
    tests = [obj for name, obj in globals().items() if name.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"  đạt   {test.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"  TRƯỢT {test.__name__}: {exc}")
    doc = doctest.testmod(overlap)
    failed += doc.failed
    print(f"{len(tests) - failed + doc.attempted - doc.failed}/{len(tests) + doc.attempted} đạt "
          f"({len(tests)} test, {doc.attempted} doctest)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
