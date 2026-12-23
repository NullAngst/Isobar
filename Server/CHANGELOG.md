# Server changelog

Format: [Better Changelogs](https://github.com/NullAngst/Better_Changelogs)

## 2026.12.23 - v2.1.0 - Version from the release tag

* Changed the relay image to take its version from the release tag. A relay built from source says "dev", in its log and in /v1/status.
* This file moved from changes.md to CHANGELOG.md, in the Better Changelogs format.
* Nothing else in the relay changed, so there's no need to update a server for this one.

Why: The image build refused the 2.1.0 tag because the relay's own version line still said 2.0.0.

## 2026.12.17 - v2.0.0 - Speed, memory and hardening

* A forecast for a new place no longer holds the app past its 5 second wait. The relay waits up to 4 seconds on the local Open-Meteo, then answers with the cached copy if it has one, or a 503 so the app moves straight on, while the fetch finishes in the background for the next request.
* Requests for the same forecast, air quality or overlay share one fetch. Before, every request that arrived while a place was being fetched started its own three-model fetch.
* The forecast cache is capped at 128 MB of answers, and place search at 32 MB, on top of the 5000 entry limit. 5000 forecasts at around 60 KB each could take most of a small VPS's memory.
* Alert polls parse the national feed, build the search tree and write alerts.json off the event loop, so a busy alert day doesn't stall every request for a moment each minute.
* NWWS-OI products arriving within a second go into the snapshot together. An outbreak sends dozens a minute, and rebuilding the national snapshot for each one kept the relay busy doing little else.
* Radar tiles get their own rate-limit bucket, ten times the size of the per-key limit, so a radar loop (a couple of hundred tiles) can't use up the budget forecasts and alerts need.
* An alerts request waits at most 3 seconds on the NWS /points lookup it uses until the zone shapes have downloaded. Past that it answers with the alerts whose polygons hold the point.
* Downloaded zone files are written off the event loop.
* compose.yml: a new `RELAY_BIND` setting picks which address the relay port listens on. The default stays 0.0.0.0, for a proxy on another machine. Set 127.0.0.1 when the proxy runs on the same box, and nothing else can reach the relay at all.
* compose.yml: the radar and geocoding containers drop every Linux capability and can't gain new privileges. The Open-Meteo containers can't gain new privileges.
* mrms.sh refuses a bucket listing entry that isn't shaped like an MRMS file, since the key and frame id end up in a URL and a folder name.
* geocoding/install.sh: the missing-library check no longer pipes into `grep -q` under pipefail (shellcheck SC2337).
* The relay version moves to 2.0.0 to match the app.

Why: A full review of the server for bugs, security faults and wasted work, released together with the app as 2.0.

## 2026.12.17 - v1.11.0 - Version bump

* No relay changes. The relay version moves to 1.11.0 to match the app, since the server image workflow checks the tag against both.
* Hosting guide: the "key not answering" entry says the app now rechecks on its own every 30 minutes, and no longer mistakes a slow server for a wrong key.

Why: The app's 1.11.0 release stops a slow server from being marked "key not answering" for good.

## 2026.12.09 - v1.10.0 - Version bump

* No server changes. The relay version moves to 1.10.0 to match the app, since the server image workflow checks the tag against both.

Why: The app's 1.10.0 release fixes a crash on start on rolling Linux distros.

## 2026.12.05 - v1.9.0 - Version bump

* No server changes. The relay version moves to 1.9.0 to match the app, since the server image workflow checks the tag against both.

Why: The app's 1.9.0 release fixes the Outlooks tabs.

## 2026.11.23 - Geocoder first start

* Geocoding image: the first start now logs each step (unpacking, the database size, the record check and how long it took, then serving) instead of going quiet after the checksum line.
* Geocoding image: unpacking overwrites a half-finished database from an interrupted first start. Before, zstd refused to overwrite it and the container exited on every restart.
* Hosting guide: a troubleshooting entry for the geocoder's long first start.

Why: The first start looked stuck after "database-v1.bin.zst: OK" while the full record check ran with no output.

## 2026.11.23 - V1.8.0 - Geocoder crash fix

* Geocoding image: tzdata is now installed. The geocoder looks up the GMT time zone when it starts and crashes without the zone files, which bare Ubuntu doesn't have. That was the exit 132 (x86) and 133 (ARM) in the build's smoke test. The earlier .deb-based image had the same bug; it just never got started during a build.
* Geocoding image: the build now starts the geocoder once and fails if it crashes. With no database yet it exits with 1, which counts as a pass.
* Workflow: the separate geocoder smoke test is gone, since the Dockerfile check covers it and handles the no-database exit correctly.

Why: The v1.8.0 image build failed the geocoder smoke test on both CPUs. Reproduced with Open-Meteo's own x86 binary by hiding /usr/share/zoneinfo.

## 2026.11.23 - ARM support

* Every image the stack runs now comes in x86 and ARM (linux/amd64 and linux/arm64), under the same `latest` tag. Docker picks the right one on pull.
* The image workflow builds each image twice, on a normal runner and on GitHub's ARM runner, then joins the two into one multi-arch tag with `docker buildx imagetools create`. No emulation.
* Geocoding image: the geocoder is now compiled from source in Swift's official image with the same build command Open-Meteo's release uses, then copied onto plain Ubuntu 22.04. Open-Meteo only ships the geocoder as an x86 .deb, so there was nothing to unpack on ARM. The final image checks the program's libraries again on the system that runs it.
* Relay and radar images needed no changes: every compiled Python package the relay uses has ARM wheels except pygrib, which already compiles on both, and GDAL's image is multi-arch.
* Version 1.8.0, since the image workflow checks the tag against the version.
* Hosting guide: the CPU requirement now covers ARM. AVX2 only applies on x86.

Why: The stack wouldn't pull on an ARM server ("no matching manifest for linux/arm64/v8"). Open-Meteo's own image already ships for ARM, so the three Isobar images were the only thing missing.

## 2026.11.23 - V1.7.0 - Build fixes

* Geocoding image: the geocoder's .deb is now unpacked into a scratch folder and only its two programs are copied out. Unpacking it over / replaced Ubuntu's /lib link with the package's own lib folder (it ships a systemd unit there), which removed every system library and broke the build.
* Relay image: the build now installs a compiler and the eccodes library before installing the Python packages, and removes the compiler afterwards. The untagged base moved to Python 3.15, and pygrib (which pyIEM needs) had no prebuilt wheel for it yet, so it has to compile.

Why: Both images failed their first build in GitHub Actions.

## 2026.11.20 - First release

* The relay: one Python service (aiohttp) in front of everything, with keys from keys.txt reloaded every 10 seconds, silence for anything that isn't an Isobar app with a working key, a per-key rate limit, and a per-address wrong-key limit.
* Alerts: the national NWS snapshot polled once a minute with conditional requests, filtered per point by the relay using NWS zone shapes, with IEM's current warnings as the backup after 5 minutes of NWS failures, expired alerts dropped even from a stale copy, and the snapshot saved to disk across restarts.
* Alert shapes for the map, with zone-only alerts drawn as the union of their zones.
* NWWS-OI ingest with nwws-oi-receiver and pyIEM, off until credentials are set.
* Forecasts from a self-hosted Open-Meteo: HRRR, NBM and GFS synced by one worker each, stitched by the relay, never the public API. GFS syncs both its 0.11 and 0.25 degree grids, and GEFS rain chances sync for where NBM doesn't reach.
* Air quality from CAMS global, synced into the same Open-Meteo.
* Place search from Open-Meteo's geocoder in its own container.
* Station observations from the NWS with IEM as the backup.
* MRMS fallback radar: GDAL renders reflectivity in IEM's own colors to XYZ tiles, zoom 3 to 8, every 2 minutes, keeping 12 frames.
* /v1/status with every dataset's age, source, last error and the forecast models' reach.
* Images built by GitHub Actions on workflow_dispatch against a release tag, pushed to GHCR as latest and the version.

Why: Upstream weather endpoints keep going down, and the app could only say "Can't connect". A server someone runs for their friends turns an outage into slightly old data, and its own Open-Meteo means it doesn't lean on the public API to do it.
