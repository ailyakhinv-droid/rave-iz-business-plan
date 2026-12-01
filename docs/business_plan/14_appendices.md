# 14. Приложения

## Источники и аудит

- [Инвентарь 50 файлов и дубли](../audit/document_inventory.md)
- [Реестр источников](../audit/source_register.csv)
- [Реестр допущений](../audit/assumption_log.csv)
- [Числовые противоречия](../audit/numeric_discrepancies.md)
- [Запросы доказательств](../audit/evidence_requests.md)
- [Базовая концепция «Рейв-Из»](../audit/concept_baseline.md)

## Исследования

- [Контекст реального «Рай-Из»](../research/rai_iz_context.md)
- [Спрос, доступность, аналоги и тарифы](../research/demand_sources.md)
- [Стоимостная база](../research/cost_basis.md)
- [Налоги, взносы и нормативы событий](../research/cost_legal_sources.md)
- [Финансовые допущения](../research/financial_assumptions.md)

## Расчеты и схемы

- [Редактируемая финансовая модель](../../outputs/financial_model.xlsx)
- [Денежные потоки](../../outputs/cashflows_base.csv)
- [Сценарии](../../outputs/scenario_metrics.csv)
- [Чувствительность](../../outputs/sensitivity_metrics.csv)
- [Спрос по месяцам](../../outputs/demand_monthly.csv)
- [CAPEX по годам](../../outputs/capex_by_phase.csv)
- [OPEX](../../outputs/opex_base.csv)
- [Рельефная методика](../terrain/method.md), [результаты](../terrain/results.md), [карта](../../outputs/maps/terrain_screening.png)
- [Календарный план](../implementation/roadmap.csv)

Исходные PDF, сторонние изображения и кадастровые/договорные документы не имитируются. Их получение отслеживается через реестр запросов и Issues.

## Комплект к защите

- [Figma Slides, восемь минут и картографическое приложение](https://www.figma.com/slides/4mngBIhkJZzxMmLeURBx3Z)
- [Финансовая модель](../../outputs/financial_model.xlsx), [пилот](../../outputs/defense/pilot.csv), [сценарии первой очереди](../../outputs/defense/phase_metrics.csv), [драйверы](../../data/assumptions/first_stage.csv)
- [Карта доступа](../../outputs/maps/access.png), [карта прибытия](../../outputs/maps/arrival.png). Географические источники: GeoNames 1493197 и 1503726, OurAirports SLY и научная публикация о плато. Карты EPSG:32641, белый фон, русская легенда, истинный север, метрическая линейка и Esri World Shaded Relief. Верстка по требованиям [Алтая](https://github.com/mfthesun/altai-spatial-planning/blob/HEAD/AGENTS.md), [Малой Охты](https://github.com/mfthesun/malaya-okhta-strategy/blob/HEAD/AGENTS.md) и [Пскова](https://github.com/mfthesun/pskov-heritage/blob/HEAD/AGENTS.md). Сборка карт: `python scripts/build_access_map.py` и `python scripts/build_access_map.py --arrival`.
- [Автономная версия презентации, PDF](../../outputs/defense/Rave-Iz.pdf). Для показа с кликабельной навигацией и заметками докладчика используйте Figma Slides.
