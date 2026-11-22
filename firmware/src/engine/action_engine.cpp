#include "action_engine.h"
#include "../drivers/display/display_base.h"
#include "../drivers/rgb_led.h"
#include "../drivers/servo_driver.h"
#include "../drivers/speaker.h"

ActionEngine::ActionEngine(DisplayBase* display, RGBLed& led, ServoDriver& servo, Speaker& speaker)
    : _display(display), _led(led), _servo(servo), _speaker(speaker) {}

void ActionEngine::execute(const JsonDocument& doc) {
    if (doc["emotion"].isNull()) {
        Serial.println("[ERROR] [ActionEngine] Invalid payload (missing emotion)");
        return;
    }

    const char* emotion = doc["emotion"];
    int level           = doc["anger_level"];
    const char* message = doc["message"];
    
    Serial.println("--- Received Command ---");
    Serial.println("Emotion:     " + String(emotion));
    Serial.println("Anger Level: " + String(level));
    
    // Update Display with all details
    if (_display) {
        _display->showAction(String(emotion), level, String(message));
    }

    // Hardware Overrides Block
    if (!doc["hardware"].isNull()) {
        const char* ledCmd   = doc["hardware"]["led"] | "off";
        const char* servoCmd = doc["hardware"]["servo"] | "center";
        int speakerTrack     = doc["hardware"]["speaker"] | 0;

        Serial.println("LED Color:   " + String(ledCmd));
        Serial.println("Servo Act:   " + String(servoCmd));
        Serial.println("Track:       " + String(speakerTrack));

        handleLED(ledCmd);
        handleServo(servoCmd);
        handleSpeaker(speakerTrack);
    }
    Serial.println("------------------------");
}

void ActionEngine::handleLED(const char* cmd) {
    String c = String(cmd);
    c.toLowerCase();

    if (c == "red")             _led.red();
    else if (c == "green")      _led.green();
    else if (c == "blue")       _led.blue();
    else if (c == "yellow")     _led.yellow();
    else if (c == "orange")     _led.orange();
    else if (c == "purple")     _led.purple();
    else if (c == "blink_red") {
        // We can simulate blinking using breathe mode but fast? 
        // Our RGBLed class in Sprint 16 supports solid and breathe. 
        // For blink we can just use red solid for now, or add blink to RGBLed.
        // Let's use red() as fallback if no blink implemented.
        _led.red();
    }
    else if (c == "rapid_flash_red") {
        _led.red();
    }
    else {
        _led.off();
    }
}

void ActionEngine::handleServo(const char* cmd) {
    String c = String(cmd);
    c.toLowerCase();

    if (c == "shake" || c == "warning") {
        _servo.shake();
    }
    else if (c == "danger") {
        _servo.shakeContinuous();
    }
    else if (c == "nod" || c == "calm") {
        _servo.nod();
    }
    else {
        _servo.stopShake();
        _servo.center();
    }
}

void ActionEngine::handleSpeaker(int track) {
    if (track > 0 && track <= 255) {
        _speaker.play(track);
    } else {
        _speaker.stop();
    }
}
