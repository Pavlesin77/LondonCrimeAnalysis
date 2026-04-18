import argparse
from datetime import datetime
from src.extract import get_borough_boundary, fetch_crimes, save_raw
from src.transform import load_raw, transform, save_processed
from src.load import (get_engine, load_crime_by_category, load_crime_by_street,
                      load_crime_by_outcome)
import logging
import requests
import os
import yaml

logging.basicConfig(
    filename="logs/app.log",
    level=logging.INFO,
    encoding="utf-8",
    format="%(asctime)s — %(levelname)s — %(message)s"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--borough", type=str, required=True, help="Borough name (e.g. westminster)")
    args = parser.parse_args()

    try:
        with open("config.yaml", "r") as f:
            config = yaml.safe_load(f)
        raw_path = config["paths"]["raw"]
        processed_path = config["paths"]["processed"]
        db_config = config["database"]
        logging.info(f"Config loaded, raw path: {raw_path}, processed path: {processed_path}")
    except Exception as e:
        logging.error(f"Error loading config.yaml: {e}")
        raise

    response = requests.get("https://data.police.uk/api/crime-last-updated")
    data = response.json()
    month = datetime.strptime(data["date"], "%Y-%m-%d").strftime("%Y-%m")
    # month = datetime.now().strftime("%Y-%m")

    logging.info(f"pipeline.py started for borough {args.borough}, month {month}")

    # # filename = f"data/raw/{args.borough}_{month}.json"
    # filename = f"{raw_path}/{args.borough}_{month}.json"
    # if os.path.exists(filename):
    #     logging.info(f"Data for {args.borough}, {month} already exists, skipping.")
    #     return
    # raw_filename = f"{raw_path}/{args.borough}_{month}.json"
    raw_filename = f"{raw_path}/{args.borough}.json"
    if not os.path.exists(raw_filename):
        # Extract phase
        poly = get_borough_boundary(args.borough)
        data = fetch_crimes(poly, month)
        save_raw(data, args.borough, month, raw_path)
        logging.info(f"Extract phase completed for borough {args.borough}, month {month}")
    else:
        logging.info(f"Raw data for {args.borough}, {month} already exists, skipping extract.")

    # Transform phase
    data = load_raw(args.borough, month, raw_path)
    df = transform(data)
    save_processed(df, args.borough, month, processed_path)
    logging.info(f"Transform phase completed for borough {args.borough}, month {month}")

    # Load phase
    engine = get_engine(db_config)
    load_crime_by_category(df, args.borough, month, engine)
    load_crime_by_street(df, args.borough, month, engine)
    load_crime_by_outcome(df, args.borough, month, engine)
    logging.info(f"Load phase completed for borough {args.borough}, month {month}")

    logging.info(f"pipeline.py finished for borough {args.borough}, month {month}")


if __name__ == "__main__":
    main()
