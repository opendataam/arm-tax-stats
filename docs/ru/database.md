# База DuckDB

[English](../en/database.md) | [Հայերեն](../hy/database.md) | **Русский**

Файл: `data/arm_tax_stats.duckdb`. Сборка создаёт `data/arm_tax_stats.building.duckdb`, выполняет разбор и проверки и атомарно заменяет результат только при отсутствии статусов `ERROR`. Полный справочник колонок формируется в [data_dictionary.md](../data_dictionary.md).

## Слои

1. **Происхождение (`meta_*`)** — языки и страницы сайта, типы/группы/документы API, файлы и листы.
2. **Исходный слой (`raw_xlsx_cell`)** — каждая непустая ячейка, определения формул и связи shared-формул с координатами XLSX.
3. **Справочники (`dim_*`)** — логические таблицы, показатели и варианты названий, единицы и правовые акты на hy/en/ru.
4. **Нормализованные факты** — `revenue_observation`, `inspection_event`, `inspection_legal_norm`, `inspection_appeal`.
5. **Тексты и переводы** — `source_note` и `translation`.
6. **Качество (`qc_*`)** — машиночитаемые проверки и нулевые артефакты вне распознанных колонок.
7. **Представления (`v_*`)** — трёхъязычные данные и последние редакции рядов доходов.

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

## Гранулярность

| таблица | одна строка |
|---|---|
| `revenue_observation` | одна числовая ячейка: файл × лист × строка × колонка, с показателем, периодом, мерой и единицей |
| `inspection_event` | одна событийная строка, включая продолжения с заполненными реквизитами |
| `inspection_legal_norm` | один элемент списка правовых норм событийной строки |
| `inspection_appeal` | один орган обжалования, отмеченный в событийной строке |
| `source_note` | одна значимая ячейка заголовка, пояснения или подписи |
| `translation` | одна армянская строка с английским и русским эквивалентами |

Первичные ключи используют координаты источника, поэтому повторы значений в разных публикациях сохраняются намеренно.

## Трёхъязычная модель

Язык исходных книг — армянский. Английские и русские названия хранятся в справочниках, метаданных документов, примечаниях и категориальных полях проверок. Факты ссылаются на справочники, а не повторяют переводы для каждого значения.

`translation` собирается из `data/translations/labels.csv` и `overrides.csv`. `method` различает машинный перевод Google и ручные переопределения; `reviewed` — отдельный признак проверки. Имена собственные, включая названия налогоплательщиков, исключены намеренно.

Кодбуки правовых актов имеют ключ `(file_id, act_code)`: названия и переводы всегда связываются в пределах той же годовой книги.

Для русского выбирайте `indicator_ru`, `unit_ru`, `legal_act_ru` и аналогичные колонки, для английского — `_en`, для армянского — `_hy`. Все языки находятся в одном представлении; отдельные языковые факты не нужны.

## Последние редакции

`v_revenue_latest` разбивает ряды по `series_id`, полному периоду, мере и единице, затем сортирует по отчётному году/месяцу публикации и идентификаторам документа/файла. Это удобное представление, а не утверждение о формальной политике ревизий КГД. Для анализа редакций и конкретных публикаций используйте `v_revenue_observation`.

## Переносимые Parquet и ZStandard-слепки

`make snapshot` экспортирует каждую таблицу и представление в `data/parquet/<объект>.parquet` и сжимает полную DuckDB в `data/arm_tax_stats.duckdb.zst`. Манифест `data/parquet/manifest.json` содержит схемы, число строк, размеры и SHA-256. Каждый Parquet-объект сравнивается с источником через `EXCEPT ALL` в обе стороны, а сжатая база проверяется потоковой распаковкой.

```sql
SELECT * FROM read_parquet('data/parquet/v_revenue_latest.parquet') LIMIT 10;
```

Для восстановления рабочей базы выполните `make clean && make decompress`. Распаковка не перезаписывает существующий файл. Parquet-файлы также пакетируются в `data/release/arm_tax_stats-parquet.zip`; готовые артефакты публикуются в [GitHub Releases](https://github.com/opendataam/arm-tax-stats/releases). Исходники, Parquet и сжатая `.duckdb.zst` версионируются в git и зеркалируются в GitHub Releases. Несжатая рабочая DuckDB, временные файлы сборки и подготовки релизов игнорируются.

## Примеры запросов

```sql
-- Месячные и нарастающие контролируемые доходы за 2025 год
SELECT period_type, period_start_month, indicator_ru, unit_ru, value
FROM v_revenue_latest
WHERE table_id = 'revenues' AND indicator_code = '1' AND period_year = 2025
ORDER BY period_type, period_start_month, measure;

-- Все редакции одного показателя и периода
SELECT document_id, publication_reference_month, value, source_url
FROM v_revenue_observation
WHERE indicator_en = 'VAT' AND period_year = 2024
  AND period_type = 'month' AND period_start_month = 1
ORDER BY publication_reference_year, publication_reference_month;

-- Событийные строки по годам и типам
SELECT reference_year, event_type_code, count(*) AS source_rows
FROM v_inspection_event GROUP BY ALL ORDER BY 1, 2;

-- Правовые акты, упомянутые в 2025 году
SELECT legal_act_ru, count(*) AS norm_rows
FROM v_inspection_legal_norm
WHERE reference_year = 2025
GROUP BY ALL ORDER BY norm_rows DESC;

-- Путь от наблюдения к исходной ячейке
SELECT file_id, sheet_name, cell_ref, source_url, value
FROM v_revenue_observation
WHERE document_id = 984 AND row_num = 8 AND col_num = 19;

-- Структурные проверки и покрытие переводов
SELECT * FROM qc_summary ORDER BY check_name;
```

## Единицы и типы

Числа хранятся как `DOUBLE` с опубликованным масштабом, без округления по формату отображения. Даты — SQL `DATE`; ИНН и коды показателей — строки, чтобы сохранить начальные нули и пунктуацию. Единицы задаются ключами `dim_unit`, а не угадываются по величине числа.
