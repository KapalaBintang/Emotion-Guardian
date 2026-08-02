#pragma once
#include <Arduino.h>

class WiFiManager {
public:
    WiFiManager() = default;

    void begin(const char* ssid, const char* password);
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
