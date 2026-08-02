#pragma once
#include <Arduino.h>
#include <PubSubClient.h>

class WiFiClient;

using MQTTMessageCallback = std::function<void(char* topic, uint8_t* payload, unsigned int length)>;

class MQTTManager {
public:
    explicit MQTTManager(WiFiClient& netClient);
    ~MQTTManager();

    void begin(const char* host, uint16_t port, const char* user, const char* pass, const char* clientId);
    void loop(bool wifiConnected);

    bool isConnected() const;
    bool publish(const char* topic, const char* payload, bool retain = false);
    void setCallback(MQTTMessageCallback callback);

private:
    PubSubClient* _client;
    const char*   _host;
    uint16_t      _port;
    const char*   _user;
    const char*   _pass;
    const char*   _clientId;

    uint32_t _lastAttemptMs = 0;
    bool     _wasConnected  = false;

    void connect();
    void onConnect();
};
