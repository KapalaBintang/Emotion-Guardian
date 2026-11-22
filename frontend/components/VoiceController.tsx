"use client";

import React, { useState } from "react";
import { Mic, MicOff, Loader2, Volume2, Sparkles, AlertCircle, Clock, Zap } from "lucide-react";
import { triggerInteract, InteractionResponseData } from "@/lib/api";

interface VoiceControllerProps {
  onInteractionComplete: (data: InteractionResponseData) => void;
}

export const VoiceController: React.FC<VoiceControllerProps> = ({
  onInteractionComplete,
}) => {
  const [isRecording, setIsRecording] = useState(false);
  const [duration, setDuration] = useState(5);
  const [error, setError] = useState<string | null>(null);
  const [lastProcessingTime, setLastProcessingTime] = useState<number | null>(null);

  const handleStartInteraction = async () => {
    setIsRecording(true);
    setError(null);

    try {
      const response = await triggerInteract(duration);

      if (response.status === "success" && response.data) {
        setLastProcessingTime(response.data.processing_time);
        onInteractionComplete(response.data);
      } else {
        setError(response.detail || "Terjadi kendala saat memproses audio.");
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Error";
      setError(`Gagal menghubungi server: ${message}`);
    } finally {
      setIsRecording(false);
    }
  };

  return (
    <div className="relative rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl transition-all duration-500 hover:border-white/[0.12] flex flex-col justify-between h-full">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
            Acoustic Interface
          </span>
          <h2 className="text-xl font-semibold tracking-tight text-zinc-100 mt-0.5">
            Voice Companion
          </h2>
        </div>

        {lastProcessingTime && (
          <div className="flex items-center gap-1.5 rounded-full bg-white/[0.04] border border-white/[0.08] px-2.5 py-1 text-[11px] font-mono text-zinc-400">
            <Zap className="h-3 w-3 text-emerald-400" />
            <span>{lastProcessingTime.toFixed(2)}s</span>
          </div>
        )}
      </div>

      {/* Main Interactive Mic Button & Waveform Area */}
      <div className="flex flex-col items-center justify-center my-8">
        <div className="relative flex items-center justify-center">
          {/* Animated acoustic ripples when active */}
          {isRecording && (
            <>
              <div className="absolute h-36 w-36 rounded-full border border-emerald-500/30 animate-ping pointer-events-none" />
              <div className="absolute h-48 w-48 rounded-full border border-emerald-500/10 animate-pulse pointer-events-none" />
            </>
          )}

          <button
            onClick={handleStartInteraction}
            disabled={isRecording}
            className={`group relative flex h-28 w-28 flex-col items-center justify-center rounded-full border transition-all duration-500 shadow-2xl ${
              isRecording
                ? "border-emerald-500 bg-emerald-950/40 text-emerald-300 shadow-[0_0_50px_rgba(16,185,129,0.3)] scale-105"
                : "border-white/15 bg-gradient-to-b from-zinc-800 to-zinc-900 text-zinc-100 hover:border-emerald-500/50 hover:shadow-[0_0_40px_rgba(16,185,129,0.2)] hover:scale-105 active:scale-95"
            }`}
          >
            {isRecording ? (
              <div className="flex flex-col items-center">
                {/* Active audio waveform bars */}
                <div className="flex items-center gap-1 h-8">
                  <div className="w-1 bg-emerald-400 rounded-full wave-bar-1" />
                  <div className="w-1 bg-emerald-400 rounded-full wave-bar-2" />
                  <div className="w-1 bg-emerald-400 rounded-full wave-bar-3" />
                  <div className="w-1 bg-emerald-400 rounded-full wave-bar-4" />
                  <div className="w-1 bg-emerald-400 rounded-full wave-bar-5" />
                </div>
                <span className="text-[10px] font-mono tracking-widest text-emerald-400 uppercase font-bold mt-1">
                  Mendengar
                </span>
              </div>
            ) : (
              <div className="flex flex-col items-center">
                <Mic className="h-8 w-8 text-zinc-200 group-hover:text-emerald-400 transition-colors" />
                <span className="text-[10px] font-mono tracking-widest text-zinc-400 group-hover:text-zinc-200 uppercase font-semibold mt-1.5">
                  Bicara
                </span>
              </div>
            )}
          </button>
        </div>

        <p className="text-xs text-zinc-400 mt-5 text-center font-medium">
          {isRecording ? (
            <span className="text-emerald-400 font-semibold animate-pulse">
              🎙️ Mikrofon aktif • Silero VAD mendeteksi suara...
            </span>
          ) : (
            <span>Sentuh tombol untuk berbicara dengan AI Guardian</span>
          )}
        </p>
      </div>

      {/* Duration Selector & Hands-free Card */}
      <div className="space-y-3">
        <div className="flex items-center justify-between rounded-xl bg-zinc-950/60 border border-white/[0.06] p-2 px-3">
          <span className="text-[11px] font-mono text-zinc-400">Jendela Rekam:</span>
          <div className="flex items-center gap-1.5">
            {[3, 5, 10].map((sec) => (
              <button
                key={sec}
                disabled={isRecording}
                onClick={() => setDuration(sec)}
                className={`rounded-lg px-2.5 py-1 text-xs font-mono font-medium transition-all ${
                  duration === sec
                    ? "bg-zinc-800 text-zinc-100 border border-white/20 shadow-sm"
                    : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                {sec}s
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-xl bg-red-500/10 border border-red-500/20 p-2.5 text-xs text-red-400">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span className="truncate">{error}</span>
          </div>
        )}

        <div className="rounded-xl border border-white/[0.06] bg-zinc-950/40 p-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-300">
            <Sparkles className="h-3.5 w-3.5 text-emerald-400" />
            <span>Mode Hands-Free Otomatis</span>
          </div>
          <p className="text-[11px] text-zinc-500 mt-1 leading-relaxed">
            Untuk interaksi non-stop tanpa perlu menekan tombol, buka terminal backend dan jalankan:
          </p>
          <code className="block mt-1 font-mono text-[10px] bg-black/60 border border-white/5 rounded-lg px-2.5 py-1.5 text-emerald-400 select-all">
            .venv\Scripts\python run_voice_loop.py
          </code>
        </div>
      </div>
    </div>
  );
};
