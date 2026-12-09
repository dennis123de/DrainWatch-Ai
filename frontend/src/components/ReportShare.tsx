import { useEffect, useMemo, useState } from "react";
import { Check, Copy, QrCode, X } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";

export function ReportShare() {
  const [open, setOpen] = useState(false);
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");
  const reportUrl = useMemo(
    () => new URL("/report", import.meta.env.VITE_PUBLIC_URL || window.location.origin).toString(),
    [],
  );

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open]);

  async function copyLink() {
    try {
      if (!navigator.clipboard?.writeText) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(reportUrl);
      setCopyState("copied");
    } catch {
      setCopyState("failed");
    }
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => { setOpen((value) => !value); setCopyState("idle"); }}
        aria-label={open ? "Close report sharing options" : "Share report form"}
        aria-expanded={open}
        aria-haspopup="dialog"
        className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-700 shadow-sm hover:border-teal-300 hover:text-teal-800 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2"
      >
        <QrCode className="h-4 w-4" aria-hidden="true" />
        <span className="hidden sm:inline">Share report</span>
      </button>

      {open && (
        <section role="dialog" aria-label="Share the drain report form" className="absolute right-0 top-full z-[700] mt-2 w-[min(19rem,calc(100vw-1.5rem))] rounded-2xl border border-slate-200 bg-white p-4 shadow-xl">
          <div className="mb-3 flex items-start justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Open the report form</h2>
              <p className="mt-0.5 text-xs text-slate-500">Scan with a phone camera or copy the short link.</p>
            </div>
            <button type="button" onClick={() => setOpen(false)} aria-label="Close report QR code" className="inline-flex h-11 w-11 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2">
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div className="mx-auto mb-3 flex w-fit rounded-xl border border-slate-100 bg-white p-2">
            <QRCodeSVG value={reportUrl} size={184} level="M" marginSize={4} title="QR code linking to the DrainWatch report form" />
          </div>

          <a href={reportUrl} className="flex min-h-11 items-center justify-center truncate rounded-lg bg-slate-50 px-3 py-2 text-center text-xs font-semibold text-teal-800 underline decoration-teal-300 underline-offset-2 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2" title={reportUrl}>
            {new URL(reportUrl).host}/report
          </a>
          <button type="button" onClick={copyLink} className="mt-2 inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-lg bg-teal-800 px-3 text-xs font-bold text-white hover:bg-teal-900 focus:outline-none focus:ring-2 focus:ring-teal-700 focus:ring-offset-2">
            {copyState === "copied" ? <Check className="h-4 w-4" aria-hidden="true" /> : <Copy className="h-4 w-4" aria-hidden="true" />}
            {copyState === "copied" ? "Link copied" : "Copy report link"}
          </button>
          {copyState === "failed" && <p role="status" className="mt-2 text-center text-[11px] text-slate-500">Copy unavailable. Open the link above and copy it from your browser.</p>}
        </section>
      )}
    </div>
  );
}
