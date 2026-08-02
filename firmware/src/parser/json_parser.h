#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

class JsonParser {
public:
    static bool parse(const char* payload, JsonDocument& doc);
};
