---
date: 2026-10-09
kind:
  - content
---
# 📊 Đếm đơn trong vùng chồng lấn, rồi đối chiếu từng ô với bản cũ (Python)

## 📌 Overview

Case này rút từ một dự án thật: một chuỗi nhà hàng muốn đặt **điểm giao hàng (hub)** của chuỗi cà phê cùng tập đoàn vào thẳng trong nhà hàng. Hub mới giao cùng khu vực với các quán cà phê đang chạy gần đó, nên lấy bớt đơn của chính các quán này. Phần đơn bị lấy gọi là **cannibalization**, viết tắt **cani**.

Báo cáo phải trả lời: *đặt hub ở nhà hàng này thì quán nào bị chạm vùng, và bao nhiêu phần đơn của quán đó nằm trong vùng hub với tới được.*

Bản đầu chạy bằng Power Query. Case này là bản viết lại bằng Python, và bài học chính không nằm ở code mà ở bước **đối chiếu từng ô với bản cũ trước khi tin bản mới**. Chính bước đó bắt được một luật lọc sai mà không ai thấy.

Dữ liệu trong case là dữ liệu giả, giữ đúng hình dạng của bài toán: 6 nhà hàng, 8 quán, 3.150 đơn (file có thêm 25 dòng trùng cố ý cài vào).

---

## 🧩 Problem

Mỗi điểm bán có một **vòng phục vụ**:

| Điểm | Bán kính vòng | Vì sao |
| --- | --- | --- |
| Quán cà phê | P90 quãng đường giao thực tế của chính quán đó | Mỗi quán một vùng khách khác nhau |
| Nhà hàng | Tra theo khu vực (`region_key`), ví dụ trung tâm 1,5 km | Nhà hàng chưa có đơn giao, phải lấy theo khu vực |

Một đơn của quán bị tính là "có thể bị tranh" khi điểm giao nằm trong **cả hai vòng**: vòng của quán và vòng của nhà hàng.

```
% cani của một cặp  = đơn của quán nằm trong cả hai vòng / tổng đơn của quán × 0,5
% cani gộp nhà hàng = TỔNG tử / TỔNG mẫu trên mọi quán chạm vòng × 0,5
```

Hệ số 0,5 là giả định: khách ở vùng chung có hai lựa chọn gần như ngang nhau, nên chỉ mất một nửa.

**Chuỗi Power Query cũ** gồm 2 file nguồn, 4 file CSV trung gian, 1 workbook phụ và **6 bước làm tay** theo đúng thứ tự. Riêng bước đếm đơn trong vùng chung thì Excel không làm nổi (dự án thật có 8,7 triệu tổ hợp đơn × cặp), phải nhờ script ngoài.

---

## ⚠️ Constraints

- **Kết quả phải khớp bản cũ**, trừ chỗ chứng minh được là bản cũ sai. Người đọc đã quen số của bản cũ; lệch mà không giải thích được là mất lòng tin.
- **Chỉ đọc file nguồn**, không sửa, không chép dữ liệu về.
- **Không đưa địa chỉ khách ra báo cáo.** File đơn thật có cột địa chỉ giao, chỉ dùng toạ độ.
- **Một lệnh chạy ra hết**, không còn bước tay.

---

## 🗂️ Data Model

**Grain:**

| Bảng | 1 dòng là | File |
| --- | --- | --- |
| `orders` | 1 đơn giao (có dòng trùng, đơn huỷ, đơn tự lấy lẫn vào) | `data/orders.csv` |
| `stores` | 1 quán cà phê | `data/stores.csv` |
| `restaurants` | 1 nhà hàng | `data/restaurants.csv` |
| `region_radius` | 1 khu vực và bán kính của nó | `data/region_radius.csv` |
| `report_pairs` | 1 cặp (nhà hàng, quán) có vòng chạm nhau | `output/report_pairs.csv` |

```mermaid
erDiagram
    stores ||--o{ orders : "store_id"
    region_radius ||--o{ restaurants : "region_key"
    restaurants ||--o{ report_pairs : "restaurant_id"
    stores ||--o{ report_pairs : "store_id"

    orders {
        string order_id
        string store_id FK
        string status
        string type
        float delivery_lat
        float delivery_lon
        float shop_distance_km
    }
    stores {
        string store_id PK
        float lat
        float lon
    }
    restaurants {
        string restaurant_id PK
        float lat
        float lon
        string region_key FK
    }
    region_radius {
        string region_key PK
        float restaurant_radius_km
    }
    report_pairs {
        string restaurant_id FK
        string store_id FK
        int in_both
    }
```

**Khoá join và bẫy:**

| Join | Khoá | Bẫy |
| --- | --- | --- |
| restaurants × stores | **cross join**, rồi lọc theo khoảng cách | Không có khoá chung: cặp sinh ra từ hình học, không từ dữ liệu. Lọc sai một vế là mất cả nhóm cặp mà không có lỗi nào báo |
| orders → report_pairs | `store_id` | Một đơn nằm trong vùng của **nhiều** nhà hàng. Cộng `in_both` của mọi cặp sẽ lớn hơn tổng số đơn thật; dự án thật cộng ra 3,8 triệu trên 203 nghìn đơn. Không cộng ngang giữa các nhà hàng |
| restaurants → region_radius | `region_key` | Khu vực không có trong bảng thì code **dừng và báo**, không để bán kính trống rồi âm thầm ra 0 cặp |

Bán kính quán, `distance_km`, `relation` và `pct_cani_store` là cột tính, không phải cột nguồn, nên không vẽ trong sơ đồ.

---

## 🧠 Thinking Process

**Ban đầu nghĩ:** viết lại bằng Python chỉ để bỏ 6 bước tay. Chạy ra số giống Power Query là xong.

**Bước đối chiếu:** trên cùng một file đơn, ghép hai báo cáo theo khoá `(restaurant_id, store_id)`, không theo thứ tự dòng, rồi so từng cột. Kết quả của dự án thật:

| | Python | Power Query |
| --- | ---: | ---: |
| Số cặp | 4.725 | 3.206 |
| Cặp có ở cả hai bên | 3.206, **khớp mọi cột** | |
| Cặp chỉ Python có | 1.519 | |

Khớp mọi cột trên phần chung nghĩa là cách tính giống nhau. Vậy 1.519 cặp kia phải do **luật chọn cặp** khác nhau.

**Sai ở đâu:** cả 1.519 cặp đều là quán có tâm nằm **bên trong** vòng nhà hàng. Truy ngược thì thấy một dòng trong bước `AddedCol_is_Overlap` của M Code:

```m
else if [TCH Distance with Restaurant] <= [#"Res P85% distance"] then false
```

Dòng này loại đúng nhóm quán **gần nhà hàng nhất**, tức nhóm bị ảnh hưởng nặng nhất. Không có luật nghiệp vụ nào yêu cầu loại họ. Lỗi này nằm trong chính bản Power Query viết trước đó, và chỉ lộ ra nhờ có một bản thứ hai để so.

**Breakthrough:** khi hai bản lệch nhau, đừng hỏi "bản nào đúng" ngay. Hỏi theo thứ tự: phần chung có khớp không (cách tính), rồi phần lệch có chung một đặc điểm không (luật chọn). Câu thứ hai trả lời trong một dòng.

Ở dự án thật, bỏ dòng đó làm % cani gộp trung vị đổi từ **6,43% lên 29,02%** (trước khi nhân hệ số 0,5). Trong dữ liệu giả của case: 5 cặp bị loại nhầm, trung vị % gộp từ **1,82% lên 8,24%** (đã nhân 0,5).

---

## 💡 Solution

```mermaid
flowchart LR
    A[orders.csv] --> B[clean_orders<br/>bỏ trùng, done, DELI]
    B --> C[store_radius_km<br/>P90 shop_distance]
    D[restaurants.csv] --> E[candidate_pairs<br/>d &lt; r1 + r2 + 0,1 km]
    F[stores.csv] --> E
    G[region_radius.csv] --> E
    C --> E
    E --> H[count_orders_in_overlap<br/>trong CẢ hai vòng]
    B --> H
    H --> I[report_pairs<br/>report_restaurant<br/>report_non_cani]
    I --> J[reconcile.py<br/>so với bản cũ]
```

| File | Việc |
| --- | --- |
| `solution/overlap.py` | Dựng 3 báo cáo từ 4 bảng nguồn. Công thức % cani chỉ nằm ở **một** hàm `cani_rate` |
| `solution/reconcile.py` | So hai báo cáo theo khoá: cặp chỉ có ở một bên, ô lệch trên phần chung, và đặc điểm chung của phần lệch |
| `solution/test_overlap.py` | 6 test biết trước đáp án + 4 doctest, gồm ca **cài lỗi sẵn** để chứng minh `reconcile` bắt được lỗi |
| `solution/make_data.py` | Sinh dữ liệu giả, seed cố định, chạy lại ra đúng từng byte |

Ba quyết định đáng ghi:

- **Bán kính quán lấy từ `shop_distance_km`** (quãng đường hệ thống đã ghi cho từng đơn), không tự tính từ toạ độ quán. Toạ độ cửa hàng trong master data có thể nhập sai; cách này bớt một chỗ phụ thuộc.
- **Giữ khoảng cách chim bay (haversine)**, không chuyển sang khoảng cách trắc địa chuẩn. Ở dự án thật hai cách lệch trung vị 0,12%, nhỏ hơn rất nhiều so với sai số của chính bán kính (đường xe chạy dài hơn chim bay khoảng 1,26 lần).
- **% gộp là tỷ số của tổng, không phải trung bình các %.** Trung bình sẽ cho quán 10 đơn nặng ngang quán 1.000 đơn; test `test_combined_rate_is_ratio_of_sums_not_mean` giữ luật này.

**Chạy:**

```
cd solution
python make_data.py      # chỉ cần khi muốn sinh lại data/
python test_overlap.py   # 10/10 đạt
python overlap.py        # 26 cặp · 5 nhà hàng có chồng lấn · 1 không · trung vị 8.24%
python reconcile.py      # bản cũ 21 cặp, chung 21 KHỚP mọi cột, 5 cặp chỉ bản mới có
```

Cần `pandas` và `numpy`.

> [!note] Về "bản cũ" trong case
> Ở dự án thật, bản cũ là một chuỗi Power Query độc lập. Trong case, `data/old_report_pairs.csv` được dựng bằng cách áp đúng luật lọc sai đó lên bản mới, để đọc giả chạy được phép đối chiếu mà không cần Excel.

---

## ⚙️ Optimization

| | Power Query cũ | Python |
| --- | --- | --- |
| Đầu vào | 2 nguồn + 4 CSV trung gian + 1 workbook phụ | 2 nguồn (dự án thật) |
| Bước tay | 6 | 1 lệnh |
| Thời gian (dự án thật) | vài phút + thao tác tay | khoảng 25 giây |
| Đếm đơn trong vùng chung | phải nhờ script ngoài | cùng một lần chạy |

- **Vector hoá thay vì lặp từng đơn.** `count_orders_in_overlap` nối đơn với cặp theo `store_id`, rồi tính khoảng cách tới hai tâm trên cả mảng numpy một lần.
- **Một nguồn chân lý cho công thức.** Đổi giả định 0,5 chỉ sửa một hằng số `LOSS_RATE`, mọi cột % đổi theo.
- **Phép kiểm phải trượt được.** `reconcile` được thử trên một bản cài sẵn 3 lỗi (đổi 1 ô, xoá 1 cặp, thêm 1 cặp) và phải bắt đủ cả 3; khoá trùng thì từ chối thay vì so bừa.

---

## 🤖 Role of AI

Phần Python do Claude viết, từ chính M Code mà mình đã viết và hiểu rõ. Mình làm Power Query trước vì đó là công cụ mình vững, rồi chuyển sang Python ở chỗ M Code không gánh nổi (vòng lặp đếm đơn trong vùng chung).

Phần quyết định là của người: luật nghiệp vụ nào đúng ("không có luật nào loại quán nằm trong vòng nhà hàng"), chấp nhận sai số haversine hay không, và đòi đối chiếu từng ô trước khi dùng bản mới.

---

## 🧠 Key Takeaways

- **Viết lại một báo cáo là cơ hội kiểm bản cũ, không chỉ là đổi công cụ.** Có hai bản độc lập thì mới thấy được lỗi mà một bản không bao giờ tự báo.
- **Đối chiếu theo khoá, không theo thứ tự dòng.** Rồi tách hai câu: phần chung có khớp không, phần lệch có chung đặc điểm gì.
- **Luật lọc sai không gây lỗi, nó chỉ làm mất dòng.** Báo cáo vẫn ra đủ cột, đủ định dạng, trông hoàn toàn bình thường.
- **Cặp sinh từ hình học thì cần test hình học.** Ca "quán nằm trong vòng nhà hàng" giờ là một test riêng, để lỗi này không quay lại.

---

## 📁 Files

- `data/`: 4 bảng nguồn giả và `old_report_pairs.csv` (bản cũ để đối chiếu)
- `solution/`: `overlap.py`, `reconcile.py`, `test_overlap.py`, `make_data.py`
- `output/`: 3 báo cáo do `overlap.py` ghi ra
