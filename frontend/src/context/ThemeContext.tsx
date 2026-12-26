import React, { createContext, useContext, useEffect, useState } from "react";

export type ThemeMode = "ivory" | "midnight";

interface ThemeContextValue {
  mode: ThemeMode;
  toggleMode: () => void;
  chartPalette: {
    oee: string;
    availability: string;
    performance: string;
    quality: string;
    energyIdle: string;
    energyRun: string;
    defect: string;
    maintenance: string;
    grid: string;
    axis: string;
    tooltipBg: string;
    tooltipText: string;
  };
}

const ThemeContext = createContext<ThemeContextValue | null>(null);
const KEY = "plantpulse_theme_mode";

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mode, setMode] = useState<ThemeMode>(() => {
    const saved = localStorage.getItem(KEY);
    return saved === "midnight" ? "midnight" : "ivory";
  });

  useEffect(() => {
    const root = document.documentElement;
    if (mode === "midnight") {
      root.classList.add("theme-midnight");
    } else {
      root.classList.remove("theme-midnight");
    }
    localStorage.setItem(KEY, mode);
  }, [mode]);

  const toggleMode = () => setMode((m) => (m === "ivory" ? "midnight" : "ivory"));

  const chartPalette =
    mode === "midnight"
      ? {
          oee: "#B9A7F5",
          availability: "#68D8E8",
          performance: "#D7BB82",
          quality: "#9BBE9A",
          energyIdle: "#D7BB82",
          energyRun: "#68D8E8",
          defect: "#F18E83",
          maintenance: "#8FAFD5",
          grid: "rgba(255,255,255,0.08)",
          axis: "#C5C8DA",
          tooltipBg: "#171A2B",
          tooltipText: "#FAF8F2",
        }
      : {
          oee: "#8976D6",
          availability: "#2D98AD",
          performance: "#B89143",
          quality: "#5E8B5D",
          energyIdle: "#D7BB82",
          energyRun: "#68D8E8",
          defect: "#E06D61",
          maintenance: "#5B7FA8",
          grid: "rgba(23,26,43,0.08)",
          axis: "#4B5068",
          tooltipBg: "#171A2B",
          tooltipText: "#FAF8F2",
        };

  return (
    <ThemeContext.Provider value={{ mode, toggleMode, chartPalette }}>
      {children}
    </ThemeContext.Provider>
  );
};

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error("useTheme must be used inside ThemeProvider");
  return ctx;
}
