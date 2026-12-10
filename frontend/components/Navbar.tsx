"use client";

import React from "react";
import { Shield, Radio, Cpu, Activity, Waves } from "lucide-react";

interface NavbarProps {
  backendConnected: boolean;
  mqttConnected: boolean;
  currentLevel: number;
  mockMode?: boolean;
  llmProvider?: string;
  audioInputMode?: string;
}

export const Navbar: React.FC<NavbarProps> = ({
  backendConnected,
  mqttConnected,
  currentLevel,
  mockMode = false,
  llmProvider,
  audioInputMode,
}) => {
  const getLevelBadge = (lvl: number) => {
    switch (lvl) {
      case 5:
        return { label: "LV 5 RAGE", dot: "bg-red-500 animate-ping", text: "text-red-400 border-red-500/40 bg-red-950/30" };
      case 4:
        return { label: "LV 4 HIGH", dot: "bg-rose-500 animate-pulse", text: "text-rose-400 border-rose-500/40 bg-rose-950/30" };
      case 3:
        return { label: "LV 3 WARNING", dot: "bg-amber-500", text: "text-amber-400 border-amber-500/40 bg-amber-950/30" };
      case 2:
        return { label: "LV 2 TENSION", dot: "bg-yellow-400", text: "text-yellow-400 border-yellow-500/40 bg-yellow-950/30" };
      default:
        return { label: "LV 1 CALM", dot: "bg-emerald-400", text: "text-emerald-400 border-emerald-500/40 bg-emerald-950/30" };
    }
  };

  const badge = getLevelBadge(currentLevel);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-white/[0.08] bg-zinc-950/80 backdrop-blur-xl">
      <div className="container mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-8">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-b from-zinc-800 to-zinc-900 border border-white/10 shadow-inner">
            <Waves className="h-4 w-4 text-emerald-400" />
            <div className="absolute inset-0 rounded-xl bg-emerald-500/10 blur-sm pointer-events-none" />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-sm tracking-tight text-zinc-100">
                Emotion Guardian
              </span>
              <span className="rounded-md bg-white/[0.06] border border-white/[0.08] px-1.5 py-0.5 text-[10px] font-mono text-zinc-400 uppercase tracking-widest">
                v1.0
              </span>
            </div>
            <p className="text-[11px] text-zinc-500 hidden sm:block">
              Voice Emotion Regulation &amp; ESP32 IoT Twin
            </p>
          </div>
        </div>

        {/* Live Status Indicators */}
        <div className="flex items-center gap-2 sm:gap-3">
          {mockMode && (
            <div
              className="flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-[11px] font-mono font-semibold text-amber-300"
              title={`Demo/Testing Mock Mode active (LLM: ${llmProvider ?? "mock"}, Audio: ${audioInputMode ?? "mock"})`}
            >
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-pulse" />
              <span>MOCK MODE</span>
            </div>
          )}

          {/* Active Level Pill */}
          <div className={`hidden xs:flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-mono font-medium ${badge.text}`}>
            <span className={`h-1.5 w-1.5 rounded-full ${badge.dot}`} />
            <span>{badge.label}</span>
          </div>

          {/* Hardware Connection Pill */}
          <div className="flex items-center gap-2 rounded-full bg-zinc-900/90 border border-white/[0.08] px-3 py-1 text-xs">
            {/* Backend API */}
            <div className="flex items-center gap-1.5" title="FastAPI Backend">
              <span className={`h-1.5 w-1.5 rounded-full ${backendConnected ? "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]" : "bg-red-400"}`} />
              <span className="text-[11px] text-zinc-400 font-medium">API</span>
            </div>

            <span className="text-zinc-700">|</span>

            {/* ESP32 MQTT */}
            <div className="flex items-center gap-1.5" title="ESP32 IoT via MQTT">
              <span className={`h-1.5 w-1.5 rounded-full ${mqttConnected ? "bg-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.8)]" : "bg-zinc-600"}`} />
              <span className="text-[11px] text-zinc-400 font-medium">ESP32</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
