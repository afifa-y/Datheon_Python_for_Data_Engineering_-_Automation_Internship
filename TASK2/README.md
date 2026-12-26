# Automated Data Cleaning & Schema Transformation

A Pandas script that cleans a messy orders dataset, validates it and writes a quality report.

## Run
```bash
pip install -r requirements.txt
python make_sample_data.py   # creates messy_data.csv
python clean_data.py         # or: python clean_data.py yourfile.csv
```

## Cleaning rules
- Trims text, standardizes names, emails, statuses and column names
- Converts dates to YYYY-MM-DD (slash dates are read as day/month/year)
- Converts amounts to USD using fixed example rates, not live rates
- Fills missing names, emails and statuses; invalid quantities become 1 (an assumption)
- Removes duplicate records
- Rejects rows with a missing ID, bad date, bad amount or unknown status

## Outputs
- `clean_data.csv`: cleaned dataset
- `rejected_rows.csv`: rejected rows with reasons
- `validation_report.txt`: counts and PASS/FAIL checks

The sample data is synthetic. Other input files need the same columns.
