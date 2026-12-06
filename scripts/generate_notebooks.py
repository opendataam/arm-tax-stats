import textwrap
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
TOTAL_HY = "ՀՀ պետական բյուջե հաշվեգրված հարկային եկամուտներ և պետական տուրք"

NARRATIVE = {
    "en": {
        "title": """# Armenia tax statistics: SQL and visualization examples

This notebook shows how to use `data/arm_tax_stats.duckdb`: source inventory, trilingual indicators, annual and monthly revenues, budget refunds, publication revisions, inspection events and quality checks. All queries run against the local database in **read-only** mode. The saved outputs let you read the notebook without executing it; **Run → Run All Cells** reproduces them after installing the notebook dependencies.

See [database](database.md), [source files](files.md), [data quality](data_quality.md) and the [data dictionary](../data_dictionary.md).""",
        "model": """## 1. Connection and data model

The connection is opened read-only. `query()` executes SQL with optional parameters and returns a pandas DataFrame. `indicator_en`, `unit_en` and `legal_act_en` are used below; replace `en` with `hy` or `ru` in the other language versions.

Use `v_revenue_latest` for one latest value per logical series and `v_revenue_observation` when every publication or revision matters. Always check `period_type`, `measure` and `unit_code`: monthly, year-to-date and annual values, monetary amounts, growth and shares are different kinds of observations.""",
        "inventory": """## 2. Source inventory

`v_sources` combines document metadata, titles, periods, URLs, checksums and workbook counts. The following queries summarize the collection and the main normalized objects.""",
        "indicators": """## 3. Trilingual indicators

`dim_indicator` stores Armenian source labels and their English and Russian equivalents. `indicator_id` identifies a precise code/label variant; `series_id` links variants over time. Some labels can occur under different headings, so use the exact identifier rather than filtering only by a translated label.""",
        "annual": """## 4. Annual controlled revenues

The next query selects annual amounts for tax revenues and state duty accrued to the state budget. Values are published in **million AMD**; the chart divides them by 1,000,000 to show **trillion AMD**. The series ends at complete year 2025; incomplete 2026 is deliberately excluded.""",
        "monthly": """## 5. Monthly and year-to-date values

`month` is one calendar month; `ytd` is cumulative January through the stated month. Do not sum both types. The table shows them side by side in million AMD, while the chart uses only monthly values converted to billion AMD.""",
        "structure": """## 6. Revenue structure

Structure observations are fractions in the 0–1 range, not percentages. This example uses the fourth quarter of 2025 and multiplies values by 100 only for the chart axis.""",
        "refunds": """## 7. Budget refunds

The `refunds` family uses **thousand AMD**. The query selects the largest categories in 2025, excluding the overall total to make the category comparison readable. The chart converts values to billion AMD.""",
        "revisions": """## 8. Publications and revisions

Monthly files repeat previous periods. `v_revenue_observation` preserves every edition, so you can inspect changes instead of hiding them. In this example, the 2020 annual value differs in the April publication. This may be a revision or a source anomaly; the database does not decide which interpretation is correct. `v_revenue_latest` selects the later publication.""",
        "inspections": """## 9. Inspection events

`v_inspection_event` contains normalized source rows for inspections, re-inspections and studies. **A source row is not necessarily an official inspection count**: older files have continuation rows and a separate `reported_quantity`. The 2020 and 2024 headline/type discrepancies are documented in [data quality](data_quality.md).""",
        "legal": """## 10. Legal norms cited in inspections

`inspection_legal_norm` splits the source lists into individual norms. The view joins the legal-act codebook, allowing analysis by act and year. Full names remain in the table; chart labels use the act code and a shortened name for readability.""",
        "quality": """## 11. Quality checks

`qc_summary` is generated on every build. `ERROR` blocks publication of the database; `WARN` marks a source characteristic or an issue that needs attention. Detail tables retain the original values and coordinates.""",
        "quality_detail": """### Year-to-date arithmetic

These are the largest differences between published year-to-date values and sums of monthly values above 0.01 source units. They are not silently corrected. Repeated editions can report the same discrepancy.""",
        "lineage": """## 12. From a value to the original cell

Analytical views retain `file_id`, `sheet_name`, `cell_ref` and `source_url`. You can compare the normalized observation with `raw_xlsx_cell` and then open the original XLSX from `v_sources`. This example checks the October 2026 value in document 984.""",
        "custom": """## 13. Adapt the queries

The last example searches indicators in the notebook language with a SQL parameter. Change `search_term`, the year, the exact `indicator_id` or the period to explore the data. Keep units and period types in your filters, and use `qc_summary` when interpreting unusual values.

To execute this notebook and save outputs for all three languages, run `make notebook` from the repository root. To open it interactively, run `make lab LANG=en`.""",
    },
    "ru": {
        "title": """# Налоговая статистика Армении: SQL и визуализация

Эта тетрадка показывает работу с `data/arm_tax_stats.duckdb`: инвентарь источников, трёхъязычные показатели, годовые и месячные доходы, возвраты из бюджета, редакции публикаций, проверки и качество данных. Все запросы выполняются к локальной базе в режиме **только чтение**. Сохранённые результаты позволяют читать тетрадку без запуска; команда **Run → Run All Cells** воспроизводит их после установки notebook-зависимостей.

См. [описание базы](database.md), [структуры файлов](files.md), [качество данных](data_quality.md) и [словарь данных](../data_dictionary.md).""",
        "model": """## 1. Подключение и модель данных

Подключение открывается только для чтения. Функция `query()` выполняет SQL с необязательными параметрами и возвращает pandas DataFrame. В этой версии используются `indicator_ru`, `unit_ru` и `legal_act_ru`; в остальных версиях выбраны соответствующие языковые колонки.

Для одного последнего значения каждого ряда используйте `v_revenue_latest`, а для анализа публикаций и редакций — `v_revenue_observation`. Всегда проверяйте `period_type`, `measure` и `unit_code`: месяцы, нарастающие итоги, годовые значения, суммы, темпы роста и доли являются разными видами наблюдений.""",
        "inventory": """## 2. Инвентарь источников

`v_sources` объединяет метаданные документов, названия, периоды, URL, контрольные суммы и количество листов. Следующие запросы показывают состав коллекции и основных нормализованных объектов.""",
        "indicators": """## 3. Трёхъязычные показатели

`dim_indicator` хранит армянские исходные названия и английские и русские эквиваленты. `indicator_id` определяет точный вариант кода и названия, а `series_id` связывает варианты во времени. Одинаковые названия могут встречаться под разными заголовками, поэтому для точного анализа лучше использовать идентификатор, а не только текстовый фильтр.""",
        "annual": """## 4. Годовые контролируемые доходы

Запрос выбирает годовые суммы налоговых доходов и госпошлины, зачисленные в государственный бюджет. В источнике единица — **млн драмов**; для графика значения делятся на 1 000 000 и отображаются в **трлн драмов**. Ряд заканчивается полным 2025 годом; неполный 2026 год намеренно исключён.""",
        "monthly": """## 5. Месяцы и нарастающие итоги

`month` означает один календарный месяц, `ytd` — накопленное значение с января по указанный месяц. Суммировать эти типы вместе нельзя. В таблице они показаны рядом в млн драмов, а на графике используются только месячные значения, преобразованные в млрд драмов.""",
        "structure": """## 6. Структура доходов

Доли хранятся в диапазоне 0–1, а не в процентах. В примере выбран четвёртый квартал 2025 года; умножение на 100 выполняется только для подписи оси графика.""",
        "refunds": """## 7. Возвраты из бюджета

В семействе `refunds` используются **тыс. драмов**. Запрос выбирает крупнейшие категории 2025 года без общего итога, чтобы сравнение было читаемым. Для графика значения преобразуются в млрд драмов.""",
        "revisions": """## 8. Публикации и редакции

Ежемесячные файлы повторяют прошлые периоды. `v_revenue_observation` сохраняет каждую редакцию, поэтому изменения можно исследовать, а не скрывать. В примере годовое значение 2020 года отличается в апрельской публикации. Это может быть ревизия или аномалия источника; база не выбирает интерпретацию автоматически. `v_revenue_latest` выбирает более позднюю публикацию.""",
        "inspections": """## 9. События проверок

`v_inspection_event` содержит нормализованные строки проверок, повторных проверок и изучений. **Строка источника не обязательно равна официальной проверке**: в старых файлах есть строки-продолжения и отдельное `reported_quantity`. Расхождения итогов и типов в 2020 и 2024 годах описаны в разделе [качество данных](data_quality.md).""",
        "legal": """## 10. Правовые нормы в проверках

`inspection_legal_norm` разделяет исходные списки на отдельные нормы. Представление связывает их со справочником правовых актов и позволяет анализировать акты по годам. Полные названия сохраняются в таблице, а на графике используются код акта и сокращённое название для читаемости.""",
        "quality": """## 11. Проверки качества

`qc_summary` создаётся при каждой сборке. `ERROR` запрещает публикацию базы; `WARN` отмечает особенность источника или вопрос, требующий внимания. Детальные таблицы сохраняют исходные значения и координаты.""",
        "quality_detail": """### Арифметика нарастающих итогов

Показаны крупнейшие расхождения опубликованных нарастающих значений и суммы месяцев свыше 0,01 исходной единицы. Они не исправляются автоматически. Одна и та же аномалия может повторяться в нескольких редакциях.""",
        "lineage": """## 12. От значения к исходной ячейке

В аналитических представлениях сохраняются `file_id`, `sheet_name`, `cell_ref` и `source_url`. Нормализованное наблюдение можно сравнить с `raw_xlsx_cell`, а затем открыть исходный XLSX через `v_sources`. Пример проверяет значение за октябрь 2026 года в документе 984.""",
        "custom": """## 13. Как изменить запросы

Последний пример ищет показатели на языке тетрадки через параметр SQL. Измените `search_term`, год, точный `indicator_id` или период для собственного анализа. Сохраняйте фильтры по единицам и типам периодов и обращайтесь к `qc_summary` при интерпретации необычных значений.

Для выполнения всех трёх тетрадок и сохранения результатов запустите `make notebook` из корня репозитория. Для интерактивного открытия этой тетрадки — `make lab LANG=ru`.""",
    },
    "hy": {
        "title": """# Հայաստանի հարկային վիճակագրություն․ SQL և պատկերացուցում

Այս նոթբուքը ցույց է տալիս `data/arm_tax_stats.duckdb`-ի օգտագործումը՝ աղբյուրների ցանկ, եռալեզու ցուցանիշներ, տարեկան և ամսական եկամուտներ, բյուջեի վերադարձեր, հրապարակումների խմբագրություններ, ստուգումներ և տվյալների որակ։ Բոլոր հարցումները կատարվում են տեղային բազայի նկատմամբ **միայն ընթերցման** ռեժիմով։ Պահված արդյունքները թույլ են տալիս կարդալ նոթբուքը առանց գործարկման, իսկ **Run → Run All Cells**-ը վերարտադրում է դրանք անհրաժեշտ փաթեթները տեղադրելուց հետո։

Տես՝ [տվյալների բազա](database.md), [ֆայլերի կառուցվածք](files.md), [տվյալների որակ](data_quality.md) և [տվյալների բառարան](../data_dictionary.md)։""",
        "model": """## 1. Միացում և տվյալների մոդել

Միացումը բացվում է միայն ընթերցման համար։ `query()` ֆունկցիան կատարում է SQL՝ ոչ պարտադիր պարամետրերով և վերադարձնում pandas DataFrame։ Այս տարբերակում օգտագործվում են `indicator_hy`, `unit_hy` և `legal_act_hy` սյունակները։

Մեկ շարքի վերջին արժեքի համար օգտագործեք `v_revenue_latest`, իսկ հրապարակումներն ու խմբագրությունները ուսումնասիրելու համար՝ `v_revenue_observation`։ Միշտ ստուգեք `period_type`, `measure` և `unit_code` դաշտերը՝ ամիսներ, աճողական և տարեկան արժեքներ, գումարներ, աճի տեմպեր և կշիռներ տարբեր դիտարկումներ են։""",
        "inventory": """## 2. Աղբյուրների ցանկ

`v_sources`-ը միավորում է փաստաթղթերի մետատվյալները, անվանումները, ժամանակաշրջանները, URL-ները, գումարներն ու թերթերի քանակը։ Հաջորդ հարցումները ամփոփում են հավաքածուն և հիմնական նորմալացված օբյեկտները։""",
        "indicators": """## 3. Եռալեզու ցուցանիշներ

`dim_indicator`-ը պահում է հայերեն բնօրինակ անվանումներն ու անգլերեն և ռուսերեն համարժեքները։ `indicator_id`-ը որոշում է կոդի և անվան ճշգրիտ տարբերակը, իսկ `series_id`-ը կապում է տարբերակները ժամանակի մեջ։ Նույն անվանումը կարող է հանդիպել տարբեր վերնագրերի տակ, ուստի ճշգրիտ վերլուծության համար օգտագործեք նույնականացուցիչը, ոչ միայն տեքստային զտիչը։""",
        "annual": """## 4. Վերահսկվող տարեկան եկամուտներ

Հարցումը ընտրում է պետական բյուջե հաշվեգրված հարկային եկամուտների և պետական տուրքի տարեկան գումարները։ Աղբյուրի միավորը **մլն դրամ** է. գծապատկերի համար արժեքները բաժանվում են 1 000 000-ի և ցուցադրվում **տրիլիոն դրամով**։ Շարքը ավարտվում է ամբողջական 2025 թվականով, թերի 2026-ը բացառված է։""",
        "monthly": """## 5. Ամսական և աճողական արժեքներ

`month`-ը մեկ օրացուցային ամիս է, `ytd`-ը՝ հունվարից մինչև նշված ամիսը կուտակված արժեք։ Այս տեսակները միասին գումարել չի կարելի։ Աղյուսակում դրանք զիգազանցված են մլն դրամով, իսկ գծապատկերում օգտագործվում են միայն ամսական արժեքները՝ միլիարդ դրամով։""",
        "structure": """## 6. Եկամուտների կառուցվածք

Կշիռները պահվում են 0–1 միջակայքում, ոչ թե տոկոսներով։ Օրինակում ընտրված է 2025 թվականի չորրորդ եռամսյակը, իսկ 100-ով բազմապատկումը կատարվում է միայն գծապատկերի առանցքի համար։""",
        "refunds": """## 7. Բյուջեից վերադարձեր

`refunds` ընտանիքում օգտագործվում են **հազ. դրամներ**։ Հարցումը ընտրում է 2025 թվականի խոշորագույն դասակարգումները՝ առանց ընդհանուր հանրագումարի, որպեսզի համեմատությունը ընթեռնելի լինի։ Գծապատկերում արժեքները վերածվում են միլիարդ դրամի։""",
        "revisions": """## 8. Հրապարակումներ և խմբագրություններ

Ամսական ֆայլերը կրկնում են նախորդ ժամանակաշրջանները։ `v_revenue_observation`-ը պահում է յուրաքանչյուր խմբագրություն, ուստի փոփոխությունները կարելի է ուսումնասիրել։ Օրինակում 2020 թվականի տարեկան արժեքը ապրիլի հրապարակումում տարբերվում է։ Սա կարող է լինել վերանայում կամ աղբյուրի անոմալիա. բազան ինքնաշխատ մեկնաբանություն չի ընտրում։ `v_revenue_latest`-ը ընտրում է ավելի ուշ հրապարակումը։""",
        "inspections": """## 9. Ստուգումների իրադարձություններ

`v_inspection_event`-ը պարունակում է ստուգումների, վերստուգումների և ուսումնասիրությունների նորմալացված տողեր։ **Աղբյուրի տողը պարտադիր չէ, որ համապատասխանի պաշտոնական ստուգման քանակին**՝ հին ֆայլերում կան շարունակության տողեր և առանձին `reported_quantity`։ 2020 և 2024 թվականների հանրագումարների և տեսակների անհամապատասխանությունները նկարագրված են [տվյալների որակ](data_quality.md) բաժնում։""",
        "legal": """## 10. Ստուգումներում հիշատակված իրավական նորմեր

`inspection_legal_norm`-ը բաժանում է սկզբնական ցանկերը առանձին նորմերի։ Տեսքը կապում է դրանք իրավական ակտերի տեղեկատուի հետ և թույլ է տալիս վերլուծել ըստ ակտի և տարվա։ Ամբողջական անվանումները պահվում են աղյուսակում, իսկ գծապատկերում ընթեռնելիության համար օգտագործվում են ակտի կոդը և կրճատված անվանումը։""",
        "quality": """## 11. Որակի ստուգումներ

`qc_summary`-ը ստեղծվում է յուրաքանչյուր կառուցման ժամանակ։ `ERROR`-ը արգելում է բազայի հրապարակումը, իսկ `WARN`-ը նշում է աղբյուրի առանձնահատկություն կամ ուշադրություն պահանջող հարց։ Մանրամասն աղյուսակները պահում են սկզբնական արժեքներն ու կոորդինատները։""",
        "quality_detail": """### Աճողական հանրագումարների թվաբանություն

Ցուցադրված են հրապարակված աճողական արժեքների և ամիսների գումարի խոշորագույն տարբերությունները՝ 0,01 աղբյուրի միավորից ավելի։ Դրանք ինքնաշխատ չեն ուղղվում։ Նույն անոմալիան կարող է կրկնվել մի քանի խմբագրություններում։""",
        "lineage": """## 12. Արժեքից դեպի սկզբնական բջիջ

Վերլուծական տեսքերում պահվում են `file_id`, `sheet_name`, `cell_ref` և `source_url` դաշտերը։ Նորմալացված դիտարկումը կարելի է համեմատել `raw_xlsx_cell`-ի հետ և `v_sources`-ի միջոցով բացել սկզբնական XLSX-ը։ Օրինակը ստուգում է 2026 թվականի հոկտեմբերի արժեքը՝ 984 փաստաթղթում։""",
        "custom": """## 13. Հարցումների փոփոխություն

Վերջին օրինակը ցուցանիշները փնտրում է նոթբուքի լեզվով՝ SQL պարամետրի միջոցով։ Փոխեք `search_term`-ը, տարին, ճշգրիտ `indicator_id`-ն կամ ժամանակաշրջանը սեփական վերլուծության համար։ Պահպանեք միավորների և ժամանակաշրջանի տեսակների զտիչները և անսովոր արժեքների դեպքում դիմեք `qc_summary`-ին։

Երեք նոթբուքերն էլ կատարելու և արդյունքները պահպանելու համար պահոցի արմատից գործարկեք `make notebook`։ Այս նոթբուքը ինտերակտիվ բացելու համար՝ `make lab LANG=hy`։""",
    },
}

PLOT = {
    "en": {"annual_title": "Tax revenues and state duty accrued to the state budget", "annual_x": "Year", "annual_y": "Trillion AMD",
           "monthly_title": "Monthly revenues in 2025", "monthly_x": "Month", "monthly_y": "Billion AMD",
           "structure_title": "Revenue structure, Q4 2025", "structure_x": "Share, %",
           "refunds_title": "Largest budget refund categories in 2025", "refunds_x": "Billion AMD",
           "revisions_title": "Annual 2020 value across monthly publications", "revisions_x": "Publication month", "revisions_y": "Million AMD",
           "inspections_title": "Inspection event source rows by year and type", "inspections_x": "Year", "inspections_y": "Source rows",
           "legal_title": "Most cited legal acts in 2025", "legal_x": "Legal-norm rows",
           "inspection": "Inspection", "reinspection": "Re-inspection", "study": "Study", "search_term": "VAT", "closed": "Connection closed."},
    "ru": {"annual_title": "Налоговые доходы и госпошлина, зачисленные в госбюджет", "annual_x": "Год", "annual_y": "Трлн драмов",
           "monthly_title": "Месячные доходы в 2025 году", "monthly_x": "Месяц", "monthly_y": "Млрд драмов",
           "structure_title": "Структура доходов, IV квартал 2025", "structure_x": "Доля, %",
           "refunds_title": "Крупнейшие категории возвратов из бюджета в 2025 году", "refunds_x": "Млрд драмов",
           "revisions_title": "Годовое значение 2020 года в ежемесячных публикациях", "revisions_x": "Месяц публикации", "revisions_y": "Млн драмов",
           "inspections_title": "Строки событий проверок по годам и типам", "inspections_x": "Год", "inspections_y": "Строки источника",
           "legal_title": "Наиболее часто упоминаемые правовые акты в 2025 году", "legal_x": "Строки правовых норм",
           "inspection": "Проверка", "reinspection": "Повторная проверка", "study": "Изучение", "search_term": "НДС", "closed": "Подключение закрыто."},
    "hy": {"annual_title": "Պետական բյուջե հաշվեգրված հարկային եկամուտներ և պետական տուրք", "annual_x": "Տարի", "annual_y": "Տրիլիոն դրամ",
           "monthly_title": "2025 թվականի ամսական եկամուտներ", "monthly_x": "Ամիս", "monthly_y": "Միլիարդ դրամ",
           "structure_title": "Եկամուտների կառուցվածք, 2025 թվականի 4-րդ եռամսյակ", "structure_x": "Կշիռ, %",
           "refunds_title": "2025 թվականի բյուջեից վերադարձերի խոշորագույն դասակարգումներ", "refunds_x": "Միլիարդ դրամ",
           "revisions_title": "2020 թվականի տարեկան արժեքը ամսական հրապարակումներում", "revisions_x": "Հրապարակման ամիս", "revisions_y": "Մլն դրամ",
           "inspections_title": "Ստուգումների իրադարձությունների տողեր ըստ տարվա և տեսակի", "inspections_x": "Տարի", "inspections_y": "Աղբյուրի տողեր",
           "legal_title": "2025 թվականին ամենաշատ հիշատակված իրավական ակտերը", "legal_x": "Իրավական նորմերի տողեր",
           "inspection": "Ստուգում", "reinspection": "Վերստուգում", "study": "Ուսումնասիրություն", "search_term": "ԱԱՀ", "closed": "Միացումը փակված է։"},
}


def code(value: str) -> str:
    return textwrap.dedent(value).strip()


def build_notebook(lang: str):
    text = NARRATIVE[lang]
    notebook = nbformat.v4.new_notebook()
    notebook.metadata.update({
        "kernelspec": {"name": "python3", "display_name": "Python 3 (ipykernel)", "language": "python"},
        "language_info": {"name": "python"},
    })
    cells = notebook.cells
    cells.append(nbformat.v4.new_markdown_cell(text["title"]))
    cells.append(nbformat.v4.new_markdown_cell(text["model"]))
    cells.append(nbformat.v4.new_code_cell(code(f"""
        from pathlib import Path
        import textwrap

        import duckdb
        import matplotlib.pyplot as plt
        import pandas as pd

        ROOT = next((path for path in (Path.cwd(), *Path.cwd().parents) if (path / "pyproject.toml").exists()), None)
        if ROOT is None:
            raise RuntimeError("Repository root was not found")
        DB_PATH = ROOT / "data" / "arm_tax_stats.duckdb"
        if not DB_PATH.exists():
            raise FileNotFoundError("Run `make build` from the repository root first")
        con = duckdb.connect(str(DB_PATH), read_only=True)

        def query(sql, params=None):
            return con.execute(sql, params or []).df()

        LABEL = "indicator_{lang}"
        DIM_LABEL = "label_{lang}"
        UNIT = "unit_{lang}"
        LEGAL_ACT = "legal_act_{lang}"
        TOTAL_HY = {TOTAL_HY!r}
        PLOT = {PLOT[lang]!r}

        plt.rcParams.update({{
            "figure.figsize": (10, 5),
            "axes.grid": True,
            "grid.alpha": 0.25,
            "font.family": "DejaVu Sans",
        }})
        pd.set_option("display.max_colwidth", 120)
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["inventory"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        sources = query('''
            SELECT family, count(*) AS files, min(reference_year) AS first_year,
                   max(reference_year) AS last_year, sum(size_bytes) AS bytes
            FROM v_sources GROUP BY family ORDER BY family
        ''')
        objects = query('''
            SELECT 'raw_xlsx_cell' AS object, count(*) AS rows FROM raw_xlsx_cell
            UNION ALL SELECT 'revenue_observation', count(*) FROM revenue_observation
            UNION ALL SELECT 'inspection_event', count(*) FROM inspection_event
            UNION ALL SELECT 'inspection_legal_norm', count(*) FROM inspection_legal_norm
            UNION ALL SELECT 'v_revenue_latest', count(*) FROM v_revenue_latest
        ''')
        display(sources)
        display(objects)
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["indicators"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        indicators = query(f'''
            SELECT table_id, indicator_id, series_id, indicator_code,
                   label_hy, label_en, label_ru
            FROM dim_indicator
            WHERE table_id = 'revenues'
            ORDER BY indicator_code, label_hy
            LIMIT 15
        ''')
        indicators
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["annual"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        annual = query(f'''
            SELECT period_year, value, {LABEL} AS indicator, {UNIT} AS unit
            FROM v_revenue_latest
            WHERE table_id = 'revenues' AND indicator_hy = ?
              AND period_type = 'year' AND measure = 'amount'
              AND period_year BETWEEN 2018 AND 2025
            ORDER BY period_year
        ''', [TOTAL_HY])
        annual
    """)))
    cells.append(nbformat.v4.new_code_cell(code("""
        fig, ax = plt.subplots()
        ax.plot(annual["period_year"], annual["value"] / 1_000_000, marker="o", linewidth=2)
        ax.set_xticks(annual["period_year"])
        ax.set_title(PLOT["annual_title"])
        ax.set_xlabel(PLOT["annual_x"])
        ax.set_ylabel(PLOT["annual_y"])
        fig.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["monthly"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        monthly = query(f'''
            SELECT period_end_month,
                   max(value) FILTER (WHERE period_type = 'month') AS monthly_value,
                   max(value) FILTER (WHERE period_type = 'ytd') AS ytd_value,
                   {UNIT} AS unit
            FROM v_revenue_latest
            WHERE table_id = 'revenues' AND indicator_hy = ?
              AND period_year = 2025 AND measure = 'amount'
              AND period_type IN ('month', 'ytd')
            GROUP BY period_end_month, {UNIT}
            ORDER BY period_end_month
        ''', [TOTAL_HY])
        monthly
    """)))
    cells.append(nbformat.v4.new_code_cell(code("""
        fig, ax = plt.subplots()
        ax.bar(monthly["period_end_month"], monthly["monthly_value"] / 1_000)
        ax.set_xticks(range(1, 13))
        ax.set_title(PLOT["monthly_title"])
        ax.set_xlabel(PLOT["monthly_x"])
        ax.set_ylabel(PLOT["monthly_y"])
        fig.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["structure"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        structure = query(f'''
            SELECT {LABEL} AS indicator, value
            FROM v_revenue_latest
            WHERE table_id = 'revenue_structure' AND period_year = 2025
              AND period_type = 'quarter' AND period_end_month = 12
              AND measure = 'share_fraction'
            ORDER BY value
        ''')
        display(structure)
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.barh(structure["indicator"], structure["value"] * 100)
        ax.set_title(PLOT["structure_title"])
        ax.set_xlabel(PLOT["structure_x"])
        fig.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["refunds"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        refunds = query(f'''
            SELECT {LABEL} AS indicator, value, {UNIT} AS unit
            FROM v_revenue_latest
            WHERE table_id = 'refunds' AND period_year = 2025
              AND period_type = 'year' AND measure = 'amount'
              AND indicator_hy <> 'ԸՆԴԱՄԵՆԸ'
            ORDER BY value DESC LIMIT 8
        ''')
        display(refunds)
        chart = refunds.iloc[::-1]
        labels = [textwrap.fill(value, 48) for value in chart["indicator"]]
        fig, ax = plt.subplots(figsize=(11, 6))
        ax.barh(labels, chart["value"] / 1_000_000)
        ax.set_title(PLOT["refunds_title"])
        ax.set_xlabel(PLOT["refunds_x"])
        fig.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["revisions"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        revisions = query('''
            SELECT document_id, publication_reference_year, publication_reference_month,
                   value, source_url
            FROM v_revenue_observation
            WHERE table_id = 'revenues' AND indicator_hy = ?
              AND period_year = 2020 AND period_type = 'year' AND measure = 'amount'
            ORDER BY publication_reference_year, publication_reference_month, document_id
        ''', [TOTAL_HY])
        display(revisions)
        fig, ax = plt.subplots()
        ax.plot(revisions["publication_reference_month"], revisions["value"], marker="o")
        ax.set_xticks(range(1, 13))
        ax.set_ylim(revisions["value"].min() - 500, revisions["value"].max() + 500)
        ax.set_title(PLOT["revisions_title"])
        ax.set_xlabel(PLOT["revisions_x"])
        ax.set_ylabel(PLOT["revisions_y"])
        fig.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["inspections"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        inspection_rows = query('''
            SELECT reference_year, event_type_code, count(*) AS source_rows
            FROM v_inspection_event
            GROUP BY reference_year, event_type_code
            ORDER BY reference_year, event_type_code
        ''')
        by_type = inspection_rows.pivot(index="reference_year", columns="event_type_code", values="source_rows").fillna(0)
        by_type = by_type.rename(columns={
            "inspection": PLOT["inspection"],
            "reinspection": PLOT["reinspection"],
            "study": PLOT["study"],
        })
        display(by_type)
        ax = by_type.plot(kind="bar", stacked=True, figsize=(11, 6), width=0.8)
        ax.set_title(PLOT["inspections_title"])
        ax.set_xlabel(PLOT["inspections_x"])
        ax.set_ylabel(PLOT["inspections_y"])
        ax.tick_params(axis="x", rotation=0)
        ax.legend(title="")
        plt.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["legal"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        legal_acts = query(f'''
            SELECT act_code, {LEGAL_ACT} AS legal_act, count(*) AS norm_rows
            FROM v_inspection_legal_norm
            WHERE reference_year = 2025 AND act_code IS NOT NULL AND {LEGAL_ACT} IS NOT NULL
            GROUP BY act_code, {LEGAL_ACT}
            ORDER BY norm_rows DESC LIMIT 8
        ''')
        display(legal_acts)
        chart = legal_acts.iloc[::-1]
        labels = [f"{code}: {textwrap.shorten(value, width=72, placeholder='…')}"
                  for code, value in zip(chart["act_code"], chart["legal_act"])]
        fig, ax = plt.subplots(figsize=(12, 7))
        ax.barh(labels, chart["norm_rows"])
        ax.set_title(PLOT["legal_title"])
        ax.set_xlabel(PLOT["legal_x"])
        fig.tight_layout()
        plt.show()
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["quality"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        qc = query('SELECT check_name, status, details FROM qc_summary ORDER BY check_name')
        qc
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["quality_detail"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        ytd_differences = query(f'''
            SELECT q.file_id, i.{DIM_LABEL} AS indicator, q.period_year, q.period_end_month,
                   q.unit_code, q.ytd_value, q.month_sum, q.difference
            FROM qc_revenue_ytd_difference q
            JOIN dim_indicator i USING (indicator_id)
            ORDER BY q.difference DESC LIMIT 5
        ''')
        ytd_differences
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["lineage"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        lineage = query(f'''
            SELECT file_id, document_id, sheet_name, cell_ref, {LABEL} AS indicator,
                   period_year, period_type, value, {UNIT} AS unit, source_url
            FROM v_revenue_observation
            WHERE document_id = 984 AND sheet_index = 1 AND row_num = 8 AND col_num = 19
        ''')
        raw_cell = query('''
            SELECT file_id, sheet_index, cell_ref, cell_type, value_number, formula,
                   formula_type, formula_ref, formula_shared_index
            FROM raw_xlsx_cell
            WHERE file_id = '984_hy' AND sheet_index = 1 AND row_num = 8 AND col_num = 19
        ''')
        display(lineage)
        display(raw_cell)
    """)))
    cells.append(nbformat.v4.new_markdown_cell(text["custom"]))
    cells.append(nbformat.v4.new_code_cell(code("""
        search_term = PLOT["search_term"]
        search_results = query(f'''
            SELECT table_id, indicator_id, indicator_code,
                   {DIM_LABEL} AS indicator, label_hy, label_en, label_ru
            FROM dim_indicator
            WHERE {DIM_LABEL} ILIKE '%' || ? || '%'
            ORDER BY table_id, indicator_code, label_hy
            LIMIT 20
        ''', [search_term])
        search_results
    """)))
    cells.append(nbformat.v4.new_code_cell(code("""
        con.close()
        print(PLOT["closed"])
    """)))
    return notebook


def main() -> None:
    for lang in ("en", "hy", "ru"):
        path = ROOT / "docs" / lang / "examples.ipynb"
        path.parent.mkdir(parents=True, exist_ok=True)
        nbformat.write(build_notebook(lang), path)
        print(path)


if __name__ == "__main__":
    main()
