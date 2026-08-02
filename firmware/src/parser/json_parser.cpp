#include "json_parser.h"

bool JsonParser::parse(const char* payload, JsonDocument& doc) {
    DeserializationError err = deserializeJson(doc, payload);
    if (err) {
        Serial.println("[ERROR] [JSON] Parse failed: " + String(err.c_str()));
        return false;
    }
    return true;
}
