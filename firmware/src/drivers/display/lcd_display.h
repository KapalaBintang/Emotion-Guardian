#pragma once
#include "display_base.h"
#include <LiquidCrystal_I2C.h>

class LCDDisplay : public DisplayBase {
public:
    LCDDisplay(uint8_t cols, uint8_t rows, uint8_t i2cAddr);
    virtual ~LCDDisplay();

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
    uint8_t _cols;
    uint8_t _rows;
    uint8_t _addr;
    LiquidCrystal_I2C* _lcd = nullptr;
    bool _ready = false;

    // Scrolling state
    String _scrollText;
    int _scrollIndex = 0;
    uint32_t _lastScrollMs = 0;
};
