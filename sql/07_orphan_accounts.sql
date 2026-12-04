-- Проверка 7. Активные неслужебные учетные записи без сотрудника в кадровых данных.
-- Риск: учетная запись без ответственного владельца.
-- Критерий: у каждой неслужебной записи есть действующий сотрудник.
SELECT a.account_id AS object,
       'Логин ' || a.login || ': сотрудник в кадровых данных не найден или не действующий' AS description,
       'Средняя' AS severity
FROM app_accounts a
LEFT JOIN hr_employees e ON e.emp_id = a.emp_id
WHERE a.active = 1
  AND a.is_service = 0
  AND (e.emp_id IS NULL OR e.status <> 'active')
  AND a.account_id NOT IN (
        SELECT a2.account_id FROM app_accounts a2
        JOIN hr_employees e2 ON e2.emp_id = a2.emp_id AND e2.status = 'terminated')
ORDER BY a.account_id;
