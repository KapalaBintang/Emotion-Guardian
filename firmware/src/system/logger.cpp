#include "logger.h"

Logger& Logger::instance() {
    static Logger inst;
    return inst;
}

void Logger::log(const char* level, const char* module, const char* message) {
    uint32_t uptime = millis();
    uint32_t secs   = uptime / 1000;
    uint32_t ms     = uptime % 1000;
    Serial.printf("[%6lu.%03lu] [%s] [%s] %s\n", secs, ms, level, module, message);
}

void Logger::info(const char* module, const char* message) {
    log("INFO ", module, message);
}

void Logger::warn(const char* module, const char* message) {
    log("WARN ", module, message);
}

void Logger::error(const char* module, const char* message) {
    log("ERROR", module, message);
}

void Logger::info(const char* module, const String& message) {
    info(module, message.c_str());
}

void Logger::warn(const char* module, const String& message) {
    warn(module, message.c_str());
}

void Logger::error(const char* module, const String& message) {
    error(module, message.c_str());
}
