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

## Firmware Architecture (Sprint 17)

```
firmware/
├── platformio.ini          # PlatformIO build config
└── src/
    ├── main.cpp            # State machine orchestrator
    ├── config/
    │   └── config.h        # Constants: WiFi, MQTT, pins, timings
    ├── network/
    │   └── wifi_manager.h / .cpp  # Non-blocking WiFi + auto-reconnect
    ├── mqtt/
    │   └── mqtt_manager.h / .cpp  # PubSubClient wrapper, LWT, subscribe
    ├── engine/
    │   └── action_engine.h / .cpp # Parses unified JSON payload and maps to hardware commands
    ├── parser/
    │   └── json_parser.h / .cpp   # ArduinoJSON wrapper
    ├── drivers/
    │   ├── led.h / .cpp          # WS2812B LED sequences
    │   ├── servo.h / .cpp        # Servo shake/nod sequences
    │   ├── oled.h / .cpp         # SSD1306 text display with non-blocking text scrolling
    │   └── speaker.h / .cpp      # DFPlayer Mini mp3 playback
    └── system/ (future/planned)
        ├── logger.h / .cpp
        └── heartbeat.h / .cpp
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `main.cpp` | State machine transitions, wires all modules together |
| `config.h` | Single source of truth for all constants |
| `WiFiManager` | Non-blocking connect + reconnect with backoff |
| `MQTTManager` | Broker connection, LWT, topic subscription, callback routing |
| `ActionEngine` | Parses unified JSON and dispatches to hardware drivers |
| `LEDDriver` | Solid/blink patterns via `millis()` — no `delay()` |
| `ServoDriver` | Non-blocking servo motion (nod, shake, continuous) |
| `Speaker` | Serial commands to DFPlayer Mini |
| `OLEDDriver` | Text display, status screen, horizontal message scrolling |
| `JsonParser` | Centralised ArduinoJSON wrappers |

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
```

---

## MQTT Topic Hierarchy

### Commands (Backend → ESP32)
```
emotion_guardian/device/action
emotion_guardian/device/config
emotion_guardian/device/update
```
ESP32 subscribes to: `emotion_guardian/device/#`

### Events (ESP32 → Backend)
```
emotion_guardian/device/status       # Online/offline (LWT retained)
```

> **LWT**: On unexpected disconnect, the broker automatically publishes `offline` to `emotion_guardian/device/status`.

---

## JSON Command Format (Unified Payload)

All commands are published to the `emotion_guardian/device/action` topic:

```json
{
  "emotion": "Anger",
  "anger_level": 4,
  "message": "Take a deep breath and step back.",
  "hardware": {
    "led": "red",
    "servo": "shake",
    "speaker": 2
  }
}
```

The ESP32 does **NOT** compute the emotion or decide the hardware action. It blindly receives the pre-calculated hardware payload and executes the requested state.

### Valid Hardware Commands
- **LED**: "red", "green", "blue", "yellow", "orange", "purple", "blink_red", "rapid_flash_red", "off"
- **Servo**: "shake", "warning", "danger" (continuous), "nod", "calm", "center"
- **Speaker**: Integer track number (1-255), 0 for stop.

---

## Command Dispatch Flow

```
MQTT Broker
    ↓
MQTTManager::loop()
    ↓
mqttCallback(topic, payload, length)
    ↓
JsonParser::parse(payload)
    ↓
ActionEngine::execute(doc)
    ↓
  _oled.showAction(doc["emotion"], doc["anger_level"], doc["message"])
  handleLED(doc["hardware"]["led"])
  handleServo(doc["hardware"]["servo"])
  handleSpeaker(doc["hardware"]["speaker"])
```

---

## Non-Blocking Design

The firmware never calls `delay()` (except for the initial serial settle in `setup()`). Timing is managed by:

- `millis()` comparisons in `loop()` methods for all drivers (`OLEDDriver`, `RGBLed`, `ServoDriver`, `WiFiManager`, `MQTTManager`).

This ensures the main loop remains responsive to MQTT messages during LED animations, servo movements, text scrolling, and connectivity recovery simultaneously.

---

## Sprint Roadmap

| Sprint | Scope |
|---|---|
| **Sprint 15** ✅ | Firmware foundation: WiFi, MQTT |
| **Sprint 16** ✅ | Hardware bring-up: WS2812B, Servo, DFPlayer, OLED |
| **Sprint 17** ✅ | Action Engine: Unified MQTT payload, dynamic scrolling, continuous sequences |
| **Sprint 18+** | I2S Microphone streaming (INMP441) |

