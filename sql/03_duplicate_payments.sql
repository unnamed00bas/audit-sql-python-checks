-- Проверка 3. Возможные дубли платежей.
-- Риск: повторная оплата одного обязательства.
-- Критерий: один контрагент, одна сумма, даты в пределах 3 дней.
SELECT p1.payment_id || ' / ' || p2.payment_id AS object,
       'Контрагент ' || p1.vendor_id || ', сумма ' || p1.amount || ', даты ' || p1.payment_date || ' и ' || p2.payment_date AS description,
       'Средняя' AS severity
FROM payments p1
JOIN payments p2
  ON p1.vendor_id = p2.vendor_id
 AND p1.amount = p2.amount
 AND p1.payment_id < p2.payment_id
 AND ABS(julianday(p1.payment_date) - julianday(p2.payment_date)) <= 3
ORDER BY p1.payment_id;
