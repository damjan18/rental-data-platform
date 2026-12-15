const eurFormat = new Intl.NumberFormat("en-GB", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0,
});

export const eur = (v) => eurFormat.format(v);
export const eurK = (v) => (v === 0 ? "€0" : `€${Math.round(v / 1000)}k`);
export const pct = (v, digits = 0) => `${(v * 100).toFixed(digits)}%`;

export const monthLabel = (iso) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  });

export const channelLabel = (channel) =>
  ({ booking: "Booking.com", airbnb: "Airbnb", direct: "Direct" })[channel] ??
  channel;
