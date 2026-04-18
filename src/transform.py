import json
import logging
import pandas as pd
import os


def load_raw(borough: str, month: str, raw_path: str) -> list:
    """
    Reads raw crime data from disk for a given borough and month.

    Parameters:
        borough (str): Name of the London borough (e.g. 'westminster').
        month (str): Month in YYYY-MM format (e.g. '2026-01').
        raw_path (str): Absolute path to the raw data folder, as defined in config.yaml.

    Returns:
        list: A list of dictionaries where each dictionary represents one recorded crime.
    """
    try:
        # filename = f"{raw_path}/{borough}_{month}.json"
        filename = f"{raw_path}/{borough}.json"
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        logging.info(f"Raw data loaded from {filename}")
        return data
    except OSError as e:
        logging.error(f"Error loading raw data from {borough}, {month}: {e}")
        raise


def transform(data: list) -> pd.DataFrame:
    """
    Transforms raw crime data into a clean Pandas DataFrame.

    Parameters:
        data (list): A list of dictionaries where each dictionary represents one recorded crime,
                     as returned by load_raw.

    Returns:
        pd.DataFrame: A cleaned DataFrame with the following columns:
                      - category: crime type
                      - street_name: approximate street name extracted from location.street.name
                      - outcome_category: last recorded outcome extracted from outcome_status.category, or null if unknown
                      - month: month of the crime record in YYYY-MM format
    """
    try:
        df = pd.DataFrame(data)
        df["street_name"] = df["location"].apply(lambda x: x["street"]["name"])
        df["outcome_category"] = df["outcome_status"].apply(lambda x: x["category"] if x is not None else None)
        df = df[["category", "street_name", "outcome_category", "month"]]
        logging.info(f"Data transformed successfully, {len(df)} records")
        return df
    except Exception as e:
        logging.error(f"Error transforming data: {e}")
        raise


def save_processed(df: pd.DataFrame, borough: str, month: str, processed_path: str) -> None:
    """
    Saves the transformed DataFrame to disk in Parquet format.

    Parameters:
        df (pd.DataFrame): Cleaned and transformed DataFrame as returned by transform.
        borough (str): Name of the London borough (e.g. 'westminster').
        month (str): Month in YYYY-MM format (e.g. '2026-01').
        processed_path (str): Absolute path to the processed data folder, as defined in config.yaml.

    Returns:
        None
    """
    try:
        os.makedirs(processed_path, exist_ok=True)
        # filename = f"{processed_path}/{borough}_{month}.parquet"
        filename = f"{processed_path}/{borough}.parquet"
        df.to_parquet(filename, index=False)
        logging.info(f"Processed data saved to {filename}")
    except OSError as e:
        logging.error(f"Error saving processed data for {borough}, {month}: {e}")
        raise
