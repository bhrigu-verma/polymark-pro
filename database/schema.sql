-- Polymark Pro Database Schema

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    telegram_id BIGINT UNIQUE NOT NULL,
    username VARCHAR(255),
    tier VARCHAR(20) DEFAULT 'free' CHECK (tier IN ('free', 'pro', 'enterprise')),
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),
    wallet_address VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Markets cache table
CREATE TABLE IF NOT EXISTS markets (
    id VARCHAR(255) PRIMARY KEY,  -- Polymarket condition_id
    question TEXT NOT NULL,
    slug VARCHAR(512),
    outcome_yes_price NUMERIC(10, 4),
    outcome_no_price NUMERIC(10, 4),
    volume NUMERIC(20, 2),
    end_date TIMESTAMP WITH TIME ZONE,
    resolved BOOLEAN DEFAULT FALSE,
    last_fetched_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Alerts table
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    market_id VARCHAR(255) NOT NULL REFERENCES markets(id) ON DELETE CASCADE,
    alert_type VARCHAR(30) NOT NULL CHECK (alert_type IN ('price_above', 'price_below', 'volume_spike', 'resolution')),
    outcome VARCHAR(10) DEFAULT 'yes' CHECK (outcome IN ('yes', 'no')),
    target_value NUMERIC(10, 4),  -- target price (0-1) or volume threshold
    triggered BOOLEAN DEFAULT FALSE,
    triggered_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_alerts_user_id ON alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_alerts_market_id ON alerts(market_id);
CREATE INDEX IF NOT EXISTS idx_alerts_active ON alerts(triggered) WHERE triggered = FALSE;
CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id);
