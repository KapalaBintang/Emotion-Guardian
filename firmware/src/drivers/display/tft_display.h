#pragma once
#include <Arduino.h>
#include <TFT_eSPI.h>
#include "display_base.h"

// ============================================================
//  TFTDisplay — 1.3" Color IPS TFT ST7789 (240x240) via TFT_eSPI
//  Features:
//  - Animated emotional avatar faces (Levels 0-5, neutral, etc.)
//  - Typewriter animated text with auto-pagination & line clearing
//  - Non-blocking render engine (zero delay in loop())
//  - 4 Hardware keys (K1-K4) support
// ============================================================

class TFTDisplay : public DisplayBase {
public:
    TFTDisplay(uint16_t width, uint16_t height, int8_t dcPin = -1, int8_t rstPin = -1, int8_t csPin = -1);
    virtual ~TFTDisplay() = default;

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
    TFT_eSPI _tft;
    bool _ready = false;

    // Current State
    String _currentEmotion = "neutral";
    int    _currentLevel   = 0;
    String _headerStatus   = "READY";
    bool   _needsFaceRedraw = true;

    // Face Animation & Glance State
    uint32_t _lastFaceTick = 0;
    uint32_t _nextBlinkMs  = 2200;
    bool     _isBlinking   = false;
    uint32_t _blinkStartMs = 0;
    int      _lookDir      = 0; // -1: Left, 0: Center, 1: Right
    uint32_t _lastLookTick = 0;
    uint32_t _nextLookMs   = 1800;
    bool     _talkMouthOpen = false;
    uint32_t _lastTalkTick = 0;
    uint32_t _lastBtnTick  = 0;

    // Typewriter State for AI Response
    String   _targetMessage     = "";
    uint16_t _charIndex         = 0;
    uint32_t _lastCharTick      = 0;
    uint16_t _typewriterCharMs  = 30;   // 30ms per character for brisk response
    bool     _isPausingPage     = false;
    uint32_t _pagePauseStartMs  = 0;
    uint32_t _pagePauseDuration = 2000; // 2.0s reading pause
    int16_t  _textCursorX       = 8;
    int16_t  _textCursorY       = 162;

    // Drawing helpers
    void drawHeader();
    void drawFace();
    void renderEyes(uint16_t eyeColor, bool blink);
    void renderMouth(uint16_t mouthColor);
    void renderEyebrows(uint16_t browColor);
    void renderEffects(uint16_t color);

    void clearTextBox();
    void updateTypewriter();
    void startNewMessage(const String& msg);
    void initButtons();
    void checkButtons();
    bool digital_read_fast_check();
};
