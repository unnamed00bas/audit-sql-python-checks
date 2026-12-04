-- Проверка 2. Конфликты разделения полномочий (SoD).
-- Риск: один пользователь замыкает на себе несовместимые операции.
-- Критерий: матрица несовместимых ролей sod_matrix.
SELECT r1.account_id AS object,
       'Роли ' || m.role_a || ' и ' || m.role_b || ': ' || m.reason AS description,
       'Высокая' AS severity
FROM account_roles r1
JOIN account_roles r2 ON r2.account_id = r1.account_id
JOIN sod_matrix m ON m.role_a = r1.role AND m.role_b = r2.role
JOIN app_accounts a ON a.account_id = r1.account_id
WHERE a.active = 1
ORDER BY r1.account_id, m.role_a, m.role_b;
