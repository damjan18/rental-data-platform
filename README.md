# rental-data-platform

Data pipeline and dashboard for a short-term rental management company. I work at one in Tivat, Montenegro, where I organize the cleaning schedule and talk to guests, and I wanted to see what the business would look like if its booking and operations data were actually modeled.

The data is synthetic. I wrote a generator that follows how the company works (owner fees, channel commissions, cleaning, repairs), so nothing from the real company is in this repo.

Dashboard: <(https://rental-data-platform.vercel.app/)>

## How the business works

The company manages around 60 apartments for their owners. On the full-service package it keeps 30% of each booking and handles bookings, guests and cleaning. There is also a cheaper booking-only package. The company pays the Booking.com or Airbnb commission out of its own 30%, and direct bookings have no commission at all. The owner gets the rest either way.

So the channel a guest books through decides how much the company earns, but it makes no difference to the owner. Most of the analysis follows from that.

## Pipeline

```
generator (Python)
  -> S3, bronze layer (raw CSV and JSON, never modified)
  -> dbt on Athena: staging -> silver -> gold (Iceberg tables)
  -> export script -> dashboard.json
  -> Next.js static site on Vercel
```

The generator produces about two and a half years of data: 60 apartments, 38 owners, their contracts, 6,006 reservations as 7,237 booking events, cleanings, repair tickets and reviews. Booking events are written to daily folders (`received_date=YYYY-MM-DD/`), the way a channel manager feed would arrive, and some of them are deliberately broken.

Raw files go to S3 once and stay as they are. The Glue tables on top of them are created with Terraform, and the events table uses partition projection so new days show up in Athena without a crawler.

dbt does the rest:

- `stg_booking_events` is an incremental Iceberg model. Every run rereads the last 7 days of files, because events can arrive late, and merges on `event_id`, so running it twice doesn't duplicate anything.
- `reservations` rebuilds the current state of each reservation from its events (latest dates and amount, and whether it was cancelled or a no-show).
- `unit_nights` has one row per apartment per night, with its status, revenue and the owner contract that was valid that night. Contracts keep their history with `valid_from` / `valid_to`, so a package change in the middle of the year is handled correctly.
- The gold models are built on top of these two: monthly KPIs per apartment, owner statements, margin per channel, booking pace, cleaning quality, orphan nights and extra cleaning.

A GitHub Actions workflow runs `dbt build` every morning, exports the gold numbers to `dashboard/public/data/dashboard.json` and commits the file if it changed. Vercel rebuilds the site from that commit. The website itself never connects to AWS.

## What the data shows

Some of these patterns were put into the generator on purpose, so they show that the pipeline picks them up, not facts about a real company.

- In 2025 the company kept 26.0% of the booking value on direct bookings, 10.7% on Airbnb and 10.4% on Booking.com. A direct guest is worth about two and a half times more to the company.
- Occupancy over the last 12 months was 52.8%, ADR 95 EUR and RevPAR 50 EUR. July and August are above 90%, winter months are around 10-25%.
- Guests who arrived after a rushed cleaning gave an average cleanliness score of 7.75. After a normal cleaning it was 9.22. With three cleaners this starts at about 10 cleanings a day.
- Extra mid-stay cleaning is ordered in 1.8% of 1-3 night stays and in 21.5% of stays of 10 nights or longer.
- One- and two-night gaps between bookings added up to 519 unsold nights in 2024, 556 in 2025 and 672 in 2026.

## Data quality

Before writing any models I profiled the raw events in Athena ([docs/data_profiling.md]):

| Problem                       | Rows | Fix                                                                   |
| ----------------------------- | ---- | --------------------------------------------------------------------- |
| duplicate `event_id`          | 150  | deduplicated in staging                                               |
| dates as `DD.MM.YYYY`         | 70   | macro that parses both formats                                        |
| missing guest country         | 174  | taken from another event of the same reservation, otherwise `unknown` |
| events received 1-5 days late | 283  | 7-day lookback in the incremental model                               |

There are about 50 dbt tests. Besides the usual unique / not null / accepted values / relationships, a few business rules are written as SQL tests: no two active reservations in the same apartment on the same night, every apartment-night appears once, review scores stay between 1 and 10. If a test fails, `dbt build` doesn't build the models after it.

The generator has its own pytest tests (deterministic output, no overlapping bookings or contracts). CI runs ruff, pytest, `terraform validate` and `dbt parse` on every push.

## Why it's built this way

The data is a few MB, so I didn't want anything that runs all the time. Athena charges per query, S3 costs almost nothing at this size, and the whole project stays under 1 USD a month on AWS. A warehouse like Redshift or Snowflake would be overkill here.

Iceberg is there mostly for `MERGE`, which makes the incremental model safe to rerun. Scheduling is a single GitHub Actions workflow because there is one daily job with steps that run in a straight line. I'd move to Airflow if there were several jobs depending on each other.

There are no AWS keys stored anywhere. Locally I use `aws login`, and GitHub Actions gets temporary credentials through OIDC. The pipeline role can read the whole lake but only write to the silver and gold prefixes, and it only trusts the `main` branch of this repo.

The dashboard is static on purpose. Since it only reads a JSON file at build time, a public link can't run queries or cost anything.

Other cost limits: a 5 USD budget alert with credits excluded, a 1 GB scan limit per query in the Athena workgroup, and query results that are deleted after 7 days.

## Things that went wrong

- GitHub Actions couldn't assume the AWS role even though the trust policy looked right. GitHub now uses a different OIDC subject for repositories created after July 2026 (`repo:owner@id/name@id:...` instead of `repo:owner/name:...`). I only found it after printing the token's `sub` claim in a temporary workflow step. There was also a duplicated `repo:` prefix in my condition.
- With the Athena workgroup set to enforce its own settings, dbt would have written tables into the query results bucket, which deletes everything after 7 days. I turned enforcement off and kept the scan limit.
- dbt-athena builds Iceberg tables at a new location and then swaps them in, so silver and gold need `s3_data_naming: schema_table_unique`.
- Athena's `sequence()` doesn't accept dates, so the calendar is generated from timestamps.
- dbt-core wouldn't install on Python 3.13 on Windows because of a dependency without a prebuilt wheel. The project uses Python 3.12.
- `data/` in `.gitignore` also ignored `dashboard/public/data`. It's `/data/` now.

## Running it

You need Python 3.12, AWS CLI 2.32+, Terraform 1.15+, Node.js 20.9+ and an AWS account.

```bash
python -m venv .venv
source .venv/bin/activate              # Git Bash on Windows: source .venv/Scripts/activate
pip install -r requirements.txt
python -m generator.main               # writes data/raw/

pip install pytest ruff
ruff check generator tests scripts
pytest
```

Infrastructure (create an S3 bucket for the Terraform state first and put its name in `infra/versions.tf`):

```bash
aws login --profile <profile>
export AWS_PROFILE=<profile>

cd infra
terraform init
terraform plan -out=tfplan
terraform apply tfplan
cd ..

aws s3 sync data/raw "s3://$(terraform -chdir=infra output -raw lake_bucket)/bronze/"
```

Transformations and dashboard:

```bash
export LAKE_BUCKET=$(terraform -chdir=infra output -raw lake_bucket)
export ATHENA_RESULTS_BUCKET=$(terraform -chdir=infra output -raw athena_results_bucket)

cd dbt && dbt build && cd ..
python scripts/export_dashboard_data.py

cd dashboard
npm install
npm run dev
```

The scheduled workflow also needs `github_sub_prefix` in `infra/variables.tf` (Settings > Actions > OIDC in your repo) and three repository variables: `AWS_PIPELINE_ROLE_ARN`, `LAKE_BUCKET` and `ATHENA_RESULTS_BUCKET`.

## Repo layout

```
generator/   data generator and config.yaml
infra/       Terraform (S3, Glue tables, Athena workgroup, IAM role for GitHub Actions)
dbt/         dbt project
scripts/     export for the dashboard
dashboard/   Next.js site
tests/       generator tests
docs/        data profiling
```

## If this were for the real company

I wouldn't copy this setup as it is. Booking.com and Airbnb only give API access to certified software partners, so the reservations would come from the channel manager the company already uses, with CSV exports as a fallback. At around 6,000 reservations a year, one Postgres database with the same dbt models would be simpler to maintain than S3 and Athena.

## Known gaps

- There's no live data source, so the daily run reprocesses the same data.
- An event more than 7 days late would be missed unless the model is fully refreshed from time to time.
- Booking pace isn't adjusted for apartments that were added during the year.
- Guest emails are hashed, but without a secret salt.
