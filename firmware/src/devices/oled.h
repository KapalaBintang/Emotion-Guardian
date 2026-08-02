#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

// ============================================================
//  OLEDDriver — SSD1306 128x64 display
//  Sprint 15: text display + status screen.
//  Sprint 16: icons, animations, multi-line layout.
// ============================================================

// Forward-declare to avoid pulling the full Adafruit headers into every TU
class Adafruit_SSD1306;

class OLEDDriver {
public:
    OLEDDriver(uint8_t width, uint8_t height, uint8_t i2cAddr);
    ~OLEDDriver();

    // Returns false if display not found on I2C bus
    bool begin();

    // Parse JSON command and display text.
    // Expected field: "text"
    bool execute(const JsonDocument& doc);

    void clear();
    void showText(const String& line1, const String& line2 = "");
    void showStatus(const char* state);  // Used by the state machine

private:
    uint8_t _width;
    uint8_t _height;
    uint8_t _addr;
    Adafruit_SSD1306* _display = nullptr;
    bool              _ready   = false;
};
