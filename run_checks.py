"""Запускает SQL-проверки на выгрузках из data/ и формирует реестр отклонений.

Загрузка идет во временную базу SQLite в памяти, поэтому исходные файлы не меняются.
Результат: deviations_register.csv (идентификатор, проверка, объект, описание, серьезность, статус).
Повторный запуск на тех же данных дает тот же реестр.
"""
import csv
import sqlite3
import sys
from pathlib import Path

import data_quality

ROOT = Path(__file__).parent
AS_OF = "2026-03-31"
TABLES = {
    "hr_employees": "emp_id TEXT, full_name TEXT, department TEXT, position TEXT, status TEXT, termination_date TEXT",
    "app_accounts": "account_id TEXT, emp_id TEXT, login TEXT, is_service INTEGER, active INTEGER, last_login TEXT, created_at TEXT",
    "account_roles": "account_id TEXT, role TEXT",
    "role_catalog": "role TEXT, description TEXT, approval_limit INTEGER",
    "sod_matrix": "role_a TEXT, role_b TEXT, reason TEXT",
    "vendors": "vendor_id TEXT, name TEXT, tax_id TEXT, created_by TEXT, created_date TEXT",
    "payments": "payment_id TEXT, vendor_id TEXT, amount INTEGER, payment_date TEXT, created_by TEXT, approved_by TEXT, status TEXT",
}


def load_db(data_dir=ROOT / "data"):
    con = sqlite3.connect(":memory:")
    for table, ddl in TABLES.items():
        con.execute(f"CREATE TABLE {table} ({ddl})")
        with open(Path(data_dir) / f"{table}.csv", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader)
            rows = [[None if v == "" else v for v in row] for row in reader]
        marks = ",".join("?" * len(TABLES[table].split(",")))
        con.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
    return con


def run_all(con, sql_dir=ROOT / "sql", as_of=AS_OF):
    register = []
    for path in sorted(Path(sql_dir).glob("*.sql")):
        check = path.stem
        cur = con.execute(path.read_text(encoding="utf-8"), {"as_of": as_of})
        for i, (obj, desc, severity) in enumerate(cur.fetchall(), start=1):
            register.append({"id": f"{check[:2]}-{i:02d}", "check": check, "object": obj,
                             "description": desc, "severity": severity, "status": "Открыто"})
    return register


def write_register(register, path=ROOT / "deviations_register.csv"):
    fields = ["id", "check", "object", "description", "severity", "status"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(register)


def main():
    con = load_db()
    problems = data_quality.check(con)
    if problems:
        print("Выгрузки не прошли сверку, проверки не запущены:")
        for p in problems:
            print(" -", p)
        return 1
    print("Сверка выгрузок пройдена.")
    register = run_all(con)
    write_register(register)
    by_check = {}
    for r in register:
        by_check[r["check"]] = by_check.get(r["check"], 0) + 1
    for check, n in by_check.items():
        print(f"{check}: {n}")
    print(f"Всего отклонений: {len(register)}. Реестр: deviations_register.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
