import sqlalchemy as sa

from green_stock.config import DATABASE_URL, PROJECT_ROOT


def get_engine():
    if DATABASE_URL is None:
        raise ValueError("DATABASE_URL not found. Check the .env file exists in the project root.")
    return sa.create_engine(DATABASE_URL)


def run_sql_file(name):
    sql = (PROJECT_ROOT / "sql" / name).read_text()
    with get_engine().begin() as conn:
        conn.exec_driver_sql(sql)


if __name__ == "__main__":
    run_sql_file("raw_tables.sql")
    run_sql_file("processed_tables.sql")
    run_sql_file("price_tables.sql")
    print("Tables:", sa.inspect(get_engine()).get_table_names())
