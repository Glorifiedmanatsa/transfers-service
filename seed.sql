-- Sample data. Dates are relative to now() so the queries always return rows.

INSERT INTO customers (full_name, email) VALUES
    ('Alice Moyo',     'alice@example.com'),
    ('Brian Ncube',    'brian@example.com'),
    ('Chipo Dube',     'chipo@example.com'),
    ('Dumisani Sibanda','dumisani@example.com');  -- never sends a transfer

-- ids are assigned 1..5 in this order
INSERT INTO recipients (customer_id, full_name, account_number) VALUES
    (1, 'Tendai Moyo',    'ACC-1001'),
    (1, 'Rudo Moyo',      'ACC-1002'),
    (2, 'Farai Ncube',    'ACC-2001'),
    (3, 'Nyasha Dube',    'ACC-3001'),
    (3, 'Tafara Dube',    'ACC-3002');

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    -- older months
    (1, 1, 100.00,  3.00, 103.00, 'PAID',      now() - interval '45 days'),
    (2, 3, 250.00,  7.50, 257.50, 'PAID',      now() - interval '40 days'),
    (3, 4, 20.00,   2.00,  22.00, 'FAILED',    now() - interval '35 days'),
    -- this month
    (1, 1, 500.00, 15.00, 515.00, 'PAID',      date_trunc('month', now()) + interval '1 hour'),
    (1, 2, 50.00,   2.00,  52.00, 'CANCELLED', date_trunc('month', now()) + interval '2 hours'),
    (2, 3, 1000.00,30.00,1030.00, 'PAID',      date_trunc('month', now()) + interval '3 hours'),
    (3, 4, 80.00,   2.40,  82.40, 'PAID',      date_trunc('month', now()) + interval '4 hours'),
    (3, 5, 10.00,   2.00,  12.00, 'FAILED',    date_trunc('month', now()) + interval '5 hours'),
    -- pending: three older than 1 hour, two recent
    (1, 2, 150.00,  4.50, 154.50, 'PENDING',   now() - interval '5 hours'),
    (2, 3, 300.00,  9.00, 309.00, 'PENDING',   now() - interval '2 hours'),
    (3, 5, 75.00,   2.25,  77.25, 'PENDING',   now() - interval '90 minutes'),
    (1, 1, 60.00,   2.00,  62.00, 'PENDING',   now() - interval '10 minutes'),
    (2, 3, 200.00,  6.00, 206.00, 'PENDING',   now() - interval '5 minutes');
