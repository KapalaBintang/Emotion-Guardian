#include "servo_driver.h"

ServoDriver::ServoDriver(uint8_t pin, uint16_t minUs, uint16_t maxUs)
    : _pin(pin), _minUs(minUs), _maxUs(maxUs) {}

void ServoDriver::begin() {
    _servo.setPeriodHertz(50);  // Standard 50 Hz PWM for servo
    _servo.attach(_pin, _minUs, _maxUs);
    center();
    Serial.println("[INFO] [Servo] Attached on pin " + String(_pin));
}

void ServoDriver::moveTo(int angle) {
    angle = constrain(angle, 0, 180);
    _servo.write(angle);
}

void ServoDriver::center() {
    moveTo(90);
}

void ServoDriver::nod() {
    static const int      angles[] = { 60,  90 };
    static const uint32_t delays[] = { 400, 400 };
    loadSequence(angles, delays, 2);
    Serial.println("[INFO] [Servo] Nod sequence loaded");
}

void ServoDriver::shake() {
    _continuousShake = false;
    static const int      angles[] = { 60, 120,  60, 90 };
    static const uint32_t delays[] = { 250, 250, 250, 300 };
    loadSequence(angles, delays, 4);
    Serial.println("[INFO] [Servo] Shake sequence loaded");
}

void ServoDriver::shakeContinuous() {
    _continuousShake = true;
    static const int      angles[] = { 60, 120,  60, 120 };
    static const uint32_t delays[] = { 250, 250, 250, 250 };
    loadSequence(angles, delays, 4);
    Serial.println("[INFO] [Servo] Continuous shake loaded");
}

void ServoDriver::stopShake() {
    _continuousShake = false;
    center();
}

bool ServoDriver::isBusy() const {
    return _step < _totalSteps || _continuousShake;
}

void ServoDriver::loop() {
    if (_step >= _totalSteps) {
        if (_continuousShake) {
            _step = 0; // Restart sequence
        } else {
            return;
        }
    }

    uint32_t now = millis();
    if (now - _lastStepMs < _stepDelayMs[_step]) return;

    moveTo(_sequence[_step]);
    _lastStepMs = now;
    _step++;

    if (_step >= _totalSteps && !_continuousShake) {
        Serial.println("[INFO] [Servo] Sequence complete");
    }
}

void ServoDriver::detach() {
    _servo.detach();
}

void ServoDriver::loadSequence(const int* angles, const uint32_t* delays, uint8_t count) {
    _totalSteps = min(count, (uint8_t)MAX_STEPS);
    _step       = 0;
    _lastStepMs = millis();
    for (uint8_t i = 0; i < _totalSteps; i++) {
        _sequence[i]     = angles[i];
        _stepDelayMs[i]  = delays[i];
    }
}
