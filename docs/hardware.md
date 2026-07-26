# Hardware Architecture

> **Note**: Hardware integration is currently **not implemented** in the repository structure. This document outlines the planned architecture for Future Sprints (Week 2+).

## Purpose

Emotion Guardian is designed to leave the digital realm and provide physical feedback to the user when they are becoming angry. This will be achieved using an ESP32 microcontroller acting as a physical edge client.

## Planned Hardware Components

- **ESP32**: The central microcontroller with built-in Wi-Fi and Bluetooth.
- **Microphone (e.g., INMP441)**: I2S microphone to capture user audio and stream it to the backend.
- **DFPlayer Mini + Speaker**: To playback the AI's generated response or warning sounds.
- **WS2812B RGB LEDs (Neopixels)**: Visual indicator of emotional state.
  - Green/Blue: Calm
  - Yellow/Orange: Warning (Anger Level 3-4)
  - Red/Flashing: Punishment/High Anger (Anger Level 5)
- **Servo Motor**: Physical punishment mechanism (e.g., physically turning off a monitor screen switch, knocking over a sign, or closing a lid).

## Communication Protocol (MQTT)

Because HTTP is too heavy for continuous real-time bidirectional triggers, the system will use **MQTT**.

### Proposed Topics

- **`emotion/guardian/audio_in`**: ESP32 streams compressed audio chunks to the backend.
- **`emotion/guardian/response_audio`**: Backend sends TTS audio URLs or buffers to the ESP32 for DFPlayer playback.
- **`emotion/guardian/led`**: Backend publishes HEX colors or state commands (`calm`, `warning`, `critical`).
- **`emotion/guardian/servo`**: Backend publishes a trigger command (`strike`, `reset`) when the Decision Engine dictates a punishment.

## Wiring (Proposed)

*To be defined fully once ESP32 integration begins.*

| Component | ESP32 Pin | Function |
| :--- | :--- | :--- |
| INMP441 | GPIO 32, 33, 25 | I2S Audio Input |
| WS2812B | GPIO 13 | LED Data Line |
| Servo | GPIO 12 | PWM Control |
| DFPlayer | GPIO 16, 17 | UART TX/RX |
