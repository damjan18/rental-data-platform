import {
  ChannelMarginChart,
  ExtraCleaningChart,
  NetRevenueChart,
  OccupancyChart,
  PaceChart,
  WorkloadChart,
} from "@/components/charts";
import { Kpi, Section, Table } from "@/components/ui";
import { channelLabel, eur, pct } from "@/lib/format";
import data from "@/public/data/dashboard.json";

const REPO_URL = "https://github.com/damjan18/rental-data-platform";

const sum = (rows, key) => rows.reduce((total, row) => total + row[key], 0);

export default function Page() {
  const last12 = data.monthly_portfolio.slice(-12);
  const booked = sum(last12, "booked_nights");
  const available = sum(last12, "available_nights");
  const revenue = sum(last12, "room_revenue");

  const lastFullYear = Number(data.data_as_of.slice(0, 4)) - 1;
  const channels = data.channel_margin_by_year.filter(
    (r) => r.year === lastFullYear,
  );
  const margin = (channel) =>
    channels.find((r) => r.channel === channel)?.company_margin_pct ?? 0;

  const rushed = data.cleaning_quality.find((r) => r.is_rushed);
  const normal = data.cleaning_quality.find((r) => !r.is_rushed);
  const topOwner = data.top_owners_last_12_months[0];

  return (
    <main className="mx-auto max-w-6xl px-4 py-10">
      <header>
        <h1 className="text-2xl font-semibold">
          Short-term rentals in Tivat: portfolio analytics
        </h1>
        <p className="mt-2 max-w-3xl text-sm text-neutral-600">
          A demo of what a property management company could see from its own
          booking and operations data. All data is synthetic, generated to
          follow how such a company works (60 apartments, owners paying a
          management fee, bookings from Booking.com, Airbnb and direct). Data as
          of {data.data_as_of}.{" "}
          <a href={REPO_URL} className="underline">
            Source code and pipeline
          </a>
        </p>
      </header>

      <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Kpi
          label="Occupancy"
          value={pct(booked / available, 1)}
          detail="last 12 months"
        />
        <Kpi
          label="ADR"
          value={eur(revenue / booked)}
          detail="revenue per booked night"
        />
        <Kpi
          label="RevPAR"
          value={eur(revenue / available)}
          detail="revenue per available night"
        />
        <Kpi
          label="Company net revenue"
          value={eur(sum(last12, "company_net_revenue"))}
          detail="after channel commission and cleaning"
        />
      </div>

      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <Section
          title="Occupancy by month"
          note="Share of available nights that were booked. Owner stays excluded. The last month is month to date."
        >
          <OccupancyChart rows={data.monthly_portfolio} />
        </Section>

        <Section
          title="Company net revenue by month"
          note="Management fee minus channel commission, plus extra cleaning charges, minus cleaning cost."
        >
          <NetRevenueChart rows={data.monthly_portfolio} />
        </Section>

        <Section
          title={`What the company keeps per channel, ${lastFullYear}`}
          note={`The company pays channel commission out of its own fee. A direct booking left ${pct(
            margin("direct"),
            1,
          )} of the booking value, against ${pct(margin("booking"), 1)} for Booking.com.`}
        >
          <ChannelMarginChart rows={channels} />
          <Table
            rowKey="channel"
            rows={channels}
            columns={[
              { key: "channel", label: "Channel", format: channelLabel },
              {
                key: "room_revenue",
                label: "Booking value",
                format: eur,
                align: "right",
              },
              {
                key: "channel_commission",
                label: "Commission",
                format: eur,
                align: "right",
              },
              {
                key: "company_margin",
                label: "Company keeps",
                format: eur,
                align: "right",
              },
            ]}
          />
        </Section>

        <Section
          title="Booking pace for the next 12 months"
          note="Nights booked as of today compared with what was booked on the same date last year. Part of the growth comes from apartments added during the year."
        >
          <PaceChart rows={data.booking_pace} />
        </Section>

        <Section
          title="Cleaning workload and guest scores"
          note={`Stays after a rushed cleaning (under 85% of the standard time) scored ${rushed?.avg_cleanliness} for cleanliness, against ${normal?.avg_cleanliness} after a normal one.`}
        >
          <WorkloadChart rows={data.cleanliness_by_daily_workload} />
          <p className="mt-2 text-xs text-neutral-500">
            Average cleanliness score (1-10) by number of cleanings the team had
            that day.
          </p>
        </Section>

        <Section
          title="Extra mid-stay cleaning"
          note="Share of full-service stays that ordered an extra cleaning."
        >
          <ExtraCleaningChart rows={data.extra_cleaning_attach} />
        </Section>

        <Section title="Neighborhoods, last 12 months">
          <Table
            rowKey="neighborhood"
            rows={data.neighborhoods_last_12_months}
            columns={[
              { key: "neighborhood", label: "Neighborhood" },
              { key: "units", label: "Units", align: "right" },
              {
                key: "occupancy",
                label: "Occupancy",
                format: (v) => pct(v, 1),
                align: "right",
              },
              { key: "adr", label: "ADR", format: eur, align: "right" },
              { key: "revpar", label: "RevPAR", format: eur, align: "right" },
            ]}
          />
        </Section>

        <Section
          title="Owner concentration, last 12 months"
          note={`The largest owner (${topOwner?.units} apartments) brings ${pct(
            topOwner?.share ?? 0,
            1,
          )} of the company's net revenue.`}
        >
          <Table
            rowKey="owner_id"
            rows={data.top_owners_last_12_months.slice(0, 5)}
            columns={[
              { key: "owner_id", label: "Owner" },
              { key: "units", label: "Units", align: "right" },
              {
                key: "company_net_revenue",
                label: "Net revenue",
                format: eur,
                align: "right",
              },
              {
                key: "share",
                label: "Share",
                format: (v) => pct(v, 1),
                align: "right",
              },
            ]}
          />
        </Section>

        <Section
          title="Orphan nights"
          note="Gaps of one or two unsold nights between two bookings. They are hard to sell and point to minimum-stay rules."
        >
          <Table
            rowKey="year"
            rows={data.orphan_nights_by_year}
            columns={[
              { key: "year", label: "Year" },
              { key: "gaps", label: "Gaps", align: "right" },
              { key: "nights", label: "Nights", align: "right" },
            ]}
          />
        </Section>
      </div>

      <footer className="mt-10 border-t border-neutral-200 pt-4 text-xs text-neutral-500">
        S3 and Athena with Iceberg tables, transformed with dbt, refreshed daily
        by GitHub Actions.{" "}
        <a href={REPO_URL} className="underline">
          {REPO_URL.replace("https://", "")}
        </a>
      </footer>
    </main>
  );
}
