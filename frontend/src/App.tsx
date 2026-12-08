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
  const [page, setPage] = useState<PageKey>("map");
  const [drains, setDrains] = useState<Drain[]>(MOCK_DRAINS);
  const [zones, setZones] = useState<ZonesGeoJSON>(MOCK_ZONES);
  const [usingMock, setUsingMock] = useState(true);

  const refreshData = useCallback(async () => {
    const [dRes, zRes] = await Promise.all([getDrains(), getZones()]);
    setDrains(dRes.data);
    setZones(zRes.data);
    setUsingMock(dRes.usingMock || zRes.usingMock);
  }, []);

  useEffect(() => {
    refreshData();
  }, [refreshData]);

  return (
    <Layout activePage={page} onNavigate={setPage} usingMock={usingMock}>
      {page === "map" && <MapPage drains={drains} zones={zones} />}
      {page === "report" && <ReportPage onSubmitted={refreshData} />}
      {page === "plan" && <PlanPage drains={drains} />}
      {page === "simulator" && <SimulatorPage drains={drains} />}
      {page === "impact" && <ImpactPage />}
    </Layout>
  );
}

export default App;
