// ============================================================
//  Emotion Guardian — Sprint 17 Main Entry Point
//  MQTT Integration & AI Action Engine
// ============================================================

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>

#include "config/config.h"
#include "drivers/display/display_factory.h"
#include "drivers/display/display_base.h"
#include "drivers/rgb_led.h"
#include "drivers/servo_driver.h"
#include "drivers/speaker.h"
#include "wifi/wifi_manager.h"
#include "mqtt/mqtt_client.h"
#include "parser/json_parser.h"
#include "engine/action_engine.h"

// ── Singleton Instances ──────────────────────────────────────────────────────
static DisplayBase* display = DisplayFactory::create();
static RGBLed       led(Config::PIN_LED, Config::NUM_LEDS, Config::LED_BRIGHTNESS);
static ServoDriver  servo(Config::PIN_SERVO, Config::SERVO_MIN_US, Config::SERVO_MAX_US);
static Speaker      speaker;

static ActionEngine actionEngine(display, led, servo, speaker);

static WiFiManager  wifiManager;
static WiFiClient   espClient;
static MQTTClient  mqttClient(espClient);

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

    // Initialise I2C (only for I2C OLED/LCD displays, avoid pin clash with TFT)
    if (Config::DISPLAY_TYPE != Config::DisplayType::TFT) {
        Wire.begin(Config::PIN_SDA, Config::PIN_SCL);
    }

    // Initialise Drivers
    Serial.println("[INFO] [Boot] Initialising display...");
    if (display) display->begin();

    Serial.println("[INFO] [Boot] Initialising LED...");
    led.begin();

    Serial.println("[INFO] [Boot] Initialising Servo...");
    servo.begin();

    Serial.println("[INFO] [Boot] Initialising DFPlayer Speaker...");
    speaker.begin(Serial2, Config::DFPLAYER_VOLUME);

    Serial.println("[INFO] [Boot] Updating display: Connecting WiFi...");
    if (display) display->showMessage("Booting...", "Connecting WiFi");
    
    // Setup WiFi
    Serial.println("[INFO] [Boot] Starting WiFi manager...");
    wifiManager.begin(Config::WIFI_SSID, Config::WIFI_PASSWORD);

    // Setup MQTT
    Serial.println("[INFO] [Boot] Initialising MQTT client...");
    mqttClient.setCallback(mqttCallback);
    mqttClient.begin(
        Config::MQTT_HOST,
        Config::MQTT_PORT,
        Config::MQTT_USERNAME,
        Config::MQTT_PASSWORD,
        Config::DEVICE_ID
    );
    
    Serial.println("[INFO] [Boot] System Ready!");
    if (display) display->showMessage("Ready", "Waiting for commands");
    led.green(); // Base state
}

// ── loop() ───────────────────────────────────────────────────────────────────
void loop() {
    // 1. Connectivity Tick
    wifiManager.loop();
    mqttClient.loop(wifiManager.isConnected());

    // 2. Hardware Non-blocking Tick
    if (display) display->loop();
    led.loop();
    servo.loop();
}
