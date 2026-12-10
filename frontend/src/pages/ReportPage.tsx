import { useEffect, useRef, useState, type FormEvent } from "react";
import { Camera, Check, LocateFixed, MapPin, RotateCcw, Upload } from "lucide-react";
import L from "leaflet";
import { submitReport } from "../api/client";
import type { ReportCreateResponse } from "../api/types";

interface ReportPageProps {
  onSubmitted: () => void;
}

interface ReportResult {
  report: ReportCreateResponse;
  usingMock: boolean;
}

const DEFAULT_LOCATION = { lat: "6.5068", lon: "3.3445" };
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;

export function ReportPage({ onSubmitted }: ReportPageProps) {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [lat, setLat] = useState(DEFAULT_LOCATION.lat);
  const [lon, setLon] = useState(DEFAULT_LOCATION.lon);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [locating, setLocating] = useState(false);
  const [showPinMap, setShowPinMap] = useState(false);
  const [locationMessage, setLocationMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ReportResult | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function handleFileChange(selected: File | undefined) {
    setError(null);
    setResult(null);
    if (!selected) {
      setFile(null);
      return;
    }
    if (!selected.type.startsWith("image/")) {
      setFile(null);
      setError("Choose an image file to continue.");
      return;
    }
    if (selected.size > MAX_IMAGE_BYTES) {
      setFile(null);
      setError("This image is larger than 10 MB. Choose a smaller photo.");
      return;
    }
    setFile(selected);
  }

  function useDeviceGps() {
    setLocationMessage(null);
    if (!navigator.geolocation) {
      setLocationMessage("Location is unavailable in this browser. Enter coordinates or place a pin on the map.");
      return;
    }

    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setLat(position.coords.latitude.toFixed(5));
        setLon(position.coords.longitude.toFixed(5));
        setLocationMessage("Current location added. Check the pin before submitting.");
        setLocating(false);
      },
      (geoError) => {
        const message = geoError.code === geoError.PERMISSION_DENIED
          ? "Location permission was denied. Enter coordinates or place a pin on the map."
          : geoError.code === geoError.TIMEOUT
            ? "Location took too long to find. Enter coordinates or place a pin on the map."
            : "Could not get your location. Enter coordinates or place a pin on the map.";
        setLocationMessage(message);
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 30000 },
    );
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("Add a drain photo before submitting.");
      return;
    }

    const latitude = Number(lat);
    const longitude = Number(lon);
    if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90) {
      setError("Enter a latitude between −90 and 90.");
      return;
    }
    if (!Number.isFinite(longitude) || longitude < -180 || longitude > 180) {
      setError("Enter a longitude between −180 and 180.");
      return;
    }

    setError(null);
    setLoading(true);
    try {
      const response = await submitReport(file, latitude, longitude, note.trim() || undefined);
      setResult({ report: response.data, usingMock: response.usingMock });
      onSubmitted();
    } catch {
      setError("The report could not be sent. Check your connection and try again.");
    } finally {
      setLoading(false);
    }
  }

  function resetForm() {
    setResult(null);
    setError(null);
    setFile(null);
    setNote("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  return (
    <div className="mx-auto w-full max-w-2xl space-y-4 p-3 pb-5 sm:p-5">
      <header className="px-1 pt-1">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Field report</p>
        <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Report a blocked drain</h2>
        <p className="mt-1 text-sm text-slate-500">Add a photo and location so the response team can assess the risk.</p>
      </header>

      <form onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
        <section aria-labelledby="photo-heading" className="space-y-2">
          <div>
            <h3 id="photo-heading" className="text-sm font-bold text-slate-900">Drain photo</h3>
            <p className="mt-0.5 text-xs text-slate-500">Take a new photo or choose one from your device. Maximum 10 MB.</p>
          </div>
          <label className="flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-teal-300 bg-teal-50/60 px-3 py-3 text-sm font-semibold text-teal-800 transition hover:bg-teal-50 focus-within:ring-2 focus-within:ring-teal-600 focus-within:ring-offset-2">
            <Camera className="h-5 w-5 shrink-0" aria-hidden="true" />
            <span className="truncate">{file ? "Change drain photo" : "Open camera or choose photo"}</span>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(event) => handleFileChange(event.currentTarget.files?.[0])}
              className="sr-only"
            />
          </label>
          {file && (
            <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              {previewUrl && <img src={previewUrl} alt="Selected drain photo preview" className="h-16 w-16 shrink-0 rounded-lg object-cover" />}
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-slate-800">{file.name}</p>
                <p className="mt-0.5 text-xs text-slate-500">{(file.size / (1024 * 1024)).toFixed(1)} MB · Ready to upload</p>
              </div>
              <Check className="ml-auto h-5 w-5 shrink-0 text-teal-700" aria-label="Photo ready" />
            </div>
          )}
        </section>

        <section aria-labelledby="location-heading" className="space-y-3 border-t border-slate-100 pt-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h3 id="location-heading" className="text-sm font-bold text-slate-900">Location</h3>
              <p className="mt-0.5 text-xs text-slate-500">Use GPS or enter coordinates / move the map pin.</p>
            </div>
            <button
              type="button"
              onClick={useDeviceGps}
              disabled={locating}
              className="inline-flex min-h-11 shrink-0 items-center gap-1.5 rounded-lg border border-teal-200 bg-white px-2.5 text-xs font-semibold text-teal-800 hover:bg-teal-50 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2 disabled:opacity-60"
            >
              <LocateFixed className={`h-4 w-4 ${locating ? "animate-pulse" : ""}`} aria-hidden="true" />
              {locating ? "Finding…" : "Use GPS"}
            </button>
          </div>

          {locationMessage && <p role="status" className="rounded-lg bg-sky-50 px-3 py-2 text-xs text-sky-800">{locationMessage}</p>}

          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs font-medium text-slate-700">
              Latitude
              <input
                type="number"
                inputMode="decimal"
                step="any"
                min="-90"
                max="90"
                required
                value={lat}
                onChange={(event) => setLat(event.target.value)}
                className="mt-1.5 min-h-11 w-full rounded-lg border border-slate-300 px-3 text-base text-slate-900 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100"
              />
            </label>
            <label className="block text-xs font-medium text-slate-700">
              Longitude
              <input
                type="number"
                inputMode="decimal"
                step="any"
                min="-180"
                max="180"
                required
                value={lon}
                onChange={(event) => setLon(event.target.value)}
                className="mt-1.5 min-h-11 w-full rounded-lg border border-slate-300 px-3 text-base text-slate-900 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100"
              />
            </label>
          </div>

          <button
            type="button"
            aria-expanded={showPinMap}
            onClick={() => setShowPinMap((visible) => !visible)}
            className="inline-flex min-h-11 items-center gap-2 rounded-lg px-1 text-xs font-semibold text-teal-800 hover:text-teal-950 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2"
          >
            <MapPin className="h-4 w-4" aria-hidden="true" />
            {showPinMap ? "Hide map pin" : "Choose location on map"}
          </button>
          {showPinMap && <LocationPinPicker lat={lat} lon={lon} onChange={(nextLat, nextLon) => { setLat(nextLat); setLon(nextLon); setLocationMessage("Map pin location selected."); }} />}
        </section>

        <section className="space-y-2 border-t border-slate-100 pt-4">
          <label htmlFor="report-note" className="block text-sm font-bold text-slate-900">What did you see? <span className="font-normal text-slate-600">Optional</span></label>
          <textarea
            id="report-note"
            value={note}
            onChange={(event) => setNote(event.target.value)}
            maxLength={500}
            rows={3}
            placeholder="For example: plastic waste blocking the inlet after heavy rain"
            className="w-full resize-y rounded-xl border border-slate-300 px-3 py-2.5 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-teal-600 focus:ring-2 focus:ring-teal-100"
          />
          <p className="text-right text-[11px] text-slate-600">{note.length}/500</p>
        </section>

        {error && <p role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-800">{error}</p>}

        <button
          type="submit"
          disabled={!file || loading}
          className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-teal-800 px-4 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-teal-900 focus:outline-none focus:ring-2 focus:ring-teal-700 focus:ring-offset-2 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {loading ? <><span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" aria-hidden="true" /> Scoring report…</> : <><Upload className="h-4 w-4" aria-hidden="true" /> Submit report</>}
        </button>
      </form>

      {result && <ResultCard result={result} onReset={resetForm} />}
    </div>
  );
}

function LocationPinPicker({ lat, lon, onChange }: { lat: string; lon: string; onChange: (lat: string, lon: string) => void }) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markerRef = useRef<L.Marker | null>(null);
  const onChangeRef = useRef(onChange);
  const latitude = Number(lat);
  const longitude = Number(lon);

  useEffect(() => {
    onChangeRef.current = onChange;
  }, [onChange]);

  useEffect(() => {
    if (!containerRef.current) return;
    const start: L.LatLngExpression = Number.isFinite(latitude) && Number.isFinite(longitude)
      ? [latitude, longitude]
      : [Number(DEFAULT_LOCATION.lat), Number(DEFAULT_LOCATION.lon)];
    const map = L.map(containerRef.current, { zoomControl: false }).setView(start, 15);
    mapRef.current = map;
    L.control.zoom({ position: "topright" }).addTo(map);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    const pinIcon = L.divIcon({
      className: "report-pin-icon",
      html: '<span class="report-pin-dot"></span>',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });
    const marker = L.marker(start, { icon: pinIcon, draggable: true }).addTo(map);
    markerRef.current = marker;
    const publishLocation = (position: L.LatLng) => {
      marker.setLatLng(position);
      onChangeRef.current(position.lat.toFixed(5), position.lng.toFixed(5));
    };
    marker.on("dragend", () => publishLocation(marker.getLatLng()));
    map.on("click", (event: L.LeafletMouseEvent) => publishLocation(event.latlng));
    const resizeFrame = window.requestAnimationFrame(() => map.invalidateSize());

    return () => {
      window.cancelAnimationFrame(resizeFrame);
      map.remove();
      mapRef.current = null;
      markerRef.current = null;
    };
    // The map instance is mounted once; coordinate changes are synced below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!markerRef.current || !Number.isFinite(latitude) || !Number.isFinite(longitude)) return;
    const position: L.LatLngExpression = [latitude, longitude];
    markerRef.current.setLatLng(position);
    mapRef.current?.panTo(position, { animate: false });
  }, [latitude, longitude]);

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div ref={containerRef} className="h-56 w-full" role="application" aria-label="Map for choosing report location" />
      <p className="flex items-center gap-1.5 border-t border-slate-100 px-3 py-2 text-xs text-slate-500">
        <MapPin className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" /> Tap the map or drag the pin to set the drain location.
      </p>
    </div>
  );
}

function ResultCard({ result, onReset }: { result: ReportResult; onReset: () => void }) {
  const { report, usingMock } = result;
  return (
    <section aria-live="polite" className={`space-y-4 rounded-2xl border p-4 shadow-sm sm:p-5 ${usingMock ? "border-amber-200 bg-amber-50" : "border-teal-200 bg-teal-50"}`}>
      <div className="flex items-start gap-3">
        <span className={`mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${usingMock ? "bg-amber-100 text-amber-800" : "bg-teal-100 text-teal-800"}`}>
          <Check className="h-5 w-5" aria-hidden="true" />
        </span>
        <div>
          <h3 className={`text-base font-bold ${usingMock ? "text-amber-950" : "text-teal-950"}`}>
            {usingMock ? "Demo result · not sent to server" : "Report scored"}
          </h3>
          <p className={`mt-0.5 text-xs ${usingMock ? "text-amber-900" : "text-teal-900"}`}>
            {usingMock ? "The API was unavailable, so this is a sample result." : `Report ${report.report_id} has been assessed.`}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div className="rounded-xl bg-white/80 p-3">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Severity</p>
          <p className="mt-1 text-lg font-bold text-slate-900">{report.severity}<span className="text-sm font-medium text-slate-500">/100</span></p>
          <p className="text-xs capitalize text-slate-600">{report.blockage_type}</p>
        </div>
        <div className="rounded-xl bg-white/80 p-3">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Updated risk</p>
          <p className="mt-1 text-lg font-bold text-slate-900">{report.new_risk}<span className="text-sm font-medium text-slate-500">/100</span></p>
          <p className="text-xs text-slate-600">{report.drain_id ?? "New candidate"}</p>
        </div>
      </div>

      <div className="rounded-xl bg-white/80 p-3">
        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Assessment</p>
        <p className="mt-1 text-sm leading-relaxed text-slate-800">{report.reason}</p>
        {report.rank_after !== null && (
          <p className="mt-2 text-sm font-semibold text-slate-800">
            Updated priority: #{report.rank_after}{report.rank_before !== null ? ` (previously #${report.rank_before})` : ""}
          </p>
        )}
      </div>

      {report.is_duplicate && (
        <p className="rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-xs font-medium text-sky-900">
          Duplicate photo detected and merged with earlier report {report.duplicate_of_report_id ?? ""}. Existing drain priority was preserved.
        </p>
      )}
      {report.suspicious && (
        <p className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-900">
          Flagged as suspicious ({(report.spam_flags ?? []).join(", ") || "consistency check"}) and routed to review.
        </p>
      )}
      {report.needs_review && <p className="rounded-lg border border-amber-200 bg-amber-100 px-3 py-2 text-xs font-medium text-amber-900">This report needs a field review before the result is treated as confirmed.</p>}

      <button type="button" onClick={onReset} className="inline-flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-semibold text-teal-900 hover:bg-white/70 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2">
        <RotateCcw className="h-4 w-4" aria-hidden="true" /> Report another drain
      </button>
    </section>
  );
}
