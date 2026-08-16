import type { Metadata } from "next";
import { headers } from "next/headers";
import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const requestHeaders = await headers();
  const host = requestHeaders.get("x-forwarded-host") ?? requestHeaders.get("host") ?? "localhost";
  const protocol = requestHeaders.get("x-forwarded-proto") ?? (host.includes("localhost") ? "http" : "https");
  const image = `${protocol}://${host}/og.png`;
  return {
    title: "OralScan AI",
    description: "Coleta estruturada para pesquisa em saúde oral.",
    openGraph: { title: "OralScan AI", description: "Coleta estruturada. Priorização experimental.", images: [image] },
    twitter: { card: "summary_large_image", title: "OralScan AI", description: "Coleta estruturada. Priorização experimental.", images: [image] },
  };
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR"><body>{children}</body></html>;
}
