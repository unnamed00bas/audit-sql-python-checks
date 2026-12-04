-- Проверка 6. Неиспользуемые активные учетные записи.
-- Риск: забытые учетные записи как точка несанкционированного доступа.
-- Критерий: вход не реже, чем раз в 90 дней. Служебные записи в проверку не входят.
SELECT account_id AS object,
       'Последний вход ' || last_login || ' (' || CAST(julianday(:as_of) - julianday(last_login) AS INTEGER) || ' дней назад)' AS description,
       'Низкая' AS severity
FROM app_accounts
WHERE active = 1
  AND is_service = 0
  AND julianday(:as_of) - julianday(last_login) > 90
ORDER BY account_id;
