import sqlalchemy as sa

from green_stock.config import DATABASE_URL


def get_engine():
    return sa.create_engine(DATABASE_URL)