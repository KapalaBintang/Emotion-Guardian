#pragma once

#include <stdint.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#warning "secrets.h not found — building with placeholder credentials from secrets.h.example"
#include "secrets.h.example"
#endif

// ============================================================
//  Emotion Guardian — Central Configuration
//  All compile-time constants live here.
//  WiFi and MQTT credentials are loaded from secrets.h (gitignored).
// ============================================================

namespace Config {

// ── Network ──────────────────────────────────────────────────────────────────
constexpr const char* WIFI_SSID     = Secrets::WIFI_SSID;
constexpr const char* WIFI_PASSWORD = Secrets::WIFI_PASSWORD;

// WiFi reconnect back-off (ms)
constexpr uint32_t WIFI_CONNECT_TIMEOUT_MS = 15000;
constexpr uint32_t WIFI_RECONNECT_DELAY_MS = 3000;

// ── MQTT ─────────────────────────────────────────────────────────────────────
constexpr const char* MQTT_HOST     = Secrets::MQTT_HOST;
constexpr uint16_t    MQTT_PORT     = Secrets::MQTT_PORT;
constexpr const char* MQTT_USERNAME = Secrets::MQTT_USERNAME;
constexpr const char* MQTT_PASSWORD = Secrets::MQTT_PASSWORD;

constexpr uint16_t   MQTT_KEEPALIVE_S       = 60;
constexpr uint32_t   MQTT_RECONNECT_DELAY_MS = 3000;

// ── Device Identity ───────────────────────────────────────────────────────────
constexpr const char* DEVICE_ID = "guardian-001";

// ── MQTT Topics ───────────────────────────────────────────────────────────────
// Subscribe (Backend → Device)
constexpr const char* TOPIC_CMD_ACTION = "emotion_guardian/device/action";

// Publish (Device → Backend)
constexpr const char* TOPIC_STATUS     = "emotion_guardian/device/status";
constexpr const char* TOPIC_HEARTBEAT  = "emotion_guardian/device/heartbeat";
constexpr const char* TOPIC_EVENT      = "emotion_guardian/device/event";
constexpr const char* TOPIC_ERROR      = "emotion_guardian/device/error";
constexpr const char* TOPIC_WILL       = "emotion_guardian/device/status";  // LWT target

// ── Timing ───────────────────────────────────────────────────────────────────
constexpr uint32_t HEARTBEAT_INTERVAL_MS = 10000;  // 10 seconds

// ── Hardware Pins ─────────────────────────────────────────────────────────────
// WS2812B NeoPixel data line (Moved from 18 to 13 to avoid conflict with TFT SCL)
constexpr uint8_t PIN_LED = 13;

// Servo PWM (Moved from 19 to 12 to avoid conflict with TFT K1)
constexpr uint8_t PIN_SERVO = 12;

// ── 1.3" Color TFT ST7789 (240x240) + Buttons ────────────────────────────────
constexpr uint8_t PIN_TFT_SCL = 18;  // SPI Clock (SCK)
constexpr uint8_t PIN_TFT_SDA = 23;  // SPI Data (MOSI)
constexpr uint8_t PIN_TFT_DC  = 22;  // Data / Command
constexpr uint8_t PIN_TFT_RES = 21;  // Reset
constexpr int8_t  PIN_TFT_CS  = -1;  // No CS on 1.3" 7-pin/11-pin module (tied to GND)

// TFT Dimensions
constexpr uint16_t SCREEN_TFT_WIDTH  = 240;
constexpr uint16_t SCREEN_TFT_HEIGHT = 240;

// Buttons on TFT module (active LOW with internal pull-up)
constexpr uint8_t PIN_BTN_K1  = 19;
constexpr uint8_t PIN_BTN_K2  = 4;
constexpr uint8_t PIN_BTN_K3  = 5;
constexpr uint8_t PIN_BTN_K4  = 15;

// Legacy OLED I2C (SSD1306) pins
constexpr uint8_t PIN_SDA = 21;
constexpr uint8_t PIN_SCL = 22;

// DFPlayer Mini UART
// D16 (GPIO 16) ESP32 -> RX DFPlayer (ESP TX)
// D17 (GPIO 17) ESP32 -> TX DFPlayer (ESP RX)
constexpr uint8_t PIN_DFPLAYER_TX = 16;
constexpr uint8_t PIN_DFPLAYER_RX = 17;

// ── Display Configurations ──────────────────────────────────────────────────────
enum class DisplayType { OLED, LCD, TFT };

// --> CHANGE THIS TO SWITCH DISPLAY HARDWARE <--
constexpr DisplayType DISPLAY_TYPE = DisplayType::TFT;

// OLED dimensions
constexpr uint8_t OLED_WIDTH  = 128;
constexpr uint8_t OLED_HEIGHT = 64;
constexpr uint8_t OLED_ADDR   = 0x3C;

// LCD configuration
constexpr uint8_t LCD_ADDR    = 0x27; // Fallback is usually 0x3F
constexpr uint8_t LCD_COLS    = 16;
constexpr uint8_t LCD_ROWS    = 2;

// ── WS2812B ───────────────────────────────────────────────────────────────────
constexpr uint8_t  NUM_LEDS       = 8;    // Number of LEDs in the ring/strip
constexpr uint8_t  LED_BRIGHTNESS = 100;  // Default brightness (0-255)

// ── Servo ─────────────────────────────────────────────────────────────────────
constexpr uint16_t SERVO_MIN_US = 500;   // Minimum pulse width (µs)
constexpr uint16_t SERVO_MAX_US = 2400;  // Maximum pulse width (µs)
constexpr uint16_t SERVO_CENTER = 90;    // Center angle (degrees)

// ── DFPlayer Mini ─────────────────────────────────────────────────────────────
constexpr uint8_t  DFPLAYER_VOLUME       = 25;    // Default volume (0-30)
constexpr uint32_t DFPLAYER_INIT_WAIT_MS = 1500;  // Startup wait (ms)

// ── Misc ─────────────────────────────────────────────────────────────────────
constexpr uint32_t SERIAL_BAUD = 115200;

}  
