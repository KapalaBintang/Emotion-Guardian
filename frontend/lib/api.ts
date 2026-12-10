const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const DEFAULT_USER_ID =
  process.env.NEXT_PUBLIC_DEFAULT_USER_ID ||
  "00000000-0000-0000-0000-000000000001";

export interface DashboardStats {
  total_interactions: number;
  calm_score: number;
  average_anger_level: number;
  level_counts: Record<string, number>;
  recent_trend: Array<{
    time: string;
    level: number;
    emotion: string;
  }>;
}

export interface InteractionHistoryItem {
  id: string;
  user_transcript: string;
  ai_response: string;
  emotion: string;
  anger_level: number;
  timestamp: string;
}

export interface DeviceStatus {
  mqtt_connected: boolean;
  broker_host: string;
  action_topic: string;
  last_device_level: number;
}

export interface HealthStatus {
  status: string;
  mock_mode: boolean;
  llm_provider: string;
  audio_input_mode: string;
}

export interface InteractionResponseData {
  speech_detected: boolean;
  transcript: string;
  emotion: string;
  anger_level: number;
  ai_response: string;
  decision: {
    warning_level: number;
    punishment_type: string;
    reward_type: string;
    system_action: string;
    system_message: string | null;
    reasoning: string;
  };
  processing_time: number;
}

export async function fetchStats(): Promise<DashboardStats | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/dashboard/stats`, {
      cache: "no-store",
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function fetchHistory(
  limit: number = 30
): Promise<InteractionHistoryItem[]> {
  try {
    const res = await fetch(
      `${API_BASE_URL}/api/v1/dashboard/history?limit=${limit}`,
      { cache: "no-store" }
    );
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}

export async function fetchHealth(): Promise<HealthStatus | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/health`, {
      cache: "no-store",
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function fetchDeviceStatus(): Promise<DeviceStatus | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/dashboard/device`, {
      cache: "no-store",
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function triggerInteract(
  duration: number = 5,
  userId: string = DEFAULT_USER_ID
): Promise<{ status: string; data?: InteractionResponseData; detail?: string }> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/interact`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ duration, user_id: userId }),
    });
    return await res.json();
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : "Network error";
    return {
      status: "error",
      detail: `Cannot connect to AI Backend: ${message}`,
    };
  }
}
