let
    Source = raw_store_trade_input,
    // Các cột trước đây là XLOOKUP trên sheet, giờ là join trong query.
    Merged_stg_stores = Table.NestedJoin(Source, {"store_code"}, stg_stores, {"store_code"}, "stg_stores", JoinKind.LeftOuter),
    Expanded_stg_stores = Table.ExpandTableColumn(Merged_stg_stores, "stg_stores", {"store_name", "brand", "city", "status"}, {"store_name", "store_brand", "city", "status"}),
    Merged_stg_malls = Table.NestedJoin(Expanded_stg_stores, {"mall_code"}, stg_malls, {"mall_code"}, "stg_malls", JoinKind.LeftOuter),
    Expanded_stg_malls = Table.ExpandTableColumn(Merged_stg_malls, "stg_malls", {"mall_name", "mall_type", "weekday_footfall", "weekend_footfall"}, {"mall_name", "mall_type", "weekday_footfall", "weekend_footfall"}),
    // Công thức cũ: =IF([@[mall_code]]>0, "Mall/supermarket", "Shophouse").
    // mall_code là mã chữ, không bao giờ bằng 0 hay âm, nên điều kiện đúng là có mã hay không.
    AddedCol_trade_area_simple = Table.AddColumn(Expanded_stg_malls, "trade_area_simple", each if [mall_code] = null then "Shophouse" else "Mall/supermarket", type text),
    AddedCol_avg_daily_footfall = Table.AddColumn(
        AddedCol_trade_area_simple,
        "avg_daily_footfall",
        each if [weekday_footfall] = null then null else ([weekday_footfall] * 5 + [weekend_footfall] * 2) / 7,
        type number
    ),
    SelectColumns = Table.SelectColumns(AddedCol_avg_daily_footfall, {"store_code", "store_name", "store_brand", "city", "status", "trade_area_name", "trade_area_simple", "mall_code", "mall_name", "mall_type", "weekday_footfall", "weekend_footfall", "avg_daily_footfall", "customer_segment_1", "note"}),
    SortedRows = Table.Sort(SelectColumns, {{"store_code", Order.Ascending}})
in
    SortedRows
