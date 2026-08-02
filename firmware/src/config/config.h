#pragma once

// ============================================================
//  Emotion Guardian — Central Configuration
//  All compile-time constants live here.
//  Never scatter magic strings or numbers across source files.
// ============================================================

namespace Config {

// ── Network ──────────────────────────────────────────────────────────────────
constexpr const char* WIFI_SSID     = "IC";
constexpr const char* WIFI_PASSWORD = "Shofwanz2405";

// WiFi reconnect back-off (ms)
constexpr uint32_t WIFI_CONNECT_TIMEOUT_MS = 15000;
constexpr uint32_t WIFI_RECONNECT_DELAY_MS = 3000;

// ── MQTT ─────────────────────────────────────────────────────────────────────
constexpr const char* MQTT_HOST     = "192.168.1.100";   // broker IP / hostname
constexpr uint16_t   MQTT_PORT     = 1883;
constexpr const char* MQTT_USERNAME = "";                 // leave empty if none
constexpr const char* MQTT_PASSWORD = "";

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
// WS2812B NeoPixel data line (Sprint 16: updated from GPIO13)
constexpr uint8_t PIN_LED = 18;

// Servo PWM (Sprint 16: updated from GPIO12)
constexpr uint8_t PIN_SERVO = 19;

// OLED I2C (SSD1306)
constexpr uint8_t PIN_SDA = 21;
constexpr uint8_t PIN_SCL = 22;

// DFPlayer Mini UART
constexpr uint8_t PIN_DFPLAYER_TX = 16;
constexpr uint8_t PIN_DFPLAYER_RX = 17;

// OLED dimensions
constexpr uint8_t OLED_WIDTH  = 128;
constexpr uint8_t OLED_HEIGHT = 64;
constexpr uint8_t OLED_ADDR   = 0x3C;

// ── WS2812B ───────────────────────────────────────────────────────────────────
constexpr uint8_t  NUM_LEDS       = 8;    // Number of LEDs in the ring/strip
constexpr uint8_t  LED_BRIGHTNESS = 100;  // Default brightness (0-255)

// ── Servo ─────────────────────────────────────────────────────────────────────
constexpr uint16_t SERVO_MIN_US = 500;   // Minimum pulse width (µs)
constexpr uint16_t SERVO_MAX_US = 2400;  // Maximum pulse width (µs)
constexpr uint16_t SERVO_CENTER = 90;    // Center angle (degrees)

// ── DFPlayer Mini ─────────────────────────────────────────────────────────────
constexpr uint8_t  DFPLAYER_VOLUME       = 20;    // Default volume (0-30)
constexpr uint32_t DFPLAYER_INIT_WAIT_MS = 1500;  // Startup wait (ms)

// ── Misc ─────────────────────────────────────────────────────────────────────
constexpr uint32_t SERIAL_BAUD = 115200;

}  
