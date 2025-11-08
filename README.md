# MileIQ to QuickBooks Converter

A Python script to convert MileIQ mileage logs to a format that QuickBooks will actually accept.

## Why This Script Exists

Even though MileIQ offers a "QuickBooks" export format, it contains errors that prevent QuickBooks from importing the data correctly. This script takes the MileIQ export and converts it to the proper QuickBooks format.

## Requirements

- Python 3.6 or higher
- No additional dependencies (uses only Python standard library)

## Usage

### 1. Export from MileIQ

1. Go to MileIQ and export your mileage log
2. Select the **QuickBooks format** when exporting (yes, even though it has issues)
3. Download the CSV file

### 2. Run the Conversion Script

```bash
python mile_iq_to_qb.py <input_file.csv> [output_file.csv] [vehicle_name]
