import type { Metadata } from "next";
import React from "react";

export const metadata: Metadata = {
  title: "Voice & Chatbot Agent Starter Kit",
  description: "Interactive Voice & Chatbot Agent Console (Next.js + Python)",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="id">
      <body style={{ margin: 0, fontFamily: "system-ui, sans-serif", background: "#0b1020", color: "#e8edf7" }}>
        {children}
      </body>
    </html>
  );
}
