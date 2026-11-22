#include "tft_display.h"
#include "../../config/config.h"

// Color compatibility defines for TFT_eSPI
#define ST77XX_BLACK   TFT_BLACK
#define ST77XX_BLUE    TFT_BLUE
#define ST77XX_RED     TFT_RED
#define ST77XX_GREEN   TFT_GREEN
#define ST77XX_CYAN    TFT_CYAN
#define ST77XX_MAGENTA TFT_MAGENTA
#define ST77XX_YELLOW  TFT_YELLOW
#define ST77XX_WHITE   TFT_WHITE
#define ST77XX_ORANGE  TFT_ORANGE

// Custom UI Color constants for 16-bit 565 format
#define COLOR_BG        0x0000 // Black
#define COLOR_CARD      0x10A2 // Deep Dark Slate
#define COLOR_BORDER    0x2965 // Dark Gray
#define COLOR_TEXT_DIM  0x8410 // Mid Gray
#define COLOR_ORANGE    0xFD20 // Vibrant Orange
#define COLOR_DARK_RED  0x6000 // Deep Dark Red

TFTDisplay::TFTDisplay(uint16_t width, uint16_t height, int8_t dcPin, int8_t rstPin, int8_t csPin)
    : _tft() {
}

bool TFTDisplay::begin() {
    Serial.println("[INFO] [TFT] Initialising 1.3\" ST7789 IPS Display via TFT_eSPI...");

    initButtons();

    _tft.init();
    _tft.setRotation(0);
    _tft.invertDisplay(true);

    _ready = true;

    // Visual color test sequence (Red -> Green -> Blue -> Canvas)
    Serial.println("[INFO] [TFT] Running visual self-test splash...");
    _tft.fillScreen(TFT_RED);
    delay(400);
    _tft.fillScreen(TFT_GREEN);
    delay(400);
    _tft.fillScreen(TFT_BLUE);
    delay(400);
    _tft.fillScreen(COLOR_BG);

    showBoot();
    Serial.println("[INFO] [TFT] ST7789 TFT_eSPI Ready");
    return true;
}

void TFTDisplay::initButtons() {
    pinMode(Config::PIN_BTN_K1, INPUT_PULLUP);
    pinMode(Config::PIN_BTN_K2, INPUT_PULLUP);
    pinMode(Config::PIN_BTN_K3, INPUT_PULLUP);
    pinMode(Config::PIN_BTN_K4, INPUT_PULLUP);
}

void TFTDisplay::checkButtons() {
    uint32_t now = millis();
    if (now - _lastBtnTick < 300) return; // Debounce 300ms

    // Interactive button triggers for instant emotion change
    if (digitalRead(Config::PIN_BTN_K1) == LOW) {
        _lastBtnTick = now;
        Serial.println("[INFO] [BTN] K1 pressed: Happy / Calm Level 0");
        showAction("happy", 0, "K1: Pikiran tenang, emosi stabil. Aku siap mendengarkanmu.");
    } else if (digitalRead(Config::PIN_BTN_K2) == LOW) {
        _lastBtnTick = now;
        Serial.println("[INFO] [BTN] K2 pressed: Mild Tension Level 2");
        showAction("anger", 2, "K2: Terdeteksi ketegangan ringan (Level 2). Tarik napas perlahan...");
    } else if (digitalRead(Config::PIN_BTN_K3) == LOW) {
        _lastBtnTick = now;
        Serial.println("[INFO] [BTN] K3 pressed: High Anger Level 4");
        showAction("anger", 4, "K3: Peringatan Keras Level 4! Nada bicara meninggi dan agresif!");
    } else if (digitalRead(Config::PIN_BTN_K4) == LOW) {
        _lastBtnTick = now;
        Serial.println("[INFO] [BTN] K4 pressed: Rage Emergency Level 5");
        showAction("anger", 5, "K4: DARURAT RAGE TERTINGGI! Sistem mendeteksi amarah tak terkontrol!");
    }
}

bool TFTDisplay::digital_read_fast_check() {
    return (digitalRead(Config::PIN_BTN_K1) == LOW ||
            digitalRead(Config::PIN_BTN_K2) == LOW ||
            digitalRead(Config::PIN_BTN_K3) == LOW ||
            digitalRead(Config::PIN_BTN_K4) == LOW);
}

void TFTDisplay::clear() {
    if (!_ready) return;
    _tft.fillScreen(COLOR_BG);
    _needsFaceRedraw = true;
}

void TFTDisplay::showBoot() {
    if (!_ready) return;
    _tft.fillScreen(COLOR_BG);

    // Cute startup screen
    _currentEmotion = "happy";
    _currentLevel   = 0;
    _headerStatus   = "STARTING...";

    drawHeader();
    drawFace();
    startNewMessage("Emotion Guardian v2.0 boot sequence started. Connecting to WiFi...");
}

void TFTDisplay::showStatus(const String& status) {
    if (!_ready) return;
    _headerStatus = status;
    drawHeader();
    drawFace();
}

void TFTDisplay::showStatus(const char* status) {
    showStatus(String(status));
}

void TFTDisplay::showTestResult(const String& component, bool ok) {
    if (!_ready) return;
    _headerStatus = component + (ok ? ": OK" : ": FAIL");
    drawHeader();
    drawFace();
    startNewMessage(component + " hardware test: " + (ok ? "PASSED" : "FAILED"));
}

void TFTDisplay::showMessage(const String& line1, const String& line2) {
    if (!_ready) return;
    _headerStatus = line1;
    drawHeader();
    drawFace();
    if (line2.length() > 0) {
        startNewMessage(line1 + " — " + line2);
    } else {
        startNewMessage(line1);
    }
}

void TFTDisplay::showAction(const String& emotion, int level, const String& message) {
    if (!_ready) return;
    _currentEmotion = emotion;
    _currentLevel   = level;

    // Set header tag based on emotion and anger level
    if (_currentEmotion == "anger" || _currentLevel >= 2) {
        if (_currentLevel >= 5)      _headerStatus = "! RAGE / BLOCKED !";
        else if (_currentLevel >= 4) _headerStatus = "! HIGH ANGER (LV 4) !";
        else if (_currentLevel >= 3) _headerStatus = "WARNING (LV 3)";
        else                         _headerStatus = "MILD TENSION (LV 2)";
    } else if (_currentEmotion == "happy") {
        _headerStatus = "STATUS: HAPPY";
    } else {
        _headerStatus = "STATUS: CALM";
    }

    drawHeader();
    drawFace();
    startNewMessage(message);
}

// ── Header Banner ──────────────────────────────────────────────
void TFTDisplay::drawHeader() {
    if (!_ready) return;

    uint16_t bannerColor = COLOR_CARD;
    uint16_t textColor   = ST77XX_CYAN;

    if (_currentEmotion == "anger" || _currentLevel >= 2) {
        if (_currentLevel >= 5) {
            bannerColor = ST77XX_RED;
            textColor   = ST77XX_WHITE;
        } else if (_currentLevel >= 3) {
            bannerColor = COLOR_DARK_RED;
            textColor   = COLOR_ORANGE;
        } else {
            bannerColor = COLOR_CARD;
            textColor   = COLOR_ORANGE;
        }
    } else if (_currentEmotion == "happy") {
        textColor = ST77XX_GREEN;
    }

    // Top banner bar (y: 0 to 22)
    _tft.fillRect(0, 0, Config::SCREEN_TFT_WIDTH, 22, bannerColor);
    _tft.drawFastHLine(0, 22, Config::SCREEN_TFT_WIDTH, COLOR_BORDER);

    _tft.setTextSize(1);
    _tft.setTextColor(textColor, bannerColor);
    _tft.setCursor(8, 7);
    _tft.print(_headerStatus);

    // Level indicator pill on top-right
    if ((_currentEmotion == "anger" || _currentLevel >= 2) && _currentLevel > 0) {
        uint16_t pillBg = (_currentLevel >= 4) ? ST77XX_RED : ((_currentLevel >= 3) ? COLOR_ORANGE : ST77XX_YELLOW);
        uint16_t pillFg = (_currentLevel <= 2) ? COLOR_BG : ST77XX_WHITE;
        _tft.fillRect(195, 4, 38, 14, pillBg);
        _tft.setTextColor(pillFg, pillBg);
        _tft.setCursor(200, 7);
        _tft.print("LV " + String(_currentLevel));
    }
}

// ── Face Rendering & Animation ─────────────────────────────────
void TFTDisplay::drawFace() {
    if (!_ready) return;

    // Face canvas area: y = 24 to 150
    _tft.fillRect(0, 24, Config::SCREEN_TFT_WIDTH, 126, COLOR_BG);

    // Determine theme color based on emotion and anger level
    uint16_t themeColor = ST77XX_CYAN;

    if (_currentEmotion == "anger" || _currentLevel >= 2) {
        if (_currentLevel >= 5)      themeColor = ST77XX_RED;
        else if (_currentLevel >= 4) themeColor = ST77XX_RED;
        else if (_currentLevel >= 3) themeColor = COLOR_ORANGE;
        else if (_currentLevel >= 2) themeColor = COLOR_ORANGE;
        else                         themeColor = ST77XX_YELLOW;
    } else if (_currentEmotion == "happy") {
        themeColor = ST77XX_GREEN;
    } else if (_currentEmotion == "sad") {
        themeColor = ST77XX_MAGENTA;
    }

    // Render features
    renderEyebrows(themeColor);
    renderEyes(themeColor, _isBlinking);
    renderMouth(themeColor);
    renderEffects(themeColor);

    _needsFaceRedraw = false;
}

void TFTDisplay::renderEyes(uint16_t eyeColor, bool blink) {
    const int16_t lx = 80;   // Left eye center X
    const int16_t rx = 160;  // Right eye center X
    const int16_t ey = 82;   // Eye center Y
    int16_t lookOffset = _lookDir * 5; // Glancing offset (-5, 0, +5)

    if (blink) {
        // Closed eye / happy slit
        _tft.fillRoundRect(lx - 16, ey - 2, 32, 5, 2, eyeColor);
        _tft.fillRoundRect(rx - 16, ey - 2, 32, 5, 2, eyeColor);
        return;
    }

    if (_currentEmotion == "anger" && _currentLevel >= 5) {
        // Level 5: Furious X_X eyes with red fury glow
        for (int i = -3; i <= 3; i++) {
            _tft.drawLine(lx - 16, ey - 16 + i, lx + 16, ey + 16 + i, ST77XX_RED);
            _tft.drawLine(lx - 16, ey + 16 + i, lx + 16, ey - 16 + i, ST77XX_RED);
            _tft.drawLine(rx - 16, ey - 16 + i, rx + 16, ey + 16 + i, ST77XX_RED);
            _tft.drawLine(rx - 16, ey + 16 + i, rx + 16, ey - 16 + i, ST77XX_RED);
        }
        return;
    }

    if (_currentEmotion == "anger" && _currentLevel >= 3) {
        // Angry slanted sharp eyes
        _tft.fillTriangle(lx - 18, ey - 10, lx + 18, ey + 14, lx - 18, ey + 14, eyeColor);
        _tft.fillTriangle(lx - 18, ey - 10, lx + 18, ey + 14, lx + 18, ey - 2, eyeColor);
        _tft.fillTriangle(rx + 18, ey - 10, rx - 18, ey + 14, rx + 18, ey + 14, eyeColor);
        _tft.fillTriangle(rx + 18, ey - 10, rx - 18, ey + 14, rx - 18, ey - 2, eyeColor);

        // Glowing pupil that shifts with look direction
        _tft.fillCircle(lx + 2 + lookOffset, ey + 4, 4, ST77XX_WHITE);
        _tft.fillCircle(rx - 2 + lookOffset, ey + 4, 4, ST77XX_WHITE);
        return;
    }

    // Default / Neutral / Happy / Level 0-2: Cute expressive capsule eyes
    int eyeW = (_currentLevel == 2) ? 26 : 28;
    int eyeH = (_currentLevel == 2) ? 30 : 36;

    _tft.fillRoundRect(lx - eyeW/2, ey - eyeH/2, eyeW, eyeH, 12, eyeColor);
    _tft.fillRoundRect(rx - eyeW/2, ey - eyeH/2, eyeW, eyeH, 12, eyeColor);

    // Cute specular highlight (pupil shine) that shifts with look direction
    _tft.fillCircle(lx - 4 + lookOffset, ey - 6, 5, ST77XX_WHITE);
    _tft.fillCircle(rx - 4 + lookOffset, ey - 6, 5, ST77XX_WHITE);
    _tft.fillCircle(lx + 4 + lookOffset, ey + 5, 2, ST77XX_WHITE);
    _tft.fillCircle(rx + 4 + lookOffset, ey + 5, 2, ST77XX_WHITE);
}

void TFTDisplay::renderEyebrows(uint16_t browColor) {
    const int16_t lx = 80;
    const int16_t rx = 160;

    if (_currentEmotion == "anger" || _currentLevel >= 2) {
        if (_currentLevel >= 4) {
            // Very sharp aggressive V-brows
            for (int i = 0; i < 4; i++) {
                _tft.drawLine(lx - 20, 52 + i, lx + 16, 68 + i, browColor);
                _tft.drawLine(rx + 20, 52 + i, rx - 16, 68 + i, browColor);
            }
        } else if (_currentLevel >= 2) {
            // Mild furrowed brows (Level 2 & 3)
            for (int i = 0; i < 3; i++) {
                _tft.drawLine(lx - 18, 56 + i, lx + 14, 65 + i, browColor);
                _tft.drawLine(rx + 18, 56 + i, rx - 14, 65 + i, browColor);
            }
        }
    } else if (_currentEmotion == "happy") {
        // High happy arched brows
        _tft.drawCircle(lx, 66, 16, browColor);
        _tft.drawCircle(rx, 66, 16, browColor);
        // Clear bottom half of arch
        _tft.fillRect(lx - 20, 66, 40, 20, COLOR_BG);
        _tft.fillRect(rx - 20, 66, 40, 20, COLOR_BG);
    }
}

void TFTDisplay::renderMouth(uint16_t mouthColor) {
    const int16_t mx = 120;
    const int16_t my = 126;

    // If typewriter is currently active, animate open talking mouth!
    if (_talkMouthOpen) {
        _tft.fillRoundRect(mx - 14, my - 6, 28, 14, 5, mouthColor);
        _tft.fillRoundRect(mx - 10, my - 3, 20, 8, 3, COLOR_BG);
        return;
    }

    if (_currentEmotion == "anger" || _currentLevel >= 2) {
        if (_currentLevel >= 5) {
            // Open shouting mouth with teeth
            _tft.fillRoundRect(mx - 24, my - 8, 48, 20, 6, ST77XX_RED);
            _tft.fillRect(mx - 20, my - 6, 40, 5, ST77XX_WHITE); // Upper teeth
            _tft.fillRect(mx - 20, my + 5, 40, 5, ST77XX_WHITE); // Lower teeth
        } else if (_currentLevel >= 4) {
            // Jagged frown / grimace
            _tft.fillRoundRect(mx - 20, my - 6, 40, 14, 4, ST77XX_RED);
            _tft.drawFastHLine(mx - 16, my, 32, ST77XX_WHITE);
        } else if (_currentLevel >= 3) {
            // Wavy angry mouth
            for (int i = -1; i <= 1; i++) {
                _tft.drawLine(mx - 18, my - 2 + i, mx, my + 4 + i, mouthColor);
                _tft.drawLine(mx, my + 4 + i, mx + 18, my - 3 + i, mouthColor);
            }
        } else {
            // Flat stern line (Level 2)
            _tft.fillRoundRect(mx - 14, my - 1, 28, 4, 2, mouthColor);
        }
    } else if (_currentEmotion == "happy") {
        // Wide smiling mouth
        _tft.fillCircle(mx, my - 4, 16, mouthColor);
        _tft.fillRect(mx - 18, my - 20, 36, 16, COLOR_BG);
    } else {
        // Calm small gentle smile
        for (int i = 0; i < 3; i++) {
            _tft.drawLine(mx - 12, my + i, mx, my + 4 + i, mouthColor);
            _tft.drawLine(mx, my + 4 + i, mx + 12, my + i, mouthColor);
        }
    }
}

void TFTDisplay::renderEffects(uint16_t color) {
    // Subtle cheek accents only for pure calm (level < 2) and happy state
    if (_currentEmotion != "anger" && _currentLevel < 2) {
        _tft.fillRoundRect(50, 96, 14, 6, 3, 0xF94B);  // Soft Pink Left
        _tft.fillRoundRect(176, 96, 14, 6, 3, 0xF94B); // Soft Pink Right
    } else if (_currentLevel >= 4) {
        // Anger pulse marks on forehead
        _tft.drawLine(114, 38, 126, 50, ST77XX_RED);
        _tft.drawLine(126, 38, 114, 50, ST77XX_RED);
        _tft.drawLine(108, 44, 132, 44, ST77XX_RED);
    }
}

// ── Typewriter & Auto-Pagination Engine ────────────────────────
void TFTDisplay::clearTextBox() {
    if (!_ready) return;
    // Box outer border
    _tft.drawRoundRect(4, 154, 232, 84, 6, COLOR_BORDER);
    // Fill interior
    _tft.fillRect(5, 155, 230, 82, COLOR_BG);
    _textCursorX = 10;
    _textCursorY = 162;
}

void TFTDisplay::startNewMessage(const String& msg) {
    _targetMessage    = msg;
    _charIndex        = 0;
    _isPausingPage    = false;
    _lastCharTick     = millis();
    clearTextBox();
}

void TFTDisplay::updateTypewriter() {
    if (!_ready || _targetMessage.length() == 0) return;

    uint32_t now = millis();

    // If currently pausing for reader after a full page
    if (_isPausingPage) {
        if (now - _pagePauseStartMs >= _pagePauseDuration) {
            _isPausingPage = false;
            clearTextBox(); // Wipe old text and start next chunk!
        }
        return;
    }

    // Has all text been typed?
    if (_charIndex >= _targetMessage.length()) {
        return; // Complete, hold text on screen
    }

    // Output characters one by one with speed timer
    if (now - _lastCharTick >= _typewriterCharMs) {
        _lastCharTick = now;

        char c = _targetMessage.charAt(_charIndex++);

        // Check if next word exceeds line width
        if (c == ' ') {
            int nextSpace = _targetMessage.indexOf(' ', _charIndex);
            if (nextSpace == -1) nextSpace = _targetMessage.length();
            int wordLen = nextSpace - _charIndex;
            if (_textCursorX + (wordLen * 6) > 224) {
                // Word wrap
                _textCursorX = 10;
                _textCursorY += 11;
            }
        }

        // Check if bottom of box reached (page full)
        if (_textCursorY > 218) {
            // Pause page so user can read what's displayed before wiping!
            _isPausingPage     = true;
            _pagePauseStartMs  = now;
            return;
        }

        if (c != '\n' && c != '\r') {
            _tft.drawChar(_textCursorX, _textCursorY, c, ST77XX_WHITE, COLOR_BG, 1);
            _textCursorX += 6;
        } else if (c == '\n') {
            _textCursorX = 10;
            _textCursorY += 11;
        }
    }
}

// ── Non-blocking Main Loop ─────────────────────────────────────
void TFTDisplay::loop() {
    if (!_ready) return;

    uint32_t now = millis();

    // 0. Redraw on demand if state changed
    if (_needsFaceRedraw) {
        _needsFaceRedraw = false;
        drawHeader();
        drawFace();
    }

    // 1. Natural Eye Saccades (looking left / center / right)
    if (!_isBlinking && now - _lastLookTick >= _nextLookMs) {
        _lastLookTick = now;
        _nextLookMs   = 1500 + (rand() % 1700); // Shift gaze every 1.5 - 3.2 seconds
        int prevLook  = _lookDir;
        int r = rand() % 3;
        _lookDir = (r == 0) ? -1 : (r == 1 ? 1 : 0);
        if (_lookDir != prevLook) {
            drawFace();
        }
    }

    // 2. Natural Blinking Scheduler
    if (!_isBlinking) {
        if (now - _lastFaceTick >= _nextBlinkMs) {
            _isBlinking    = true;
            _blinkStartMs  = now;
            drawFace(); // Draw closed eyes
        }
    } else {
        if (now - _blinkStartMs >= 100) { // Fast 100ms realistic blink
            _isBlinking    = false;
            _lastFaceTick  = now;
            _nextBlinkMs   = 1800 + (rand() % 2000); // Next blink in 1.8s - 3.8s
            drawFace(); // Re-open eyes
        }
    }

    // 3. Animated Mouth Flap while typewriter is typing
    bool isTyping = (_charIndex < _targetMessage.length());
    if (isTyping) {
        if (now - _lastTalkTick >= 110) {
            _lastTalkTick = now;
            _talkMouthOpen = !_talkMouthOpen;
            // Clear mouth area and redraw open/shut mouth
            _tft.fillRect(90, 114, 60, 28, COLOR_BG);
            uint16_t mColor = (_currentEmotion == "anger") ? (_currentLevel >= 4 ? ST77XX_RED : ST77XX_ORANGE) : (_currentEmotion == "happy" ? ST77XX_GREEN : ST77XX_CYAN);
            renderMouth(mColor);
        }
    } else if (_talkMouthOpen) {
        _talkMouthOpen = false;
        _tft.fillRect(90, 114, 60, 28, COLOR_BG);
        uint16_t mColor = (_currentEmotion == "anger") ? (_currentLevel >= 4 ? ST77XX_RED : ST77XX_ORANGE) : (_currentEmotion == "happy" ? ST77XX_GREEN : ST77XX_CYAN);
        renderMouth(mColor);
    }

    // 4. Typewriter Text Update (per-character streaming)
    updateTypewriter();

    // 5. Scan Hardware Buttons (K1 - K4) for instant live interaction
    checkButtons();
}
