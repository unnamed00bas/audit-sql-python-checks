import csv
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import data_quality  # noqa: E402
import gen_data  # noqa: E402
import run_checks  # noqa: E402


class ChecksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gen_data.main()
        cls.con = run_checks.load_db()
        cls.register = run_checks.run_all(cls.con)

    def count(self, check):
        return sum(1 for r in self.register if r["check"] == check)

    def test_each_check_finds_planted_deviations(self):
        for check, expected in gen_data.PLANTED.items():
            with self.subTest(check=check):
                self.assertEqual(self.count(check), expected)

    def test_blocked_account_of_terminated_is_not_reported(self):
        objects = {r["object"] for r in self.register if r["check"].startswith("01_")}
        self.assertNotIn(gen_data.KNOWN["blocked_account"], objects)

    def test_monthly_recurring_payments_are_not_duplicates(self):
        objects = " ".join(r["object"] for r in self.register if r["check"].startswith("03_"))
        self.assertNotIn(gen_data.KNOWN["recurring_vendor"], objects)

    def test_severity_high_for_login_after_termination(self):
        row = next(r for r in self.register
                   if r["check"].startswith("01_") and r["object"] == gen_data.KNOWN["high_severity_account"])
        self.assertEqual(row["severity"], "Высокая")

    def test_rerun_gives_same_register(self):
        again = run_checks.run_all(run_checks.load_db())
        self.assertEqual(again, self.register)

    def test_data_quality_passes_on_clean_data(self):
        self.assertEqual(data_quality.check(self.con), [])

    def test_data_quality_detects_unknown_approver(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for f in (ROOT / "data").glob("*.csv"):
                shutil.copy(f, tmp / f.name)
            path = tmp / "payments.csv"
            with open(path, encoding="utf-8") as f:
                rows = list(csv.reader(f))
            rows[1][5] = "A9999"
            with open(path, "w", encoding="utf-8", newline="") as f:
                csv.writer(f).writerows(rows)
            problems = data_quality.check(run_checks.load_db(tmp))
            self.assertTrue(any("неизвестным" in p for p in problems))

    def test_population_sizes_are_in_thousands(self):
        self.assertGreaterEqual(len(list(self.con.execute("SELECT 1 FROM hr_employees"))), 4000)
        self.assertGreaterEqual(len(list(self.con.execute("SELECT 1 FROM payments"))), 4000)
        self.assertGreaterEqual(len(list(self.con.execute("SELECT 1 FROM app_accounts"))), 4000)


if __name__ == "__main__":
    unittest.main()
