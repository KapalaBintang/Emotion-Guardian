from enum import Enum


class MQTTTopic(str, Enum):
    """
    Central registry for all MQTT topics.
    Prevents hardcoding topic strings across the codebase.
    """

    # Device -> Backend (Events/Subscribing)
    DEVICE_STATUS = "emotion_guardian/device/status"
    DEVICE_EVENTS = "emotion_guardian/device/events"
    DEVICE_LOGS = "emotion_guardian/device/log"
    DEVICE_HEARTBEAT = "emotion_guardian/device/heartbeat"

    # Backend -> Device (Commands/Publishing)
    CMD_ACTION = "emotion_guardian/device/action"
    CMD_CONFIG = "emotion_guardian/device/config"
    CMD_UPDATE = "emotion_guardian/device/update"

    # Deprecated topics (kept for backward compatibility)
    CMD_LED = "guardian/led"
    CMD_SERVO = "guardian/servo"
    CMD_OLED = "guardian/oled"
    CMD_AUDIO = "guardian/audio"
    CMD_SYSTEM = "guardian/system"


