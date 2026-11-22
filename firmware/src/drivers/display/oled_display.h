#pragma once
#include "display_base.h"
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

class OLEDDisplay : public DisplayBase {
public:
    OLEDDisplay(uint8_t width, uint8_t height, uint8_t i2cAddr);
    virtual ~OLEDDisplay();

    bool begin() override;
    bool isReady() const override { return _ready; }

    void showBoot() override;
    void showStatus(const String& status) override;
    void showStatus(const char* status) override;
    void clear() override;
    void showTestResult(const String& component, bool ok) override;
    void showMessage(const String& line1, const String& line2 = "") override;
    void showAction(const String& emotion, int level, const String& message) override;
    void loop() override;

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
