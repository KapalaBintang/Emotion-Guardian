"use client";

import React, { useState } from "react";
import {
  ShieldCheck,
  ShieldAlert,
  ShieldX,
  Flame,
  Wind,
  CheckCircle2,
  Sparkles,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

interface AngerGaugeProps {
  level: number;
  emotion: string;
  systemAction?: string;
  reasoning?: string;
}

export const AngerGauge: React.FC<AngerGaugeProps> = ({
  level = 1,
  emotion = "neutral",
  systemAction = "proceed_to_llm",
  reasoning = "Normal conversational state",
}) => {
  const [showBreathing, setShowBreathing] = useState(false);
  const safeEmotion = emotion || "neutral";
  const safeLevel = level || 1;

  // Dynamic configuration based on level
  const getTheme = (lvl: number) => {
    switch (lvl) {
      case 5:
        return {
          title: "Extreme Rage",
          subtitle: "Intervensi Aktif • Interaksi Diblokir Sementara",
          badge: "bg-red-500/10 text-red-400 border-red-500/30",
          orbGradient: "from-red-600 via-rose-700 to-amber-900 shadow-[0_0_80px_rgba(220,38,38,0.45)]",
          orbAnimation: "animate-orb-rage",
          textColor: "text-red-400",
          barColor: "bg-red-500",
          accentColor: "#ef4444",
          advice: "Tingkat kemarahan melampaui batas aman. Tarik napas panjang dan beri jeda sebelum melanjutkan percakapan.",
        };
      case 4:
        return {
          title: "High Anger",
          subtitle: "Agresi Vokal Kuat Terdeteksi",
          badge: "bg-rose-500/10 text-rose-400 border-rose-500/30",
          orbGradient: "from-rose-500 via-orange-600 to-zinc-900 shadow-[0_0_60px_rgba(244,63,94,0.35)]",
          orbAnimation: "animate-orb-rage",
          textColor: "text-rose-400",
          barColor: "bg-rose-500",
          accentColor: "#f43f5e",
          advice: "Nada bicara atau kata-kata Anda terdeteksi sangat tajam. AI memberi teguran tegas agar suasana mereda.",
        };
      case 3:
        return {
          title: "Elevated Tension",
          subtitle: "Kemarahan Nyata / Umpatan Terdeteksi",
          badge: "bg-amber-500/10 text-amber-400 border-amber-500/30",
          orbGradient: "from-amber-500 via-orange-700 to-zinc-900 shadow-[0_0_50px_rgba(245,158,11,0.3)]",
          orbAnimation: "animate-orb-breathe",
          textColor: "text-amber-400",
          barColor: "bg-amber-500",
          accentColor: "#f59e0b",
          advice: "Umpatan atau ketegangan emosi mulai naik. ESP32 menampilkan status Warning untuk mengingatkan Anda.",
        };
      case 2:
        return {
          title: "Mild Irritation",
          subtitle: "Frustrasi / Ketegangan Ringan",
          badge: "bg-yellow-500/10 text-yellow-300 border-yellow-500/30",
          orbGradient: "from-yellow-400 via-amber-600 to-zinc-900 shadow-[0_0_40px_rgba(250,204,21,0.25)]",
          orbAnimation: "animate-orb-breathe",
          textColor: "text-yellow-400",
          barColor: "bg-yellow-400",
          accentColor: "#facc15",
          advice: "Ada sedikit kejengkelan yang terasa. AI siap mendengarkan dan membantu mengurai masalah secara objektif.",
        };
      case 1:
      default:
        return {
          title: "Calm & Stable",
          subtitle: "Kondisi Emosional Seimbang & Optimal",
          badge: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
          orbGradient: "from-emerald-500 via-teal-700 to-zinc-900 shadow-[0_0_50px_rgba(16,185,129,0.25)]",
          orbAnimation: "animate-orb-breathe",
          textColor: "text-emerald-400",
          barColor: "bg-emerald-500",
          accentColor: "#10b981",
          advice: "Pikiran Anda dalam kondisi tenang dan fokus. Diskusi berjalan dalam mode optimal.",
        };
    }
  };

  const theme = getTheme(safeLevel);

  return (
    <div className="relative rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl transition-all duration-500 hover:border-white/[0.12] flex flex-col justify-between h-full">
      {/* Card Header */}
      <div className="flex items-center justify-between">
        <div>
          <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
            Emotional Core
          </span>
          <h2 className="text-xl font-semibold tracking-tight text-zinc-100 mt-0.5">
            {theme.title}
          </h2>
        </div>

        <div className="flex items-center gap-2">
          <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-mono font-medium ${theme.badge}`}>
            <span className="h-1.5 w-1.5 rounded-full bg-current" />
            {safeEmotion.toUpperCase()}
          </span>

          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-mono font-medium border ${
              systemAction === "block_llm"
                ? "bg-red-500/10 text-red-400 border-red-500/30 animate-pulse"
                : "bg-white/[0.04] text-zinc-400 border-white/[0.08]"
            }`}
          >
            {systemAction === "block_llm" ? "⛔ LLM HALTED" : "⚡ ACTIVE"}
          </span>
        </div>
      </div>

      {/* Centerpiece: Reactive Organic Orb */}
      <div className="relative flex flex-col items-center justify-center my-8">
        {/* Outer ambient glow circles */}
        <div className="absolute h-56 w-56 rounded-full bg-gradient-to-tr from-white/[0.02] to-transparent border border-white/[0.04] pointer-events-none" />
        <div className="absolute h-44 w-44 rounded-full border border-white/[0.06] pointer-events-none" />

        {/* The Breathing Orb */}
        <div
          className={`relative flex h-32 w-32 items-center justify-center rounded-full bg-gradient-to-tr ${theme.orbGradient} ${theme.orbAnimation} transition-all duration-700 cursor-pointer`}
          onClick={() => setShowBreathing(!showBreathing)}
          title="Klik untuk membuka panduan pernapasan"
        >
          {/* Inner glass lens */}
          <div className="flex h-24 w-24 flex-col items-center justify-center rounded-full bg-zinc-950/80 backdrop-blur-md border border-white/20 text-center shadow-inner">
            <span className="text-[10px] font-mono text-zinc-400 uppercase tracking-wider">
              Level
            </span>
            <span className={`text-4xl font-extrabold font-mono tracking-tighter ${theme.textColor}`}>
              {safeLevel}
            </span>
            <span className="text-[9px] font-mono text-zinc-500">
              / 5.0
            </span>
          </div>
        </div>

        <p className="text-xs text-zinc-400 mt-4 text-center max-w-xs font-medium">
          {theme.subtitle}
        </p>
      </div>

      {/* Segmented Level Slider */}
      <div className="space-y-2">
        <div className="flex justify-between items-center text-[11px] font-mono text-zinc-500">
          <span>Tingkat Kemarahan</span>
          <span className="text-zinc-300 font-semibold">Skala {safeLevel} dari 5</span>
        </div>

        <div className="grid grid-cols-5 gap-1.5">
          {[1, 2, 3, 4, 5].map((idx) => {
            const isFilled = idx <= safeLevel;
            return (
              <div
                key={idx}
                className={`h-2 rounded-full transition-all duration-500 ${
                  isFilled ? theme.barColor : "bg-zinc-800/60"
                }`}
              />
            );
          })}
        </div>
      </div>

      {/* Interactive De-escalation & Breathing Pacer Accordion */}
      <div className="mt-4 pt-3 border-t border-white/[0.06]">
        <button
          onClick={() => setShowBreathing(!showBreathing)}
          className="w-full flex items-center justify-between text-left text-xs text-zinc-400 hover:text-zinc-200 transition-colors py-1"
        >
          <span className="flex items-center gap-1.5 font-medium">
            <Wind className="h-3.5 w-3.5 text-emerald-400" />
            Latihan Relaksasi &amp; Catatan Sistem
          </span>
          {showBreathing ? (
            <ChevronUp className="h-3.5 w-3.5 text-zinc-500" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5 text-zinc-500" />
          )}
        </button>

        {showBreathing && (
          <div className="mt-2.5 rounded-xl bg-zinc-950/60 border border-white/[0.06] p-3 text-xs space-y-2 animate-in fade-in duration-300">
            <p className="text-zinc-300 leading-relaxed">
              {theme.advice}
            </p>
            {reasoning && (
              <p className="text-[11px] font-mono text-zinc-500 pt-1 border-t border-white/[0.04]">
                Decision Engine: &ldquo;{reasoning}&rdquo;
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
