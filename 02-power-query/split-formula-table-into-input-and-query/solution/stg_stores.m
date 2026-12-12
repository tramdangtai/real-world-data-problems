let
    Source = Csv.Document(File.Contents(param_filePath_stores), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {{"store_code", type text}, {"store_name", type text}, {"brand", type text}, {"city", type text}, {"status", type text}})
in
    ChangedType
