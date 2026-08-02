#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

// ============================================================
//  LEDDriver — controls a single GPIO indicator LED
//  Sprint 15: solid color + blink via millis().
//  Sprint 16: WS2812B NeoPixel ring with full animations.
// ============================================================

enum class LEDPattern { SOLID, BLINK, OFF };

class LEDDriver {
public:
    explicit LEDDriver(uint8_t pin);

    void begin();

    // Parse a JSON command and apply the requested LED state.
    // Expected fields: "action" (set|off), "brightness" (0-255), "pattern" (solid|blink|off)
    bool execute(const JsonDocument& doc);

    // Must be called every loop() — handles non-blocking blink timer.
    void loop();

    void setOff();
    void setSolid(uint8_t brightness);
    void setBlink(uint8_t brightness, uint32_t intervalMs = 500);

private:
    uint8_t    _pin;
    LEDPattern _pattern     = LEDPattern::OFF;
    uint8_t    _brightness  = 0;
    uint32_t   _blinkInterval = 500;
    uint32_t   _lastToggleMs  = 0;
    bool       _ledState      = false;

    void applyState();
};
