"""Turn a Meta Ads Manager CSV export into a small, consistent table."""
import csv
import re

# Column names in Ads Manager exports -> names used here.
COLUMNS = {
    "campaign name": "campaign", "название кампании": "campaign",
    "ad set name": "adset", "название группы объявлений": "adset",
    "ad name": "ad", "название объявления": "ad",
    "impressions": "impressions", "показы": "impressions",
    "link clicks": "link_clicks", "клики по ссылке": "link_clicks",
    "results": "results", "результаты": "results", "результат": "results",
    "result indicator": "result_type", "result type": "result_type",
    "индикатор результата": "result_type", "тип результата": "result_type",
}
SPEND = re.compile(r"^(?:amount spent|потраченная сумма|сумма затрат)\s*(?:\((\w+)\))?$")
LEVELS = ("campaign", "adset", "ad")
SUMS = ("spend", "impressions", "link_clicks", "results")


def parse_number(text):
    """Read 1234.5, 1,234.50, 1 234,50 and 1.234,50. Empty or a dash is None."""
    s = re.sub(r"[\s\u00a0\u202f]", "", text or "")
    if s in ("", "-", "—", "–"):
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?[1-9]\d{0,2}(,\d{3})+", s):
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        raise ValueError(f"cannot read number: {text!r}") from None


def _result_type(text):
    """actions:onsite_conversion.messaging_... -> messaging_..."""
    return re.sub(r"^(actions:)?(onsite_conversion\.)?", "", text)


def _header(name):
    name = re.sub(r"\s+", " ", name.strip().lower())
    spend = SPEND.match(name)
    if spend:
        return "spend", (spend.group(1) or "").upper()
    return COLUMNS.get(name), None


def read(path):
    """Return (rows, currency, columns found)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        head = f.readline()
        f.seek(0)
        delimiter = max(",;\t", key=head.count)
        table = [r for r in csv.reader(f, delimiter=delimiter) if any(c.strip() for c in r)]
    if not table:
        raise ValueError(f"{path}: file is empty")
    index, currency = {}, ""
    for i, name in enumerate(table[0]):
        key, cur = _header(name)
        if key and key not in index:
            index[key] = i
            currency = cur or currency
    if "spend" not in index:
        raise ValueError(f"{path}: no amount spent column; found: {', '.join(table[0])}")
    rows = []
    for line, cells in enumerate(table[1:], 2):
        row = {k: cells[i].strip() if i < len(cells) else "" for k, i in index.items()}
        for key in SUMS:
            if key in row:
                try:
                    row[key] = parse_number(row[key])
                except ValueError as e:
                    raise ValueError(f"{path}, row {line}, {key}: {e}") from None
        rows.append(row)
    return rows, currency, set(index)


def summarize(paths, level="campaign"):
    """Group rows by level and result type. Returns (rows, currency)."""
    groups, currencies = {}, set()
    for path in paths:
        rows, currency, columns = read(path)
        if level not in columns:
            raise ValueError(f"{path}: no {level} name column, export the report at that level")
        currencies.add(currency)
        for row in rows:
            if not row[level]:  # Ads Manager's own totals row has no name
                continue
            if not any(row.get(k) for k in SUMS):  # nothing was delivered in this period
                continue
            names = tuple(row.get(n, "") for n in LEVELS[: LEVELS.index(level) + 1])
            total = groups.setdefault(names + (_result_type(row.get("result_type", "")),), dict.fromkeys(SUMS))
            for key in SUMS:
                if row.get(key) is not None:
                    total[key] = (total[key] or 0) + row[key]
    if len(currencies) > 1:
        raise ValueError("files use different currencies: " + ", ".join(sorted(c or "unknown" for c in currencies)))

    def ratio(a, b, times=1):
        return round(a / b * times, 2) if a is not None and b else None

    out = []
    for key, t in groups.items():
        row = dict(zip(LEVELS[: LEVELS.index(level) + 1], key))
        row["result_type"] = key[-1]
        for name in SUMS:
            row[name] = None if t[name] is None else round(t[name], 2)
        row["cost_per_result"] = ratio(t["spend"], t["results"])
        row["ctr_link_%"] = ratio(t["link_clicks"], t["impressions"], 100)
        row["cpm"] = ratio(t["spend"], t["impressions"], 1000)
        out.append(row)
    out.sort(key=lambda r: -(r["spend"] or 0))
    return out, currencies.pop() if currencies else ""
