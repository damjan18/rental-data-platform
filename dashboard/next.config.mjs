/** @type {import('next').NextConfig} */
const nextConfig = {
  // static HTML export: the site is plain files, no server and no AWS access
  output: "export",
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
      },
    },
  },
};

export default nextConfig;
