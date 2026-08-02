#include "rgb_led.h"
#include <math.h>

// FastLED requires the data pin as a compile-time template argument.
// We work around this by using a runtime-dispatched begin() pattern.
// For a fixed pin (GPIO 18) this compiles fine — change PIN_LED in config.h
// if rewiring; rebuild required.

RGBLed::RGBLed(uint8_t pin, uint8_t numLeds, uint8_t brightness)
    : _pin(pin), _numLeds(numLeds), _brightness(brightness) {}

void RGBLed::begin() {
    _leds = new CRGB[_numLeds];
    // FastLED template pin must be a compile-time constant.
    // GPIO 18 is the Sprint 16 WS2812B pin from config.h.
    FastLED.addLeds<WS2812B, 18, GRB>(_leds, _numLeds);
    FastLED.setBrightness(_brightness);
    off();
    Serial.println("[INFO] [RGB] FastLED WS2812B initialised");
}

// ── Solid colours ─────────────────────────────────────────────────────────────

void RGBLed::red()   { setColor(CRGB::Red);   }
void RGBLed::green() { setColor(CRGB::Green);  }
void RGBLed::blue()  { setColor(CRGB::Blue);   }
void RGBLed::white() { setColor(CRGB::White);  }

void RGBLed::off() {
    _anim = LEDAnim::NONE;
    applyAll(CRGB::Black);
}

void RGBLed::setColor(CRGB color) {
    _anim = LEDAnim::NONE;
    applyAll(color);
}

// ── Breathe animation ─────────────────────────────────────────────────────────

void RGBLed::breathe(CRGB color) {
    _anim       = LEDAnim::BREATHE;
    _animColor  = color;
    _animPhase  = 0.0f;
    _animTickMs = millis();
}

void RGBLed::stopAnimation() {
    _anim = LEDAnim::NONE;
}

void RGBLed::loop() {
    if (_anim != LEDAnim::BREATHE) return;
    uint32_t now = millis();
    if (now - _animTickMs < BREATHE_TICK_MS) return;
    _animTickMs = now;

    // Sine wave: 0.0 → 1.0 → 0.0  (full inhale/exhale cycle)
    float sineVal   = (sinf(_animPhase) + 1.0f) * 0.5f;  // 0.0 – 1.0
    uint8_t bright  = (uint8_t)(sineVal * _brightness);

    CRGB dimmed = _animColor;
    dimmed.nscale8(bright);
    applyAll(dimmed);

    _animPhase += BREATHE_SPEED;
    if (_animPhase > TWO_PI) _animPhase -= TWO_PI;
}

// ── Private ───────────────────────────────────────────────────────────────────

void RGBLed::applyAll(CRGB color) {
    if (!_leds) return;
    fill_solid(_leds, _numLeds, color);
    FastLED.show();
}
