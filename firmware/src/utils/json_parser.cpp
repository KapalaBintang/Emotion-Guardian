#include "json_parser.h"
#include "../system/logger.h"

static const char* TAG = "JSON";

bool JsonParser::parse(const char* payload, JsonDocument& doc) {
    DeserializationError err = deserializeJson(doc, payload);
    if (err) {
        LOG_ERROR(TAG, String("Parse error: ") + err.c_str());
        return false;
    }
    return true;
}

void JsonParser::buildHeartbeat(
    JsonDocument& doc,
    const char*   deviceId,
    bool          wifiOk,
    bool          mqttOk,
    uint32_t      uptimeMs,
    uint32_t      freeHeap
) {
    doc.clear();
    doc["device_id"] = deviceId;
    doc["status"]    = "online";
    doc["wifi"]      = wifiOk;
    doc["mqtt"]      = mqttOk;
    doc["uptime_ms"] = uptimeMs;
    doc["free_heap"] = freeHeap;
}

void JsonParser::buildError(
    JsonDocument& doc,
    const char*   deviceId,
    const char*   code,
    const char*   message
) {
    doc.clear();
    doc["device_id"] = deviceId;
    doc["type"]      = "error";
    doc["code"]      = code;
    doc["message"]   = message;
}

void JsonParser::buildAck(
    JsonDocument& doc,
    const char*   deviceId,
    const char*   commandType,
    bool          success
) {
    doc.clear();
    doc["device_id"] = deviceId;
    doc["type"]      = "ack";
    doc["command"]   = commandType;
    doc["success"]   = success;
}

String JsonParser::serialize(const JsonDocument& doc) {
    String out;
    serializeJson(doc, out);
    return out;
}
