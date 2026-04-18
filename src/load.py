from sqlalchemy import create_engine
import logging
import pandas as pd


def get_engine(db_config: dict):
    """
    Creates and returns a SQLAlchemy engine for connecting to the PostgreSQL database.

    Parameters:
        db_config (dict): Dictionary containing database connection parameters:
                          host, port, database, username, password.

    Returns:
        sqlalchemy.engine.Engine: SQLAlchemy engine object used for database operations.
    """
    try:
        url = (
            f"postgresql+psycopg2://{db_config['username']}:{db_config['password']}"
            f"@{db_config['host']}:{db_config['port']}/{db_config['database']}"
        )
        engine = create_engine(url)
        logging.info("Database engine created successfully")
        return engine
    except Exception as e:
        logging.error(f"Error creating database engine: {e}")
        raise


def load_crime_by_category(df: pd.DataFrame, borough: str, month: str, engine) -> None:
    """
    Aggregates crime data by category and loads results into the crime_by_category table.

    Parameters:
        df (pd.DataFrame): Cleaned and transformed DataFrame as returned by transform.
        borough (str): Name of the London borough (e.g. 'westminster').
        month (str): Month in YYYY-MM format (e.g. '2026-02').
        engine: SQLAlchemy engine object used to connect to the PostgreSQL database.

    Returns:
        None
    """
    try:
        result = (
            df.groupby("category")
            .size()
            .reset_index(name="count")
        )
        result["borough"] = borough
        result["month"] = month
        result = result[["borough", "month", "category", "count"]]
        result.to_sql("crime_by_category", engine, if_exists="replace", index=False)
        logging.info(f"Loaded {len(result)} rows into crime_by_category for {borough}, {month}")
    except Exception as e:
        logging.error(f"Error loading crime_by_category for {borough}, {month}: {e}")
        raise


def load_crime_by_street(df: pd.DataFrame, borough: str, month: str, engine) -> None:
    """
    Aggregates crime data by street name and loads results into the crime_by_street table.

    Parameters:
        df (pd.DataFrame): Cleaned and transformed DataFrame as returned by transform.
        borough (str): Name of the London borough (e.g. 'westminster').
        month (str): Month in YYYY-MM format (e.g. '2026-02').
        engine: SQLAlchemy engine object used to connect to the PostgreSQL database.

    Returns:
        None
    """
    try:
        result = (
            df.groupby("street_name")
            .size()
            .reset_index(name="count")
        )
        result["borough"] = borough
        result["month"] = month
        result = result[["borough", "month", "street_name", "count"]]
        result.to_sql("crime_by_street", engine, if_exists="replace", index=False)
        logging.info(f"Loaded {len(result)} rows into crime_by_street for {borough}, {month}")
    except Exception as e:
        logging.error(f"Error loading crime_by_street for {borough}, {month}: {e}")
        raise


def load_crime_by_outcome(df: pd.DataFrame, borough: str, month: str, engine) -> None:
    """
    Aggregates crime data by outcome category and loads results into the crime_by_outcome table.

    Parameters:
        df (pd.DataFrame): Cleaned and transformed DataFrame as returned by transform.
        borough (str): Name of the London borough (e.g. 'westminster').
        month (str): Month in YYYY-MM format (e.g. '2026-02').
        engine: SQLAlchemy engine object used to connect to the PostgreSQL database.

    Returns:
        None
    """
    try:
        result = (
            df.groupby("outcome_category", dropna=False)
            .size()
            .reset_index(name="count")
        )
        result["borough"] = borough
        result["month"] = month
        result = result[["borough", "month", "outcome_category", "count"]]
        result.to_sql("crime_by_outcome", engine, if_exists="replace", index=False)
        logging.info(f"Loaded {len(result)} rows into crime_by_outcome for {borough}, {month}")
    except Exception as e:
        logging.error(f"Error loading crime_by_outcome for {borough}, {month}: {e}")
        raise
