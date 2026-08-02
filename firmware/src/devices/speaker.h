#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

// ============================================================
//  SpeakerDriver — STUB for Sprint 15.
//  DFPlayer Mini integration belongs to Sprint 16.
// ============================================================

class SpeakerDriver {
public:
    SpeakerDriver() = default;

    void begin();

    // Parse command and log intent. Returns false (no playback this sprint).
    bool execute(const JsonDocument& doc);
};
