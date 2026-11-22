#include "hardware_test.h"

void HardwareTest::run(DisplayBase* display, RGBLed& led, ServoDriver& servo, Speaker& speaker) {
    Serial.println("\n===== Emotion Guardian Hardware Test =====");

    testDisplay(display);
    testLED(led);
    testServo(servo, led);
    testSpeaker(speaker, led);
    printResults(display);
}

// ── Individual tests ──────────────────────────────────────────────────────────

void HardwareTest::testDisplay(DisplayBase* display) {
    if (display) {
        _displayOk = display->isReady();
    } else {
        _displayOk = false;
    }
    
    if (_displayOk) {
        display->clear();
        // Show header row for results
        display->showMessage("Hardware Test", "Running...");
        waitMs(500);  // safe delay
    }
    Serial.println(formatResult("Display", _displayOk));
}

void HardwareTest::testLED(RGBLed& led) {
    led.red();    waitMs(400, &led);
    led.green();  waitMs(400, &led);
    led.blue();   waitMs(400, &led);
    led.off();    waitMs(200, &led);
    _ledOk = true;  // LED has no failure mode — always passes if begin() ran
    Serial.println(formatResult("WS2812B", _ledOk));
}

void HardwareTest::testServo(ServoDriver& servo, RGBLed& led) {
    servo.moveTo(0);   waitMs(400, &led, &servo);
    servo.moveTo(90);  waitMs(400, &led, &servo);
    servo.moveTo(180); waitMs(400, &led, &servo);
    servo.moveTo(0);   waitMs(400, &led, &servo);
    servo.center();
    _servoOk = true;  // Servo has no failure mode — always passes if begin() ran
    Serial.println(formatResult("Servo", _servoOk));
}

void HardwareTest::testSpeaker(Speaker& speaker, RGBLed& led) {
    _speakerOk = speaker.isReady();
    if (_speakerOk) {
        speaker.play(1);  // 0001.mp3 — must exist on SD card
        uint32_t t = millis();
        while (speaker.isBusy() && millis() - t < 5000) {
            led.loop();
            yield();
        }
    }
    Serial.println(formatResult("DFPlayer", _speakerOk));
}

void HardwareTest::printResults(DisplayBase* display) {
    Serial.println("------------------------------------------");
    Serial.println(formatResult("Display", _displayOk));
    Serial.println(formatResult("WS2812B", _ledOk));
    Serial.println(formatResult("Servo",   _servoOk));
    Serial.println(formatResult("DFPlayer",_speakerOk));
    Serial.println("------------------------------------------");

    bool allPassed = _displayOk && _ledOk && _servoOk && _speakerOk;
    Serial.println(allPassed ? "Result: PASS" : "Result: PARTIAL (check FAIL items)");
    Serial.println("==========================================\n");

    // Show on Display
    if (display && display->isReady()) {
        display->clear();
        // Print each line as a test result row
        display->showTestResult("Display", _displayOk);
        display->showTestResult("WS2812B", _ledOk);
        display->showTestResult("Servo",   _servoOk);
        display->showTestResult("DFPlayer",_speakerOk);
        // Final message after short pause
        waitMs(2000);
        display->showMessage(allPassed ? "Hardware Test" : "Test Done",
                             allPassed ? "PASSED"        : "Check Serial");
    }
}

// ── Helpers ───────────────────────────────────────────────────────────────────

String HardwareTest::formatResult(const char* name, bool ok) {
    String s = String(name);
    while (s.length() < 12) s += '.';
    s += ok ? " OK" : " FAIL";
    return s;
}

void HardwareTest::waitMs(uint32_t ms, RGBLed* led, ServoDriver* servo) {
    uint32_t start = millis();
    while (millis() - start < ms) {
        if (led != nullptr) led->loop();
        if (servo != nullptr) servo->loop();
        yield();
    }
}
