#pragma once
#include <ArduinoJson.h>
#include "../drivers/display/display_base.h"

class RGBLed;
class ServoDriver;
class Speaker;

class ActionEngine {
public:
    ActionEngine(DisplayBase* display, RGBLed& led, ServoDriver& servo, Speaker& speaker);

    // Parse unified payload and direct drivers
    void execute(const JsonDocument& doc);

private:
    DisplayBase* _display;
    RGBLed&      _led;
    ServoDriver& _servo;
    Speaker&     _speaker;

    void handleLED(const char* ledCmd);
    void handleServo(const char* servoCmd);
    void handleSpeaker(int track);
};
