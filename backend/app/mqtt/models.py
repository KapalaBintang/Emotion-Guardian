from typing import Literal

from pydantic import BaseModel, Field


# ── Commands (Backend -> Device) ──────────────────────────────────────────────

class LEDCommand(BaseModel):
    """Command to control the RGB LED ring or individual LEDs."""
    color: str = Field(..., description="Hex color code or predefined name (e.g., 'red', '#FF0000')")
    pattern: Literal["solid", "blink", "pulse", "spin"] = "solid"
    brightness: int = Field(255, ge=0, le=255)
    duration_ms: int | None = Field(None, description="Duration in ms to show the pattern, None for infinite")


class ServoCommand(BaseModel):
    """Command to control the servo mechanism."""
    action: Literal["warning_shake", "calm_nod", "center", "look_left", "look_right"] = Field(...)
    speed: int = Field(50, ge=1, le=100)


class OLEDCommand(BaseModel):
    """Command to control the OLED display."""
    text: str = Field(..., max_length=128)
    icon: str | None = Field(None, description="Optional icon name to display next to text")


class SpeakerCommand(BaseModel):
    """Command to play audio from the device speaker."""
    action: Literal["play_url", "play_local", "stop", "volume"] = Field(...)
    payload: str = Field(..., description="URL, local filename, or volume level")


class SystemCommand(BaseModel):
    """Command to trigger system-level actions on the device."""
    action: Literal["reboot", "update_firmware", "deep_sleep", "ping"] = Field(...)


# ── Events (Device -> Backend) ────────────────────────────────────────────────

class DeviceStatusEvent(BaseModel):
    """Status update emitted by the device."""
    device_id: str | None = "guardian-001"
    status: Literal["online", "offline", "error", "processing"] = Field(...)
    uptime_s: int = 0
    wifi_rssi: int = 0
    free_heap: int = 0


class HeartbeatEvent(BaseModel):
    """Periodic heartbeat emitted by the device."""
    device_id: str
    status: str
    wifi: bool
    mqtt: bool
    uptime_ms: int
    free_heap: int


class HardwareErrorEvent(BaseModel):
    """Emitted when a hardware component fails."""
    component: str = Field(..., description="Component name (e.g., 'servo', 'oled')")
    error_code: int
    message: str


class ActionCompletedEvent(BaseModel):
    """Emitted when a long-running physical action finishes."""
    action_id: str
    component: str
    status: Literal["success", "failed"]


# ── Unified Device Command ────────────────────────────────────────────────────

class HardwareBlock(BaseModel):
    """Specific hardware commands encapsulated inside the unified action command."""
    led: str = Field(..., description="LED color/state (red, green, blue, yellow, off, blink_red, rapid_flash_red)")
    servo: Literal["center", "shake", "nod", "none", "warning", "danger", "calm"] = "center"
    speaker: int = Field(0, description="Track number to play on DFPlayer (1-5), 0 for none")
    oled: bool = True


class DeviceActionCommand(BaseModel):
    """The unified command payload sent to the ESP32 ActionEngine."""
    emotion: str = Field(..., description="Detected emotion label (anger, neutral, happy, sad, etc.)")
    anger_level: int = Field(..., ge=0, le=5, description="Anger level (0-5)")
    message: str = Field(..., description="The calming TTS/OLED message text")
    hardware: HardwareBlock = Field(..., description="Hardware-level overrides/actions")

