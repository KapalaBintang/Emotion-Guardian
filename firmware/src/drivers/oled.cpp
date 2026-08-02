#include "oled.h"

static const char* OLED_TAG = "OLED";

OLEDDriver::OLEDDriver(uint8_t width, uint8_t height, uint8_t i2cAddr)
    : _width(width), _height(height), _addr(i2cAddr) {}

OLEDDriver::~OLEDDriver() {
    delete _display;
}

bool OLEDDriver::begin() {
    _display = new Adafruit_SSD1306(_width, _height, &Wire, -1);
    if (!_display->begin(SSD1306_SWITCHCAPVCC, _addr)) {
        Serial.println("[ERROR] [OLED] SSD1306 not found on I2C bus");
        _ready = false;
        return false;
    }
    _display->clearDisplay();
    _display->setTextColor(SSD1306_WHITE);
    _ready = true;
    return true;
}

void OLEDDriver::showBoot() {
    if (!_ready) return;
    _display->clearDisplay();
    // Line 1: large title
    _display->setTextSize(1);
    _display->setCursor(0, 0);
    _display->println("Emotion Guardian");
    // Divider
    _display->drawLine(0, 10, _width - 1, 10, SSD1306_WHITE);
    // Line 2: status
    _display->setTextSize(1);
    _display->setCursor(0, 16);
    _display->println("Booting...");
    _display->display();
}

void OLEDDriver::showStatus(const String& status) {
    showStatus(status.c_str());
}

void OLEDDriver::showStatus(const char* status) {
    if (!_ready) return;
    _display->clearDisplay();
    _display->setTextSize(1);
    _display->setCursor(0, 0);
    _display->println("Emotion Guardian");
    _display->drawLine(0, 10, _width - 1, 10, SSD1306_WHITE);
    _display->setTextSize(1);
    _display->setCursor(0, 16);
    _display->println(status);
    _display->display();
}

void OLEDDriver::showTestResult(const String& component, bool ok) {
    if (!_ready) return;
    // Each result row is 9px tall — fits ~6 rows in 64px display
    uint8_t y = 16 + (_resultRow * 9);
    if (y >= _height) return;  // display full
    _display->setTextSize(1);
    _display->setCursor(0, y);

    // Pad component name to 10 chars, then dots, then result
    String line = component;
    while (line.length() < 10) line += ' ';
    line += ".. ";
    line += ok ? "OK" : "FAIL";
    _display->println(line);
    _display->display();
    _resultRow++;
}

void OLEDDriver::showMessage(const String& line1, const String& line2) {
    if (!_ready) return;
    _display->clearDisplay();
    _display->setTextSize(1);
    _display->setCursor(0, 20);
    _display->println(line1);
    if (line2.length() > 0) {
        _display->setCursor(0, 34);
        _display->println(line2);
    }
    _display->display();
}

void OLEDDriver::showAction(const String& emotion, int level, const String& message) {
    if (!_ready) return;
    _display->clearDisplay();
    _display->setTextSize(1);
    
    // Header
    _display->setCursor(0, 0);
    _display->println("Emotion Guardian");
    _display->drawLine(0, 8, _width - 1, 8, SSD1306_WHITE);
    
    // Emotion & Level
    _display->setCursor(0, 12);
    _display->print("Emotion: ");
    _display->println(emotion);
    
    _display->setCursor(0, 22);
    _display->print("Level:   ");
    _display->println(level);
    
    _display->setCursor(0, 34);
    _display->println("Message:");
    
    _scrollText = message;
    _scrollIndex = 0;
    _lastScrollMs = millis();
    
    // Message rendering row
    _display->setCursor(0, 44);
    if (_scrollText.length() <= 20) {
        _display->println(_scrollText);
    } else {
        _display->println(_scrollText.substring(0, 20));
    }
    _display->display();
}

void OLEDDriver::loop() {
    if (!_ready || _scrollText.length() <= 20) return;
    
    uint32_t now = millis();
    if (now - _lastScrollMs >= 350) {  // scroll every 350ms
        _lastScrollMs = now;
        _scrollIndex++;
        if (_scrollIndex > (int)_scrollText.length() - 20) {
            _scrollIndex = 0;  // wrap around
        }
        
        // Redraw only the message text row (y = 44 to 52)
        _display->fillRect(0, 44, _width, 10, SSD1306_BLACK);
        _display->setCursor(0, 44);
        _display->println(_scrollText.substring(_scrollIndex, _scrollIndex + 20));
        _display->display();
    }
}

void OLEDDriver::clear() {
    _resultRow = 0;
    if (!_ready) return;
    _display->clearDisplay();
    _display->display();
}
