import requests
from bs4 import BeautifulSoup
import csv
import re
from datetime import datetime

URL = "https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/"
OUTPUT_CSV = "federal_holidays.csv"


def clean_text(text):
    """Remove footnote markers like *, **, ***"""
    return re.sub(r"\*+", "", text).strip()


def parse_date(date_text, year):
    """
    Parses a date string as it exists on the OPM website (e.g. "January 1, 2024")
    and returns it in "YYYY-MM-DD" format.
    """

    # Pass the date text through the clean_text() function to remove footnote
    # markers, then split on the comma
    split_date = clean_text(date_text).split(",")

    # In the case where the date contains a different year (i.e. New Year's Day 
    # observed on December 31), we should use that year instead of the one from
    # the table caption
    resolved_year = year if len(split_date) == 2 else split_date[2].strip()

    # A second special case: The OPM website doesn't always list the year when
    # New Year's Day is observed on December 31. In that case, we need to
    # manually set the year to the previous year.
    if len(split_date) == 2 and "December 31" in split_date[1]:
        resolved_year = str(int(year) - 1)

    date_text = split_date[1].strip()

    full_date = f"{date_text} {resolved_year}"

    try:
        parsed_date = datetime.strptime(full_date, "%B %d %Y").strftime("%Y-%m-%d")
    except ValueError:
        print(f"Error parsing date: {full_date} for year: {year}")
        return None

    return parsed_date


def main():
    response = requests.get(URL)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    rows = []

    for table in soup.find_all('table', class_='DataTable HolidayTable'):
        year = table.find("caption").get_text(strip=True).split(" ")[0]
        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) != 2:
                continue

            holiday_name = tds[1].get_text(strip=True)
            holiday_dt_txt = tds[0].get_text(strip=True)
            holiday_dt = parse_date(holiday_dt_txt, year)

            if not holiday_dt or not holiday_name:
                print(f"Skipping row with date: {holiday_dt_txt} and holiday: {holiday_name}")
                continue

            # Date first, then Holiday
            rows.append([holiday_dt, holiday_name])

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["DATE_ID", "HOLIDAY_NAME"])
        writer.writerows(rows)

    print(f"Created {OUTPUT_CSV} with {len(rows)} rows")


if __name__ == "__main__":
    main()
