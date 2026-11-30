-- Adjusted daily prices (yfinance auto_adjust=True). Full refresh each run (D51).
-- No foreign key to companies: companies is fully replaced on each membership run,
-- so processing checks company_ids in code instead.
CREATE TABLE IF NOT EXISTS prices (
    company_id TEXT NOT NULL,
    date DATE NOT NULL,
    open DOUBLE PRECISION,
    high DOUBLE PRECISION,
    low DOUBLE PRECISION,
    close DOUBLE PRECISION NOT NULL,
    volume BIGINT,
    source TEXT NOT NULL,
    PRIMARY KEY (company_id, date),
    CHECK (close > 0),
    CHECK (high >= low)
);

CREATE TABLE IF NOT EXISTS index_prices (
    index_name TEXT NOT NULL CHECK (index_name IN ('FTSE 100', 'FTSE 250')),
    date DATE NOT NULL,
    open DOUBLE PRECISION,
    high DOUBLE PRECISION,
    low DOUBLE PRECISION,
    close DOUBLE PRECISION NOT NULL,
    volume BIGINT,
    source TEXT NOT NULL,
    PRIMARY KEY (index_name, date),
    CHECK (close > 0),
    CHECK (high >= low)
);
