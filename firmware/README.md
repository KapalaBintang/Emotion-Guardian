# Emotion Guardian — Firmware

## Build Targets

| Command | What it does |
|---|---|
| `pio run -e esp32dev` | Boot animation only (default) |
| `pio run -e hw_test` | Boot animation + hardware self-test |
| `pio run -e sprint15` | Sprint 15 WiFi/MQTT pipeline (reference) |

## Flash & Monitor

```bash
# Flash default (Sprint 16 hardware bring-up)
pio run -e esp32dev --target upload

# Open serial monitor
pio device monitor

# Flash hardware self-test
pio run -e hw_test --target upload
```

## SD Card Setup (DFPlayer Mini)

The DFPlayer requires an SD card (≤ 32 GB, FAT32) with audio files named using the DFRobot convention:

```
SD card root/
├── 0001.mp3   ← boot sound (track 1)
├── 0002.mp3   ← calm tone (track 2)
├── 0003.mp3   ← warning sound (track 3)
└── 0004.mp3   ← alert sound (track 4)
```

**Naming rules:**
- Files must be 4-digit zero-padded numbers: `0001.mp3`, `0002.mp3`, etc.
- Files must be in the **root** of the SD card (not in a subfolder).
- Use `play(1)` to play `0001.mp3`, `play(2)` for `0002.mp3`, etc.

> If no SD card / audio files are present, the DFPlayer will report as FAIL in the hardware test, but the firmware will continue running normally.

## GPIO Wiring

| Component | ESP32 Pin |
|---|---|
| WS2812B DIN | GPIO **18** |
| Servo Signal | GPIO **19** |
| OLED SDA | GPIO 21 |
| OLED SCL | GPIO 22 |
| DFPlayer TX→ESP RX | GPIO 17 |
| DFPlayer RX←ESP TX | GPIO 16 |

## Configuration

All constants are in `src/config/config.h`. Key values:

| Constant | Default | Description |
|---|---|---|
| `NUM_LEDS` | 8 | WS2812B strip/ring length |
| `LED_BRIGHTNESS` | 100 | FastLED global brightness (0–255) |
| `DFPLAYER_VOLUME` | 20 | DFPlayer volume (0–30) |
| `SERVO_MIN_US` | 500 | Servo min pulse (µs) |
| `SERVO_MAX_US` | 2400 | Servo max pulse (µs) |
