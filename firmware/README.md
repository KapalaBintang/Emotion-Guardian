# Emotion Guardian — ESP32 Firmware

PlatformIO project for the ESP32 physical companion. See [docs/firmware.md](../docs/firmware.md) for full hardware wiring, MQTT payload format, and LAN broker security notes.

## Quick Setup (Secrets)

```bash
cp src/config/secrets.h.example src/config/secrets.h
# Edit src/config/secrets.h with your WiFi SSID/password and MQTT broker IP (never commit secrets.h)
```

## Build & Flash

| Command | Description |
|---|---|
| `pio run -e esp32dev` | Compile production WiFi + MQTT + `ActionEngine` firmware |
| `pio run -e esp32dev --target upload` | Flash `esp32dev` over USB |
| `pio run -e hw_test --target upload` | Flash hardware self-test build (`-DRUN_HARDWARE_TEST`) |
| `pio device monitor` | Open serial monitor (`115200` baud) |

## GPIO Summary (`src/config/config.h`)

| Component | ESP32 GPIO |
|---|---|
| WS2812B LED DIN | GPIO 13 |
| Servo PWM Signal | GPIO 12 |
| ST7789 TFT (SCL / SDA / DC / RES / CS) | GPIO 18 / 23 / 22 / 21 / `-1` |
| TFT Buttons (K1 / K2 / K3 / K4) | GPIO 19 / 4 / 5 / 15 |
| DFPlayer Mini (ESP TX → RX / ESP RX ← TX) | GPIO 16 / 17 |

## DFPlayer SD Card Tracks

Place FAT32 root MP3 files `0001.mp3` (Level 0–1) through `0005.mp3` (Level 5) on a microSD card (<= 32 GB).
