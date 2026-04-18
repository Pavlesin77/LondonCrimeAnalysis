import requests
import json
import logging
import os


def get_borough_boundary(borough: str) -> str:
    """
    Retrieves the polygon boundary of a London borough from the GeoJSON file.

    Parameters:
        borough (str): Name of the London borough (e.g. 'westminster').

    Returns:
        str: Polygon string in the format required by the Street level crimes endpoint
             (latitude,longitude pairs separated by colons).

    Raises:
        ValueError: If the borough is not found in the GeoJSON file.
    """

    url = "https://raw.githubusercontent.com/radoi90/housequest-data/master/london_boroughs.geojson"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        for feature in data["features"]:
            if feature["properties"]["name"].lower() == borough.lower():
                coords = feature["geometry"]["coordinates"][0]
                poly = ":".join([f"{point[1]},{point[0]}" for point in coords])
                logging.info(f"Boundary retrieved for borough {borough}")
                return poly

        logging.error(f"Borough '{borough}' not found")
        raise ValueError(f"Borough '{borough}' not found")
    except requests.exceptions.RequestException as e:
        logging.error(f"HTTP error in get_borough_boundary: {e}")
        raise


def fetch_crimes(poly: str, month: str) -> list:
    """
    Fetches street level crime data from the data.police.uk API for a given borough and month.

    Parameters:
        poly (str): Polygon string defining the boundary of the borough,
                    as returned by get_borough_boundary.
        month (str): Month in YYYY-MM format (e.g. '2026-02').

    Returns:
        list: A list of dictionaries where each dictionary represents one recorded crime.
    """

    url = "https://data.police.uk/api/crimes-street/all-crime"
    try:
        response = requests.post(url, data={"poly": poly, "date": month})
        response.raise_for_status()
        data = response.json()
        logging.info(f"Fetched {len(data)} crimes for month {month}")
        return data
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to fetch crimes for {month} — data may not be available yet: {e}")
        raise


def save_raw(data: list, borough: str, month: str, raw_path: str) -> None:
    """
    Saves raw crime data to disk in JSON format.

    Parameters:
        data (list): A list of dictionaries where each dictionary represents one recorded crime,
                     as returned by fetch_crimes.
        borough (str): Name of the London borough (e.g. 'westminster').
        month (str): Month in YYYY-MM format (e.g. '2026-02').
        raw_path (str): Absolute path to the raw data folder, as defined in config.yaml.

    Returns:
        None
    """

    try:
        os.makedirs(raw_path, exist_ok=True)
        # filename = f"{raw_path}/{borough}_{month}.json"
        filename = f"{raw_path}/{borough}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logging.info(f"Raw data saved to {filename}")
    except OSError as e:
        logging.error(f"Error saving raw data for {borough}, {month}: {e}")
        raise
