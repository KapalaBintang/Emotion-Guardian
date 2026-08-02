#pragma once
#include <Arduino.h>

// ============================================================
//  HeartbeatService — publishes device health every N seconds
// ============================================================

// Forward declaration — publisher callback
using PublishFn = std::function<void(const char* topic, const String& payload)>;

class HeartbeatService {
public:
    HeartbeatService(const char* deviceId, uint32_t intervalMs);

    void setPublishCallback(PublishFn fn);

    // Call every loop() — publishes if interval has elapsed.
    void loop(bool wifiOk, bool mqttOk);

private:
    const char* _deviceId;
    uint32_t    _intervalMs;
    uint32_t    _lastPublishMs = 0;
    PublishFn   _publish;
};
