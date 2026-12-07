import { useState, type FormEvent } from "react";
import { submitReport } from "../api/client";
import type { ReportCreateResponse } from "../api/types";

interface ReportPageProps {
  onSubmitted: () => void;
}

export function ReportPage({ onSubmitted }: ReportPageProps) {
  const [file, setFile] = useState<File | null>(null);
  const [lat, setLat] = useState("6.5068");
  const [lon, setLon] = useState("3.3445");
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ReportCreateResponse | null>(null);

  function useDeviceGps() {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      setLat(pos.coords.latitude.toFixed(5));
      setLon(pos.coords.longitude.toFixed(5));
    });
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    try {
      const res = await submitReport(file, Number(lat), Number(lon), note || undefined);
      setResult(res.data);
      onSubmitted();
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-md space-y-4 p-4">
      <h2 className="text-base font-bold text-slate-900">Report a Blocked Drain</h2>
      <form onSubmit={handleSubmit} className="space-y-3 rounded-xl border bg-white p-4 shadow-sm">
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">Drain Photo</label>
          <input
            type="file"
            accept="image/*"
            capture="environment"
            required
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="w-full text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-teal-50 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-teal-700"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Latitude</label>
            <input
              type="number"
              step="any"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Longitude</label>
            <input
              type="number"
              step="any"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
        </div>

        <button
          type="button"
          onClick={useDeviceGps}
          className="text-xs font-medium text-teal-700 underline"
        >
          Use my current GPS location
        </button>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">Note (optional)</label>
          <input
            type="text"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="e.g. Heavy plastic sachet pileup"
            className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
          />
        </div>

        <button
          type="submit"
          disabled={!file || loading}
          className="w-full rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
        >
          {loading ? "Scoring..." : "Submit Report"}
        </button>
      </form>

      {result && (
        <div className="space-y-1 rounded-xl border border-teal-200 bg-teal-50 p-4 text-sm">
          <div className="font-bold text-teal-900">
            Score: {result.severity}/100 ({result.blockage_type})
          </div>
          <p className="text-xs text-teal-800">{result.reason}</p>
          <div className="pt-1 text-xs text-teal-900">
            Matched drain: <b>{result.drain_id ?? "New candidate"}</b> · New risk (est.):{" "}
            <b>{result.new_risk}</b>
            {result.rank_after && ` · Rank #${result.rank_after}`}
          </div>
        </div>
      )}
    </div>
  );
}
