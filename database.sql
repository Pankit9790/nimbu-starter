-- The Nimbu database: 15 tables first, then made-up sample data.
-- MySQL runs this file by itself the first time the database starts.
-- Parent tables come first, because a foreign key needs its parent to exist.

-- ---------------------------------------------------------------- people

CREATE TABLE customers (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    name     VARCHAR(100) NOT NULL,
    phone    VARCHAR(15)  NOT NULL UNIQUE,
    city     VARCHAR(100) NOT NULL,
    address  VARCHAR(255) NOT NULL
);

CREATE TABLE riders (
    id     INT AUTO_INCREMENT PRIMARY KEY,
    name   VARCHAR(100) NOT NULL,
    phone  VARCHAR(15)  NOT NULL UNIQUE,
    city   VARCHAR(100) NOT NULL
);

-- One login for everyone. The role decides what they may do.
CREATE TABLE users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    email          VARCHAR(100) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,          -- never the password itself
    role           VARCHAR(20)  NOT NULL,
    customer_id    INT,                            -- filled only for customers
    rider_id       INT,                            -- filled only for riders
    CHECK (role IN ('customer', 'store', 'rider', 'support')),
    FOREIGN KEY (customer_id) REFERENCES customers (id),
    FOREIGN KEY (rider_id)    REFERENCES riders (id)
);

-- Practice money. One wallet per customer.
CREATE TABLE wallets (
    customer_id  INT PRIMARY KEY,
    balance      DECIMAL(10,2) NOT NULL,           -- money is DECIMAL, never FLOAT
    CHECK (balance >= 0),
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

-- ---------------------------------------------------------------- products and stock

CREATE TABLE products (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(200)  NOT NULL UNIQUE,
    price     DECIMAL(10,2) NOT NULL,
    category  VARCHAR(100)  NOT NULL,
    CHECK (price > 0)
);

CREATE TABLE inventory (
    product_id  INT PRIMARY KEY,
    quantity    INT NOT NULL,
    CHECK (quantity >= 0),                         -- stock can never go below zero
    FOREIGN KEY (product_id) REFERENCES products (id)
);

-- ---------------------------------------------------------------- orders

CREATE TABLE orders (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    customer_id  INT           NOT NULL,
    status       VARCHAR(20)   NOT NULL,
    total        DECIMAL(10,2) NOT NULL,
    placed_at    DATETIME      NOT NULL,
    promised_at  DATETIME      NOT NULL,
    CHECK (status IN ('placed', 'packed', 'out_for_delivery', 'delivered', 'cancelled')),
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

-- One order has many items. This is how one order can hold milk, bread and paneer.
CREATE TABLE order_items (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    order_id    INT           NOT NULL,
    product_id  INT           NOT NULL,
    quantity    INT           NOT NULL,
    price       DECIMAL(10,2) NOT NULL,            -- price of one piece ON THAT DAY
    UNIQUE (order_id, product_id),
    CHECK (quantity > 0),
    FOREIGN KEY (order_id)   REFERENCES orders (id),
    FOREIGN KEY (product_id) REFERENCES products (id)
);

CREATE TABLE payments (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    order_id  INT           NOT NULL UNIQUE,
    method    VARCHAR(20)   NOT NULL,
    amount    DECIMAL(10,2) NOT NULL,
    status    VARCHAR(20)   NOT NULL,
    CHECK (method IN ('wallet', 'cash')),
    CHECK (status IN ('paid', 'due', 'returned')),
    FOREIGN KEY (order_id) REFERENCES orders (id)
);

CREATE TABLE deliveries (
    order_id      INT PRIMARY KEY,                 -- one delivery per order
    rider_id      INT NOT NULL,
    picked_up_at  DATETIME,
    delivered_at  DATETIME,
    FOREIGN KEY (order_id) REFERENCES orders (id),
    FOREIGN KEY (rider_id) REFERENCES riders (id)
);

-- A diary of the order: every status, who set it, and when.
CREATE TABLE order_events (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    order_id     INT         NOT NULL,
    status       VARCHAR(20) NOT NULL,
    user_id      INT         NOT NULL,
    happened_at  DATETIME    NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders (id),
    FOREIGN KEY (user_id)  REFERENCES users (id)
);

-- ---------------------------------------------------------------- complaints and refunds

CREATE TABLE tickets (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    order_id     INT         NOT NULL,
    customer_id  INT         NOT NULL,
    issue_type   VARCHAR(30),                      -- filled after the model reads it
    status       VARCHAR(30) NOT NULL,
    created_at   DATETIME    NOT NULL,
    CHECK (status IN ('open', 'waiting_for_person', 'closed')),
    FOREIGN KEY (order_id)    REFERENCES orders (id),
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

CREATE TABLE ticket_messages (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id  INT         NOT NULL,
    sender     VARCHAR(20) NOT NULL,
    message    TEXT        NOT NULL,
    sent_at    DATETIME    NOT NULL,
    CHECK (sender IN ('customer', 'agent', 'support')),
    FOREIGN KEY (ticket_id) REFERENCES tickets (id)
);

CREATE TABLE refunds (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id      INT           NOT NULL,
    order_id       INT           NOT NULL,
    order_item_id  INT,                            -- empty for a late-delivery credit
    amount         DECIMAL(10,2) NOT NULL,
    reason         VARCHAR(100)  NOT NULL,
    status         VARCHAR(20)   NOT NULL,
    decided_by     VARCHAR(100),                   -- 'rules', or the email of a person
    refund_key     VARCHAR(100)  NOT NULL UNIQUE,  -- stops the same item being paid twice
    created_at     DATETIME      NOT NULL,
    CHECK (amount > 0),
    CHECK (status IN ('paid', 'waiting', 'rejected')),
    FOREIGN KEY (ticket_id)     REFERENCES tickets (id),
    FOREIGN KEY (order_id)      REFERENCES orders (id),
    FOREIGN KEY (order_item_id) REFERENCES order_items (id)
);

-- What the support agent did and why, so that we can check it later.
CREATE TABLE agent_logs (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id       INT          NOT NULL,
    prompt_version  VARCHAR(20)  NOT NULL,
    model_output    TEXT,
    rule_used       VARCHAR(100) NOT NULL,
    tokens          INT,
    time_ms         INT          NOT NULL,
    created_at      DATETIME     NOT NULL,
    FOREIGN KEY (ticket_id) REFERENCES tickets (id)
);


-- ================================================================ sample data
-- Made-up sample data. Nobody here is real.
-- Every sample login uses the same practice password: practice123

INSERT INTO customers (id, name, phone, city, address) VALUES
    (1, 'Asha Sample',  '9000000001', 'Noida', 'Flat 1, Lemon Apartments'),
    (2, 'Bilal Sample', '9000000002', 'Noida', 'Flat 2, Lemon Apartments');

INSERT INTO riders (id, name, phone, city) VALUES
    (1, 'Ravi Sample', '9000000011', 'Noida'),
    (2, 'Tara Sample', '9000000012', 'Noida');

-- This long text is the hash of practice123. Nobody can read the password from it.
SET @practice_hash = 'scrypt:32768:8:1$qTfqfYIwrQgr7dM2$2d92dd208433f40be7bad07c4f4030e8622f4e23e438d29dfb4fdc7073c689a08075f2763952eb7937b902fc37b22c00ce6bb9f993d7f8450485507ef5d2fad9';

INSERT INTO users (id, email, password_hash, role, customer_id, rider_id) VALUES
    (1, 'asha@example.com',    @practice_hash, 'customer', 1,    NULL),
    (2, 'bilal@example.com',   @practice_hash, 'customer', 2,    NULL),
    (3, 'store@example.com',   @practice_hash, 'store',    NULL, NULL),
    (4, 'rider@example.com',   @practice_hash, 'rider',    NULL, 1),
    (5, 'support@example.com', @practice_hash, 'support',  NULL, NULL);

INSERT INTO wallets (customer_id, balance) VALUES
    (1, 500.00),
    (2, 200.00);

INSERT INTO products (id, name, price, category) VALUES
    (1,  'Cow Milk 1L',            68.00,  'Dairy'),
    (2,  'Brown Bread',            45.00,  'Bakery'),
    (3,  'Eggs Tray 6',            55.00,  'Dairy'),
    (4,  'Banana 1kg',             60.00,  'Fruits'),
    (5,  'Basmati Rice 1kg',       110.00, 'Staples'),
    (6,  'Wheat Atta 5kg',         275.00, 'Staples'),
    (7,  'Salt 1kg',               28.00,  'Staples'),
    (8,  'Potato 1kg',             35.00,  'Vegetables'),
    (9,  'Tomato 1kg',             40.00,  'Vegetables'),
    (10, 'Dark Chocolate 100g',    95.00,  'Snacks'),
    (11, 'Dishwash Liquid 500ml',  99.00,  'Household'),
    (12, 'Orange Juice 1L',        120.00, 'Beverages'),
    (13, 'Paneer 200g',            90.00,  'Dairy'),
    (14, 'Instant Noodles',        72.00,  'Snacks'),
    (15, 'Ground Coffee 100g',     160.00, 'Beverages');

INSERT INTO inventory (product_id, quantity) VALUES
    (1, 80), (2, 45), (3, 30), (4, 55), (5, 40),
    (6, 25), (7, 100), (8, 60), (9, 50), (10, 35),
    (11, 28), (12, 22), (13, 32), (14, 70), (15, 18);

-- Order 101: Asha's order, delivered. We use it to practise complaints.
-- Order 102: Bilal's order, delivered. Asha must never be able to see it.
-- Order 103: Asha's order, still on its way.
INSERT INTO orders (id, customer_id, status, total, placed_at, promised_at) VALUES
    (101, 1, 'delivered',        271.00, NOW() - INTERVAL 60 MINUTE, NOW() - INTERVAL 40 MINUTE),
    (102, 2, 'delivered',        110.00, NOW() - INTERVAL 90 MINUTE, NOW() - INTERVAL 70 MINUTE),
    (103, 1, 'out_for_delivery', 120.00, NOW() - INTERVAL 10 MINUTE, NOW() + INTERVAL 10 MINUTE);

INSERT INTO order_items (order_id, product_id, quantity, price) VALUES
    (101, 1,  2, 68.00),
    (101, 2,  1, 45.00),
    (101, 13, 1, 90.00),
    (102, 5,  1, 110.00),
    (103, 12, 1, 120.00);

INSERT INTO payments (order_id, method, amount, status) VALUES
    (101, 'wallet', 271.00, 'paid'),
    (102, 'cash',   110.00, 'paid'),
    (103, 'wallet', 120.00, 'paid');

INSERT INTO deliveries (order_id, rider_id, picked_up_at, delivered_at) VALUES
    (101, 1, NOW() - INTERVAL 52 MINUTE, NOW() - INTERVAL 42 MINUTE),
    (102, 2, NOW() - INTERVAL 82 MINUTE, NOW() - INTERVAL 72 MINUTE),
    (103, 1, NOW() - INTERVAL 3 MINUTE,  NULL);

INSERT INTO order_events (order_id, status, user_id, happened_at) VALUES
    (101, 'placed',           1, NOW() - INTERVAL 60 MINUTE),
    (101, 'packed',           3, NOW() - INTERVAL 55 MINUTE),
    (101, 'out_for_delivery', 3, NOW() - INTERVAL 52 MINUTE),
    (101, 'delivered',        4, NOW() - INTERVAL 42 MINUTE),
    (102, 'placed',           2, NOW() - INTERVAL 90 MINUTE),
    (102, 'packed',           3, NOW() - INTERVAL 85 MINUTE),
    (102, 'out_for_delivery', 3, NOW() - INTERVAL 82 MINUTE),
    (102, 'delivered',        4, NOW() - INTERVAL 72 MINUTE),
    (103, 'placed',           1, NOW() - INTERVAL 10 MINUTE),
    (103, 'packed',           3, NOW() - INTERVAL 6 MINUTE),
    (103, 'out_for_delivery', 3, NOW() - INTERVAL 3 MINUTE);
