-- Raw monthly snapshots of Wikipedia's FTSE 100 and FTSE 250 constituent tables (D37),
-- kept as downloaded (D38). Rebuilt in full by python -m green_stock.membership.
-- company and ticker can be blank: some Wikipedia rows lack them.
CREATE TABLE IF NOT EXISTS index_snapshots_raw (
    index_name          TEXT NOT NULL CHECK (index_name IN ('FTSE 100', 'FTSE 250')),
    snapshot_date       DATE NOT NULL,
    revision_id         BIGINT NOT NULL,
    revision_timestamp  TIMESTAMPTZ NOT NULL,
    company             TEXT,
    ticker              TEXT
);
