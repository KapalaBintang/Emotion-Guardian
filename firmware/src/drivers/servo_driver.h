#pragma once
#include <Arduino.h>
#include <ESP32Servo.h>

// ============================================================
//  ServoDriver — non-blocking servo controller (Sprint 16)
//  Uses ESP32Servo library for proper ESP32 PWM channels.
//  Sequences (nod, shake) are stepped with millis().
// ============================================================

class ServoDriver {
public:
    explicit ServoDriver(uint8_t pin, uint16_t minUs = 500, uint16_t maxUs = 2400);

    // Attaches servo and moves to center position.
    void begin();

    // Immediate angle write (0–180°).
    void moveTo(int angle);

    // Move to 90° center.
    void center();

    // Non-blocking sequences — each call to loop() advances one step.
    void nod();    // 90° → 60° → 90°
    void shake();  // 90° → 60° → 120° → 60° → 90°
    void shakeContinuous();
    void stopShake();

    bool isBusy() const;

    // Must be called every loop() iteration.
    void loop();

    // Detach servo (saves power when idle).
    void detach();

private:
    uint8_t  _pin;
    uint16_t _minUs;
    uint16_t _maxUs;
    Servo    _servo;

    // Step sequencer
    static constexpr uint8_t MAX_STEPS = 8;
    int      _sequence[MAX_STEPS] = {};
    uint32_t _stepDelayMs[MAX_STEPS] = {};
    uint8_t  _step       = 0;
    uint8_t  _totalSteps = 0;
    uint32_t _lastStepMs = 0;
    bool     _continuousShake = false;

    void loadSequence(const int* angles, const uint32_t* delays, uint8_t count);
};
