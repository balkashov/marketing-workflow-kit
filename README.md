# Marketing Workflow Kit

Command-line helpers for people who run Meta Ads. Clean up Ads Manager CSV exports, **in English or Russian**, and build or check UTM links. Plain Python, no dependencies.

[По-русски](README.ru.md)

## Install

Needs Python 3.9 or newer.

```
pip install git+https://github.com/balkashov/marketing-workflow-kit
```

## Summarize an export

```
mwk report export.csv
mwk report january.csv february.csv --level adset -o summary.csv
```

For `examples/meta_export_en.csv`:

| campaign | result_type | spend | impressions | link_clicks | results | cost_per_result | ctr_link_% | cpm | currency |
|---|---|---|---|---|---|---|---|---|---|
| Leads - Example | leads | 150 | 20000 | 260 | 30 | 5 | 1.3 | 7.5 | USD |
| Messages - Example | conversations | 60 | 10000 | 150 | 30 | 2 | 1.5 | 6 | USD |

- Reads `1,234.50`, `1 234,50` and `1.234,50`. A lone `1,234` is read as 1234.
- Recalculates cost per result, CTR and CPM from totals instead of averaging them.
- Keeps different result types apart, drops the totals row and refuses to add up different currencies.
- Skips campaigns that had no delivery in the period.
- Leaves reach out, because reach cannot be added across rows.

Export the CSV without breakdowns that overlap, or spend will be counted twice.

## UTM links

```
mwk utm-build https://example.com --source meta --medium paid_social --campaign "Spring Sale"
mwk utm-check "https://example.com/?utm_source=Meta"
mwk utm-check < links.txt
```

Meta macros such as `{{campaign.name}}` are kept as they are. `utm-check` exits with code 1 if it finds a problem.

## Checklists

- [Meta Ads launch](checklists/meta-ads-launch.md)

## Contributing

An export that is not read correctly is the most useful report: open an issue with the **header row only**, without client data. Run the tests with `pip install -e . && python -m unittest discover tests`.

## License

MIT, see [LICENSE](LICENSE).
