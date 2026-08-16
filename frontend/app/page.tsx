import type { Metadata } from "next";
import { OralScanApp } from "./OralScanApp";

export const metadata: Metadata = {
  title: "OralScan AI | Coleta de pesquisa",
  description: "Coleta estruturada e priorização experimental de lesões orais.",
};

export default function Home() {
  return <OralScanApp />;
}
