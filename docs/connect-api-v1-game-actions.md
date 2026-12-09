# Devers Connect API v1 — game actions

All endpoints below require the paired-device bearer token.

- `GET /api/v1/games` returns the library snapshot, including favorite and running state.
- `POST /api/v1/games/{id}/launch` requests a game launch.
- `POST /api/v1/games/{id}/stop` stops the currently tracked game through the Launcher's existing process lifecycle. The Launcher publishes a close event when the session ends.
- `POST /api/v1/games/{id}/favorite` accepts a JSON body with a boolean `favorite` field and persists the shared desktop favorites list.
- `GET /api/v1/events` returns recent lifecycle events.
- `GET /api/v1/operations` returns active extraction operations.
- `POST /api/v1/operations/{id}/cancel` cancels an active extraction.

The Android app refreshes the library snapshot while connected on the same LAN. Favorites are stored by the Launcher, so changes from the phone also appear in the desktop favorites page.
