-- Проверка 1. Уволенные сотрудники с активной учетной записью.
-- Риск: доступ к системе у лица, прекратившего трудовые отношения.
-- Критерий: учетная запись заблокирована не позднее даты увольнения.
-- Серьезность: высокая, если был вход после даты увольнения, иначе средняя.
SELECT a.account_id AS object,
       'Уволен ' || e.termination_date || ', учетная запись активна, последний вход ' || a.last_login AS description,
       CASE WHEN a.last_login > e.termination_date THEN 'Высокая' ELSE 'Средняя' END AS severity
FROM hr_employees e
JOIN app_accounts a ON a.emp_id = e.emp_id
WHERE e.status = 'terminated'
  AND a.active = 1
ORDER BY a.account_id;
