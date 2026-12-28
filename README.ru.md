# Marketing Workflow Kit

Утилиты командной строки для таргетологов. Приводят в порядок CSV-выгрузки из Ads Manager **на русском и английском**, собирают и проверяют UTM-ссылки. Обычный Python без зависимостей.

[In English](README.md)

## Установка

Нужен Python 3.9 или новее.

```
pip install git+https://github.com/balkashov/marketing-workflow-kit
```

## Сводка по выгрузке

```
mwk report export.csv
mwk report january.csv february.csv --level adset -o summary.csv
```

Считает цену результата, CTR и CPM по суммам, а не усредняет их. Не смешивает разные типы результатов и разные валюты, убирает итоговую строку и кампании без показов. Охват не выводит: его нельзя складывать по строкам.

## UTM-ссылки

```
mwk utm-build https://example.com --source meta --medium paid_social --campaign "Spring Sale"
mwk utm-check "https://example.com/?utm_source=Meta"
```

## Если выгрузка не читается

Откройте issue и приложите **только строку заголовков**, без данных клиента.
