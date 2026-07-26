# Frontend Architecture

> **Note**: The frontend is currently **not implemented**. This document outlines the planned architecture for Future Sprints (Week 3+).

## Purpose

The frontend will act as a Dashboard for the user to:
1. View real-time logs of their emotional state and anger levels.
2. Review past conversations and transcripts.
3. Monitor their "Calm Score" and other gamified habit-tracking metrics.
4. Configure hardware settings (e.g., LED brightness, volume, punishment strictness).

## Proposed Tech Stack

- **Framework**: Next.js (React) or Vue/Nuxt.
- **Styling**: TailwindCSS.
- **State Management**: React Query (or Vue Query) for async data fetching, local Zustand/Pinia for UI state.
- **Charts**: Chart.js or Recharts to visualize anger level fluctuations over time.

## Proposed Routing

- `/`: Dashboard Home. Shows current active conversation, today's average anger level, and quick stats.
- `/history`: Conversation log. Allows filtering by date and anger severity.
- `/settings`: User settings. Preferences for the AI tone, hardware controls, and API configurations.

## API Integration

The frontend will communicate strictly with the FastAPI backend via REST.
- `GET /api/v1/users/{username}/dashboard`
- `GET /api/v1/users/{username}/conversations`

It will NOT connect directly to the database or the AI models.
