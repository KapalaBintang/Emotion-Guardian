// ============================================================
//  Emotion Guardian — Sprint 17 Main Entry Point
//  MQTT Integration & AI Action Engine
// ============================================================

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>

#include "config/config.h"
#include "drivers/oled.h"
#include "drivers/rgb_led.h"
#include "drivers/servo_driver.h"
#include "drivers/speaker.h"
#include "wifi/wifi_manager.h"
#include "mqtt/mqtt_manager.h"
#include "parser/json_parser.h"
#include "engine/action_engine.h"

// ── Singleton Instances ──────────────────────────────────────────────────────
static OLEDDriver   oled(Config::OLED_WIDTH, Config::OLED_HEIGHT, Config::OLED_ADDR);
static RGBLed       led(Config::PIN_LED, Config::NUM_LEDS, Config::LED_BRIGHTNESS);
static ServoDriver  servo(Config::PIN_SERVO, Config::SERVO_MIN_US, Config::SERVO_MAX_US);
static Speaker      speaker;

static ActionEngine actionEngine(oled, led, servo, speaker);

static WifiManager  wifiManager;
static WiFiClient   espClient;
static MQTTManager  mqttManager(espClient);

// ── MQTT Callback ───────────────────────────────────────────────────────────
void mqttCallback(char* topic, uint8_t* payload, unsigned int length) {
    // We only care about the action topic for now.
    // Ensure payload is null-terminated for JsonParser
    char* jsonStr = new char[length + 1];
    memcpy(jsonStr, payload, length);
    jsonStr[length] = '\0';

    Serial.println("[INFO] [MQTT] Message arrived on topic: " + String(topic));

    JsonDocument doc;
    if (JsonParser::parse(jsonStr, doc)) {
        actionEngine.execute(doc);
    } else {
        Serial.println("[ERROR] [MQTT] Failed to parse incoming JSON payload.");
    }
    
    delete[] jsonStr;
}

// ── setup() ──────────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(Config::SERIAL_BAUD);
    delay(200);

    Serial.println();
    Serial.println("===========================");
    Serial.println("  Emotion Guardian v2.0  ");
    Serial.println("  MQTT & AI Action Engine ");
    Serial.println("===========================");

    // Initialise I2C (OLED)
    Wire.begin(Config::PIN_SDA, Config::PIN_SCL);

    // Initialise Drivers
    oled.begin();
    led.begin();
    servo.begin();
    speaker.begin(Serial2, Config::DFPLAYER_VOLUME);

    oled.showMessage("Booting...", "Connecting WiFi");
    
    // Setup WiFi
    wifiManager.begin(Config::WIFI_SSID, Config::WIFI_PASSWORD);

    // Setup MQTT
    mqttManager.setCallback(mqttCallback);
    mqttManager.begin(
        Config::MQTT_BROKER,
        Config::MQTT_PORT,
        Config::MQTT_USER,
        Config::MQTT_PASS,
        Config::MQTT_CLIENT_ID
    );
    
    oled.showMessage("Ready", "Waiting for commands");
    led.green(); // Base state
}

// ── loop() ───────────────────────────────────────────────────────────────────
void loop() {
    // 1. Connectivity Tick
    wifiManager.loop();
    mqttManager.loop(wifiManager.isConnected());

    // 2. Hardware Non-blocking Tick
    oled.loop();
    led.loop();
    servo.loop();
}
