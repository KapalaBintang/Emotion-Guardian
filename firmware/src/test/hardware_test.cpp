#include "hardware_test.h"

void HardwareTest::run(OLEDDriver& oled, RGBLed& led, ServoDriver& servo, Speaker& speaker) {
    Serial.println("\n===== Emotion Guardian Hardware Test =====");

    testOLED(oled);
    testLED(led);
    testServo(servo, led);
    testSpeaker(speaker, led);
    printResults(oled);
}

// ── Individual tests ──────────────────────────────────────────────────────────

void HardwareTest::testOLED(OLEDDriver& oled) {
    _oledOk = oled.isReady();
    if (_oledOk) {
        oled.clear();
        // Show header row for results
        oled.showMessage("Hardware Test", "Running...");
        waitMs(500);  // safe delay
    }
    Serial.println(formatResult("OLED", _oledOk));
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

void HardwareTest::printResults(OLEDDriver& oled) {
    Serial.println("------------------------------------------");
    Serial.println(formatResult("OLED",    _oledOk));
    Serial.println(formatResult("WS2812B", _ledOk));
    Serial.println(formatResult("Servo",   _servoOk));
    Serial.println(formatResult("DFPlayer",_speakerOk));
    Serial.println("------------------------------------------");

    bool allPassed = _oledOk && _ledOk && _servoOk && _speakerOk;
    Serial.println(allPassed ? "Result: PASS" : "Result: PARTIAL (check FAIL items)");
    Serial.println("==========================================\n");

    // Show on OLED
    if (oled.isReady()) {
        oled.clear();
        // Print each line as a test result row
        oled.showTestResult("OLED",    _oledOk);
        oled.showTestResult("WS2812B", _ledOk);
        oled.showTestResult("Servo",   _servoOk);
        oled.showTestResult("DFPlayer",_speakerOk);
        // Final message after short pause
        waitMs(2000);
        oled.showMessage(allPassed ? "Hardware Test" : "Test Done",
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
