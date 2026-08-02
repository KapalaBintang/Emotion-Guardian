# Hardware Architecture

## Overview

Emotion Guardian uses an **ESP32** microcontroller as the physical execution device. The ESP32 receives JSON commands from the AI backend via MQTT and executes them on connected hardware peripherals. All business logic stays in the backend — the ESP32 is a pure execution layer.

---

## Planned Hardware Components

| Component | Purpose | Sprint |
|---|---|---|
| **ESP32 DevKit** | Main microcontroller (WiFi + Bluetooth) | Sprint 15 ✅ |
| **WS2812B LEDs** | Visual anger level indicator | Sprint 16 |
| **Servo Motor** | Physical warning mechanism | Sprint 16 |
| **SSD1306 OLED** (128×64) | Status display | Sprint 15 ✅ (stub) |
| **DFPlayer Mini + Speaker** | Audio playback of AI responses | Sprint 16 |
| **INMP441 Microphone** | I2S audio capture (future) | Sprint 17+ |

---

## GPIO Pin Assignments

| Component | ESP32 Pin | Protocol |
|---|---|---|
| WS2812B LED data | GPIO 13 | Digital out |
| Servo PWM | GPIO 12 | PWM |
| OLED SDA | GPIO 21 | I2C |
| OLED SCL | GPIO 22 | I2C |
| DFPlayer TX | GPIO 16 | UART |
| DFPlayer RX | GPIO 17 | UART |
| INMP441 SCK | GPIO 32 | I2S |
| INMP441 WS | GPIO 33 | I2S |
| INMP441 SD | GPIO 25 | I2S |

---

## Firmware Architecture (Sprint 15)

```
firmware/
├── platformio.ini          # PlatformIO build config (esp32dev, ArduinoJSON, PubSubClient)
└── src/
    ├── main.cpp            # State machine orchestrator (BOOT→WIFI→MQTT→READY)
    ├── config/
    │   └── config.h        # All constants: WiFi, MQTT, pins, timings
    ├── network/
    │   ├── wifi_manager.h
    │   └── wifi_manager.cpp  # Non-blocking WiFi + auto-reconnect
    ├── mqtt/
    │   ├── mqtt_client.h
    │   └── mqtt_client.cpp   # PubSubClient wrapper, LWT, subscribe on connect
    ├── handlers/
    │   ├── command_handler.h
    │   └── command_handler.cpp  # JSON parse → dispatch → ACK/error publish
    ├── devices/
    │   ├── led.h / led.cpp       # GPIO indicator (WS2812B in Sprint 16)
    │   ├── servo.h / servo.cpp   # STUB (Sprint 16)
    │   ├── oled.h / oled.cpp     # SSD1306 text display
    │   └── speaker.h / speaker.cpp # STUB (DFPlayer in Sprint 16)
    ├── system/
    │   ├── logger.h / logger.cpp    # Structured [LEVEL] [module] output
    │   └── heartbeat.h / heartbeat.cpp  # Publishes health every 10s
    └── utils/
        ├── json_parser.h
        └── json_parser.cpp  # ArduinoJSON v7 wrappers
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `main.cpp` | State machine transitions, wires all modules together |
| `config.h` | Single source of truth for all constants |
| `WiFiManager` | Non-blocking connect + reconnect with backoff |
| `MQTTClient` | Broker connection, LWT, topic subscription, callback routing |
| `CommandHandler` | JSON parse, type dispatch, ACK/error publishing |
| `LEDDriver` | Solid/blink patterns via `millis()` — no `delay()` |
| `OLEDDriver` | Text display, status screen for state machine |
| `HeartbeatService` | Device health JSON published every 10 seconds |
| `Logger` | Timestamped structured serial output for all modules |
| `JsonParser` | Centralised ArduinoJSON wrappers (parse, build payloads) |

---

## Firmware State Machine

```mermaid
stateDiagram-v2
    [*] --> BOOT
    BOOT --> CONNECT_WIFI : always
    CONNECT_WIFI --> CONNECT_MQTT : WiFi connected
    CONNECT_WIFI --> CONNECT_WIFI : timeout → retry
    CONNECT_MQTT --> READY : MQTT connected
    CONNECT_MQTT --> CONNECT_WIFI : WiFi lost
    READY --> CONNECT_WIFI : WiFi lost
    READY --> CONNECT_MQTT : MQTT lost
    READY --> EXECUTING_COMMAND : command received
    EXECUTING_COMMAND --> READY : action complete
    ERROR --> CONNECT_WIFI : after 5s timeout
```

State transitions are deterministic and logged on every change. The OLED displays the current state name.

---

## MQTT Topic Hierarchy

### Commands (Backend → ESP32)
```
guardian/device/{device_id}/command/led
guardian/device/{device_id}/command/servo
guardian/device/{device_id}/command/oled
guardian/device/{device_id}/command/speaker
guardian/device/{device_id}/command/system
```
ESP32 subscribes to the wildcard: `guardian/device/{device_id}/command/#`

### Events (ESP32 → Backend)
```
guardian/device/{device_id}/status       # Online/offline (retained)
guardian/device/{device_id}/heartbeat    # Every 10 seconds
guardian/device/{device_id}/event        # ACK after command execution
guardian/device/{device_id}/error        # Hardware or parse errors
```

> **LWT**: On unexpected disconnect, the broker automatically publishes `{"status":"offline"}` to `guardian/device/{device_id}/status`.

---

## JSON Command Format

All commands follow a consistent envelope:

```json
{ "type": "<driver>", "action": "<action>", ...driver-specific fields }
```

### LED
```json
{ "type": "led", "action": "set", "brightness": 255, "pattern": "blink", "duration_ms": 500 }
{ "type": "led", "action": "off" }
```

### Servo (Sprint 16)
```json
{ "type": "servo", "action": "warning_shake" }
{ "type": "servo", "action": "center" }
```

### OLED
```json
{ "type": "oled", "action": "display", "text": "Take a deep breath." }
```

### Speaker (Sprint 16)
```json
{ "type": "speaker", "action": "play_local", "payload": "calm.mp3" }
```

---

## Heartbeat Payload

Published to `guardian/device/{device_id}/heartbeat` every 10 seconds:

```json
{
  "device_id": "guardian-001",
  "status": "online",
  "wifi": true,
  "mqtt": true,
  "uptime_ms": 12345,
  "free_heap": 210000
}
```

---

## Command Dispatch Flow

```
MQTT Broker
    ↓
MQTTClient::loop() — PubSubClient receives message
    ↓
onMQTTMessage(topic, payload, length)
    ↓
CommandHandler::handle(topic, payload, length)
    ↓
JsonParser::parse(payload) — ArduinoJSON v7
    ↓
switch(doc["type"]):
  "led"     → LEDDriver::execute(doc)
  "servo"   → ServoDriver::execute(doc)    [STUB]
  "oled"    → OLEDDriver::execute(doc)
  "speaker" → SpeakerDriver::execute(doc)  [STUB]
  default   → publishError("unknown_type")
    ↓
publishAck(type, success) → guardian/device/{id}/event
```

---

## Non-Blocking Design

The firmware never calls `delay()` (except for the initial 200ms serial settle in `setup()`). Timing is managed by:

- `millis()` comparisons in `LEDDriver::loop()` (blink), `HeartbeatService::loop()`, `WiFiManager::loop()` (reconnect backoff), `MQTTClient::loop()` (reconnect backoff)

This ensures the main loop remains responsive to MQTT messages during LED animations, heartbeat publishing, and connectivity recovery simultaneously.

---

## Sprint Roadmap

| Sprint | Scope |
|---|---|
| **Sprint 15** ✅ | Firmware foundation: WiFi, MQTT, state machine, dispatcher, stubs |
| **Sprint 16** | WS2812B animations, Servo sequences, DFPlayer audio, OLED UI |
| **Sprint 17+** | INMP441 I2S audio streaming to backend |
