import "./globals.css";

export const metadata = {
  title: "Rental data platform - Tivat demo",
  description:
    "Analytics for a short-term rental company, built on a serverless AWS data pipeline. Synthetic data.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="bg-neutral-50 text-neutral-900 antialiased">
        {children}
      </body>
    </html>
  );
}
