CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS household_preferences (
    id SERIAL PRIMARY KEY,
    household_id TEXT NOT NULL,
    raw_name TEXT NOT NULL,
    embedding vector(1536),
    sku_id TEXT NOT NULL,
    name TEXT NOT NULL,
    brand TEXT NOT NULL,
    size TEXT NOT NULL,
    unit_price_inr FLOAT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(household_id, raw_name)
);

CREATE INDEX IF NOT EXISTS idx_pref_embedding
    ON household_preferences USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 10);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    household_id TEXT NOT NULL,
    order_id TEXT NOT NULL UNIQUE,
    amount_inr FLOAT NOT NULL,
    items_json TEXT NOT NULL,
    placed_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_household_month
    ON orders (household_id, date_trunc('month', placed_at));
