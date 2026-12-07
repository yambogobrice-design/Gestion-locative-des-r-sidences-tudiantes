import type { Metadata } from "next";
import { Geist_Mono, Inter } from "next/font/google";
import { ResiGestProvider } from "@/lib/store";
import "./globals.css";

// Police des maquettes du livrable L2
const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin", "latin-ext"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "ResiGest · Résidences étudiantes 2iE",
  description: "Gestion locative des résidences étudiantes de 2iE (DSG)",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr" data-theme="2ie" className={`${inter.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="min-h-full bg-base-200 text-base-content">
        <ResiGestProvider>{children}</ResiGestProvider>
      </body>
    </html>
  );
}
