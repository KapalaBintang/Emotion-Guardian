#include "mqtt_client.h"
#include "../system/logger.h"
#include "../config/config.h"
#include <WiFi.h>
#include <WiFiClient.h>

static const char* TAG = "MQTT";

MQTTClient::MQTTClient(WiFiClient& netClient) {
    _client = new PubSubClient(netClient);
    _client->setBufferSize(2048);
}

MQTTClient::~MQTTClient() {
    delete _client;
}

void MQTTClient::begin(const char* host, uint16_t port, const char* user, const char* pass, const char* clientId) {
    _host     = host;
    _port     = port;
    _user     = user;
    _pass     = pass;
    _clientId = clientId;

    _client->setServer(_host, _port);
    _client->setKeepAlive(Config::MQTT_KEEPALIVE_S);
}

void MQTTClient::setCallback(MessageCallback callback) {
    _client->setCallback(callback);
}

bool MQTTClient::isConnected() const {
    return _client->connected();
}

bool MQTTClient::publish(const char* topic, const char* payload, bool retain) {
    if (!isConnected()) return false;
    return _client->publish(topic, (const uint8_t*)payload, strlen(payload), retain);
}

void MQTTClient::loop(bool wifiConnected) {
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

void MQTTClient::connect() {
    LOG_INFO(TAG, String("Connecting to broker: ") + _host + ":" + _port);

    // Setup LWT (Last Will and Testament)
    String willPayload = String("{\"device_id\":\"") + _clientId + "\",\"status\":\"offline\"}";

    bool success;
    if (strlen(_user) > 0) {
        success = _client->connect(_clientId, _user, _pass, Config::TOPIC_WILL, 1, true, willPayload.c_str());
    } else {
        success = _client->connect(_clientId, "", "", Config::TOPIC_WILL, 1, true, willPayload.c_str());
    }

    if (!success) {
        LOG_WARN(TAG, String("Connect failed, rc=") + _client->state());
    }
}

void MQTTClient::onConnect() {
    LOG_INFO(TAG, "Connected to broker");

    // Publish online status with telemetry
    String onlinePayload = String("{\"device_id\":\"") + _clientId + 
                           "\",\"status\":\"online\"" +
                           ",\"uptime_s\":" + String(millis() / 1000) +
                           ",\"wifi_rssi\":" + String(WiFi.RSSI()) +
                           ",\"free_heap\":" + String(ESP.getFreeHeap()) + "}";
    publish(Config::TOPIC_STATUS, onlinePayload.c_str(), true);

    // Subscribe to commands
    _client->subscribe(Config::TOPIC_CMD_ACTION);
    LOG_INFO(TAG, String("Subscribed to ") + Config::TOPIC_CMD_ACTION);
}
