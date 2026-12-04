"""Сверка полноты и целостности выгрузок перед запуском проверок.

Если выгрузка неполная, результаты проверок нельзя считать надежными, поэтому запуск останавливается.
"""
import sqlite3

# (описание, запрос, возвращающий нарушающие строки)
RULES = [
    ("Дубли идентификаторов учетных записей",
     "SELECT account_id FROM app_accounts GROUP BY account_id HAVING COUNT(*) > 1"),
    ("Дубли идентификаторов платежей",
     "SELECT payment_id FROM payments GROUP BY payment_id HAVING COUNT(*) > 1"),
    ("Роли учетных записей, которых нет в справочнике ролей",
     "SELECT ar.account_id || ':' || ar.role FROM account_roles ar LEFT JOIN role_catalog rc ON rc.role = ar.role WHERE rc.role IS NULL"),
    ("Роли для несуществующих учетных записей",
     "SELECT ar.account_id FROM account_roles ar LEFT JOIN app_accounts a ON a.account_id = ar.account_id WHERE a.account_id IS NULL"),
    ("Платежи с неизвестным создателем или согласующим",
     "SELECT p.payment_id FROM payments p WHERE p.created_by NOT IN (SELECT account_id FROM app_accounts) OR p.approved_by NOT IN (SELECT account_id FROM app_accounts)"),
    ("Платежи с неизвестным контрагентом",
     "SELECT p.payment_id FROM payments p WHERE p.vendor_id NOT IN (SELECT vendor_id FROM vendors)"),
    ("Платежи без суммы или с неположительной суммой",
     "SELECT payment_id FROM payments WHERE amount IS NULL OR amount <= 0"),
    ("Уволенные сотрудники без даты увольнения",
     "SELECT emp_id FROM hr_employees WHERE status = 'terminated' AND termination_date IS NULL"),
]


def check(con: sqlite3.Connection):
    problems = []
    for title, sql in RULES:
        rows = [r[0] for r in con.execute(sql).fetchall()]
        if rows:
            problems.append(f"{title}: {', '.join(map(str, rows[:5]))}" + (" и другие" if len(rows) > 5 else ""))
    return problems
