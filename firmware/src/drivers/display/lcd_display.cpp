#include "lcd_display.h"

LCDDisplay::LCDDisplay(uint8_t cols, uint8_t rows, uint8_t i2cAddr)
    : _cols(cols), _rows(rows), _addr(i2cAddr) {}

LCDDisplay::~LCDDisplay() {
    delete _lcd;
}

bool LCDDisplay::begin() {
    _lcd = new LiquidCrystal_I2C(_addr, _cols, _rows);
    _lcd->init();
    _lcd->backlight();
    _lcd->clear();
    _ready = true;
    // We assume true since LiquidCrystal_I2C doesn't easily return connection status on init()
    return true;
}

void LCDDisplay::showBoot() {
    if (!_ready) return;
    _lcd->clear();
    _lcd->setCursor(0, 0);
    _lcd->print("Emotion Guardian");
    _lcd->setCursor(0, 1);
    _lcd->print("Booting...");
}

void LCDDisplay::showStatus(const String& status) {
    showStatus(status.c_str());
}

void LCDDisplay::showStatus(const char* status) {
    if (!_ready) return;
    _lcd->clear();
    _lcd->setCursor(0, 0);
    _lcd->print("Emotion Guardian");
    _lcd->setCursor(0, 1);
    _lcd->print(status);
}

void LCDDisplay::clear() {
    if (!_ready) return;
    _lcd->clear();
}

void LCDDisplay::showTestResult(const String& component, bool ok) {
    if (!_ready) return;
    _lcd->clear();
    _lcd->setCursor(0, 0);
    _lcd->print(component.substring(0, 16));
    _lcd->setCursor(0, 1);
    _lcd->print(ok ? "OK" : "FAIL");
    // LCD only has 2 lines, so we overwrite instead of stacking like OLED
}

void LCDDisplay::showMessage(const String& line1, const String& line2) {
    if (!_ready) return;
    _lcd->clear();
    _lcd->setCursor(0, 0);
    _lcd->print(line1.substring(0, _cols));
    if (line2.length() > 0) {
        _lcd->setCursor(0, 1);
        _lcd->print(line2.substring(0, _cols));
    }
}

void LCDDisplay::showAction(const String& emotion, int level, const String& message) {
    if (!_ready) return;
    _lcd->clear();
    _lcd->setCursor(0, 0);
    
    String header = "ANGER LV" + String(level);
    _lcd->print(header);

    _scrollText = message;
    _scrollIndex = 0;
    _lastScrollMs = millis();
    
    _lcd->setCursor(0, 1);
    if (_scrollText.length() <= _cols) {
        _lcd->print(_scrollText);
    } else {
        _lcd->print(_scrollText.substring(0, _cols));
    }
}

void LCDDisplay::loop() {
    if (!_ready || _scrollText.length() <= _cols) return;
    
    uint32_t now = millis();
    if (now - _lastScrollMs >= 400) {  // slightly slower scroll for LCD
        _lastScrollMs = now;
        _scrollIndex++;
        if (_scrollIndex > (int)_scrollText.length() - _cols) {
            _scrollIndex = 0;
        }
        
        _lcd->setCursor(0, 1);
        _lcd->print(_scrollText.substring(_scrollIndex, _scrollIndex + _cols));
    }
}
