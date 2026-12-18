-- ============================================
-- PART 1: SCHEMA (tables aur constraints)
-- ============================================

CREATE TABLE rental_customer (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    email       VARCHAR(254) NOT NULL UNIQUE,
    license_no  VARCHAR(30)  NOT NULL UNIQUE
);

CREATE TABLE rental_car (
    id          SERIAL PRIMARY KEY,
    make        VARCHAR(50)  NOT NULL,
    model       VARCHAR(50)  NOT NULL,
    plate_no    VARCHAR(15)  NOT NULL UNIQUE,
    daily_rate  NUMERIC(10,2) NOT NULL,
    status      VARCHAR(15)  NOT NULL DEFAULT 'available',
    CONSTRAINT car_rate_positive CHECK (daily_rate > 0)
);

CREATE TABLE rental_booking (
    id            SERIAL PRIMARY KEY,
    customer_id   INT NOT NULL REFERENCES rental_customer(id),
    car_id        INT NOT NULL REFERENCES rental_car(id),
    start_date    DATE NOT NULL,
    end_date      DATE NOT NULL,
    total_amount  NUMERIC(10,2) NOT NULL,
    CONSTRAINT booking_dates_valid    CHECK (end_date > start_date),
    CONSTRAINT booking_total_positive CHECK (total_amount > 0)
);

CREATE TABLE rental_payment (
    id          SERIAL PRIMARY KEY,
    booking_id  INT NOT NULL REFERENCES rental_booking(id),
    amount      NUMERIC(10,2) NOT NULL,
    method      VARCHAR(15) NOT NULL,
    paid_at     TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT payment_amount_positive CHECK (amount > 0)
);

CREATE TABLE rental_paymentcard (
    id           SERIAL PRIMARY KEY,
    card_number  VARCHAR(16) NOT NULL UNIQUE,
    holder_name  VARCHAR(100) NOT NULL,
    balance      NUMERIC(12,2) NOT NULL,
    CONSTRAINT card_balance_non_negative CHECK (balance >= 0)
);


-- ============================================
-- PART 2: QUERIES
-- ============================================

-- Rented cars aur customers
SELECT c.make, c.model, cu.name, b.start_date, b.end_date
FROM rental_booking b
JOIN rental_car c ON b.car_id = c.id
JOIN rental_customer cu ON b.customer_id = cu.id
WHERE c.status = 'rented';

-- Har car ka revenue
SELECT c.make, c.model, SUM(p.amount) AS total_revenue
FROM rental_payment p
JOIN rental_booking b ON p.booking_id = b.id
JOIN rental_car c ON b.car_id = c.id
GROUP BY c.make, c.model
ORDER BY total_revenue DESC;

-- Har customer ki bookings
SELECT cu.name, COUNT(b.id) AS total_bookings
FROM rental_customer cu
LEFT JOIN rental_booking b ON b.customer_id = cu.id
GROUP BY cu.name;

-- Card balances
SELECT holder_name, card_number, balance FROM rental_paymentcard;


-- ============================================
-- PART 3: TRANSACTIONS
-- ============================================

-- A. ROLLBACK (balance kam hai, CHECK constraint rokta hai)
BEGIN;
UPDATE rental_paymentcard
SET balance = balance - 15000
WHERE card_number = '5555555555554444';
ROLLBACK;

SELECT balance FROM rental_paymentcard WHERE card_number = '5555555555554444';

-- B. COMMIT (poori booking ek transaction mein)
BEGIN;
INSERT INTO rental_booking (customer_id, car_id, start_date, end_date, total_amount)
VALUES (1, 1, '2026-12-20', '2026-12-23', 15000);
UPDATE rental_car SET status = 'rented' WHERE id = 1;
UPDATE rental_paymentcard SET balance = balance - 15000 WHERE card_number = '4242424242424242';
INSERT INTO rental_payment (booking_id, amount, method, paid_at)
VALUES (currval(pg_get_serial_sequence('rental_booking', 'id')), 15000, 'card', now());
COMMIT;