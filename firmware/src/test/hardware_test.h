#pragma once

#include "../drivers/display/display_base.h"
#include "../drivers/rgb_led.h"
#include "../drivers/servo_driver.h"
#include "../drivers/speaker.h"

// ============================================================
//  HardwareTest — sequential self-test for all peripherals.
//
//  Tests run in order:
//    1. Display
//    2. WS2812B LED (R / G / B / off)
//    3. Servo (0° / 90° / 180° / 0°)
//    4. DFPlayer (play 001.mp3, await finish)
//    5. Print final status table to Serial + Display
// ============================================================

class HardwareTest {
public:
    HardwareTest() = default;

    void run(DisplayBase* display, RGBLed& led, ServoDriver& servo, Speaker& speaker);

private:
    bool _displayOk = false;
    bool _ledOk     = false;
    bool _servoOk   = false;
    bool _speakerOk = false;

    void testDisplay(DisplayBase* display);
    void testLED    (RGBLed& led);
    void testServo  (ServoDriver& servo, RGBLed& led);
    void testSpeaker(Speaker& speaker, RGBLed& led);

    void printResults(DisplayBase* display);
    void waitMs(uint32_t ms, RGBLed* led = nullptr, ServoDriver* servo = nullptr);

    // Right-pad a string with dots to width then append ok/fail
    static String formatResult(const char* name, bool ok);
};
