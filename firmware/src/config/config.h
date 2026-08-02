#pragma once

// ============================================================
//  Emotion Guardian — Central Configuration
//  All compile-time constants live here.
//  Never scatter magic strings or numbers across source files.
// ============================================================

namespace Config {

// ── Network ──────────────────────────────────────────────────────────────────
constexpr const char* WIFI_SSID     = "YourSSID";
constexpr const char* WIFI_PASSWORD = "YourPassword";

// WiFi reconnect back-off (ms)
constexpr uint32_t WIFI_CONNECT_TIMEOUT_MS = 15000;
constexpr uint32_t WIFI_RECONNECT_DELAY_MS = 3000;

// ── MQTT ─────────────────────────────────────────────────────────────────────
constexpr const char* MQTT_HOST     = "192.168.1.100";   // broker IP / hostname
constexpr uint16_t   MQTT_PORT     = 1883;
constexpr const char* MQTT_USERNAME = "";                 // leave empty if none
constexpr const char* MQTT_PASSWORD = "";

constexpr uint16_t   MQTT_KEEPALIVE_S      = 60;
constexpr uint32_t   MQTT_RECONNECT_DELAY_MS = 3000;

// ── Device Identity ───────────────────────────────────────────────────────────
constexpr const char* DEVICE_ID = "guardian-001";

// ── MQTT Topics ───────────────────────────────────────────────────────────────
// Subscribe (Backend → Device)
constexpr const char* TOPIC_CMD_WILDCARD = "guardian/device/guardian-001/command/#";

// Publish (Device → Backend)
constexpr const char* TOPIC_STATUS    = "guardian/device/guardian-001/status";
constexpr const char* TOPIC_HEARTBEAT = "guardian/device/guardian-001/heartbeat";
constexpr const char* TOPIC_EVENT     = "guardian/device/guardian-001/event";
constexpr const char* TOPIC_ERROR     = "guardian/device/guardian-001/error";
constexpr const char* TOPIC_WILL      = "guardian/device/guardian-001/status";  // LWT target

// ── Timing ───────────────────────────────────────────────────────────────────
constexpr uint32_t HEARTBEAT_INTERVAL_MS = 10000;  // 10 seconds

// ── Hardware Pins ─────────────────────────────────────────────────────────────
// LED (single GPIO indicator for this sprint; WS2812B in Sprint 16)
constexpr uint8_t PIN_LED = 13;

// Servo PWM (stub for this sprint; full movement in Sprint 16)
constexpr uint8_t PIN_SERVO = 12;

// OLED I2C (SSD1306)
constexpr uint8_t PIN_SDA = 21;
constexpr uint8_t PIN_SCL = 22;

// DFPlayer UART (stub for this sprint; full playback in Sprint 16)
constexpr uint8_t PIN_DFPLAYER_TX = 16;
constexpr uint8_t PIN_DFPLAYER_RX = 17;

// OLED dimensions
constexpr uint8_t OLED_WIDTH  = 128;
constexpr uint8_t OLED_HEIGHT = 64;
constexpr uint8_t OLED_ADDR   = 0x3C;

// ── Misc ─────────────────────────────────────────────────────────────────────
constexpr uint32_t SERIAL_BAUD = 115200;

}  // namespace Config
