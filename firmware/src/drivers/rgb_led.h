#pragma once
#include <Arduino.h>
#include <FastLED.h>

// ============================================================
//  RGBLed — WS2812B NeoPixel driver via FastLED (Sprint 16)
//  Non-blocking breathe animation using millis() + sine curve.
// ============================================================

enum class LEDAnim { NONE, BREATHE };

class RGBLed {
public:
    // pin: FastLED data pin; numLeds: strip/ring length; brightness: 0-255
    RGBLed(uint8_t pin, uint8_t numLeds, uint8_t brightness = 100);

    // Call once in setup().
    void begin();

    // Solid colour helpers
    void red();
    void green();
    void blue();
    void white();
    void yellow();
    void orange();
    void purple();
    void off();
    void setColor(CRGB color);

    // Non-blocking breathe animation — call loop() to tick it.
    void breathe(CRGB color);
    void stopAnimation();

    // Must be called every loop() iteration.
    void loop();

private:
    uint8_t    _pin;
    uint8_t    _numLeds;
    uint8_t    _brightness;
    CRGB*      _leds = nullptr;

    LEDAnim    _anim         = LEDAnim::NONE;
    CRGB       _animColor    = CRGB::Black;
    uint32_t   _animTickMs   = 0;
    float      _animPhase    = 0.0f;

    static constexpr uint32_t BREATHE_TICK_MS = 20;   // update every 20 ms
    static constexpr float    BREATHE_SPEED   = 0.05f; // radians per tick

    void applyAll(CRGB color);
};
