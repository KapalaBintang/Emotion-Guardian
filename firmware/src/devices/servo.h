#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

// ============================================================
//  ServoDriver — STUB for Sprint 15.
//  Full movement implementation belongs to Sprint 16.
// ============================================================

class ServoDriver {
public:
    explicit ServoDriver(uint8_t pin);

    void begin();

    // Parse command and log the intent. Returns false (no movement this sprint).
    bool execute(const JsonDocument& doc);

    void loop();  // Reserved for non-blocking movement sequences

private:
    uint8_t _pin;
};
