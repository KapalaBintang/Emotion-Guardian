"use client";

import React, { useState } from "react";
import { MessageSquare, User, Bot, Clock, Volume2, ShieldAlert, Search, Filter } from "lucide-react";
import { InteractionHistoryItem } from "@/lib/api";

interface InteractionFeedProps {
  items: InteractionHistoryItem[];
}

export const InteractionFeed: React.FC<InteractionFeedProps> = ({ items }) => {
  const [filter, setFilter] = useState<"all" | "anger" | "calm">("all");
  const [search, setSearch] = useState("");

  const filteredItems = items.filter((item) => {
    // Filter by tab
    if (filter === "anger" && item.anger_level < 3) return false;
    if (filter === "calm" && item.anger_level >= 3) return false;

    // Filter by search text
    if (search.trim()) {
      const q = search.toLowerCase();
      return (
        item.user_transcript.toLowerCase().includes(q) ||
        item.ai_response.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const getLevelStyle = (level: number) => {
    switch (level) {
      case 5:
        return "bg-red-500/10 text-red-400 border-red-500/30";
      case 4:
        return "bg-rose-500/10 text-rose-400 border-rose-500/30";
      case 3:
        return "bg-amber-500/10 text-amber-400 border-amber-500/30";
      case 2:
        return "bg-yellow-500/10 text-yellow-300 border-yellow-500/30";
      default:
        return "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
    }
  };

  return (
    <div className="rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl flex flex-col h-[640px]">
      {/* Feed Header with Filter Tabs and Search */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-white/[0.06]">
        <div>
          <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
            Interaction Journal
          </span>
          <h2 className="text-xl font-semibold tracking-tight text-zinc-100 mt-0.5">
            Voice Conversation Stream
          </h2>
        </div>

        {/* Filters & Search */}
        <div className="flex items-center gap-3">
          {/* Tabs */}
          <div className="flex items-center rounded-xl bg-zinc-950/80 p-1 border border-white/[0.06] text-xs">
            <button
              onClick={() => setFilter("all")}
              className={`rounded-lg px-2.5 py-1 font-medium transition-all ${
                filter === "all" ? "bg-zinc-800 text-zinc-100 shadow-sm" : "text-zinc-500 hover:text-zinc-300"
              }`}
            >
              Semua ({items.length})
            </button>
            <button
              onClick={() => setFilter("anger")}
              className={`rounded-lg px-2.5 py-1 font-medium transition-all ${
                filter === "anger" ? "bg-zinc-800 text-rose-300 shadow-sm" : "text-zinc-500 hover:text-zinc-300"
              }`}
            >
              Kemarahan (LV 3-5)
            </button>
            <button
              onClick={() => setFilter("calm")}
              className={`rounded-lg px-2.5 py-1 font-medium transition-all ${
                filter === "calm" ? "bg-zinc-800 text-emerald-300 shadow-sm" : "text-zinc-500 hover:text-zinc-300"
              }`}
            >
              Tenang (LV 1-2)
            </button>
          </div>

          {/* Search Box */}
          <div className="relative hidden md:block">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-zinc-500" />
            <input
              type="text"
              placeholder="Cari transkrip..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="h-8 w-44 rounded-xl bg-zinc-950/80 border border-white/[0.06] pl-8 pr-3 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:border-white/20 transition-all"
            />
          </div>
        </div>
      </div>

      {/* Message List */}
      <div className="flex-1 overflow-y-auto pt-4 pr-1 space-y-4">
        {filteredItems.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center text-zinc-500 p-8">
            <ShieldAlert className="h-10 w-10 text-zinc-700 mb-2 stroke-1" />
            <p className="text-sm font-medium text-zinc-400">Belum ada riwayat untuk filter ini.</p>
            <p className="text-xs text-zinc-600 mt-1">
              Bicaralah melalui tombol &ldquo;Bicara&rdquo; untuk merekam interaksi baru.
            </p>
          </div>
        ) : (
          filteredItems.map((item) => {
            const timeStr = new Date(item.timestamp).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            });

            return (
              <div
                key={item.id}
                className="group rounded-2xl border border-white/[0.06] bg-zinc-950/40 p-4 space-y-3 transition-all duration-300 hover:border-white/[0.12] hover:bg-zinc-950/60"
              >
                {/* Meta Top Line */}
                <div className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-mono font-medium ${getLevelStyle(item.anger_level ?? 1)}`}>
                      <span className="h-1.5 w-1.5 rounded-full bg-current" />
                      LV {item.anger_level ?? 1} • {(item.emotion || "neutral").toUpperCase()}
                    </span>

                    <span className="flex items-center gap-1 text-[10px] font-mono text-zinc-500">
                      <Volume2 className="h-3 w-3 text-zinc-600" />
                      000{item.anger_level}.mp3
                    </span>
                  </div>

                  <span className="flex items-center gap-1 text-[11px] font-mono text-zinc-500">
                    <Clock className="h-3 w-3 text-zinc-600" />
                    {timeStr}
                  </span>
                </div>

                {/* User Speech Transcript */}
                <div className="flex items-start gap-3">
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-zinc-800/80 border border-white/5 text-zinc-400 mt-0.5">
                    <User className="h-3.5 w-3.5" />
                  </div>
                  <div className="flex-1 rounded-xl bg-white/[0.03] border border-white/[0.04] p-3 text-xs text-zinc-200 leading-relaxed font-sans">
                    &ldquo;{item.user_transcript}&rdquo;
                  </div>
                </div>

                {/* AI Guidance Message */}
                <div className="flex items-start gap-3">
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 mt-0.5">
                    <Bot className="h-3.5 w-3.5" />
                  </div>
                  <div className="flex-1 rounded-xl bg-emerald-500/[0.03] border border-emerald-500/15 p-3 text-xs text-emerald-200/90 leading-relaxed font-sans">
                    {item.ai_response}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
