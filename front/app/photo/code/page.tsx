"use client";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import Image from "next/image";
import DrawNowButton from "../../components/DrawNowButton";

function PhotoCodeContent() {
  const code = useSearchParams().get("code") || "";
  return (
    <main className="min-h-screen flex flex-col items-center bg-[#033778] px-4 py-8 text-white">
      <Image
        src="/erni_logo_white.png"
        alt="ERNI Logo"
        width={240}
        height={80}
        priority
        className="object-contain"
      />
      <div className="flex-1 w-full max-w-md flex flex-col items-center justify-center gap-8 py-8">
        <p className="text-center text-xl">
          Your caricature is ready. Keep your number to draw it again.
        </p>
        <p
          aria-label="Your order number"
          className="text-center font-bold text-8xl break-all"
        >
          {code || "—"}
        </p>
        <DrawNowButton key={code} code={code} />
        <a
          href="https://www.linkedin.com/company/erni/"
          className="text-center underline"
        >
          Know more about ERNI
        </a>
      </div>
    </main>
  );
}

export default function PhotoCodePage() {
  return (
    <Suspense
      fallback={
        <main className="min-h-screen bg-[#033778] text-white p-8">
          Loading…
        </main>
      }
    >
      <PhotoCodeContent />
    </Suspense>
  );
}
