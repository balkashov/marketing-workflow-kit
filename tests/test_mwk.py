import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from mwk import report, utm
from mwk.cli import main

EXAMPLES = Path(__file__).parent.parent / "examples"


class Numbers(unittest.TestCase):
    def test_formats(self):
        for text, want in {"1234.5": 1234.5, "1,234.50": 1234.5, "1 234,50": 1234.5,
                           "1.234,50": 1234.5, "1\u00a0234": 1234, "12,000": 12000,
                           "0,123": 0.123, "0": 0, "": None, "—": None}.items():
            self.assertEqual(report.parse_number(text), want, text)

    def test_garbage(self):
        with self.assertRaises(ValueError):
            report.parse_number("abc")


class Report(unittest.TestCase):
    def test_english(self):
        rows, currency = report.summarize([EXAMPLES / "meta_export_en.csv"])
        self.assertEqual(currency, "USD")
        self.assertEqual(len(rows), 2)  # totals row dropped
        self.assertEqual((rows[0]["spend"], rows[0]["cost_per_result"], rows[0]["ctr_link_%"], rows[0]["cpm"]),
                         (150, 5, 1.3, 7.5))

    def test_russian(self):
        rows, currency = report.summarize([EXAMPLES / "meta_export_ru.csv"])
        self.assertEqual(currency, "KZT")
        self.assertEqual(rows[0]["cost_per_result"], 1900.02)
        self.assertIsNone(rows[1]["cost_per_result"])

    def test_russian_daily_ad_export(self):
        # Column set documented at help.scananalytics.ru for a manual export.
        head = ("Дата рекламы,Название аккаунта,Идентификатор аккаунта,Название кампании,"
                "Идентификатор кампании,Название группы объявлений,Идентификатор группы объявлений,"
                "Название объявления,ID рекламы,Сумма затрат (USD),Показы,Клики по ссылке\n")
        day = "2026-12-0{},Acc,1,Кампания,2,Группа,3,Объявление,4,{},1000,20\n"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.csv"
            p.write_text(head + day.format(1, "3.50") + day.format(2, "4.50"), encoding="utf-8")
            rows, currency = report.summarize([p], "ad")
        self.assertEqual((len(rows), currency, rows[0]["ad"], rows[0]["spend"], rows[0]["cpm"]),
                         (1, "USD", "Объявление", 8, 4))

    def test_russian_campaign_export(self):
        # Header copied from a real Ads Manager export (December 2026); the data is made up.
        head = ('"Дата начала отчетности","Окончание отчетности","Название кампании","Показ кампании",'
                '"Настройка атрибуции",Результат,"Индикатор результата",Охват,Частота,"Цена за результаты",'
                '"Бюджет группы объявлений","Тип бюджета группы объявлений","Потраченная сумма (USD)",Конец,'
                'Показы,"CPM (цена за 1 000 показов) (USD)","Клики по ссылке",shop_clicks\n')
        kind = "actions:onsite_conversion.messaging_conversation_started_7d"
        rows = (f"2026-12-01,2026-12-27,Пример,active,x,10,{kind},900,1.1,2,5,Дневной,20.00,Текущие,1000,20,15,\n"
                "2026-12-01,2026-12-27,Архив,archived,x,,,0,0,,5,0,0,2026-12-07,0,0,,\n")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.csv"
            p.write_text(head + rows, encoding="utf-8")
            got, currency = report.summarize([p])
        self.assertEqual([r["campaign"] for r in got], ["Пример"])
        self.assertEqual((got[0]["result_type"], got[0]["cost_per_result"], got[0]["cpm"], currency),
                         ("messaging_conversation_started_7d", 2, 20, "USD"))

    def test_mixed_currency(self):
        with self.assertRaises(ValueError):
            report.summarize(sorted(EXAMPLES.glob("*.csv")))

    def test_missing_level(self):
        with self.assertRaises(ValueError):
            report.summarize([EXAMPLES / "meta_export_ru.csv"], "ad")

    def test_result_types_stay_apart(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.csv"
            p.write_text("Campaign name,Results,Result type,Amount spent (USD)\nA,1,leads,5\nA,9,clicks,5\n")
            self.assertEqual(len(report.summarize([p])[0]), 2)


class Utm(unittest.TestCase):
    def test_build(self):
        self.assertEqual(
            utm.build("https://example.com/p?id=1&utm_source=old#top", "Meta", "paid social", "Spring Sale"),
            "https://example.com/p?id=1&utm_source=meta&utm_medium=paid_social&utm_campaign=spring_sale#top")

    def test_macro(self):
        url = utm.build("https://example.com", "meta", "cpc", "{{campaign.name}}")
        self.assertIn("utm_campaign={{campaign.name}}", url)
        self.assertEqual(utm.check(url), [])

    def test_check(self):
        text = " ".join(utm.check("https://example.com/?utm_source=Meta&utm_medium="))
        for part in ("uppercase", "utm_medium is empty", "utm_campaign is missing"):
            self.assertIn(part, text)
        self.assertIn("after '#'", " ".join(utm.check("https://example.com/#x?utm_source=a")))

    def test_bad_url(self):
        with self.assertRaises(ValueError):
            utm.build("example.com", "a", "b", "c")


class Cli(unittest.TestCase):
    def test_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["report", str(EXAMPLES / "meta_export_en.csv")]), 0)
            self.assertEqual(main(["utm-check", "https://example.com"]), 1)
            self.assertEqual(main(["report", "missing.csv"]), 2)


if __name__ == "__main__":
    unittest.main()
