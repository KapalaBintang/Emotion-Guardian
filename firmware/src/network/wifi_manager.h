#pragma once
#include <Arduino.h>

// ============================================================
//  WiFiManager — non-blocking WiFi connection + auto-reconnect
// ============================================================

class WiFiManager {
public:
    WiFiManager() = default;

    // Call once during setup(); registers WiFi event handlers.
    void begin(const char* ssid, const char* password);

    // Call every loop() iteration; handles reconnect without blocking.
    void loop();

    bool isConnected() const;

    const char* ipAddress() const;

private:
    const char* _ssid     = nullptr;
    const char* _password = nullptr;

    bool     _connecting         = false;
    uint32_t _lastAttemptMs      = 0;
    uint32_t _connectStartMs     = 0;

    void startConnection();
};
