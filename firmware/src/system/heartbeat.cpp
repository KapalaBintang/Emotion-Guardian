#include "heartbeat.h"
#include "logger.h"
#include "../utils/json_parser.h"
#include "../config/config.h"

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
    JsonParser::buildHeartbeat(
        doc,
        _deviceId,
        wifiOk,
        mqttOk,
        now,
        ESP.getFreeHeap()
    );

    String payload = JsonParser::serialize(doc);
    _publish(Config::TOPIC_HEARTBEAT, payload);
    LOG_INFO(TAG, "Published heartbeat");
}
