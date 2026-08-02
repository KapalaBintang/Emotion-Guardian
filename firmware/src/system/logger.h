#pragma once
#include <Arduino.h>

// ============================================================
//  Logger — structured serial output singleton
//  All modules use Logger::info/warn/error — never Serial.println.
// ============================================================

class Logger {
public:
    static Logger& instance();

    void info(const char* module, const char* message);
    void warn(const char* module, const char* message);
    void error(const char* module, const char* message);

    // Convenience overloads accepting Arduino String
    void info(const char* module, const String& message);
    void warn(const char* module, const String& message);
    void error(const char* module, const String& message);

private:
    Logger() = default;

    void log(const char* level, const char* module, const char* message);
};

// Global shorthand macro so call-sites stay concise
#define LOG_INFO(mod, msg)  Logger::instance().info(mod, msg)
#define LOG_WARN(mod, msg)  Logger::instance().warn(mod, msg)
#define LOG_ERROR(mod, msg) Logger::instance().error(mod, msg)
