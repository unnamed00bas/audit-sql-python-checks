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

N_EMP = 4800
N_SERVICE = 24
N_VENDORS = 420
N_PAYMENTS = 4180
N_TERMINATED = 62
N_TERM_ACTIVE = 9          # of them, 4 with login after termination
N_TERM_ACTIVE_HIGH = 4
N_DORMANT = 46
N_ORPHAN = 4
N_SOD = 17                 # 8 vendor+L1, 6 creator+L1, 3 admin+L1
N_DUP_PAIRS = 9
N_OVER_LIMIT = 7
N_SELF_APPROVED = 8


def write(name, header, rows):
    DATA.mkdir(exist_ok=True)
    with open(DATA / name, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def aid(i):
    return f"A{i:04d}"


def eid(i):
    return f"E{i:04d}"


def main():
    rnd = random.Random(2026)
    employees, accounts, account_roles = [], [], []

    # Role pools (non-overlapping, no accidental SoD)
    creator_ids = list(range(1, 281))            # 280 creators
    approver_l1_ids = list(range(281, 401))      # 120 L1
    approver_l2_ids = list(range(401, 421))      # 20 L2
    vendor_ids = list(range(421, 461))           # 40 vendor editors
    # reserved blocks later: 100-145 dormant (must stay VIEWER, active, not terminated)
    # 200-216 SoD (roles assigned separately)
    reserved = set(range(100, 146)) | set(range(200, 217))
    # terminated use 4700-4761

    def base_role(i):
        if i in creator_ids:
            return "PAYMENT_CREATOR"
        if i in approver_l1_ids:
            return "PAYMENT_APPROVER_L1"
        if i in approver_l2_ids:
            return "PAYMENT_APPROVER_L2"
        if i in vendor_ids:
            return "VENDOR_EDITOR"
        return "VIEWER"

    for i in range(1, N_EMP + 1):
        dept = rnd.choice(DEPARTMENTS)
        employees.append([eid(i), f"Сотрудник {i:04d}", dept, f"Специалист {dept.lower()}", "active", ""])
        last = AS_OF - timedelta(days=rnd.randint(0, 40))
        accounts.append([aid(i), eid(i), f"user{i:04d}", 0, 1, last.isoformat(), "2024-01-15"])
        account_roles.append([aid(i), base_role(i)])

    for i in range(1, N_SERVICE + 1):
        accounts.append([f"S{i:03d}", "", f"svc_{i:02d}", 1, 1, AS_OF.isoformat(), "2024-02-01"])
        account_roles.append([f"S{i:03d}", "DB_ADMIN" if i <= 6 else "VIEWER"])

    # Orphans: active non-service accounts without an employee
    for i in range(1, N_ORPHAN + 1):
        accounts.append([f"X{i:03d}", "", f"legacy_user_{i:02d}", 0, 1,
                         (AS_OF - timedelta(days=10 + i)).isoformat(), "2022-05-10"])
        account_roles.append([f"X{i:03d}", "VIEWER"])

    # --- Planted deviations ---
    # 1. Terminated employees: E4700-E4761
    term_ids = list(range(4700, 4700 + N_TERMINATED))  # 4700..4761
    # last 9 are active; last 4 of those have login after termination
    term_active = term_ids[-N_TERM_ACTIVE:]            # 4753-4761
    term_high = term_active[-N_TERM_ACTIVE_HIGH:]      # 4758-4761
    term_medium = [i for i in term_active if i not in term_high]
    term_blocked = [i for i in term_ids if i not in term_active]

    for i, emp_i in enumerate(term_ids):
        term_date = date(2026, 1, 8) + timedelta(days=(i * 2) % 70)
        row = next(e for e in employees if e[0] == eid(emp_i))
        row[4], row[5] = "terminated", term_date.isoformat()
        acc = next(a for a in accounts if a[1] == eid(emp_i))
        if emp_i in term_blocked:
            acc[4] = 0
            acc[5] = term_date.isoformat()
        elif emp_i in term_high:
            acc[4] = 1
            acc[5] = (term_date + timedelta(days=6 + (emp_i % 5))).isoformat()
        else:
            acc[4] = 1
            acc[5] = term_date.isoformat()  # login on termination date -> medium

    # Keep a known blocked example for tests: E4700 / A4700
    KNOWN_BLOCKED_ACC = aid(term_blocked[0])
    KNOWN_HIGH_ACC = aid(term_high[0])

    # 2. SoD conflicts
    # Clear reserved 200-216 and assign conflicting pairs
    account_roles[:] = [r for r in account_roles if not (r[0].startswith("A") and 200 <= int(r[0][1:]) <= 216)]
    sod_vendor_l1 = list(range(200, 208))   # 8
    sod_creator_l1 = list(range(208, 214))  # 6
    for i in sod_vendor_l1:
        account_roles.append([aid(i), "VENDOR_EDITOR"])
        account_roles.append([aid(i), "PAYMENT_APPROVER_L1"])
    for i in sod_creator_l1:
        account_roles.append([aid(i), "PAYMENT_CREATOR"])
        account_roles.append([aid(i), "PAYMENT_APPROVER_L1"])
    # 3 service admins also approve payments
    for i in (1, 2, 3):
        account_roles.append([f"S{i:03d}", "PAYMENT_APPROVER_L1"])

    # 3. Dormant accounts A0100-A0145 (not terminated)
    for i in range(100, 100 + N_DORMANT):
        acc = next(a for a in accounts if a[0] == aid(i))
        acc[5] = (AS_OF - timedelta(days=100 + (i % 40))).isoformat()
        # stay VIEWER, active

    # Vendors
    vendor_editors_acc = [aid(i) for i in vendor_ids]
    vendors = []
    for i in range(1, N_VENDORS + 1):
        vendors.append([f"V{i:03d}", f"Контрагент {i:03d}", f"77{80000000 + i}",
                        rnd.choice(vendor_editors_acc),
                        (date(2025, 1, 1) + timedelta(days=rnd.randint(0, 400))).isoformat()])

    creators_acc = [aid(i) for i in creator_ids if i not in reserved and i not in term_ids]
    approvers_l1_acc = [aid(i) for i in approver_l1_ids if i not in reserved and i not in term_ids]
    # enough clean approvers
    assert len(creators_acc) > 50 and len(approvers_l1_acc) > 20

    payments = []
    used_keys = set()  # (vendor, amount, day_bucket) to avoid accidental dups in 3-day window

    def add_payment(vendor, amount, d, created, approved):
        payments.append([f"P{len(payments)+1:05d}", vendor, amount, d, created, approved, "paid"])

    # Regular unique payments
    target_regular = N_PAYMENTS  # total including planted will be a bit higher; we fill regular first
    # We'll generate N_PAYMENTS regular unique, then add planted extras (dups, over, self, recurring)
    i = 0
    while len(payments) < N_PAYMENTS:
        i += 1
        d = date(2026, 1, 5) + timedelta(days=rnd.randint(0, 80))
        vendor = f"V{rnd.randint(1, N_VENDORS):03d}"
        amount = rnd.randrange(10_000, 250_000, 100)
        if 261_000 <= amount < 262_000:
            amount += 1_300
        # unique in 3-day window: use day number // 3 as bucket
        bucket = (d - date(2026, 1, 1)).days // 3
        key = (vendor, amount, bucket)
        if key in used_keys:
            continue
        used_keys.add(key)
        add_payment(vendor, amount, d.isoformat(), rnd.choice(creators_acc), rnd.choice(approvers_l1_acc))

    assert len(payments) == N_PAYMENTS

    # Remove accidental pairs in a 3-day window (bucket edges can collide).
    def dup_pairs(rows):
        out = []
        by_ven_amt = {}
        for rec in rows:
            by_ven_amt.setdefault((rec[1], rec[2]), []).append(rec)
        for group in by_ven_amt.values():
            group = sorted(group, key=lambda r: r[3])
            for i, a in enumerate(group):
                da = date.fromisoformat(a[3])
                for b in group[i+1:]:
                    db = date.fromisoformat(b[3])
                    if abs((da - db).days) <= 3:
                        out.append((a, b))
                    else:
                        break
        return out

    for a, b in dup_pairs(payments):
        # bump amount of the later payment out of collision
        b[2] = int(b[2]) + 17

    assert not dup_pairs(payments), "accidental duplicates remain"

    # Monthly recurring (correct, check 3 must not flag): same vendor+amount, 30 days apart
    add_payment("V009", 150_000, "2026-01-15", creators_acc[0], approvers_l1_acc[0])
    add_payment("V009", 150_000, "2026-02-15", creators_acc[0], approvers_l1_acc[0])
    add_payment("V009", 150_000, "2026-03-15", creators_acc[0], approvers_l1_acc[0])
    RECURRING_VENDOR = "V009"

    # Duplicate pairs (dates within 3 days, unique amounts)
    dup_specs = [
        ("V015", 187_300, "2026-02-03", "2026-02-05"),
        ("V022", 96_400, "2026-03-09", "2026-03-09"),
        ("V031", 214_700, "2026-01-18", "2026-01-20"),
        ("V044", 73_200, "2026-02-21", "2026-02-22"),
        ("V058", 128_900, "2026-03-02", "2026-03-04"),
        ("V063", 55_600, "2026-01-27", "2026-01-27"),
        ("V071", 199_100, "2026-02-11", "2026-02-13"),
        ("V080", 88_800, "2026-03-18", "2026-03-19"),
        ("V091", 142_000, "2026-01-09", "2026-01-11"),
    ]
    assert len(dup_specs) == N_DUP_PAIRS
    for vendor, amount, d1, d2 in dup_specs:
        add_payment(vendor, amount, d1, creators_acc[1], approvers_l1_acc[1])
        add_payment(vendor, amount, d2, creators_acc[2], approvers_l1_acc[2])

    # Over limit: L1 approves above 500_000
    over_amounts = [640_000, 720_000, 810_000, 550_000, 905_000, 675_000, 1_200_000]
    assert len(over_amounts) == N_OVER_LIMIT
    for i, amount in enumerate(over_amounts):
        d = (date(2026, 2, 2) + timedelta(days=i * 3)).isoformat()
        add_payment(f"V{100+i:03d}", amount, d, creators_acc[3], approvers_l1_acc[3 + i])

    # Self-approved: creator == approver, using SoD creator+L1 accounts
    self_acc = [aid(i) for i in sod_creator_l1] + [aid(sod_creator_l1[0]), aid(sod_creator_l1[1])]
    self_acc = self_acc[:N_SELF_APPROVED]
    for i, acc in enumerate(self_acc):
        d = (date(2026, 2, 8) + timedelta(days=i * 2)).isoformat()
        add_payment(f"V{120+i:03d}", 40_000 + i * 1500, d, acc, acc)

    write("hr_employees.csv", ["emp_id", "full_name", "department", "position", "status", "termination_date"], employees)
    write("app_accounts.csv", ["account_id", "emp_id", "login", "is_service", "active", "last_login", "created_at"], accounts)
    write("account_roles.csv", ["account_id", "role"], sorted(set(map(tuple, account_roles))))
    write("role_catalog.csv", ["role", "description", "approval_limit"], [[r, d, l] for r, (d, l) in ROLES.items()])
    write("sod_matrix.csv", ["role_a", "role_b", "reason"], SOD)
    write("vendors.csv", ["vendor_id", "name", "tax_id", "created_by", "created_date"], vendors)
    write("payments.csv", ["payment_id", "vendor_id", "amount", "payment_date", "created_by", "approved_by", "status"], payments)

    # Stash known ids for tests via a tiny sidecar? Tests import PLANTED and constants.
    global KNOWN
    KNOWN = {
        "blocked_account": KNOWN_BLOCKED_ACC,
        "high_severity_account": KNOWN_HIGH_ACC,
        "recurring_vendor": RECURRING_VENDOR,
    }


PLANTED = {
    "01_terminated_active_accounts": N_TERM_ACTIVE,  # 9
    "02_sod_conflicts": N_SOD,                       # 17
    "03_duplicate_payments": N_DUP_PAIRS,            # 9
    "04_over_limit_approvals": N_OVER_LIMIT,         # 7
    "05_self_approved_payments": N_SELF_APPROVED,    # 8
    "06_dormant_accounts": N_DORMANT,                # 46
    "07_orphan_accounts": N_ORPHAN,                  # 4
}

# Filled in main()
KNOWN = {
    "blocked_account": "A4700",
    "high_severity_account": "A4758",
    "recurring_vendor": "V009",
}


if __name__ == "__main__":
    main()
    print("PLANTED", PLANTED)
    print("KNOWN", KNOWN)
    for name in ("hr_employees.csv", "app_accounts.csv", "account_roles.csv", "payments.csv", "vendors.csv"):
        path = DATA / name
        print(name, sum(1 for _ in open(path, encoding="utf-8")) - 1)
