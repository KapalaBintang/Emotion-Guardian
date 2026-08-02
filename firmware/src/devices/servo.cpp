#include "servo.h"
#include "../system/logger.h"

static const char* TAG = "Servo";

ServoDriver::ServoDriver(uint8_t pin) : _pin(pin) {}

void ServoDriver::begin() {
    // Servo library attachment deferred to Sprint 16
    LOG_INFO(TAG, "Stub initialised (Sprint 16 for full movement)");
}

bool ServoDriver::execute(const JsonDocument& doc) {
    const char* action = doc["action"] | "unknown";
    LOG_INFO(TAG, String("[STUB] Received action=") + action + " — deferred to Sprint 16");
    // Return false to indicate no hardware action was taken
    return false;
}

void ServoDriver::loop() {
    // Non-blocking movement sequencer — Sprint 16
}
