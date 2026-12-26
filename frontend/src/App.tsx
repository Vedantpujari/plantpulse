import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { Layout } from "./components/Layout";
import { LoadingState } from "./components/States";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { MachinesPage } from "./pages/MachinesPage";
import { MachineDetailPage } from "./pages/MachineDetailPage";
import { ProductionPage } from "./pages/ProductionPage";
import { QualityPage } from "./pages/QualityPage";
import { EnergyPage } from "./pages/EnergyPage";
import { AnomaliesPage } from "./pages/AnomaliesPage";
import { MaintenancePage } from "./pages/MaintenancePage";
import { ImportReportsPage } from "./pages/ImportReportsPage";

const ProtectedShell: React.FC = () => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <LoadingState label="Checking session..." />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <Layout />;
};

export const App: React.FC = () => (
  <AuthProvider>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<ProtectedShell />}>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/machines" element={<MachinesPage />} />
          <Route path="/machines/:id" element={<MachineDetailPage />} />
          <Route path="/production" element={<ProductionPage />} />
          <Route path="/quality" element={<QualityPage />} />
          <Route path="/energy" element={<EnergyPage />} />
          <Route path="/anomalies" element={<AnomaliesPage />} />
          <Route path="/maintenance" element={<MaintenancePage />} />
          <Route path="/imports" element={<ImportReportsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
);

export default App;
