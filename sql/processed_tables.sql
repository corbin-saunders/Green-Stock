-- Processed membership tables, rebuilt in full from index_snapshots_raw and
-- references/ticker_changes.csv by green_stock.processing (see D38 to D46).

-- company_id is a slug made by processing (e.g. natwest, berkeley-group-holdings).
-- It can change when a rename is added to ticker_changes.csv; ISIN/LEI will be
-- added later as stable external identifiers.
CREATE TABLE IF NOT EXISTS companies (
    company_id  TEXT PRIMARY KEY,
    name         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS company_tickers (
    company_id  TEXT NOT NULL REFERENCES companies (company_id),
    ticker       TEXT NOT NULL,
    valid_from   DATE,
    valid_to     DATE,
    UNIQUE NULLS NOT DISTINCT (company_id, valid_from),
    CHECK (valid_from IS NULL OR valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE IF NOT EXISTS index_membership (
    company_id     TEXT NOT NULL REFERENCES companies (company_id),
    index_name      TEXT NOT NULL CHECK (index_name IN ('FTSE 100', 'FTSE 250')),
    start_date      DATE NOT NULL,
    start_basis     TEXT NOT NULL CHECK (start_basis IN ('review', 'snapshot', 'before_data')),
    end_date        DATE,
    end_basis       TEXT NOT NULL CHECK (end_basis IN ('review', 'snapshot', 'ongoing')),
    first_seen      DATE NOT NULL,
    last_seen       DATE NOT NULL,
    snapshots_seen  INTEGER NOT NULL,
    gap_filled      BOOLEAN NOT NULL,
    PRIMARY KEY (company_id, index_name, start_date),
    CHECK (end_date IS NULL OR end_date > start_date),
    CHECK ((end_date IS NULL) = (end_basis = 'ongoing'))
);
