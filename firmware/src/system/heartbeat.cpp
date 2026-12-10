#include "heartbeat.h"
#include "logger.h"
#include "../config/config.h"
#include <ArduinoJson.h>

static const char* TAG = "Heartbeat";

HeartbeatService::HeartbeatService(const char* deviceId, uint32_t intervalMs)
    : _deviceId(deviceId), _intervalMs(intervalMs) {}

void HeartbeatService::setPublishCallback(PublishFn fn) {
    _publish = fn;
}

void HeartbeatService::loop(bool wifiOk, bool mqttOk) {
    if (!_publish) return;

    uint32_t now = millis();
    if (now - _lastPublishMs < _intervalMs) return;
    _lastPublishMs = now;

    JsonDocument doc;
    doc["device_id"] = _deviceId;
    doc["status"]    = (wifiOk && mqttOk) ? "online" : "degraded";
    doc["wifi"]      = wifiOk;
    doc["mqtt"]      = mqttOk;
    doc["uptime_ms"] = now;
    doc["free_heap"] = ESP.getFreeHeap();

    String payload;
    serializeJson(doc, payload);
    _publish(Config::TOPIC_HEARTBEAT, payload);
    LOG_INFO(TAG, "Published heartbeat");
}
