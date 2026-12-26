import React, { useEffect, useState } from "react";
import { Download, FlaskConical, UploadCloud } from "lucide-react";
import { apiRequest, downloadAuthenticatedCsv } from "../api/client";
import type { ImportJob, UploadResult } from "../types";
import { useAuth } from "../context/AuthContext";
import { SimulatedBadge, StatusBadge } from "../components/Badges";

const DATASETS = [
  { key: "production_runs", label: "Production Shift Runs" },
  { key: "downtime_events", label: "Downtime Events" },
  { key: "defect_logs", label: "Quality Defect Logs" },
  { key: "energy_readings", label: "Energy Meter Readings" },
];

export const ImportReportsPage: React.FC = () => {
  const { canResetDemo } = useAuth();
  const [datasetType, setDatasetType] = useState("production_runs");
  const [file, setFile] = useState<File | null>(null);
  const [markSimulated, setMarkSimulated] = useState(false);
  const [result, setResult] = useState<UploadResult | null>(null);
  const [history, setHistory] = useState<ImportJob[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadHistory = () => {
    apiRequest<ImportJob[]>("/api/imports/history")
      .then(setHistory)
      .catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const upload = async (commit: boolean) => {
    if (!file) {
      setErr("Choose a CSV file first.");
      return;
    }
    setBusy(true);
    setErr(null);
    setMsg(null);
    try {
      const fd = new FormData();
      fd.append("dataset_type", datasetType);
      fd.append("commit", String(commit));
      fd.append("is_simulated", String(markSimulated));
      fd.append("file", file);
      const res = await apiRequest<UploadResult>("/api/imports/upload", {
        method: "POST",
        body: fd,
      });
      setResult(res);
      if (commit) {
        setMsg(`Imported ${res.valid_rows} valid row(s) (${res.error_rows} error(s)).`);
        loadHistory();
      } else {
        setMsg(`Validation preview complete: ${res.valid_rows} valid, ${res.error_rows} error(s).`);
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleResetDemo = async () => {
    setBusy(true);
    setErr(null);
    setMsg(null);
    try {
      const res = await apiRequest<{ message: string }>("/api/imports/seed-simulated?days=21", {
        method: "POST",
      });
      setMsg(res.message);
      loadHistory();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Reset failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold text-[#eef2f6]">CSV Import & Management Reports</h1>
        <p className="text-xs text-[#9aa7b8]">
          Brownfield onboarding path for non-networked legacy machines: validate CSV shift logs with row-level errors before importing, or export clean reporting tables (Power BI ready).
        </p>
      </div>

      {msg && <div className="rounded-md border border-teal-500/30 bg-teal-500/10 px-3.5 py-2 text-xs text-teal-200">{msg}</div>}
      {err && <div className="rounded-md border border-red-500/30 bg-red-500/10 px-3.5 py-2 text-xs text-red-300">{err}</div>}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="space-y-4 rounded-lg border border-[#24303f] bg-[#121820] p-4 xl:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[#eef2f6]">Validated CSV Upload</h2>
            <a
              href={`/api/imports/templates/${datasetType}/download`}
              className="inline-flex items-center gap-1 text-xs text-teal-400 hover:text-teal-300"
            >
              <Download className="h-3.5 w-3.5" /> Download Sample Template
            </a>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-[#9aa7b8]">Dataset Type</label>
              <select
                value={datasetType}
                onChange={(e) => {
                  setDatasetType(e.target.value);
                  setResult(null);
                }}
                className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-3 py-2 text-xs text-[#eef2f6]"
              >
                {DATASETS.map((d) => (
                  <option key={d.key} value={d.key}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-[#9aa7b8]">CSV File (max 5 MB)</label>
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setFile(e.target.files?.[0] || null);
                  setResult(null);
                }}
                className="w-full rounded border border-[#24303f] bg-[#0b0f14] px-2.5 py-1.5 text-xs text-[#9aa7b8] file:mr-2 file:rounded file:border-0 file:bg-[#18202b] file:px-2 file:py-1 file:text-xs file:text-[#eef2f6]"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-[#9aa7b8]">
            <input
              type="checkbox"
              checked={markSimulated}
              onChange={(e) => setMarkSimulated(e.target.checked)}
              className="rounded border-[#334356] bg-[#0b0f14]"
            />
            Tag imported rows as <span className="font-mono text-amber-300">is_simulated = true</span> (check if testing synthetic data)
          </label>

          <div className="flex flex-wrap gap-2">
            <button
              disabled={busy}
              onClick={() => upload(false)}
              className="inline-flex items-center gap-1.5 rounded border border-[#334356] bg-[#18202b] px-3 py-1.5 text-xs font-medium text-[#eef2f6] hover:border-teal-500/40 disabled:opacity-50"
            >
              Validate Preview
            </button>
            <button
              disabled={busy || !file}
              onClick={() => upload(true)}
              className="inline-flex items-center gap-1.5 rounded bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-500 disabled:opacity-50"
            >
              <UploadCloud className="h-3.5 w-3.5" /> Commit Valid Rows
            </button>
          </div>

          {result && (
            <div className="space-y-2 rounded-md border border-[#24303f] bg-[#0e1319] p-3 text-xs">
              <div className="flex flex-wrap gap-4 font-mono tabular-nums">
                <span>Total: <strong>{result.total_rows}</strong></span>
                <span className="text-emerald-400">Valid: <strong>{result.valid_rows}</strong></span>
                <span className="text-red-400">Errors: <strong>{result.error_rows}</strong></span>
              </div>
              {result.errors.length > 0 && (
                <div className="max-h-40 overflow-y-auto rounded border border-red-500/25 bg-red-500/5 p-2 text-[11px] text-red-300">
                  {result.errors.map((er, i) => (
                    <div key={i} className="font-mono">Row {er.row}: {er.error}</div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="rounded-lg border border-[#24303f] bg-[#121820] p-4">
            <h2 className="mb-2 text-sm font-semibold text-[#eef2f6]">Export Management Reports</h2>
            <p className="mb-3 text-xs text-[#9aa7b8]">Download normalized CSVs ready for Excel, Power Query, or Power BI.</p>
            <div className="space-y-2">
              {[...DATASETS, { key: "work_orders", label: "Maintenance Work Orders" }].map((d) => (
                <button
                  key={d.key}
                  onClick={() => downloadAuthenticatedCsv(`/api/analytics/reports/export?dataset=${d.key}`, `plantpulse_${d.key}.csv`)}
                  className="flex w-full items-center justify-between rounded border border-[#24303f] bg-[#161e28] px-3 py-2 text-xs text-[#eef2f6] hover:border-teal-500/40"
                >
                  <span>{d.label}</span>
                  <Download className="h-3.5 w-3.5 text-teal-400" />
                </button>
              ))}
            </div>
          </div>

          {canResetDemo && (
            <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4">
              <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-amber-300">
                <FlaskConical className="h-4 w-4" /> Regenerate Demo Data (Owner)
              </div>
              <p className="mb-3 text-[11px] text-amber-200/80">
                Resets plant records and creates 21 days of fresh SIMULATED data with intentional fault scenarios.
              </p>
              <button
                disabled={busy}
                onClick={handleResetDemo}
                className="w-full rounded border border-amber-500/40 bg-amber-500/15 px-3 py-1.5 text-xs font-medium text-amber-200 hover:bg-amber-500/25 disabled:opacity-50"
              >
                Reset & Seed 21 Days (SIMULATED)
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="overflow-x-auto rounded-lg border border-[#24303f] bg-[#121820] p-4">
        <h3 className="mb-3 text-sm font-semibold text-[#eef2f6]">Import Audit Log</h3>
        {history.length === 0 ? (
          <p className="text-xs text-[#6e7d91]">No CSV imports recorded yet.</p>
        ) : (
          <table className="w-full min-w-[640px] text-left text-xs">
            <thead className="border-b border-[#24303f] text-[11px] uppercase text-[#9aa7b8]">
              <tr>
                <th className="py-2">File</th>
                <th className="py-2">Dataset</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Valid / Total</th>
                <th className="py-2 text-right">Errors</th>
                <th className="py-2">Tag</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1d2735]">
              {history.map((j) => (
                <tr key={j.id}>
                  <td className="py-2 font-mono">{j.filename}</td>
                  <td className="py-2 text-[#9aa7b8]">{j.dataset_type}</td>
                  <td className="py-2"><StatusBadge status={j.status} /></td>
                  <td className="py-2 text-right font-mono">{j.valid_rows} / {j.total_rows}</td>
                  <td className="py-2 text-right font-mono text-red-400">{j.error_rows}</td>
                  <td className="py-2">{j.is_simulated ? <SimulatedBadge compact /> : <span className="text-[#9aa7b8]">CSV</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
