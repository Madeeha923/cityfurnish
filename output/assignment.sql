-- SQLite dialect. Run after loading customers.txt, rentals.txt, payments.txt as tables.
-- Part A1: month-wise new rentals and successful cash collected.
WITH rm AS (
  SELECT strftime('%Y-%m', start_date) AS month, COUNT(*) AS new_rentals
  FROM rentals WHERE start_date IS NOT NULL GROUP BY 1
), pm AS (
  SELECT strftime('%Y-%m', payment_date) AS month, SUM(amount) AS successful_revenue
  FROM payments WHERE lower(trim(status))='success' AND payment_date IS NOT NULL GROUP BY 1
), months AS (SELECT month FROM rm UNION SELECT month FROM pm)
SELECT m.month, coalesce(r.new_rentals,0) AS new_rentals,
       coalesce(p.successful_revenue,0) AS successful_revenue
FROM months m LEFT JOIN rm r USING(month) LEFT JOIN pm p USING(month) ORDER BY m.month;

-- Part A2: cohort denominator is every customer signup in that month, including
-- customers with no rentals. Numerator requires >=1 rental and all rentals closed
-- with an end date on/before the exact three-calendar-month deadline.
WITH per_customer AS (
 SELECT c.customer_id, strftime('%Y-%m',c.signup_date) AS cohort_month,
        CASE WHEN COUNT(r.rental_id)>0
          AND SUM(CASE WHEN lower(trim(r.status))='closed' AND r.end_date IS NOT NULL
                        AND date(r.end_date)<=date(c.signup_date,'+3 months') THEN 0 ELSE 1 END)=0
          THEN 1 ELSE 0 END AS qualifies
 FROM customers c LEFT JOIN rentals r ON r.customer_id=c.customer_id
 WHERE c.signup_date IS NOT NULL
 GROUP BY c.customer_id, c.signup_date
)
SELECT cohort_month, COUNT(*) AS customers, SUM(qualifies) AS qualifying_customers,
       ROUND(100.0*SUM(qualifies)/COUNT(*),2) AS pct_closed_all_within_3_months
FROM per_customer GROUP BY cohort_month ORDER BY cohort_month;

-- Part A3: payment success rate uses payment rows; rental duration uses completed
-- rentals only because active rentals have no observed end date.
WITH p AS (
 SELECT c.channel, COUNT(*) AS total_payments,
        SUM(CASE WHEN lower(trim(p.status))='success' THEN 1 ELSE 0 END) AS successful_payments,
        ROUND(100.0*SUM(CASE WHEN lower(trim(p.status))='success' THEN 1 ELSE 0 END)/COUNT(*),2) AS success_rate_pct
 FROM customers c JOIN rentals r ON r.customer_id=c.customer_id
 JOIN payments p ON p.rental_id=r.rental_id GROUP BY c.channel
), d AS (
 SELECT c.channel, ROUND(AVG(julianday(r.end_date)-julianday(r.start_date)),2) AS avg_completed_rental_days
 FROM customers c JOIN rentals r ON r.customer_id=c.customer_id
 WHERE lower(trim(r.status))='closed' AND r.start_date IS NOT NULL AND r.end_date IS NOT NULL
 GROUP BY c.channel
)
SELECT p.channel,p.total_payments,p.successful_payments,p.success_rate_pct,d.avg_completed_rental_days
FROM p LEFT JOIN d USING(channel) ORDER BY p.success_rate_pct DESC;
