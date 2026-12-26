-- The 15 tables of Nimbu.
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
