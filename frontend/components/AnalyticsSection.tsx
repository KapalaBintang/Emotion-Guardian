"use client";

import React from "react";
import { TrendingUp, ShieldCheck, Activity, BarChart2 } from "lucide-react";
import { DashboardStats } from "@/lib/api";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
} from "recharts";

interface AnalyticsSectionProps {
  stats: DashboardStats | null;
}

export const AnalyticsSection: React.FC<AnalyticsSectionProps> = ({ stats }) => {
  const calmScore = stats?.calm_score ?? 100;
  const avgLevel = stats?.average_anger_level ?? 1.0;
  const totalInteractions = stats?.total_interactions ?? 0;

  // Prepare Level distribution data for BarChart
  const distributionData = [
    { name: "LV 1", count: stats?.level_counts?.["1"] ?? 0, color: "#10b981", label: "Calm" },
    { name: "LV 2", count: stats?.level_counts?.["2"] ?? 0, color: "#facc15", label: "Tension" },
    { name: "LV 3", count: stats?.level_counts?.["3"] ?? 0, color: "#f97316", label: "Warning" },
    { name: "LV 4", count: stats?.level_counts?.["4"] ?? 0, color: "#f43f5e", label: "High" },
    { name: "LV 5", count: stats?.level_counts?.["5"] ?? 0, color: "#ef4444", label: "Rage" },
  ];

  const trendData = stats?.recent_trend?.length
    ? stats.recent_trend
    : [
        { time: "00:00", level: 1 },
        { time: "00:01", level: 1 },
      ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {/* 1. Calm Score Card */}
      <div className="rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl flex flex-col justify-between">
        <div className="flex items-center justify-between">
          <div>
            <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
              Regulation Index
            </span>
            <h3 className="text-base font-semibold text-zinc-100 mt-0.5">
              Calm Score
            </h3>
          </div>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <ShieldCheck className="h-4 w-4" />
          </div>
        </div>

        <div className="my-4 flex items-baseline gap-3">
          <span className="text-5xl font-extrabold font-mono tracking-tight text-emerald-400">
            {calmScore}%
          </span>
          <span className="text-xs text-zinc-400 font-medium">
            {calmScore >= 80
              ? "Kondisi sangat tenang & terkontrol"
              : calmScore >= 50
              ? "Terdapat fluktuasi emosi moderat"
              : "Eskalasi tinggi sering terdeteksi"}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-2 pt-3 border-t border-white/[0.06] text-xs">
          <div>
            <span className="text-[10px] font-mono text-zinc-500 uppercase block">
              Total Interaksi
            </span>
            <span className="font-bold text-sm font-mono text-zinc-200">
              {totalInteractions} sesi
            </span>
          </div>
          <div>
            <span className="text-[10px] font-mono text-zinc-500 uppercase block">
              Rata-rata Emosi
            </span>
            <span className="font-bold text-sm font-mono text-cyan-400">
              LV {avgLevel.toFixed(1)} / 5
            </span>
          </div>
        </div>
      </div>

      {/* 2. Anger Trend AreaChart */}
      <div className="rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl flex flex-col justify-between">
        <div className="flex items-center justify-between mb-2">
          <div>
            <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
              Temporal Dynamics
            </span>
            <h3 className="text-base font-semibold text-zinc-100 mt-0.5">
              Anger Timeline
            </h3>
          </div>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
            <TrendingUp className="h-4 w-4" />
          </div>
        </div>

        <div className="h-32 w-full my-auto">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={trendData}>
              <defs>
                <linearGradient id="calmGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="time" hide />
              <YAxis domain={[1, 5]} hide />
              <Tooltip
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    return (
                      <div className="rounded-xl bg-zinc-950/90 border border-white/10 px-3 py-1.5 text-xs font-mono text-zinc-200 shadow-xl backdrop-blur-md">
                        <span className="text-zinc-400 text-[10px] block">
                          Waktu: {payload[0].payload.time}
                        </span>
                        <span className="font-bold text-emerald-400">
                          Anger Level {payload[0].value}
                        </span>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <Area
                type="monotone"
                dataKey="level"
                stroke="#10b981"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#calmGradient)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="flex items-center justify-between text-[11px] font-mono text-zinc-500 pt-2 border-t border-white/[0.06]">
          <span>Riwayat Terbaru</span>
          <span>Fluktuasi Terkendali</span>
        </div>
      </div>

      {/* 3. Level Distribution BarChart */}
      <div className="rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl flex flex-col justify-between">
        <div className="flex items-center justify-between mb-2">
          <div>
            <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
              Frequency Spectrum
            </span>
            <h3 className="text-base font-semibold text-zinc-100 mt-0.5">
              Level Distribution
            </h3>
          </div>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
            <BarChart2 className="h-4 w-4" />
          </div>
        </div>

        <div className="h-32 w-full my-auto">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={distributionData}>
              <XAxis dataKey="name" stroke="#52525b" fontSize={10} tickLine={false} axisLine={false} />
              <YAxis hide />
              <Tooltip
                cursor={{ fill: "rgba(255, 255, 255, 0.03)" }}
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    return (
                      <div className="rounded-xl bg-zinc-950/90 border border-white/10 px-3 py-1.5 text-xs font-mono text-zinc-200 shadow-xl backdrop-blur-md">
                        <span className="block font-semibold">
                          {payload[0].payload.name} ({payload[0].payload.label})
                        </span>
                        <span className="text-zinc-400">{payload[0].value} kali muncul</span>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {distributionData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="flex items-center justify-between text-[11px] font-mono text-zinc-500 pt-2 border-t border-white/[0.06]">
          <span>Toleransi Emosi</span>
          <span>Ambang Batas Dinamis</span>
        </div>
      </div>
    </div>
  );
};
