# LINH MỤC ĐOÀN v1.6 — migration checkpoint
- Source: existing deployed Site, original commit d2c5e6a. Original Site is not changed by migration.
- Snapshot: 689 profiles, 207 pastoral facilities, 119 verified deceased; all 646 source portraits copied byte-for-byte from the live independent archive; SHA-256 manifest included (43 profiles have no source photo). Live data and extra JSON match the deployed source byte for byte.
- No credentials in this package. Keep repository PRIVATE.
- Original Cloudflare worker and SMART SYNC are preserved unchanged. Node adapter supports local encrypted-transport/reverse-proxy hosting with password and persistent file storage; do not expose without HTTPS and set APP_ORIGIN to the public HTTPS origin. Runtime writes go to DATA_DIR; use a persistent volume or a durable external storage adapter before deployment.
- Live sync status captured; internal scan list and full R2 journal were not exposed by the status endpoint. Restart the partial directory scan from page 1; retain reported last status, cursor and visible review/journal.
- Personal favorites and edits are browser-origin local storage; use Data & Settings > Sao lưu cá nhân from the old app and Nhập bản sao lưu in the replacement.
- Local commands: Python 3 and Node 22+; no npm dependencies. `npm test`; `APP_PASSWORD='<strong secret>' npm start` (default 127.0.0.1:3000). Username defaults to cha.
- Do not use free ephemeral hosting as a durable sync DB without an additional persistence setup. Deployment/cutover must be verified separately.
