"use client";

import React, { useState, useEffect, useCallback } from "react";
import { Navbar } from "@/components/Navbar";
import { AngerGauge } from "@/components/AngerGauge";
import { VoiceController } from "@/components/VoiceController";
import { DeviceMirror } from "@/components/DeviceMirror";
import { InteractionFeed } from "@/components/InteractionFeed";
import { AnalyticsSection } from "@/components/AnalyticsSection";
import {
  fetchStats,
  fetchHistory,
  fetchDeviceStatus,
  fetchHealth,
  DashboardStats,
  InteractionHistoryItem,
  DeviceStatus,
  HealthStatus,
  InteractionResponseData,
} from "@/lib/api";
import { SlidersHorizontal } from "lucide-react";

export default function Home() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [history, setHistory] = useState<InteractionHistoryItem[]>([]);
  const [device, setDevice] = useState<DeviceStatus | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [backendOnline, setBackendOnline] = useState<boolean>(true);

  // Active state
  const [currentLevel, setCurrentLevel] = useState<number>(1);
  const [currentEmotion, setCurrentEmotion] = useState<string>("neutral");
  const [currentMessage, setCurrentMessage] = useState<string>(
    "Emotion Guardian siap mendengarkan."
  );
  const [systemAction, setSystemAction] = useState<string>("proceed_to_llm");
  const [reasoning, setReasoning] = useState<string>(
    "Kondisi awal stabil dan tenang."
  );

  const loadData = useCallback(async () => {
    try {
      const [statsData, historyData, deviceData, healthData] = await Promise.all([
        fetchStats(),
        fetchHistory(30),
        fetchDeviceStatus(),
        fetchHealth(),
      ]);

      if (healthData) {
        setHealth(healthData);
      }

      if (statsData) {
        setStats(statsData);
        setBackendOnline(true);
      } else {
        setBackendOnline(false);
      }

      if (historyData && historyData.length > 0) {
        setHistory(historyData);
        // Only update current level if not overridden manually in the last few seconds
        const latest = historyData[0];
        if (latest) {
          setCurrentLevel(latest.anger_level ?? 1);
          setCurrentEmotion(latest.emotion || "neutral");
          setCurrentMessage(latest.ai_response || "Emotion Guardian siap mendengarkan.");
        }
      }

      if (deviceData) {
        setDevice(deviceData);
      }
    } catch {
      setBackendOnline(false);
    }
  }, []);

  // Poll for background loop updates (from run_voice_loop.py)
  useEffect(() => {
    const initialTimer = setTimeout(() => {
      void loadData();
    }, 0);
    const interval = setInterval(() => {
      void loadData();
    }, 3500);
    return () => {
      clearTimeout(initialTimer);
      clearInterval(interval);
    };
  }, [loadData]);

  // Handle immediate update from VoiceController
  const handleInteractionComplete = (data: InteractionResponseData) => {
    if (!data.speech_detected || !data.transcript) {
      setCurrentMessage("Tidak ada suara atau percakapan yang terdeteksi.");
      return;
    }

    setCurrentLevel(data.anger_level ?? 1);
    setCurrentEmotion(data.emotion || "neutral");
    setCurrentMessage(data.ai_response);
    setSystemAction(data.decision?.system_action || "proceed_to_llm");
    setReasoning(data.decision?.reasoning || "");

    const newItem: InteractionHistoryItem = {
      id: Math.random().toString(),
      user_transcript: data.transcript,
      ai_response: data.ai_response,
      emotion: data.emotion || "neutral",
      anger_level: data.anger_level ?? 1,
      timestamp: new Date().toISOString(),
    };
    setHistory((prev) => [newItem, ...prev]);

    // Give the database a brief window to finish committing before refreshing history
    setTimeout(() => {
      loadData();
    }, 600);
  };

  // Quick Emotion Preview simulator (helps user test and preview levels easily)
  const simulateLevel = (lvl: number) => {
    setCurrentLevel(lvl);
    if (lvl === 5) {
      setCurrentEmotion("anger");
      setCurrentMessage("Tingkat kemarahan Anda melampaui batas aman. Sistem menolak respon langsung demi memberi ruang tenang.");
      setSystemAction("block_llm");
      setReasoning("Anger level 5 triggers immediate refusal and bypasses the LLM.");
    } else if (lvl === 4) {
      setCurrentEmotion("anger");
      setCurrentMessage("Aku mendengar kata-kata yang sangat tajam. Mari tarik napas dan jeda sejenak sebelum situasi memanas.");
      setSystemAction("proceed_to_llm");
      setReasoning("Anger level 4 requires a stern warning.");
    } else if (lvl === 3) {
      setCurrentEmotion("anger");
      setCurrentMessage("Aku mengerti kamu jengkel. Coba kita urai satu per satu apa yang membuatmu kesal.");
      setSystemAction("proceed_to_llm");
      setReasoning("Anger level 3 requires a mild warning.");
    } else if (lvl === 2) {
      setCurrentEmotion("neutral");
      setCurrentMessage("Aku mendengarmu. Ada yang terasa berat atau membingungkan?");
      setSystemAction("proceed_to_llm");
      setReasoning("Anger level 2 is within acceptable limits.");
    } else {
      setCurrentEmotion("neutral");
      setCurrentMessage("Semuanya terdengar baik dan terkendali. Apa yang ingin kita bahas hari ini?");
      setSystemAction("proceed_to_llm");
      setReasoning("Anger level 1 is calm and stable.");
    }
  };

  return (
    <div className="min-h-screen bg-[#090a0f] text-zinc-100 flex flex-col font-sans relative selection:bg-emerald-500/20 selection:text-emerald-300">
      {/* Subtle Dot Matrix Canvas */}
      <div className="absolute inset-0 bg-[radial-gradient(#ffffff08_1px,transparent_1px)] [background-size:24px_24px] pointer-events-none" />

      {/* Top Navbar */}
      <Navbar
        backendConnected={backendOnline}
        mqttConnected={device?.mqtt_connected ?? false}
        currentLevel={currentLevel}
        mockMode={health?.mock_mode ?? false}
        llmProvider={health?.llm_provider}
        audioInputMode={health?.audio_input_mode}
      />

      <main className="relative z-10 flex-1 container mx-auto max-w-7xl px-4 sm:px-8 py-8 space-y-8">
        {/* Quick Simulator Bar */}
        <div className="rounded-2xl border border-white/[0.06] bg-zinc-950/60 p-3 px-4 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2 text-zinc-400">
            <SlidersHorizontal className="h-4 w-4 text-emerald-400" />
            <span className="font-medium text-zinc-300">Simulasi Respon Emosi Cepat:</span>
            <span className="text-[11px] text-zinc-500 hidden md:inline">
              (Uji visual respon level 1-5 tanpa perlu bersuara)
            </span>
          </div>

          <div className="flex items-center gap-1.5 flex-wrap">
            <button
              onClick={() => simulateLevel(1)}
              className="rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 px-2.5 py-1 font-mono text-[11px] text-emerald-300 transition-colors"
            >
              LV 1: Calm
            </button>
            <button
              onClick={() => simulateLevel(2)}
              className="rounded-lg bg-yellow-500/10 hover:bg-yellow-500/20 border border-yellow-500/30 px-2.5 py-1 font-mono text-[11px] text-yellow-300 transition-colors"
            >
              LV 2: Tension
            </button>
            <button
              onClick={() => simulateLevel(3)}
              className="rounded-lg bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 px-2.5 py-1 font-mono text-[11px] text-amber-300 transition-colors"
            >
              LV 3: Warning
            </button>
            <button
              onClick={() => simulateLevel(4)}
              className="rounded-lg bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 px-2.5 py-1 font-mono text-[11px] text-rose-300 transition-colors"
            >
              LV 4: High Anger
            </button>
            <button
              onClick={() => simulateLevel(5)}
              className="rounded-lg bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 px-2.5 py-1 font-mono text-[11px] text-red-300 transition-colors"
            >
              LV 5: Blocked
            </button>
          </div>
        </div>

        {/* Analytics Top Row */}
        <section>
          <AnalyticsSection stats={stats} />
        </section>

        {/* Central Core Triptych: Emotional Core + Voice Companion + ESP32 Device Twin */}
        <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Column 1: Living Emotion Orb */}
          <div>
            <AngerGauge
              level={currentLevel}
              emotion={currentEmotion}
              systemAction={systemAction}
              reasoning={reasoning}
            />
          </div>

          {/* Column 2: Voice Controller Field Deck */}
          <div>
            <VoiceController
              onInteractionComplete={handleInteractionComplete}
            />
          </div>

          {/* Column 3: Physical ESP32 Live Chassis Mirror */}
          <div>
            <DeviceMirror
              level={currentLevel}
              emotion={currentEmotion}
              message={currentMessage}
              mqttConnected={device?.mqtt_connected ?? false}
              brokerHost={
                device?.broker_host ??
                process.env.NEXT_PUBLIC_MQTT_BROKER_HOST ??
                "localhost"
              }
            />
          </div>
        </section>

        {/* Bottom Section: Clean Audio Transcript Journal */}
        <section>
          <InteractionFeed items={history} />
        </section>
      </main>

      {/* Sleek Minimalist Footer */}
      <footer className="relative z-10 border-t border-white/[0.06] py-6 text-center text-xs text-zinc-500 font-mono">
        <p>Emotion Guardian • Real-Time AI IoT Anger Regulation Assistant • FastAPI &amp; Next.js</p>
      </footer>
    </div>
  );
}
