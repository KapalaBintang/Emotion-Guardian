#include "boot_sequence.h"

void BootSequence::run(DisplayBase* display, RGBLed& led, ServoDriver& servo, Speaker& speaker) {

    // ── 1. Display: boot screen ────────────────────────────────────────────────
    if (display) display->showBoot();
    Serial.println("[INFO] [Boot] Display boot screen displayed");

    // ── 2. LED: blue breathe for ~2.5 seconds ──────────────────────────────
    led.breathe(CRGB::Blue);
    waitMs(2500, led, servo);
    led.stopAnimation();

    // ── 3. Servo: sweep 0° → 90° → 0° ──────────────────────────────────────
    servo.moveTo(0);
    waitMs(300, led, servo);
    servo.nod();
    // Wait for nod to finish (~800ms total)
    uint32_t t = millis();
    while (servo.isBusy() && millis() - t < 1500) {
        servo.loop();
        led.loop();
        yield();
    }
    servo.center();

    // ── 4. Speaker: play boot track ─────────────────────────────────────────
    speaker.play(1);  // 0001.mp3 = boot.mp3 on SD card
    // Wait for up to 4 seconds for playback (non-blocking polling)
    t = millis();
    while (speaker.isBusy() && millis() - t < 4000) {
        led.loop();
        yield();
    }

    // ── 5. Ready state ───────────────────────────────────────────────────────
    if (display) display->showStatus("READY");
    led.green();
    Serial.println("[INFO] [Boot] Boot sequence complete");
}

// ── Private helper ────────────────────────────────────────────────────────────

void BootSequence::waitMs(uint32_t ms, RGBLed& led, ServoDriver& servo) {
    uint32_t start = millis();
    while (millis() - start < ms) {
        led.loop();
        servo.loop();
        yield();
    }
}
