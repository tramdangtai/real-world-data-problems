"""Đếm đơn giao hàng nằm trong vùng chồng lấn giữa nhà hàng và cửa hàng lân cận.

Bài toán: đặt một điểm giao hàng (hub) vào trong nhà hàng thì hub sẽ giao cùng khu
vực với các cửa hàng đang chạy gần đó, và lấy bớt đơn của họ (cannibalization, "cani").
Module này trả lời: với mỗi nhà hàng, những cửa hàng nào bị chạm vùng, và bao nhiêu
phần đơn của cửa hàng đó nằm trong vùng hub với tới được.

Chạy:  python overlap.py            (đọc ../data, ghi ../output)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0088  # bán kính trung bình IUGG
PAIR_BUFFER_KM = 0.1  # hai vòng cách nhau dưới 100 m vẫn tính là chạm nhau
RADIUS_QUANTILE = 0.90  # bán kính cửa hàng = P90 quãng đường giao của chính nó
LOSS_RATE = 0.5  # giả định: khách ở vùng chung có 2 lựa chọn ngang nhau, mất một nửa
ORDER_STATUS_KEPT = "done"
ORDER_TYPE_KEPT = "DELI"  # PICKUP và TABLE không có quãng đường giao

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"


def use_utf8_console() -> None:
    """Console Windows mặc định cp1252, in tiếng Việt sẽ lỗi UnicodeEncodeError."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def haversine_km(lat1, lon1, lat2, lon2) -> np.ndarray:
    """Khoảng cách chim bay (km) giữa hai điểm, nhận số hoặc mảng.

    >>> round(float(haversine_km(10.0, 106.0, 11.0, 106.0)), 2)
    111.2
    """
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def clean_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """Giữ đơn dùng được: bỏ dòng trùng y hệt, chỉ đơn hoàn tất và giao tận nơi."""
    kept = orders.drop_duplicates()
    kept = kept[(kept["status"] == ORDER_STATUS_KEPT) & (kept["type"] == ORDER_TYPE_KEPT)]
    return kept.reset_index(drop=True)


def store_radius_km(orders: pd.DataFrame) -> pd.Series:
    """Bán kính phục vụ của từng cửa hàng: P90 quãng đường giao thực tế.

    Dùng `shop_distance_km` (quãng đường xe chạy hệ thống đã ghi) thay vì tự tính từ
    toạ độ, để bán kính không phụ thuộc vào toạ độ cửa hàng có thể nhập sai.
    Nội suy tuyến tính, cho cùng kết quả với Excel PERCENTILE.INC.

    >>> s = pd.DataFrame({"store_id": ["A"] * 5, "shop_distance_km": [1, 2, 3, 4, 5]})
    >>> float(store_radius_km(s)["A"])
    4.6
    """
    return (
        orders.groupby("store_id")["shop_distance_km"]
        .quantile(RADIUS_QUANTILE, interpolation="linear")
        .rename("store_radius_km")
    )


def circle_relation(distance, r1, r2) -> np.ndarray:
    """Hai vòng tròn nằm với nhau ra sao: SEPARATE, CONTAINED hay LENS.

    >>> circle_relation(np.array([5.0, 0.5, 2.0]), 1.0, np.array([1.0, 3.0, 1.5])).tolist()
    ['SEPARATE', 'CONTAINED', 'LENS']
    """
    distance, r1, r2 = np.broadcast_arrays(distance, r1, r2)
    return np.select(
        [distance >= r1 + r2, distance <= np.abs(r1 - r2)],
        ["SEPARATE", "CONTAINED"],
        default="LENS",
    )


def cani_rate(orders_in_overlap, store_total_orders):
    """Nguồn chân lý DUY NHẤT của công thức % cani. Mọi cột % đều gọi hàm này.

    % cani = đơn trong vùng chung / tổng đơn của cửa hàng × hệ số mất đơn.
    """
    return orders_in_overlap / store_total_orders * LOSS_RATE


def candidate_pairs(
    restaurants: pd.DataFrame, stores: pd.DataFrame, radius: pd.Series
) -> pd.DataFrame:
    """Mọi cặp (nhà hàng, cửa hàng) có vòng chạm nhau.

    Luật chọn cặp chỉ có một: khoảng cách hai tâm nhỏ hơn tổng hai bán kính cộng
    100 m. KHÔNG loại cửa hàng nằm trong vòng nhà hàng: đó là nhóm bị ảnh hưởng nặng
    nhất, không có lý do nghiệp vụ nào để bỏ.
    """
    stores = stores.join(radius, on="store_id").dropna(subset=["store_radius_km"])
    pairs = restaurants.merge(stores, how="cross", suffixes=("_res", "_store"))
    pairs["distance_km"] = haversine_km(
        pairs["lat_res"], pairs["lon_res"], pairs["lat_store"], pairs["lon_store"]
    )
    pairs["relation"] = circle_relation(
        pairs["distance_km"].to_numpy(),
        pairs["restaurant_radius_km"].to_numpy(),
        pairs["store_radius_km"].to_numpy(),
    )
    touching = pairs["distance_km"] < (
        pairs["restaurant_radius_km"] + pairs["store_radius_km"] + PAIR_BUFFER_KM
    )
    return pairs[touching].reset_index(drop=True)


def count_orders_in_overlap(pairs: pd.DataFrame, orders: pd.DataFrame) -> pd.Series:
    """Với mỗi cặp: số đơn CỦA cửa hàng đó có điểm giao nằm trong CẢ hai vòng.

    Nối đơn với cặp theo store_id, rồi tính khoảng cách bằng numpy trên cả mảng một
    lần, không lặp từng đơn. Excel không làm nổi bước này vì số tổ hợp đơn × cặp
    lên tới hàng triệu.
    """
    grid = pairs[
        ["restaurant_id", "store_id", "lat_res", "lon_res", "lat_store", "lon_store",
         "restaurant_radius_km", "store_radius_km"]
    ].merge(orders[["store_id", "delivery_lat", "delivery_lon"]], on="store_id")

    in_restaurant = haversine_km(
        grid["delivery_lat"], grid["delivery_lon"], grid["lat_res"], grid["lon_res"]
    ) <= grid["restaurant_radius_km"]
    in_store = haversine_km(
        grid["delivery_lat"], grid["delivery_lon"], grid["lat_store"], grid["lon_store"]
    ) <= grid["store_radius_km"]

    counted = grid.assign(in_both=(in_restaurant & in_store).astype(int))
    return counted.groupby(["restaurant_id", "store_id"])["in_both"].sum()


def build_report(
    orders_raw: pd.DataFrame,
    restaurants: pd.DataFrame,
    stores: pd.DataFrame,
    region_radius: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Dựng ba bảng đầu ra từ bốn bảng nguồn."""
    orders = clean_orders(orders_raw)
    radius = store_radius_km(orders)
    totals = orders.groupby("store_id").size().rename("store_total_orders")

    restaurants = restaurants.merge(region_radius, on="region_key", how="left", validate="m:1")
    if restaurants["restaurant_radius_km"].isna().any():
        missing = restaurants.loc[restaurants["restaurant_radius_km"].isna(), "region_key"]
        raise ValueError(f"region_key không có trong bảng bán kính: {sorted(missing.unique())}")

    pairs = candidate_pairs(restaurants, stores, radius)
    pairs = pairs.join(count_orders_in_overlap(pairs, orders), on=["restaurant_id", "store_id"])
    pairs["in_both"] = pairs["in_both"].fillna(0).astype(int)
    pairs = pairs.join(totals, on="store_id")
    pairs["pct_cani_store"] = cani_rate(pairs["in_both"], pairs["store_total_orders"])

    report_pairs = pairs[
        ["restaurant_id", "store_id", "distance_km", "restaurant_radius_km",
         "store_radius_km", "relation", "in_both", "store_total_orders", "pct_cani_store"]
    ].sort_values(["restaurant_id", "pct_cani_store"], ascending=[True, False])

    # % gộp = TỔNG tử / TỔNG mẫu, không phải trung bình các %: trung bình sẽ cho cửa
    # hàng 50 đơn nặng ngang cửa hàng 5.000 đơn.
    agg = report_pairs.groupby("restaurant_id")[["in_both", "store_total_orders"]].sum()
    agg["pct_cani_combined"] = cani_rate(agg["in_both"], agg["store_total_orders"])
    agg["n_stores"] = report_pairs.groupby("restaurant_id").size()

    non_cani = restaurants.loc[
        ~restaurants["restaurant_id"].isin(report_pairs["restaurant_id"]), ["restaurant_id"]
    ]
    return {
        "pairs": report_pairs.reset_index(drop=True),
        "restaurant": agg.reset_index(),
        "non_cani": non_cani.reset_index(drop=True),
    }


def load_sources(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Đọc bốn file nguồn. Khoá đọc dạng chữ để mã có số 0 đầu không bị mất."""
    ids = {"restaurant_id": str, "store_id": str, "region_key": str}
    return {
        "orders_raw": pd.read_csv(data_dir / "orders.csv", dtype=ids),
        "restaurants": pd.read_csv(data_dir / "restaurants.csv", dtype=ids),
        "stores": pd.read_csv(data_dir / "stores.csv", dtype=ids),
        "region_radius": pd.read_csv(data_dir / "region_radius.csv", dtype=ids),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DATA_DIR)
    parser.add_argument("--out", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args(argv)
    use_utf8_console()

    report = build_report(**load_sources(args.data))
    args.out.mkdir(parents=True, exist_ok=True)
    for name, table in report.items():
        table.to_csv(args.out / f"report_{name}.csv", index=False)

    pairs, agg = report["pairs"], report["restaurant"]
    print(
        f"{len(pairs)} cặp · {agg.shape[0]} nhà hàng có chồng lấn · "
        f"{len(report['non_cani'])} nhà hàng không chồng lấn · "
        f"% cani gộp trung vị {agg['pct_cani_combined'].median():.2%}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
