"""Sinh dữ liệu giả cho case, giữ đúng hình dạng bài toán thật.

Ghi vào ../data:
  orders.csv, restaurants.csv, stores.csv, region_radius.csv  bốn bảng nguồn
  old_report_pairs.csv  báo cáo "bản cũ", dựng lại đúng luật lọc cặp của Power Query
                        cũ (loại cửa hàng nằm trong vòng nhà hàng), để đối chiếu

Seed cố định nên chạy lại ra đúng từng byte.  Chạy:  python make_data.py
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from overlap import DATA_DIR, build_report, load_sources, use_utf8_console

SEED = 42
CENTER_LAT, CENTER_LON = 10.80, 106.65  # một điểm bất kỳ, không phải cửa hàng thật
KM_PER_DEG_LAT = 111.2
ROAD_FACTOR = 1.26  # đường xe chạy dài hơn chim bay

# (id, toạ độ lệch tâm km theo trục x, y, region_key)
RESTAURANTS = [
    ("R01", 0.0, 0.0, "CBD"),
    ("R02", 3.0, 1.0, "CBD"),
    ("R03", -2.5, 2.0, "SUB"),
    ("R04", 1.0, -3.0, "SUB"),
    ("R05", -4.0, -2.5, "OUTER"),
    ("R06", 25.0, 20.0, "OUTER"),  # đứng một mình: không chạm cửa hàng nào
]
REGION_RADIUS_KM = {"CBD": 1.5, "SUB": 2.5, "OUTER": 3.0}

# (id, x, y, số đơn, quãng giao trung bình km)
STORES = [
    ("S01", 0.6, 0.4, 700, 1.0),   # nằm TRONG vòng R01: nhóm bản cũ loại nhầm
    ("S02", 2.2, 1.6, 500, 1.2),
    ("S03", -1.8, 1.2, 450, 1.4),
    ("S04", 1.5, -2.0, 400, 1.6),
    ("S05", -3.2, -1.6, 350, 1.8),
    ("S06", 4.5, 3.0, 300, 1.2),
    ("S07", -0.5, 3.8, 250, 1.1),
    ("S08", 9.0, -8.0, 200, 1.0),  # xa mọi nhà hàng
]


def km_to_latlon(x_km, y_km):
    lat = CENTER_LAT + np.asarray(y_km) / KM_PER_DEG_LAT
    lon = CENTER_LON + np.asarray(x_km) / (KM_PER_DEG_LAT * np.cos(np.radians(CENTER_LAT)))
    return lat, lon


def make_orders(rng: np.random.Generator) -> pd.DataFrame:
    """Đơn giao quanh từng cửa hàng, có lẫn đơn huỷ, đơn tự lấy, và dòng trùng."""
    frames = []
    for store_id, x, y, n, mean_km in STORES:
        crow_km = rng.gamma(shape=2.0, scale=mean_km / 2.0, size=n)
        angle = rng.uniform(0, 2 * np.pi, size=n)
        lat, lon = km_to_latlon(x + crow_km * np.cos(angle), y + crow_km * np.sin(angle))
        frames.append(pd.DataFrame({
            "store_id": store_id,
            "status": rng.choice(["done", "cancel"], size=n, p=[0.94, 0.06]),
            "type": rng.choice(["DELI", "PICKUP"], size=n, p=[0.97, 0.03]),
            "delivery_lat": lat.round(6),
            "delivery_lon": lon.round(6),
            "shop_distance_km": (crow_km * ROAD_FACTOR * rng.uniform(0.95, 1.10, n)).round(3),
        }))
    orders = pd.concat(frames, ignore_index=True)
    pickup = orders["type"] == "PICKUP"
    orders.loc[pickup, "shop_distance_km"] = 0.03  # tự lấy tại quầy
    orders.insert(0, "order_id", [f"O{i:05d}" for i in range(len(orders))])
    duplicates = orders.sample(n=25, random_state=SEED)  # xuất dữ liệu bị lặp dòng
    return pd.concat([orders, duplicates], ignore_index=True)


def make_old_report(sources: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Báo cáo bản cũ: giống hệt bản mới, trừ một luật lọc sai.

    Power Query cũ có dòng
        else if [TCH Distance with Restaurant] <= [#"Res P85% distance"] then false
    tức loại mọi cửa hàng có tâm nằm trong vòng nhà hàng. Ở đây dựng lại đúng luật đó.
    """
    pairs = build_report(**sources)["pairs"]
    old = pairs[pairs["distance_km"] > pairs["restaurant_radius_km"]].copy()
    # Bản cũ lưu số đã làm tròn, như khi xuất từ Excel
    for col in ["distance_km", "store_radius_km", "pct_cani_store"]:
        old[col] = old[col].round(6)
    return old.reset_index(drop=True)


def main() -> int:
    use_utf8_console()
    rng = np.random.default_rng(SEED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    lat, lon = km_to_latlon([r[1] for r in RESTAURANTS], [r[2] for r in RESTAURANTS])
    pd.DataFrame({
        "restaurant_id": [r[0] for r in RESTAURANTS],
        "lat": lat.round(6), "lon": lon.round(6),
        "region_key": [r[3] for r in RESTAURANTS],
    }).to_csv(DATA_DIR / "restaurants.csv", index=False)

    lat, lon = km_to_latlon([s[1] for s in STORES], [s[2] for s in STORES])
    pd.DataFrame({
        "store_id": [s[0] for s in STORES], "lat": lat.round(6), "lon": lon.round(6),
    }).to_csv(DATA_DIR / "stores.csv", index=False)

    pd.DataFrame({
        "region_key": list(REGION_RADIUS_KM), "restaurant_radius_km": list(REGION_RADIUS_KM.values()),
    }).to_csv(DATA_DIR / "region_radius.csv", index=False)

    make_orders(rng).to_csv(DATA_DIR / "orders.csv", index=False)

    old = make_old_report(load_sources(DATA_DIR))
    old.to_csv(DATA_DIR / "old_report_pairs.csv", index=False)
    print(f"Đã ghi 5 file vào {DATA_DIR} · bản cũ có {len(old)} cặp")
    return 0


if __name__ == "__main__":
    sys.exit(main())
