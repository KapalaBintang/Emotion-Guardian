"use client";

import React from "react";
import { Cpu, Music, Radio, Sliders, Volume2, HardDrive } from "lucide-react";

interface DeviceMirrorProps {
  level: number;
  emotion: string;
  message?: string;
  mqttConnected: boolean;
  brokerHost?: string;
}

export const DeviceMirror: React.FC<DeviceMirrorProps> = ({
  level = 1,
  emotion = "neutral",
  message = "Guardian stands by ready to assist.",
  mqttConnected = true,
  brokerHost = "10.168.77.180",
}) => {
  const getTftState = (lvl: number) => {
    switch (lvl) {
      case 5:
        return {
          banner: "! RAGE / BLOCKED !",
          bannerStyle: "bg-red-600 text-white font-bold animate-pulse",
          faceColor: "text-red-500",
          eyes: "><",
          mouth: "___",
          ledGlow: "bg-red-500 shadow-[0_0_16px_rgba(239,68,68,1)] animate-ping",
          ledText: "Flash Red",
          track: "0005.mp3",
          trackName: "Rage Refusal",
          servo: "Danger (-90°)",
        };
      case 4:
        return {
          banner: "! HIGH ANGER (LV 4) !",
          bannerStyle: "bg-rose-950 text-rose-300 font-bold border-b border-rose-800",
          faceColor: "text-rose-400",
          eyes: "ò_ó",
          mouth: "﹏﹏",
          ledGlow: "bg-rose-500 shadow-[0_0_12px_rgba(244,63,94,0.9)] animate-pulse",
          ledText: "Blink Red",
          track: "0004.mp3",
          trackName: "Stern Warning",
          servo: "Warning (-45°)",
        };
      case 3:
        return {
          banner: "WARNING (LV 3)",
          bannerStyle: "bg-amber-950 text-amber-300 font-bold border-b border-amber-800",
          faceColor: "text-amber-400",
          eyes: "•_•",
          mouth: "---",
          ledGlow: "bg-orange-500 shadow-[0_0_10px_rgba(249,115,22,0.8)]",
          ledText: "Orange",
          track: "0003.mp3",
          trackName: "Mild Warning",
          servo: "Tilt (-30°)",
        };
      case 2:
        return {
          banner: "MILD TENSION (LV 2)",
          bannerStyle: "bg-zinc-800 text-yellow-300 font-medium",
          faceColor: "text-yellow-400",
          eyes: "o_o",
          mouth: "~.~",
          ledGlow: "bg-yellow-400 shadow-[0_0_8px_rgba(250,204,21,0.7)]",
          ledText: "Yellow",
          track: "0002.mp3",
          trackName: "Attentive Calming",
          servo: "Neutral (0°)",
        };
      case 1:
      default:
        return {
          banner: "STATUS: CALM",
          bannerStyle: "bg-zinc-800/90 text-emerald-400 font-medium",
          faceColor: "text-emerald-400",
          eyes: "^‿^",
          mouth: " ‿ ",
          ledGlow: "bg-emerald-400 shadow-[0_0_10px_rgba(52,211,153,0.8)]",
          ledText: "Green",
          track: "0001.mp3",
          trackName: "Peaceful Ambient",
          servo: "Neutral (0°)",
        };
    }
  };

  const tft = getTftState(level);

  return (
    <div className="relative rounded-2xl border border-white/[0.08] bg-zinc-900/40 p-6 backdrop-blur-xl transition-all duration-500 hover:border-white/[0.12] flex flex-col justify-between h-full">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <span className="text-[11px] font-mono tracking-widest text-zinc-500 uppercase block">
            Physical Companion
          </span>
          <h2 className="text-xl font-semibold tracking-tight text-zinc-100 mt-0.5">
            ESP32 Live Deck
          </h2>
        </div>

        <div className="flex items-center gap-1.5 rounded-full bg-white/[0.04] border border-white/[0.08] px-2.5 py-1 text-[11px] font-mono text-zinc-400">
          <span className={`h-1.5 w-1.5 rounded-full ${mqttConnected ? "bg-cyan-400" : "bg-zinc-600"}`} />
          <span>{mqttConnected ? "MQTT SYNCED" : "OFFLINE"}</span>
        </div>
      </div>

      {/* Boutique Hardware Chassis: 1.3" ST7789 TFT Display Mirror */}
      <div className="my-6 flex flex-col items-center">
        <div className="w-full max-w-[270px] rounded-2xl bg-gradient-to-b from-zinc-800 via-zinc-900 to-black p-3.5 border border-white/10 shadow-2xl ring-1 ring-black">
          {/* Hardware Sub-label */}
          <div className="flex items-center justify-between text-[9px] font-mono text-zinc-500 mb-2 px-1">
            <span>ST7789 • 240x240</span>
            <div className="flex items-center gap-1">
              <span className="text-zinc-600">LED:</span>
              <span className={`h-2 w-2 rounded-full ${tft.ledGlow}`} />
            </div>
          </div>

          {/* TFT Screen Interior */}
          <div className="relative h-44 w-full rounded-xl bg-black border border-zinc-800 flex flex-col justify-between overflow-hidden p-2.5 text-center select-none shadow-inner">
            {/* Screen Banner */}
            <div
              className={`w-full py-1 rounded text-[11px] font-mono tracking-widest uppercase transition-all duration-300 ${tft.bannerStyle}`}
            >
              {tft.banner}
            </div>

            {/* Pixel Character Face */}
            <div className="my-auto flex flex-col items-center justify-center">
              <span className={`text-3xl font-mono font-bold tracking-widest transition-colors duration-300 ${tft.faceColor}`}>
                {tft.eyes}
              </span>
              <span className={`text-xl font-mono mt-1 ${tft.faceColor}`}>
                {tft.mouth}
              </span>
            </div>

            {/* Terminal Transcript Ticker */}
            <div className="w-full bg-zinc-900/90 rounded px-2 py-1 text-left border border-white/5">
              <p className="text-[10px] font-mono text-zinc-400 truncate">
                &gt; {message || "Standing by..."}
              </p>
            </div>

            {/* Subtle Screen Scanline Overlay */}
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-transparent via-white/[0.02] to-transparent opacity-60" />
          </div>
        </div>
      </div>

      {/* Hardware Module Deck */}
      <div className="grid grid-cols-2 gap-2 text-xs">
        {/* DFPlayer Track */}
        <div className="rounded-xl bg-zinc-950/60 border border-white/[0.06] p-2.5 flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-zinc-900 text-zinc-400">
            <Volume2 className="h-3.5 w-3.5" />
          </div>
          <div className="min-w-0">
            <span className="text-[10px] font-mono text-zinc-500 uppercase block">Audio Track</span>
            <span className="font-semibold text-xs text-zinc-200 block truncate">{tft.track}</span>
          </div>
        </div>

        {/* Servo Motor */}
        <div className="rounded-xl bg-zinc-950/60 border border-white/[0.06] p-2.5 flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-zinc-900 text-zinc-400">
            <Sliders className="h-3.5 w-3.5" />
          </div>
          <div className="min-w-0">
            <span className="text-[10px] font-mono text-zinc-500 uppercase block">Servo Actuator</span>
            <span className="font-semibold text-xs text-zinc-200 block truncate">{tft.servo}</span>
          </div>
        </div>

        {/* RGB LED */}
        <div className="rounded-xl bg-zinc-950/60 border border-white/[0.06] p-2.5 flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-zinc-900 text-zinc-400">
            <Radio className="h-3.5 w-3.5" />
          </div>
          <div className="min-w-0">
            <span className="text-[10px] font-mono text-zinc-500 uppercase block">RGB State</span>
            <span className="font-semibold text-xs text-zinc-200 block truncate">{tft.ledText}</span>
          </div>
        </div>

        {/* MQTT Broker IP */}
        <div className="rounded-xl bg-zinc-950/60 border border-white/[0.06] p-2.5 flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-zinc-900 text-zinc-400">
            <HardDrive className="h-3.5 w-3.5" />
          </div>
          <div className="min-w-0">
            <span className="text-[10px] font-mono text-zinc-500 uppercase block">Broker Host</span>
            <span className="font-semibold text-xs text-zinc-200 block truncate">{brokerHost}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
