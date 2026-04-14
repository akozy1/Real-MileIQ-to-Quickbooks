#!/usr/bin/env python3
"""
Convert mileIq mileage log CSV to QuickBooks Mileage format.
"""

import csv
import sys
from datetime import datetime


DATE_FORMATS = [
    ("%m/%d/%Y %H:%M", "%m/%d/%Y"),
    ("%d/%m/%Y %H:%M", "%d/%m/%Y"),
]


def parse_detailed_date(date_str, datetime_format, date_format):
    """Parse detailed log date string to datetime."""
    try:
        return datetime.strptime(date_str, datetime_format)
    except ValueError:
        # Try without time
        return datetime.strptime(date_str.split()[0], date_format)


def detect_date_format(date_values):
    """Detect whether dates are MM/DD or DD/MM for the entire file."""
    scores = {fmt: 0 for fmt, _ in DATE_FORMATS}

    for value in date_values:
        date_str = (value or "").strip()
        if not date_str:
            continue

        for datetime_fmt, date_fmt in DATE_FORMATS:
            try:
                datetime.strptime(date_str, datetime_fmt)
                scores[datetime_fmt] += 1
                continue
            except ValueError:
                try:
                    datetime.strptime(date_str.split()[0], date_fmt)
                    scores[datetime_fmt] += 1
                except ValueError:
                    pass

    best_datetime_fmt = max(scores, key=scores.get)
    best_score = scores[best_datetime_fmt]

    if best_score == 0:
        raise ValueError("Could not detect date format from START_DATE* values")

    for datetime_fmt, date_fmt in DATE_FORMATS:
        if datetime_fmt == best_datetime_fmt:
            return datetime_fmt, date_fmt

    raise ValueError("Failed to map detected date format")


def format_qb_date(dt):
    """Format datetime to QuickBooks format (YYYY-MM-DD)."""
    return dt.strftime("%Y-%m-%d")


def clean_address(address):
    """Clean up address string."""
    if not address:
        return ""
    # Remove extra whitespace
    address = " ".join(address.split())
    return address


def extract_miles(miles_str):
    """Extract numeric miles value, handling formulas."""
    if not miles_str:
        return 0.0

    # If it's a formula, we can't evaluate it without the spreadsheet
    # So we'll need to handle this differently
    if isinstance(miles_str, str) and miles_str.startswith("="):
        # Extract number from the row if possible
        return 0.0

    try:
        return float(miles_str)
    except (ValueError, TypeError):
        return 0.0


def calculate_deduction(miles, rate=0.67):
    """Calculate deduction amount."""
    return round(miles * rate, 2)


def convert_detailed_to_qb(input_file, output_file, vehicle="Unknown Vehicle"):
    """
    Convert detailed mileage log CSV to QuickBooks format.

    Args:
        input_file: Path to detailed log CSV
        output_file: Path to output QuickBooks CSV
        vehicle: Vehicle name
    """

    trips = []
    detailed_rows = []

    # Read detailed format
    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.reader(f)

        # Skip header rows until we find "DETAILED LOG"
        in_detailed_section = False
        headers = None

        for row in reader:
            if not row or not any(row):
                continue

            # Look for detailed log section
            if row[0] == "DETAILED LOG":
                in_detailed_section = True
                continue

            if not in_detailed_section:
                continue

            # Get headers
            if headers is None:
                if row[0] == "START_DATE*":
                    headers = row
                continue

            # Skip totals row and footer
            if row[0] in ("Totals", "Report created at MileIQ.com", ""):
                continue

            if row[0].startswith('"*') or row[0].startswith("*"):
                continue

            detailed_rows.append(row)

    datetime_format, date_format = detect_date_format(
        [row[0] for row in detailed_rows if row]
    )

    for row in detailed_rows:
        try:
            # Parse the row
            start_date_str = row[0] if len(row) > 0 else ""
            category = row[2] if len(row) > 2 else "Business"
            start_addr = row[3] if len(row) > 3 else ""
            stop_addr = row[4] if len(row) > 4 else ""
            miles_str = row[6] if len(row) > 6 else "0"
            csv_vehicle = row[11] if len(row) > 11 else ""
            purpose = row[12] if len(row) > 12 else ""

            if not start_date_str:
                continue

            date = parse_detailed_date(start_date_str, datetime_format, date_format)
            miles = extract_miles(miles_str)

            if miles == 0:
                print(
                    f"Warning: Zero miles for trip on {start_date_str}",
                    file=sys.stderr,
                )

            deduction = calculate_deduction(miles)

            trips.append(
                {
                    "date": format_qb_date(date),
                    "type": category.upper(),
                    "purpose": purpose,
                    "vehicle": csv_vehicle or vehicle,
                    "start": clean_address(start_addr),
                    "stop": clean_address(stop_addr),
                    "miles": miles,
                    "deduction": deduction,
                }
            )

        except (ValueError, IndexError) as e:
            print(
                f"Warning: Skipping invalid row: {row[0] if row else 'empty'} - {e}",
                file=sys.stderr,
            )
            continue

    # Sort by date
    trips.sort(key=lambda x: x["date"])

    # Write QuickBooks format
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        # Write header
        writer.writerow(
            [
                "Date",
                "Type",
                "Trip Purpose",
                "Vehicle",
                "Start Address",
                "End Address",
                "Distance",
                "Deduction",
                "Logging Method",
            ]
        )

        # Write trip data
        for trip in trips:
            writer.writerow(
                [
                    trip["date"],
                    trip["type"],
                    trip["purpose"],
                    trip["vehicle"],
                    trip["start"],
                    trip["stop"],
                    f"{trip['miles']:.1f}",
                    f"{trip['deduction']:.2f}",
                    "Manual",
                ]
            )

    total_miles = sum(t["miles"] for t in trips)
    total_deduction = sum(t["deduction"] for t in trips)

    print(f"Converted {len(trips)} trips")
    print(f"Total miles: {total_miles:.1f}")
    print(f"Total deduction: ${total_deduction:.2f}")
    print(f"Output written to: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            "Usage: python convert_to_quickbooks.py <input_detailed_csv> [output_qb_csv] [vehicle]"
        )
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "quickbooks_mileage.csv"
    vehicle = sys.argv[3] if len(sys.argv) > 3 else ""

    convert_detailed_to_qb(input_file, output_file, vehicle)
