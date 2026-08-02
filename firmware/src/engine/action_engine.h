#pragma once
#include <ArduinoJson.h>

class OLEDDriver;
class RGBLed;
class ServoDriver;
class Speaker;

class ActionEngine {
public:
    ActionEngine(OLEDDriver& oled, RGBLed& led, ServoDriver& servo, Speaker& speaker);

    // Parse unified payload and direct drivers
    void execute(const JsonDocument& doc);

private:
    OLEDDriver&  _oled;
    RGBLed&      _led;
    ServoDriver& _servo;
    Speaker&     _speaker;

    void handleLED(const char* ledCmd);
    void handleServo(const char* servoCmd);
    void handleSpeaker(int track);
};
