#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ============================================================
//  OLEDDriver — SSD1306 128x64 display (Sprint 16: full impl)
// ============================================================

class OLEDDriver {
public:
    OLEDDriver(uint8_t width, uint8_t height, uint8_t i2cAddr);
    ~OLEDDriver();

    // Returns false if display not found on I2C bus — non-fatal.
    bool begin();

    bool isReady() const { return _ready; }

    // Boot screen: "Emotion Guardian / Booting..."
    void showBoot();

    // Two-line status: "Emotion Guardian" + status string.
    void showStatus(const String& status);

    // Single large status line for state machine display.
    void showStatus(const char* status);

    // Print "COMPONENT ........ OK/FAIL" test result line.
    // Advances the cursor down — call clear() before first result.
    void showTestResult(const String& component, bool ok);

    // Full-screen centred message.
    void showMessage(const String& line1, const String& line2 = "");

    // Display the unified action command: Emotion, Level, and scrolling Message
    void showAction(const String& emotion, int level, const String& message);

    // Call continually to handle text scrolling
    void loop();

private:
    uint8_t            _width;
    uint8_t            _height;
    uint8_t            _addr;
    Adafruit_SSD1306*  _display = nullptr;
    bool               _ready   = false;
    uint8_t            _resultRow = 0;  // tracks row for showTestResult

    // Scrolling state
    String             _scrollText;
    int                _scrollIndex = 0;
    uint32_t           _lastScrollMs = 0;
};
