# Decision log (one line per change of mind)
- Local-only transport (serial/UDP). MQTT/cloud deferred.
- Single message format for all tags; hardware differences live in adapters (`server/ingest`).
- KNN fingerprinting = primary, trilateration = comparison/fallback, Wi-Fi/RF-energy = cross-check only.
- EKF deferred; exponential smoothing in `positioning/fusion.py` for now.
- Floors: `floor` field everywhere, always 0 for now.
- Future ideas (not built): BT 6.0 channel sounding, Wi-Fi RTT, AoA, multi-floor, image maps, MQTT, EKF.
- Database: SQLite, accessed only through server/storage/db.py. schema.sql is the readable copy; migrations/ + migrate.py are ready for future changes; CSV export/import for sharing surveys.
- Firmware/phone folders hold sample skeletons (not compiled here). All three tags produce the same JSON message; the phone demo sender (mobile/udp_sender_demo.py) is the tested reference.
- Kalman filter (server/positioning/ekf.py) is used in the Table 6.2 experiment only; the live pipeline still uses the simple PositionSmoother.
