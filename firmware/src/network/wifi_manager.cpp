#include "wifi_manager.h"
#include "../config/config.h"
#include "../system/logger.h"
#include <WiFi.h>

static const char* TAG = "WiFi";

void WiFiManager::begin(const char* ssid, const char* password) {
    _ssid     = ssid;
    _password = password;
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(false);  // We manage reconnect manually
    startConnection();
}

void WiFiManager::loop() {
    uint32_t now = millis();

    if (WiFi.isConnected()) {
        _connecting = false;
        return;
    }

    // Connection attempt timed out — retry after backoff
    if (_connecting) {
        if (now - _connectStartMs >= Config::WIFI_CONNECT_TIMEOUT_MS) {
            LOG_WARN(TAG, "Connection timeout. Retrying...");
            WiFi.disconnect(true);
            _connecting = false;
            _lastAttemptMs = now;
        }
        return;
    }

    // Wait for backoff window before next attempt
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
    LOG_INFO(TAG, String("Connecting to SSID: ") + _ssid);
    WiFi.begin(_ssid, _password);
    _connecting      = true;
    _connectStartMs  = millis();
}
