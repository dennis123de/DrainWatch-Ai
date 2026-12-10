import { useCallback, useEffect, useState } from "react";
import { getDrains, getZones } from "./api/client";
import type { Drain, ZonesGeoJSON } from "./api/types";
import { Layout, type PageKey } from "./components/Layout";
import { MOCK_DRAINS, MOCK_ZONES } from "./mock/data";
import { ImpactPage } from "./pages/ImpactPage";
import { MapPage } from "./pages/MapPage";
import { PlanPage } from "./pages/PlanPage";
import { ReportPage } from "./pages/ReportPage";
import { SimulatorPage } from "./pages/SimulatorPage";

export function App() {
  const [page, setPage] = useState<PageKey>(() => pageFromPath(window.location.pathname));
  const [drains, setDrains] = useState<Drain[]>(MOCK_DRAINS);
  const [zones, setZones] = useState<ZonesGeoJSON>(MOCK_ZONES);
  const [usingMock, setUsingMock] = useState(true);
  const [refreshing, setRefreshing] = useState(true);
  const [dataUnavailable, setDataUnavailable] = useState(false);

  const refreshData = useCallback(async () => {
    setRefreshing(true);
    try {
      const [dRes, zRes] = await Promise.all([getDrains(), getZones()]);
      setDrains(dRes.data);
      setZones(zRes.data);
      const useDemo = dRes.usingMock || zRes.usingMock;
      setUsingMock(useDemo);
      setDataUnavailable(useDemo);
    } catch {
      setUsingMock(true);
      setDataUnavailable(true);
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    refreshData();
    const handlePopState = () => setPage(pageFromPath(window.location.pathname));
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, [refreshData]);

  const handleNavigate = useCallback((nextPage: PageKey) => {
    setPage(nextPage);
    window.history.pushState(null, "", PAGE_PATHS[nextPage]);
  }, []);

  return (
    <Layout activePage={page} onNavigate={handleNavigate} usingMock={usingMock}>
      {refreshing && <div role="status" className="mx-auto mt-3 max-w-6xl px-4 text-xs text-slate-500">Checking live data. Demo data is ready if the service is offline…</div>}
      {dataUnavailable && !refreshing && <div role="status" className="mx-auto mt-3 flex max-w-6xl flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-900 sm:px-4">Live data is unavailable. Showing bundled demo data.<button type="button" onClick={refreshData} className="min-h-11 rounded-lg px-2 font-bold underline underline-offset-2 hover:bg-amber-100 focus:outline-none focus:ring-2 focus:ring-amber-700 focus:ring-offset-2">Retry connection</button></div>}
      {page === "map" && <MapPage drains={drains} zones={zones} />}
      {page === "report" && <ReportPage onSubmitted={refreshData} />}
      {page === "plan" && <PlanPage drains={drains} onDrainsChanged={refreshData} />}
      {page === "simulator" && <SimulatorPage drains={drains} />}
      {page === "impact" && <ImpactPage />}
    </Layout>
  );
}

const PAGE_PATHS: Record<PageKey, string> = {
  map: "/",
  report: "/report",
  plan: "/plan",
  simulator: "/simulate",
  impact: "/impact",
};

function pageFromPath(pathname: string): PageKey {
  const normalizedPath = pathname.replace(/\/+$/, "") || "/";
  return (Object.entries(PAGE_PATHS).find(([, path]) => path === normalizedPath)?.[0] as PageKey | undefined) ?? "map";
}

export default App;
