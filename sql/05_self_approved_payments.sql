-- Проверка 5. Платежи, согласованные их создателем.
-- Риск: отсутствие независимого согласования.
-- Критерий: created_by и approved_by различаются.
SELECT payment_id AS object,
       'Платеж на ' || amount || ' создан и согласован учетной записью ' || created_by AS description,
       'Высокая' AS severity
FROM payments
WHERE created_by = approved_by
ORDER BY payment_id;
