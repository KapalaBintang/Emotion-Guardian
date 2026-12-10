# ESP32 Firmware & Hardware Guide

Emotion Guardian uses an **ESP32 DevKit** as a physical execution companion. All speech processing, emotion scoring, decision rules, and LLM generation run on the backend — the ESP32 subscribes to a single MQTT action topic, parses JSON commands in `ActionEngine`, and drives its attached peripherals.

---

## Hardware Components

| Component | Purpose | Status in Active Firmware (`src/main.cpp`) |
|---|---|---|
| **ESP32 DevKit** (`esp32dev`) | WiFi + MQTT client and peripheral controller | Implemented |
| **1.3" ST7789 IPS TFT (240×240)** + 4 buttons (K1–K4) | Expression face, anger status banner, scrolling AI message, local level-test buttons | Implemented (default `DisplayType::TFT`) |
| **WS2812B LED Strip/Ring (8 LEDs)** | Color feedback per emotion/level (`FastLED`) | Implemented (note: `blink_red`/`rapid_flash_red` currently fall back to solid red) |
| **Servo Motor** | Physical motion cues (`calm`/`nod`, `warning`/`shake`, `danger` continuous shake, `center`) | Implemented (`ESP32Servo`) |
| **DFPlayer Mini + Speaker** | Plays local MP3 tracks (`0001.mp3`–`0005.mp3`) mapped to anger level | Implemented (`DFRobotDFPlayerMini`) |
| **SSD1306 OLED / I2C LCD** | Optional alternative displays (`DisplayType::OLED` or `LCD`) | Drivers present in `src/drivers/display/` |
| **INMP441 I2S Microphone** | On-device audio streaming to backend | **Not implemented** (audio is captured on the backend host microphone) |

---

## GPIO Pin Assignments

All pin constants are centralized in [firmware/src/config/config.h](../firmware/src/config/config.h):

| Peripheral | Signal | ESP32 GPIO | Protocol / Notes |
|---|---|---|---|
| **WS2812B LEDs** | DIN | GPIO 13 | Digital out (`NUM_LEDS = 8`, `LED_BRIGHTNESS = 100`) |
| **Servo Motor** | PWM Signal | GPIO 12 | PWM (`500–2400 µs`, center `90°`) |
| **ST7789 TFT (240×240)** | SCL (SCK) | GPIO 18 | SPI (`20 MHz`, `TFT_eSPI`) |
| **ST7789 TFT (240×240)** | SDA (MOSI) | GPIO 23 | SPI |
| **ST7789 TFT (240×240)** | DC | GPIO 22 | Data / Command |
| **ST7789 TFT (240×240)** | RES | GPIO 21 | Reset |
| **ST7789 TFT (240×240)** | CS | `-1` | No CS pin on 7-pin/11-pin module (tied to GND) |
| **TFT Module Buttons** | K1 / K2 / K3 / K4 | GPIO 19 / 4 / 5 / 15 | Active LOW (`INPUT_PULLUP`); local trigger for Levels 0, 2, 4, 5 |
| **DFPlayer Mini** | ESP TX → DFPlayer RX | GPIO 16 | UART2 (`Serial2`) |
| **DFPlayer Mini** | ESP RX ← DFPlayer TX | GPIO 17 | UART2 (`Serial2`) |
| **Optional I2C OLED/LCD** | SDA / SCL | GPIO 21 / 22 | Only initialized when `DISPLAY_TYPE != DisplayType::TFT` |

---

## Configuring WiFi & MQTT Without Committing Secrets

Never put real WiFi passwords or broker credentials into `firmware/src/config/config.h`.

1. Copy the tracked template to the gitignored secrets header:
   ```bash
   cp firmware/src/config/secrets.h.example firmware/src/config/secrets.h
   ```
2. Edit `firmware/src/config/secrets.h` with your local credentials:
   ```cpp
   namespace Secrets {
   constexpr const char* WIFI_SSID     = "your-wifi-ssid";
   constexpr const char* WIFI_PASSWORD = "your-wifi-password";
   constexpr const char* MQTT_HOST     = "192.168.1.100";  // Your host's LAN IP
   constexpr uint16_t    MQTT_PORT     = 1883;
   constexpr const char* MQTT_USERNAME = "";               // Set if Mosquitto auth is enabled
   constexpr const char* MQTT_PASSWORD = "";
   }
   ```
3. `firmware/src/config/secrets.h` is listed in both `.gitignore` and `firmware/.gitignore`. If `secrets.h` is absent (for example in CI or a fresh clone), `config.h` emits a `#warning` and compiles against `secrets.h.example` placeholders.

> **LAN broker note**: By default, `docker-compose.yml` binds Mosquitto to `127.0.0.1:1883`. To allow your physical ESP32 on WiFi to reach Mosquitto, follow the LAN exposure instructions and authentication warning in [docs/deployment.md](deployment.md#exposing-mosquitto-to-a-lan-for-esp32).

---

## Building & Flashing (PlatformIO)

Requires [PlatformIO CLI](https://platformio.org/install/cli) (`pio`).

```bash
cd firmware

# Compile firmware
pio run -e esp32dev

# Flash over USB
pio run -e esp32dev --target upload

# Open serial monitor (115200 baud)
pio device monitor
```

Available environments in [firmware/platformio.ini](../firmware/platformio.ini):
- `esp32dev` (default): Production WiFi + MQTT + `ActionEngine` firmware.
- `hw_test`: Adds `-DRUN_HARDWARE_TEST` flag for hardware bring-up diagnostics.

---

## DFPlayer Mini SD Card Setup

Format a microSD card (<= 32 GB) as **FAT32** and place 4-digit zero-padded MP3 files in the **root** directory matching the backend's level-to-track mapping in `backend/app/services/mqtt_service.py`:

```text
SD card root/
├── 0001.mp3   # Level 0–1 (calm / neutral)
├── 0002.mp3   # Level 2 (mild tension)
├── 0003.mp3   # Level 3 (warning)
├── 0004.mp3   # Level 4 (high anger)
└── 0005.mp3   # Level 5 (rage refusal)
```

---

## MQTT Contract

### Topics Used by Active Firmware (`src/main.cpp` & `src/mqtt/mqtt_client.cpp`)

| Topic | Direction | Payload |
|---|---|---|
| `emotion_guardian/device/action` | Backend → ESP32 | Unified `DeviceActionCommand` JSON (buffer size: `2048` bytes) |
| `emotion_guardian/device/status` | ESP32 → Backend | Retained JSON online telemetry (`device_id`, `status`, `uptime_s`, `wifi_rssi`, `free_heap`) and LWT offline payload |

> `HeartbeatService` (`firmware/src/system/heartbeat.cpp`) and backend subscriber handling for `emotion_guardian/device/heartbeat` exist in the repository, but `HeartbeatService` is not yet instantiated in `src/main.cpp`.

### Unified Action Payload Example

```json
{
  "emotion": "anger",
  "anger_level": 4,
  "message": "Take a slow breath before reacting.",
  "hardware": {
    "led": "blink_red",
    "servo": "warning",
    "speaker": 4,
    "oled": true
  }
}
```

### Non-Blocking Loop Design

After startup initialization (`setup()`), `loop()` avoids `delay()` calls and ticks `wifiManager`, `mqttClient`, `display`, `led`, and `servo` via `millis()` comparisons so incoming MQTT packets remain responsive during display scrolling and servo movement.
