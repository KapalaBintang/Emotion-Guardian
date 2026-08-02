#pragma once
#include <Arduino.h>
#include <PubSubClient.h>

class WiFiClient;

// ============================================================
//  MQTTClient — wrapper around PubSubClient handling auto-reconnect,
//  LWT (Last Will and Testament), and topic subscriptions.
// ============================================================

// Callback type for incoming messages from PubSubClient
using MessageCallback = std::function<void(char* topic, uint8_t* payload, unsigned int length)>;

class MQTTClient {
public:
    // Requires an underlying network client (e.g. WiFiClient)
    explicit MQTTClient(WiFiClient& netClient);
    ~MQTTClient();

    // Call once to configure broker details
    void begin(const char* host, uint16_t port, const char* user, const char* pass, const char* clientId);

    // Call every loop() — handles non-blocking reconnect and processes incoming messages
    void loop(bool wifiConnected);

    bool isConnected() const;

    // Publish a payload to a topic
    bool publish(const char* topic, const char* payload, bool retain = false);

    void setCallback(MessageCallback callback);

private:
    PubSubClient* _client;
    
    const char* _host;
    uint16_t    _port;
    const char* _user;
    const char* _pass;
    const char* _clientId;

    uint32_t _lastAttemptMs = 0;
    bool     _wasConnected  = false;

    void connect();
    void onConnect();
};
