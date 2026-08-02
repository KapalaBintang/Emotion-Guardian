#include "oled.h"
#include "../system/logger.h"
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

static const char* TAG = "OLED";

OLEDDriver::OLEDDriver(uint8_t width, uint8_t height, uint8_t i2cAddr)
    : _width(width), _height(height), _addr(i2cAddr) {}

OLEDDriver::~OLEDDriver() {
    delete _display;
}

bool OLEDDriver::begin() {
    _display = new Adafruit_SSD1306(_width, _height, &Wire, -1);
    if (!_display->begin(SSD1306_SWITCHCAPVCC, _addr)) {
        LOG_ERROR(TAG, "SSD1306 not found on I2C bus");
        _ready = false;
        return false;
    }
    _display->clearDisplay();
    _display->setTextSize(1);
    _display->setTextColor(SSD1306_WHITE);
    _ready = true;
    LOG_INFO(TAG, "SSD1306 initialised");
    showText("Emotion Guardian", "Booting...");
    return true;
}

bool OLEDDriver::execute(const JsonDocument& doc) {
    const char* text = doc["text"] | "";
    if (!_ready) {
        LOG_WARN(TAG, "Display not initialised — skipping");
        return false;
    }
    showText(text);
    LOG_INFO(TAG, String("Display: ") + text);
    return true;
}

void OLEDDriver::clear() {
    if (!_ready) return;
    _display->clearDisplay();
    _display->display();
}

void OLEDDriver::showText(const String& line1, const String& line2) {
    if (!_ready) return;
    _display->clearDisplay();
    _display->setCursor(0, 0);
    _display->println(line1);
    if (line2.length() > 0) {
        _display->setCursor(0, 16);
        _display->println(line2);
    }
    _display->display();
}

void OLEDDriver::showStatus(const char* state) {
    if (!_ready) return;
    showText("Emotion Guardian", String(state));
}
