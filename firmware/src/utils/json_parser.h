#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

// ============================================================
//  JsonParser — utility wrappers around ArduinoJSON v7
// ============================================================

class JsonParser {
public:
    // Parse a raw C-string payload into a JsonDocument.
    // Returns true on success, false on error.
    static bool parse(const char* payload, JsonDocument& doc);

    // Build a heartbeat payload document.
    static void buildHeartbeat(
        JsonDocument& doc,
        const char*   deviceId,
        bool          wifiOk,
        bool          mqttOk,
        uint32_t      uptimeMs,
        uint32_t      freeHeap
    );

    // Build an error event document.
    static void buildError(
        JsonDocument& doc,
        const char*   deviceId,
        const char*   code,
        const char*   message
    );

    // Build a command ACK document.
    static void buildAck(
        JsonDocument& doc,
        const char*   deviceId,
        const char*   commandType,
        bool          success
    );

    // Serialize a JsonDocument into a String for MQTT publish.
    static String serialize(const JsonDocument& doc);
};
