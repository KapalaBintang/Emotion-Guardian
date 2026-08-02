#include "mqtt_manager.h"
#include "../config/config.h"
#include <WiFiClient.h>

MQTTManager::MQTTManager(WiFiClient& netClient) {
    _client = new PubSubClient(netClient);
}

MQTTManager::~MQTTManager() {
    delete _client;
}

void MQTTManager::begin(const char* host, uint16_t port, const char* user, const char* pass, const char* clientId) {
    _host     = host;
    _port     = port;
    _user     = user;
    _pass     = pass;
    _clientId = clientId;

    _client->setServer(_host, _port);
    _client->setKeepAlive(Config::MQTT_KEEPALIVE_S);
}

void MQTTManager::setCallback(MQTTMessageCallback callback) {
    _client->setCallback(callback);
}

bool MQTTManager::isConnected() const {
    return _client->connected();
}

bool MQTTManager::publish(const char* topic, const char* payload, bool retain) {
    if (!isConnected()) return false;
    return _client->publish(topic, (const uint8_t*)payload, strlen(payload), retain);
}

void MQTTManager::loop(bool wifiConnected) {
    if (!wifiConnected) {
        _wasConnected = false;
        return;
    }

    bool currentlyConnected = isConnected();

    if (currentlyConnected) {
        if (!_wasConnected) {
            onConnect();
            _wasConnected = true;
        }
        _client->loop();
        return;
    }

    _wasConnected = false;
    uint32_t now = millis();
    if (now - _lastAttemptMs >= Config::MQTT_RECONNECT_DELAY_MS) {
        _lastAttemptMs = now;
        connect();
    }
}

void MQTTManager::connect() {
    Serial.println("[INFO] [MQTT] Connecting to broker: " + String(_host) + ":" + String(_port));

    // Setup LWT (Last Will and Testament) on status topic with offline payload
    String willPayload = "offline";

    bool success;
    if (strlen(_user) > 0) {
        success = _client->connect(_clientId, _user, _pass, Config::TOPIC_WILL, 1, true, willPayload.c_str());
    } else {
        success = _client->connect(_clientId, "", "", Config::TOPIC_WILL, 1, true, willPayload.c_str());
    }

    if (!success) {
        Serial.println("[WARN] [MQTT] Connect failed, rc=" + String(_client->state()));
    }
}

void MQTTManager::onConnect() {
    Serial.println("[INFO] [MQTT] Connected to broker");

    // Publish online status
    publish(Config::TOPIC_STATUS, "online", true);

    // Subscribe to unified action command topic
    _client->subscribe(Config::TOPIC_CMD_ACTION);
    Serial.println("[INFO] [MQTT] Subscribed: " + String(Config::TOPIC_CMD_ACTION));
}
