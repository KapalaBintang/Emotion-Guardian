// ============================================================
//  Emotion Guardian — ESP32 Firmware Entry Point
//  Implements a deterministic state machine:
//    BOOT → CONNECT_WIFI → CONNECT_MQTT → READY → (EXECUTING_COMMAND | ERROR)
//
//  Non-blocking design: no delay() calls anywhere.
//  All timing managed via millis().
// ============================================================

#include <Arduino.h>
#include <WiFiClient.h>
#include <Wire.h>

#include "config/config.h"
#include "system/logger.h"
#include "system/heartbeat.h"
#include "network/wifi_manager.h"
#include "mqtt/mqtt_client.h"
#include "handlers/command_handler.h"
#include "devices/led.h"
#include "devices/servo.h"
#include "devices/oled.h"
#include "devices/speaker.h"

// ── Firmware State Machine ────────────────────────────────────────────────────

enum class FirmwareState {
    BOOT,
    CONNECT_WIFI,
    CONNECT_MQTT,
    READY,
    EXECUTING_COMMAND,
    ERROR
};

static const char* stateToString(FirmwareState s) {
    switch (s) {
        case FirmwareState::BOOT:              return "BOOT";
        case FirmwareState::CONNECT_WIFI:      return "CONNECT_WIFI";
        case FirmwareState::CONNECT_MQTT:      return "CONNECT_MQTT";
        case FirmwareState::READY:             return "READY";
        case FirmwareState::EXECUTING_COMMAND: return "EXECUTING";
        case FirmwareState::ERROR:             return "ERROR";
        default:                               return "UNKNOWN";
    }
}

// ── Module Instances ──────────────────────────────────────────────────────────

static Logger&       logger      = Logger::instance();

static WiFiClient    netClient;
static WiFiManager   wifiManager;
static MQTTClient    mqttClient(netClient);

static LEDDriver     led(Config::PIN_LED);
static ServoDriver   servo(Config::PIN_SERVO);
static OLEDDriver    oled(Config::OLED_WIDTH, Config::OLED_HEIGHT, Config::OLED_ADDR);
static SpeakerDriver speaker;

static CommandHandler cmdHandler(led, servo, oled, speaker, Config::DEVICE_ID);
static HeartbeatService heartbeat(Config::DEVICE_ID, Config::HEARTBEAT_INTERVAL_MS);

static FirmwareState state      = FirmwareState::BOOT;
static FirmwareState prevState  = FirmwareState::ERROR;  // force first transition log

// ── State Transition Helper ───────────────────────────────────────────────────

static void transitionTo(FirmwareState next) {
    if (next == state) return;
    LOG_INFO("Main", String("State: ") + stateToString(state) + " → " + stateToString(next));
    state = next;
    oled.showStatus(stateToString(next));
}

// ── MQTT Publish Helper (shared by CommandHandler + HeartbeatService) ─────────

static void mqttPublish(const char* topic, const String& payload) {
    mqttClient.publish(topic, payload.c_str());
}

// ── MQTT Message Callback (called by PubSubClient) ────────────────────────────

static void onMQTTMessage(char* topic, uint8_t* payload, unsigned int length) {
    cmdHandler.handle(topic, payload, length);
}

// ── setup() ──────────────────────────────────────────────────────────────────

void setup() {
    Serial.begin(Config::SERIAL_BAUD);
    delay(200);  // Allow serial to settle — only delay() call permitted in setup

    LOG_INFO("Main", "========================================");
    LOG_INFO("Main", "  Emotion Guardian — Firmware v1.0.0  ");
    LOG_INFO("Main", "========================================");
    LOG_INFO("Main", String("Device ID : ") + Config::DEVICE_ID);

    // Initialise I2C for OLED
    Wire.begin(Config::PIN_SDA, Config::PIN_SCL);

    // Initialise peripherals
    oled.begin();     // Display may not be physically connected; failures are logged, not fatal
    led.begin();
    servo.begin();
    speaker.begin();

    // Wire MQTT publish callback to handler + heartbeat
    cmdHandler.setPublishCallback(mqttPublish);
    heartbeat.setPublishCallback(mqttPublish);

    // Configure MQTT client with message callback
    mqttClient.begin(
        Config::MQTT_HOST,
        Config::MQTT_PORT,
        Config::MQTT_USERNAME,
        Config::MQTT_PASSWORD,
        Config::DEVICE_ID
    );
    mqttClient.setCallback(onMQTTMessage);

    state = FirmwareState::BOOT;
}

// ── loop() ────────────────────────────────────────────────────────────────────

void loop() {
    bool wifiOk = wifiManager.isConnected();
    bool mqttOk = mqttClient.isConnected();

    switch (state) {

        // ── BOOT ──────────────────────────────────────────────────────────────
        case FirmwareState::BOOT: {
            wifiManager.begin(Config::WIFI_SSID, Config::WIFI_PASSWORD);
            transitionTo(FirmwareState::CONNECT_WIFI);
            break;
        }

        // ── CONNECT_WIFI ──────────────────────────────────────────────────────
        case FirmwareState::CONNECT_WIFI: {
            wifiManager.loop();
            if (wifiManager.isConnected()) {
                LOG_INFO("Main", String("WiFi connected — IP: ") + wifiManager.ipAddress());
                transitionTo(Config::MQTT_HOST[0] ? FirmwareState::CONNECT_MQTT : FirmwareState::READY);
            }
            break;
        }

        // ── CONNECT_MQTT ──────────────────────────────────────────────────────
        case FirmwareState::CONNECT_MQTT: {
            wifiManager.loop();
            if (!wifiManager.isConnected()) {
                transitionTo(FirmwareState::CONNECT_WIFI);
                break;
            }
            mqttClient.loop(true);
            if (mqttClient.isConnected()) {
                transitionTo(FirmwareState::READY);
            }
            break;
        }

        // ── READY ─────────────────────────────────────────────────────────────
        case FirmwareState::READY: {
            // Check for loss of connectivity
            if (!wifiManager.isConnected()) {
                LOG_WARN("Main", "WiFi lost — reconnecting");
                transitionTo(FirmwareState::CONNECT_WIFI);
                break;
            }
            if (!mqttClient.isConnected() && Config::MQTT_HOST[0]) {
                LOG_WARN("Main", "MQTT lost — reconnecting");
                transitionTo(FirmwareState::CONNECT_MQTT);
                break;
            }

            // Normal operation: poll all services
            wifiManager.loop();
            mqttClient.loop(true);
            heartbeat.loop(wifiOk, mqttOk);
            led.loop();
            servo.loop();
            break;
        }

        // ── EXECUTING_COMMAND ─────────────────────────────────────────────────
        // Reserved for long-running hardware actions (Sprint 16: servo sequences)
        case FirmwareState::EXECUTING_COMMAND: {
            led.loop();
            servo.loop();
            // CommandHandler will transition back to READY when done
            transitionTo(FirmwareState::READY);
            break;
        }

        // ── ERROR ─────────────────────────────────────────────────────────────
        case FirmwareState::ERROR: {
            static uint32_t errorEnteredMs = millis();
            if (millis() - errorEnteredMs > 5000) {
                LOG_INFO("Main", "Recovering from error — attempting reconnect");
                errorEnteredMs = millis();
                transitionTo(FirmwareState::CONNECT_WIFI);
            }
            led.loop();
            break;
        }
    }
}
