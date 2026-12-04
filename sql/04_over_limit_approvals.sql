-- Проверка 4. Согласование платежа выше лимита роли (операция вне полномочий).
-- Риск: платеж одобрен лицом без достаточных полномочий.
-- Критерий: сумма платежа не превышает максимальный лимит ролей согласующего.
WITH limits AS (
    SELECT ar.account_id, MAX(rc.approval_limit) AS max_limit
    FROM account_roles ar
    JOIN role_catalog rc ON rc.role = ar.role
    GROUP BY ar.account_id
)
SELECT p.payment_id AS object,
       'Сумма ' || p.amount || ' выше лимита ' || IFNULL(l.max_limit, 0) || ' согласующего ' || p.approved_by AS description,
       'Высокая' AS severity
FROM payments p
LEFT JOIN limits l ON l.account_id = p.approved_by
WHERE p.amount > IFNULL(l.max_limit, 0)
ORDER BY p.payment_id;
