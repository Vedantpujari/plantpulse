import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, ArrowUpRight, FlaskConical } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const DEMO_ACCOUNTS = [
  { role: "Owner", email: "owner@plantpulse.local", pwd: "owner123" },
  { role: "Production Mgr", email: "prod@plantpulse.local", pwd: "prod123" },
  { role: "Maintenance Eng", email: "maint@plantpulse.local", pwd: "maint123" },
  { role: "Quality Inspector", email: "quality@plantpulse.local", pwd: "qual123" },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("owner@plantpulse.local");
  const [password, setPassword] = useState("owner123");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="insight-shell animate-insight-in grid w-full max-w-4xl overflow-hidden rounded-[26px] md:grid-cols-12">
        <div className="insight-purple-hero relative flex flex-col justify-between p-8 md:col-span-5">
          <div className="text-lg font-semibold tracking-tight text-white">PlantPulse</div>
          <div className="my-10">
            <h1 className="text-3xl font-light leading-tight tracking-tight text-white">
              Manufacturing Intelligence,{" "}
              <span className="font-semibold">clarified.</span>
            </h1>
            <p className="mt-3 text-xs leading-relaxed text-white/80">
              Real OEE calculations, explainable anomaly diagnostics, energy intensity, and
              closed-loop maintenance in one cohesive workspace.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {["OEE", "Defects", "Energy", "CMMS"].map((chip) => (
              <span
                key={chip}
                className="rounded-full bg-white/20 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-white backdrop-blur"
              >
                {chip}
              </span>
            ))}
          </div>
        </div>

        <div className="flex flex-col justify-center bg-[#09090C] p-8 md:col-span-7">
          <h2 className="text-xl font-medium text-white">Sign in to overview</h2>
          <p className="mt-1 text-xs text-[#80808F]">
            Sahyadri Precision Components · Chakan Cluster Demo
          </p>

          <div className="mt-4 flex items-start gap-2 rounded-xl border border-[#A18CFF]/30 bg-[#7B5CFF]/12 p-3 text-xs text-[#D5CCFF]">
            <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-[#B4A2FF]" />
            <p>
              <strong>Transparency:</strong> Demo readings are explicitly labeled{" "}
              <span className="font-mono font-semibold">SIMULATED</span> — not live factory telemetry.
            </p>
          </div>

          {error && (
            <div className="mt-4 flex items-center gap-2 rounded-xl border border-[#E34A27]/45 bg-[#E34A27]/15 p-3 text-xs text-[#FFB3A2]">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label className="mb-1.5 block text-xs text-[#9B9BA8]">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full rounded-xl border border-white/10 bg-[#121217] px-3.5 py-2.5 text-sm text-white outline-none focus:border-[#8B6BFF]"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs text-[#9B9BA8]">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full rounded-xl border border-white/10 bg-[#121217] px-3.5 py-2.5 text-sm text-white outline-none focus:border-[#8B6BFF]"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="insight-purple-btn flex w-full items-center justify-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign in"}
              <ArrowUpRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-6 border-t border-white/[0.08] pt-4">
            <p className="mb-2 text-[10px] font-semibold uppercase tracking-widest text-[#6C6C79]">
              Quick Role Switcher
            </p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword(acc.pwd);
                  }}
                  className="rounded-xl border border-white/[0.08] bg-[#111116] px-3 py-2 text-left text-xs transition-colors hover:border-[#8B6BFF]/50"
                >
                  <div className="font-medium text-white">{acc.role}</div>
                  <div className="truncate font-mono text-[10px] text-[#7A7A89]">{acc.email}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
