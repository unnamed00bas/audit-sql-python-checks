"""Генерация синтетических выгрузок для проверок. Данные вымышленные, генерация детерминированная.

В данные заложены известные отклонения (см. PLANTED в конце файла), чтобы тесты могли
проверить, что каждая проверка находит ровно то, что заложено.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
AS_OF = date(2026, 3, 31)
DEPARTMENTS = ["Закупки", "Финансы", "Склад", "ИТ", "Бухгалтерия", "Логистика"]
ROLES = {
    # роль: (описание, лимит согласования платежа, 0 если роль не согласует)
    "PAYMENT_CREATOR": ("Создание платежа", 0),
    "PAYMENT_APPROVER_L1": ("Согласование платежа до 500 000", 500_000),
    "PAYMENT_APPROVER_L2": ("Согласование платежа до 3 000 000", 3_000_000),
    "VENDOR_EDITOR": ("Создание и изменение контрагента", 0),
    "VIEWER": ("Просмотр отчетов", 0),
    "DB_ADMIN": ("Администрирование базы данных", 0),
}
SOD = [
    ("VENDOR_EDITOR", "PAYMENT_APPROVER_L1", "Создание контрагента и согласование платежа ему"),
    ("VENDOR_EDITOR", "PAYMENT_APPROVER_L2", "Создание контрагента и согласование платежа ему"),
    ("PAYMENT_CREATOR", "PAYMENT_APPROVER_L1", "Создание и согласование одного платежа"),
    ("PAYMENT_CREATOR", "PAYMENT_APPROVER_L2", "Создание и согласование одного платежа"),
    ("DB_ADMIN", "PAYMENT_APPROVER_L1", "Администратор БД согласует платежи"),
    ("DB_ADMIN", "PAYMENT_APPROVER_L2", "Администратор БД согласует платежи"),
]


def write(name, header, rows):
    DATA.mkdir(exist_ok=True)
    with open(DATA / name, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    rnd = random.Random(2026)
    employees, accounts, account_roles = [], [], []

    creators = ["A001", "A003", "A005", "A007", "A008", "A009", "A013", "A015"]
    approvers_l1 = ["A002", "A006", "A012", "A014", "A016", "A018", "A024", "A026"]
    approvers_l2 = ["A010", "A020"]
    vendor_editors = ["A004", "A017"]

    # 1. Сотрудники и учетные записи (50 сотрудников, 5 служебных, 1 запись без сотрудника)
    for i in range(1, 51):
        emp = f"E{i:03d}"
        dept = rnd.choice(DEPARTMENTS)
        employees.append([emp, f"Сотрудник {i:03d}", dept, f"Специалист {dept.lower()}", "active", ""])
        acc = f"A{i:03d}"
        last = AS_OF - timedelta(days=rnd.randint(0, 40))
        accounts.append([acc, emp, f"user{i:03d}", 0, 1, last.isoformat(), "2024-01-15"])
        if acc in creators:
            role = "PAYMENT_CREATOR"
        elif acc in approvers_l1:
            role = "PAYMENT_APPROVER_L1"
        elif acc in approvers_l2:
            role = "PAYMENT_APPROVER_L2"
        elif acc in vendor_editors:
            role = "VENDOR_EDITOR"
        else:
            role = "VIEWER"
        account_roles.append([acc, role])

    for i in range(1, 6):
        accounts.append([f"S{i:03d}", "", f"svc_{i:02d}", 1, 1, AS_OF.isoformat(), "2024-02-01"])
        account_roles.append([f"S{i:03d}", "VIEWER"])
    accounts.append(["A900", "", "legacy_user", 0, 1, (AS_OF - timedelta(days=20)).isoformat(), "2022-05-10"])
    account_roles.append(["A900", "VIEWER"])

    # 2. Заложенные отклонения
    # 2.1 Уволенные с активной учетной записью (3)
    for emp, term, login in (("E031", "2026-01-12", "2026-01-12"), ("E032", "2026-02-02", "2026-03-10"), ("E033", "2026-03-20", "2026-03-20")):
        row = next(e for e in employees if e[0] == emp)
        row[4], row[5] = "terminated", term
        acc = next(a for a in accounts if a[1] == emp)
        acc[5] = login
    # 2.2 Уволенный с заблокированной учетной записью (корректный случай)
    row = next(e for e in employees if e[0] == "E034")
    row[4], row[5] = "terminated", "2026-02-15"
    next(a for a in accounts if a[1] == "E034")[4] = 0

    # 2.3 Конфликты SoD (3 учетных записи с конфликтующими ролями)
    account_roles = [r for r in account_roles if r[0] not in ("A011", "A022")]
    account_roles += [["A011", "PAYMENT_APPROVER_L1"], ["A011", "VENDOR_EDITOR"]]
    account_roles += [["A022", "PAYMENT_APPROVER_L1"], ["A022", "PAYMENT_CREATOR"]]
    account_roles += [["S001", "DB_ADMIN"], ["S001", "PAYMENT_APPROVER_L1"]]

    # 2.4 Неактивные пользователи (4 записи без входа более 90 дней)
    for acc in ("A040", "A041", "A042", "A043"):
        next(a for a in accounts if a[0] == acc)[5] = (AS_OF - timedelta(days=120 + int(acc[-1]) * 10)).isoformat()

    # 3. Контрагенты и платежи
    vendors = []
    for i in range(1, 31):
        vendors.append([f"V{i:03d}", f"Контрагент {i:03d}", f"77{rnd.randint(10000000, 99999999)}",
                        rnd.choice(vendor_editors), (date(2025, 1, 1) + timedelta(days=rnd.randint(0, 300))).isoformat()])
    # контрагент, созданный A011 (у которой конфликт SoD), и платеж ему, согласованный ею же
    vendors.append(["V031", "Контрагент 031", "7712345678", "A011", "2026-02-10"])

    payments = []
    for i in range(1, 196):
        d = date(2026, 1, 5) + timedelta(days=rnd.randint(0, 80))
        amount = rnd.randrange(10_000, 250_000, 100)
        payments.append([f"P{i:04d}", f"V{rnd.randint(1, 30):03d}", amount, d.isoformat(),
                         rnd.choice(creators), rnd.choice(approvers_l1), "paid"])
    n = len(payments)

    def add(vendor, amount, d, created, approved):
        nonlocal n
        n += 1
        payments.append([f"P{n:04d}", vendor, amount, d, created, approved, "paid"])

    # дубли (2 пары): тот же контрагент и сумма, дата в пределах 3 дней
    add("V005", 187_300, "2026-02-03", "A007", "A012")
    add("V005", 187_300, "2026-02-05", "A008", "A014")
    add("V012", 96_400, "2026-03-09", "A001", "A016")
    add("V012", 96_400, "2026-03-09", "A001", "A016")
    # платеж выше лимита роли (2): L1 согласует более 500 000
    add("V020", 640_000, "2026-02-18", "A005", "A006")
    add("V021", 780_000, "2026-03-12", "A009", "A024")
    # регулярные платежи с интервалом в месяц (корректные, проверка 3 их не находит)
    add("V009", 150_000, "2026-01-15", "A003", "A002")
    add("V009", 150_000, "2026-02-15", "A003", "A002")
    # самосогласование (2)
    add("V031", 210_000, "2026-02-12", "A011", "A011")
    add("V008", 45_000, "2026-03-02", "A022", "A022")
    assert n == 205

    write("hr_employees.csv", ["emp_id", "full_name", "department", "position", "status", "termination_date"], employees)
    write("app_accounts.csv", ["account_id", "emp_id", "login", "is_service", "active", "last_login", "created_at"], accounts)
    write("account_roles.csv", ["account_id", "role"], sorted(set(map(tuple, account_roles))))
    write("role_catalog.csv", ["role", "description", "approval_limit"], [[r, d, l] for r, (d, l) in ROLES.items()])
    write("sod_matrix.csv", ["role_a", "role_b", "reason"], SOD)
    write("vendors.csv", ["vendor_id", "name", "tax_id", "created_by", "created_date"], vendors)
    write("payments.csv", ["payment_id", "vendor_id", "amount", "payment_date", "created_by", "approved_by", "status"], payments)


# Что заложено в данных (ожидаемое число находок по проверкам)
PLANTED = {
    "01_terminated_active_accounts": 3,
    "02_sod_conflicts": 3,
    "03_duplicate_payments": 2,
    "04_over_limit_approvals": 2,
    "05_self_approved_payments": 2,
    "06_dormant_accounts": 4,
    "07_orphan_accounts": 1,
}

if __name__ == "__main__":
    main()
