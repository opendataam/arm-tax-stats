# DuckDB տվյալների բազա

[English](../en/database.md) | **Հայերեն** | [Русский](../ru/database.md)

Ֆայլը՝ `data/arm_tax_stats.duckdb`։ Կառուցումը ստեղծում է `data/arm_tax_stats.building.duckdb`, կատարում վերլուծությունն ու ստուգումները և ատոմար փոխարինում արդյունքը միայն `ERROR` կարգավիճակների բացակայության դեպքում։ Սյունակների ամբողջական տեղեկատուն ստեղծվում է [data_dictionary.md](../data_dictionary.md)-ում։

## Շերտեր

1. **Ծագում (`meta_*`)`** — կայքի լեզուներ/էջեր, API տեսակներ/խմբեր/փաստաթղթեր, ֆայլեր և թերթեր։
2. **Անկորստ աղբյուր (`raw_xlsx_cell`)`** — յուրաքանչյուր ոչ դատարկ բջիջ, բանաձևերի սահմանումներ և ընդհանուր բանաձևերի կապեր՝ XLSX կոորդինատներով։
3. **Տեղեկատուներ (`dim_*`)`** — տրամաբանական աղյուսակներ, ցուցանիշներ և անվան տարբերակներ, միավորներ և իրավական ակտեր՝ hy/en/ru։
4. **Նորմալացված փաստեր** — `revenue_observation`, `inspection_event`, `inspection_legal_norm`, `inspection_appeal`։
5. **Տեքստեր և թարգմանություններ** — `source_note` և `translation`։
6. **Որակ (`qc_*`)`** — մեքենայական ստուգումներ և չճանաչված սյունակերի զրոյական արժեքներ։
7. **Տեսքեր (`v_*`)`** — եռալեզու տվյալներ և եկամուտների վերջին խմբագրություններ։

```mermaid
erDiagram
    meta_document ||--o{ meta_file : document_id
    meta_file ||--o{ meta_sheet : file_id
    meta_sheet ||--o{ raw_xlsx_cell : file_sheet
    dim_table ||--o{ dim_indicator : table_id
    dim_indicator ||--o{ revenue_observation : indicator_id
    dim_unit ||--o{ revenue_observation : unit_code
    meta_file ||--o{ revenue_observation : file_id
    meta_file ||--o{ inspection_event : file_id
    inspection_event ||--o{ inspection_legal_norm : source_row
    inspection_event ||--o{ inspection_appeal : source_row
    dim_legal_act ||--o{ inspection_legal_norm : file_act
```

## Հիմնական աղյուսակների մանրություն

| աղյուսակ | մեկ տող |
|---|---|
| `revenue_observation` | մեկ թվային բջիջ՝ ֆայլ × թերթ × տող × սյունակ, ցուցանիշով, ժամանակաշրջանով, չափով և միավորով |
| `inspection_event` | մեկ իրադարձության տող՝ ներառյալ լրացված շարունակության տողերը |
| `inspection_legal_norm` | իրադարձության իրավական նորմերի ցանկի մեկ տարր |
| `inspection_appeal` | իրադարձության տողում նշված բողոքարկման մեկ մարմին |
| `source_note` | վերնագրի, բացատրության կամ ենթագրի մեկ նշանակալի տեքստային բջիջ |
| `translation` | մեկ հայերեն տող՝ անգլերեն և ռուսերեն համարժեքներով |

Առաջնային բանալիները օգտագործում են աղբյուրի կոորդինատներ, ուստի տարբեր հրապարակումներում կրկնվող արժեքները պահվում են դիտավորությամբ։

## Եռալեզու մոդել

Գրքերի աղբյուրային լեզուն հայերենն է։ Անգլերեն և ռուսերեն անվանումները պահվում են տեղեկատուներում, փաստաթղթերի մետատվյալներում, ծանոթագրություններում և ստուգումների դասակարգման դաշտերում։ Փաստերը կապվում են տեղեկատուներին և յուրաքանչյուր արժեքի համար չեն կրկնում թարգմանությունը։

`translation`-ը կառուցվում է `data/translations/labels.csv` և `overrides.csv` ֆայլերից։ `method`-ը տարբերակում է Google մեքենայական թարգմանությունը և ձեռքով փոփոխությունները, իսկ `reviewed`-ը առանձին ստուգման նշում է։ Սեփական անունները, ներառյալ հարկ վճարողների անվանումները, բացառված են։

Իրավական ակտերի տեղեկատուների բանալին `(file_id, act_code)`-ն է. անվանումներն ու թարգմանությունները միացվում են միայն նույն տարեկան գրքի սահմաններում։

Ռուսերենի համար ընտրեք `indicator_ru`, `unit_ru`, `legal_act_ru` և նման սյունակներ, անգլերենի համար՝ `_en`, հայերենի համար՝ `_hy`։ Բոլոր լեզուները նույն տեսքում են. առանձին լեզվական փաստերի աղյուսակներ պետք չեն։

## Վերջին խմբագրություններ

`v_revenue_latest`-ը խմբավորում է ըստ `series_id`-ի, ամբողջական ժամանակաշրջանի, չափի և միավորի, ապա դասավորում ըստ հրապարակման հաշվետու տարվա/ամսվա և փաստաթղթի/ֆայլի նույնականացուցիչների։ Սա հարմար տեսք է, ոչ թե ՊԵԿ վերանայման պաշտոնական քաղաքականության հաստատում։ Խմբագրությունները կամ որոշակի հրապարակումներ ուսումնասիրելու համար օգտագործեք `v_revenue_observation`։

## Parquet և ZStandard արխիվներ

`make snapshot`-ը արտահանում է բոլոր աղյուսակներն ու տեսքերը `data/parquet/<օբյեկտ>.parquet` ֆայլեր և սեղմում ամբողջական DuckDB-ն `data/arm_tax_stats.duckdb.zst` տեսքով։ `data/parquet/manifest.json` մանիֆեստը պարունակում է սխեմաներ, տողերի քանակներ, չափեր և SHA-256 գումարներ։ Յուրաքանչյուր Parquet օբյեկտ ստուգվում է սկզբնականի հետ երկկողմանի `EXCEPT ALL` համեմատությամբ, իսկ սեղմված բազան՝ հոսքային ապասեղմամբ։

```sql
SELECT * FROM read_parquet('data/parquet/v_revenue_latest.parquet') LIMIT 10;
```

Աշխատանքային բազան վերականգնելու համար կատարեք `make clean && make decompress`։ Ապասեղմումը չի վերագրում առկա ֆայլի վրա։ Parquet ֆայլերը նաև փաթեթավորվում են `data/release/arm_tax_stats-parquet.zip` տեսքով, իսկ պատրաստի արխիվները հրապարակվում են [GitHub Releases](https://github.com/opendataam/arm-tax-stats/releases) բաժնում։ Սկզբնական աղբյուրները, Parquet ֆայլերը և սեղմված `.duckdb.zst`-ը տարբերակվում են git-ում և հրապարակվում նաև GitHub Releases-ում։ Չսեղմված աշխատանքային DuckDB-ն, կառուցման ժամանակավոր ֆայլերն ու թողարկման նախապատրաստման արխիվները անտեսվում են։

## Հարցումների օրինակներ

```sql
-- 2025 թվականի ամսական և աճողական վերահսկվող եկամուտներ
SELECT period_type, period_start_month, indicator_hy, unit_hy, value
FROM v_revenue_latest
WHERE table_id = 'revenues' AND indicator_code = '1' AND period_year = 2025
ORDER BY period_type, period_start_month, measure;

-- Մեկ ցուցանիշի և ժամանակաշրջանի բոլոր խմբագրությունները
SELECT document_id, publication_reference_month, value, source_url
FROM v_revenue_observation
WHERE indicator_en = 'VAT' AND period_year = 2024
  AND period_type = 'month' AND period_start_month = 1
ORDER BY publication_reference_year, publication_reference_month;

-- Իրադարձության տողեր ըստ տարվա և տեսակի
SELECT reference_year, event_type_code, count(*) AS source_rows
FROM v_inspection_event GROUP BY ALL ORDER BY 1, 2;

-- 2025 թվականին հիշատակված իրավական ակտեր
SELECT legal_act_hy, count(*) AS norm_rows
FROM v_inspection_legal_norm
WHERE reference_year = 2025
GROUP BY ALL ORDER BY norm_rows DESC;

-- Դիտարկումից դեպի սկզբնական բջիջ
SELECT file_id, sheet_name, cell_ref, source_url, value
FROM v_revenue_observation
WHERE document_id = 984 AND row_num = 8 AND col_num = 19;

-- Կառուցվածքային ստուգումներ և թարգմանության ընդգրկում
SELECT * FROM qc_summary ORDER BY check_name;
```

## Միավորներ և թվային տեսակներ

Թվերը պահվում են որպես `DOUBLE`՝ հրապարակված մասշտաբով, առանց ցուցադրման ձևաչափով կլորացման։ Ամսաթվերը SQL `DATE` են, ՀՎՀՀ-ն և ցուցանիշների կոդերը՝ տողեր, որպեսզի պահվեն սկզբնական զրոներն ու կետադրությունը։ Միավորները սահմանվում են `dim_unit`-ի բանալիներով և չեն կռահվում թվի մեծությունից։
