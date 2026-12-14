import os
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username="civic_app",
    password=os.environ["CIVIC_DB_PASSWORD"],
    host="127.0.0.1",
    port=3307,
    database="bengaluru_civic_complaints"
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


def load_complaints():

    query = """
    SELECT
        c.complaint_id,
        c.created_at,
        YEAR(c.created_at) AS complaint_year,
        MONTH(c.created_at) AS complaint_month,
        DATE_FORMAT(c.created_at, '%Y-%m') AS complaint_year_month,
        DAYNAME(c.created_at) AS complaint_weekday,
        w.ward_id,
        w.ward_title,
        cat.category_id,
        cat.category_title,
        sc.sub_category_id,
        sc.sub_category_title,
        ca.civic_agency_id,
        ca.civic_agency_title,
        ca.civic_agency_full_name,
        c.title,
        c.description,
        c.location,
        c.address,
        c.latitude,
        c.longitude,
        cs.status_title AS complaint_status_title,
        c.comment_count,
        c.is_possible_duplicate

    FROM Complaints c

    JOIN Wards w
        ON c.ward_id = w.ward_id

    JOIN SubCategories sc
        ON c.sub_category_id = sc.sub_category_id

    JOIN Categories cat
        ON sc.category_id = cat.category_id

    JOIN CivicAgencies ca
        ON c.civic_agency_id = ca.civic_agency_id

    JOIN ComplaintStatuses cs
        ON c.status_id = cs.status_id
    """

    with engine.connect() as connection:
        df = pd.read_sql(text(query), connection)

    df["created_at"] = pd.to_datetime(df["created_at"])

    return df


if __name__ == "__main__":

    df = load_complaints()

    print("MySQL connection successful!")
    print("Dataset shape:", df.shape)
    print("Total complaints:", len(df))
    print(df.head())