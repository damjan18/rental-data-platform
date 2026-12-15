"""Export gold-layer aggregates to a static JSON file for the public dashboard.

The dashboard never talks to AWS: it only reads this file at build time,
so a public website cannot run queries or create costs.
"""

import json
import os
import time
from pathlib import Path

import boto3

WORKGROUP = os.environ.get("ATHENA_WORKGROUP", "rental-data-platform")
REGION = os.environ.get("AWS_REGION", "eu-central-1")
OUTPUT = Path(__file__).resolve().parents[1] / "dashboard" / "public" / "data" / "dashboard.json"

LAST_12_MONTHS = "month > (SELECT date_add('month', -12, max(month)) FROM rentals_gold.kpi_monthly_unit)"

QUERIES = {
    "data_as_of": """
        SELECT max(night) AS last_actual_night
        FROM rentals_silver.unit_nights
        WHERE is_past
    """,
    "monthly_portfolio": """
        SELECT
            month,
            sum(available_nights) AS available_nights,
            sum(booked_nights) AS booked_nights,
            round(cast(sum(booked_nights) AS double) / nullif(sum(available_nights), 0), 4) AS occupancy,
            round(sum(room_revenue) / nullif(sum(booked_nights), 0), 2) AS adr,
            round(sum(room_revenue) / nullif(sum(available_nights), 0), 2) AS revpar,
            round(sum(room_revenue), 2) AS room_revenue,
            round(sum(company_net_revenue), 2) AS company_net_revenue
        FROM rentals_gold.kpi_monthly_unit
        GROUP BY month
        ORDER BY month
    """,
    "channel_margin_by_year": """
        SELECT
            year(month) AS year,
            channel,
            sum(booked_nights) AS booked_nights,
            round(sum(room_revenue), 2) AS room_revenue,
            round(sum(channel_commission), 2) AS channel_commission,
            round(sum(company_margin), 2) AS company_margin,
            round(sum(company_margin) / nullif(sum(room_revenue), 0), 4) AS company_margin_pct
        FROM rentals_gold.channel_margin_monthly
        GROUP BY 1, 2
        ORDER BY 1, 2
    """,
    "neighborhoods_last_12_months": f"""
        SELECT
            neighborhood,
            count(DISTINCT unit_id) AS units,
            round(cast(sum(booked_nights) AS double) / nullif(sum(available_nights), 0), 4) AS occupancy,
            round(sum(room_revenue) / nullif(sum(booked_nights), 0), 2) AS adr,
            round(sum(room_revenue) / nullif(sum(available_nights), 0), 2) AS revpar,
            round(sum(company_net_revenue), 2) AS company_net_revenue
        FROM rentals_gold.kpi_monthly_unit
        WHERE {LAST_12_MONTHS}
        GROUP BY neighborhood
        ORDER BY revpar DESC
    """,
    "booking_pace": """
        SELECT *
        FROM rentals_gold.booking_pace
        ORDER BY stay_month
    """,
    "cleaning_quality": """
        SELECT
            is_rushed,
            count(*) AS stays,
            round(avg(cleanliness_score), 2) AS avg_cleanliness,
            round(avg(overall_score), 2) AS avg_overall
        FROM rentals_gold.cleaning_quality
        GROUP BY is_rushed
    """,
    "cleanliness_by_daily_workload": """
        SELECT
            cleanings_that_day,
            count(*) AS stays,
            round(avg(cleanliness_score), 2) AS avg_cleanliness
        FROM rentals_gold.cleaning_quality
        GROUP BY cleanings_that_day
        ORDER BY cleanings_that_day
    """,
    "extra_cleaning_attach": """
        SELECT *
        FROM rentals_gold.extra_cleaning_attach
        ORDER BY CASE stay_length WHEN '1-3' THEN 1 WHEN '4-6' THEN 2 WHEN '7-9' THEN 3 ELSE 4 END
    """,
    "orphan_nights_by_year": """
        SELECT
            year(start_night) AS year,
            count(*) AS gaps,
            sum(orphan_nights) AS nights
        FROM rentals_gold.orphan_nights
        GROUP BY 1
        ORDER BY 1
    """,
    "top_owners_last_12_months": f"""
        SELECT
            owner_id,
            count(DISTINCT unit_id) AS units,
            round(sum(company_net_revenue), 2) AS company_net_revenue,
            round(sum(company_net_revenue) / sum(sum(company_net_revenue)) OVER (), 4) AS share
        FROM rentals_gold.kpi_monthly_unit
        WHERE {LAST_12_MONTHS}
        GROUP BY owner_id
        ORDER BY company_net_revenue DESC
        LIMIT 10
    """,
}

INTEGER_TYPES = {"tinyint", "smallint", "integer", "bigint"}
FLOAT_TYPES = {"double", "float", "real", "decimal"}


def convert(value, athena_type):
    if value is None:
        return None
    if athena_type in INTEGER_TYPES:
        return int(value)
    if athena_type in FLOAT_TYPES:
        return float(value)
    if athena_type == "boolean":
        return value == "true"
    return value


def run_query(client, sql):
    query_id = client.start_query_execution(QueryString=sql, WorkGroup=WORKGROUP)["QueryExecutionId"]

    while True:
        status = client.get_query_execution(QueryExecutionId=query_id)["QueryExecution"]["Status"]
        if status["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    if status["State"] != "SUCCEEDED":
        raise RuntimeError(f"Athena query {status['State']}: {status.get('StateChangeReason')}\n{sql}")

    rows, columns = [], None
    for page in client.get_paginator("get_query_results").paginate(QueryExecutionId=query_id):
        page_rows = page["ResultSet"]["Rows"]
        if columns is None:
            columns = [(c["Name"], c["Type"]) for c in page["ResultSet"]["ResultSetMetadata"]["ColumnInfo"]]
            page_rows = page_rows[1:]   # the first row of the first page is the header
        for row in page_rows:
            values = [cell.get("VarCharValue") for cell in row["Data"]]
            rows.append({name: convert(v, t) for (name, t), v in zip(columns, values)})
    return rows


def main():
    client = boto3.client("athena", region_name=REGION)
    data = {name: run_query(client, sql) for name, sql in QUERIES.items()}
    data["data_as_of"] = data["data_as_of"][0]["last_actual_night"]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT} ({', '.join(f'{k}: {len(v)}' for k, v in data.items() if isinstance(v, list))})")


if __name__ == "__main__":
    main()