#pragma once
#include <Arduino.h>
#include <DFRobotDFPlayerMini.h>

// ============================================================
//  Speaker — DFPlayer Mini driver via HardwareSerial (Sprint 16)
//  UART2: TX=GPIO16, RX=GPIO17 (connected to DFPlayer RX/TX).
// ============================================================

class Speaker {
public:
    Speaker() = default;

    // Pass in a HardwareSerial (e.g. Serial2) configured at 9600 baud.
    // Returns false if DFPlayer does not respond.
    bool begin(HardwareSerial& serial, uint8_t volume = 20);

    bool isReady() const { return _ready; }

    // Play track by number (1-based, matches filename on SD: 0001.mp3, etc.)
    void play(uint8_t track);

    void stop();

    // Returns true if DFPlayer is currently playing audio.
    bool isBusy();

    // Adjust volume 0-30.
    void setVolume(uint8_t vol);

private:
    DFRobotDFPlayerMini _player;
    bool _ready = false;
};
