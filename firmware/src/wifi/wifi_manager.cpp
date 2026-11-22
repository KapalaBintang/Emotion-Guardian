#include "wifi_manager.h"
#include "../config/config.h"
#include <WiFi.h>

void WiFiManager::begin(const char* ssid, const char* password) {
    _ssid     = ssid;
    _password = password;
    WiFi.mode(WIFI_STA);
    WiFi.setSleep(false); // Prevent BEACON_TIMEOUT due to modem sleep issues
    WiFi.setAutoReconnect(false);  // Manage reconnect manually
    startConnection();
}

void WiFiManager::loop() {
    uint32_t now = millis();

    if (WiFi.isConnected()) {
        if (_connecting) {
            _connecting = false;
            Serial.println("[INFO] [WiFi] Connected successfully! IP: " + WiFi.localIP().toString());
        }
        return;
    }

    if (_connecting) {
        if (now - _connectStartMs >= Config::WIFI_CONNECT_TIMEOUT_MS) {
            Serial.println("[WARN] [WiFi] Connection timeout. Retrying...");
            WiFi.disconnect(true);
            _connecting = false;
            _lastAttemptMs = now;
        }
        return;
    }

    if (now - _lastAttemptMs >= Config::WIFI_RECONNECT_DELAY_MS) {
        startConnection();
    }
}

bool WiFiManager::isConnected() const {
    return WiFi.isConnected();
}

const char* WiFiManager::ipAddress() const {
    static char ip[16];
    WiFi.localIP().toString().toCharArray(ip, sizeof(ip));
    return ip;
}

void WiFiManager::startConnection() {
    Serial.println("[INFO] [WiFi] Connecting to SSID: " + String(_ssid));
    WiFi.begin(_ssid, _password);
    _connecting      = true;
    _connectStartMs  = millis();
}
