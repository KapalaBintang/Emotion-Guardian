#include "led.h"
#include "../system/logger.h"

static const char* TAG = "LED";

LEDDriver::LEDDriver(uint8_t pin) : _pin(pin) {}

void LEDDriver::begin() {
    pinMode(_pin, OUTPUT);
    setOff();
    LOG_INFO(TAG, "Initialised");
}

bool LEDDriver::execute(const JsonDocument& doc) {
    const char* action = doc["action"] | "set";
    uint8_t     bri    = doc["brightness"] | 255;
    const char* pat    = doc["pattern"]    | "solid";

    if (strcmp(action, "off") == 0 || strcmp(pat, "off") == 0) {
        setOff();
        LOG_INFO(TAG, "OFF");
        return true;
    }

    if (strcmp(pat, "blink") == 0) {
        uint32_t interval = doc["duration_ms"] | 500;
        setBlink(bri, interval);
        LOG_INFO(TAG, "BLINK");
        return true;
    }

    // Default: solid
    setSolid(bri);
    LOG_INFO(TAG, String("SOLID brightness=") + bri);
    return true;
}

void LEDDriver::loop() {
    if (_pattern != LEDPattern::BLINK) return;

    uint32_t now = millis();
    if (now - _lastToggleMs >= _blinkInterval) {
        _ledState    = !_ledState;
        _lastToggleMs = now;
        // Map 0-255 brightness to HIGH/LOW for single GPIO
        digitalWrite(_pin, _ledState ? HIGH : LOW);
    }
}

void LEDDriver::setOff() {
    _pattern = LEDPattern::OFF;
    digitalWrite(_pin, LOW);
}

void LEDDriver::setSolid(uint8_t brightness) {
    _pattern    = LEDPattern::SOLID;
    _brightness = brightness;
    // Single GPIO: treat any brightness > 0 as HIGH
    digitalWrite(_pin, brightness > 0 ? HIGH : LOW);
}

void LEDDriver::setBlink(uint8_t brightness, uint32_t intervalMs) {
    _pattern       = LEDPattern::BLINK;
    _brightness    = brightness;
    _blinkInterval = intervalMs;
    _lastToggleMs  = millis();
}

void LEDDriver::applyState() {
    // Reserved for WS2812B color application in Sprint 16
}
