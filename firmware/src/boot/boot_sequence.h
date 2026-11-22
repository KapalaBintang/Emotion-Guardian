#pragma once

#include "../drivers/display/display_base.h"
#include "../drivers/rgb_led.h"
#include "../drivers/servo_driver.h"
#include "../drivers/speaker.h"

// ============================================================
//  BootSequence — runs once at startup to animate all hardware.
//
//  1. Display: "Emotion Guardian / Booting..."
//  2. LED:  Blue breathe for ~2 seconds
//  3. Servo: sweep 0° → 90° → 0°
//  4. Speaker: play track 1 (boot.mp3)
//  5. Display: "Emotion Guardian / READY"  +  LED solid green
//
//  Non-blocking: run() pumps loop() calls internally, never
//  calls delay() except for the initial settle.
// ============================================================

class BootSequence {
public:
    BootSequence() = default;

    // Executes the full boot animation. Blocks until complete
    // (managed via millis() polling — no RTOS blocking).
    void run(DisplayBase* display, RGBLed& led, ServoDriver& servo, Speaker& speaker);

private:
    void waitMs(uint32_t ms, RGBLed& led, ServoDriver& servo);
};
