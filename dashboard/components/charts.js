"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { CHANNEL_COLORS, SERIES } from "@/lib/colors";
import { channelLabel, eur, eurK, monthLabel, pct } from "@/lib/format";

const AXIS = { stroke: "#a3a3a3", fontSize: 12, tickLine: false };
const GRID = "#e5e5e5";
const LABEL = { fill: "#404040", fontSize: 12 };
const HOVER = { fill: "#f5f5f5" };
const MARGIN = { top: 16, right: 8, left: 0, bottom: 0 };

export function OccupancyChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={rows} margin={MARGIN}>
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis
          dataKey="month"
          tickFormatter={monthLabel}
          minTickGap={24}
          {...AXIS}
        />
        <YAxis
          domain={[0, 1]}
          tickFormatter={(v) => pct(v)}
          width={44}
          {...AXIS}
        />
        <Tooltip
          labelFormatter={monthLabel}
          formatter={(v) => [pct(v, 1), "Occupancy"]}
        />
        <Line
          dataKey="occupancy"
          stroke={SERIES[0]}
          strokeWidth={2}
          dot={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function NetRevenueChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={rows} margin={MARGIN}>
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis
          dataKey="month"
          tickFormatter={monthLabel}
          minTickGap={24}
          {...AXIS}
        />
        <YAxis tickFormatter={eurK} width={48} {...AXIS} />
        <Tooltip
          labelFormatter={monthLabel}
          formatter={(v) => [eur(v), "Company net revenue"]}
          cursor={HOVER}
        />
        <Bar
          dataKey="company_net_revenue"
          fill={SERIES[0]}
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ChannelMarginChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={rows} margin={MARGIN}>
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis dataKey="channel" tickFormatter={channelLabel} {...AXIS} />
        <YAxis tickFormatter={(v) => pct(v)} width={44} {...AXIS} />
        <Tooltip
          labelFormatter={channelLabel}
          formatter={(v) => [pct(v, 1), "Company margin"]}
          cursor={HOVER}
        />
        <Bar dataKey="company_margin_pct" radius={[4, 4, 0, 0]}>
          {rows.map((r) => (
            <Cell key={r.channel} fill={CHANNEL_COLORS[r.channel]} />
          ))}
          <LabelList
            dataKey="company_margin_pct"
            position="top"
            formatter={(v) => pct(v, 1)}
            {...LABEL}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function PaceChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={rows} barGap={2} margin={MARGIN}>
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis dataKey="stay_month" tickFormatter={monthLabel} {...AXIS} />
        <YAxis width={40} {...AXIS} />
        <Tooltip labelFormatter={monthLabel} cursor={HOVER} />
        <Legend iconType="square" wrapperStyle={{ fontSize: 12 }} />
        <Bar
          dataKey="nights_on_books"
          name="Booked nights now"
          fill={SERIES[0]}
          radius={[4, 4, 0, 0]}
        />
        <Bar
          dataKey="nights_on_books_last_year"
          name="Same date last year"
          fill={SERIES[1]}
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function WorkloadChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={rows} margin={MARGIN}>
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis dataKey="cleanings_that_day" {...AXIS} />
        <YAxis domain={[0, 10]} width={32} {...AXIS} />
        <Tooltip
          labelFormatter={(v) => `${v} cleanings that day`}
          formatter={(v) => [v.toFixed(2), "Avg cleanliness score"]}
          cursor={HOVER}
        />
        <Bar dataKey="avg_cleanliness" fill={SERIES[0]} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ExtraCleaningChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={rows} margin={MARGIN}>
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis
          dataKey="stay_length"
          tickFormatter={(v) => `${v} nights`}
          {...AXIS}
        />
        <YAxis tickFormatter={(v) => pct(v)} width={44} {...AXIS} />
        <Tooltip
          labelFormatter={(v) => `${v} nights`}
          formatter={(v) => [pct(v, 1), "Stays with extra cleaning"]}
          cursor={HOVER}
        />
        <Bar dataKey="attach_rate" fill={SERIES[0]} radius={[4, 4, 0, 0]}>
          <LabelList
            dataKey="attach_rate"
            position="top"
            formatter={(v) => pct(v, 1)}
            {...LABEL}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
