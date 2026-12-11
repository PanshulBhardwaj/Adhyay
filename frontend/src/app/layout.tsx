import type { Metadata, Viewport } from "next";
import { headers } from "next/headers";
import "@fontsource-variable/inter";
import "@fontsource-variable/source-serif-4";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: { default: "Adhyay — personalised JEE study", template: "%s · Adhyay" },
  description: "A diagnostic assessment and personalised study PDFs for JEE Main and Advanced, built from your own material.",
};

export const viewport: Viewport = { themeColor: "#e9e8e6" };

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // Reading the per-request nonce makes every page dynamically rendered, which lets Next.js attach the
  // nonce from src/proxy.ts to its scripts so the strict Content-Security-Policy can be enforced.
  await headers();
  return (
    <html lang="en-IN">
      <body className="min-h-dvh">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
