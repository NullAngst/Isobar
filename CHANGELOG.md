# Changelog

Format: [Better Changelogs](https://github.com/NullAngst/Better_Changelogs)

## 2026.12.23 - v2.1.0 - Timeline hold, Use my location, one warning bar on Now

* Fixed the hourly timeline closing its popup while you hold it. Android's long-press text selection grabbed a word in the popup and took the touch away. The popup now stays until you let go, and once you've held for a quarter second you can slide to read other hours. A quick swipe still scrolls.
* Changed "Use my location" to stick. It used to jump to where you were once and never look again unless you also found "Follow my location" in Settings. It now turns that setting on, so your place is checked each time Isobar opens, and the search list says "Following". Picking any other place turns it off. If you picked "Use my location" before this update, pick it once more.
* Added a message when Isobar can't check your location, naming the reason and the place still on screen. Before, it failed silently.
* Fixed the location permission question coming straight back after every "Don't allow" while following was on. It asks once.
* Fixed Now showing the same warning twice, as a strip and as a banner. Now keeps the banner, since that has the end time and impact tags. Every other view keeps the strip.
* Fixed a high below the current temperature, like "High 33" next to 36 now and 37 at 3 PM. An Isobar Server takes hours from HRRR and highs from NBM. The high and low now always cover the hours shown, on Now, the 10-day list and the widgets.
* Fixed "Forecast unavailable" when an Isobar Server started an answer and then stalled or dropped the line. Isobar moves on to the next server, or goes direct.
* Fixed a weather service answering with an error page or a garbled body hiding the last good copy.
* Fixed the high, low and rain chance showing yesterday's values after midnight when a forecast is kept through an outage, in the app and the widgets.
* Fixed Enter in the search box picking from the old list when you type fast. "duluth" and Enter could pick "Use my location". It now waits for the matches to what you typed.
* Fixed the search list popping open after you'd left the box.
* Fixed the last place's warning strip and badge staying up while a new place loads.
* Fixed an outlook day that fails to load leaving another day's risk areas on the map under its tab.
* Fixed Settings, Servers: typing an address and tapping the key field threw away what you typed next, and Test needed two clicks after an edit.
* Fixed the Android back button leaving Radar instead of closing the layers panel, and doing nothing visible when a panel was left open on another view.
* Fixed Space and the arrow keys driving the radar while Settings or the shortcut list is open over it. Space on a button you reached with Tab now presses it.
* Fixed the radar loop starting up unseen when you left Radar while its frames were loading.
* Fixed the notice that the NWS can't be reached coming through in quiet hours. It waits until they end.
* Fixed the day name cut off at the right edge of the timeline, and the popup running off the left edge on narrow phones.
* Fixed a bar of unloaded map at the bottom of Radar and Outlooks after a warning ends.
* Changed the changelogs to CHANGELOG.md in the Better Changelogs format, with every old entry kept.
* Changed release builds to take their version from the release tag, so nothing in the code needs a bump first. A copy run from source says "dev". Test builds from main carry the newest release's number plus "-dev".

Why: The popup closed before it could be read, a phone stayed on the old town after "Use my location", and Now showed a winter storm warning twice. A review of the app for those turned up the rest.

## 2026.12.17 - v2.0.0 - Security, speed and reliability

* An Isobar Server address can only be plain `http://` when it's on your own network: private, loopback, link-local or Tailscale (100.64.0.0/10) addresses, a name with no dots, or a name ending in .local, .lan, .home.arpa, .internal or .ts.net. A saved `http://` address on the public internet is dropped when Settings loads, and the Test button says why. Change it to `https://`.
* The server stack moves to 2.0 with the app. See Server/CHANGELOG.md.
* The map's watch and warning boxes and the model grid check their corners. A huge or non-finite longitude used to send the antimeridian split into a loop that never ended, tying up a server thread for good. Every number the local API takes must now be finite, and the box must be the right way round.
* Opening a link no longer falls back to opening anything the local server refused. In the Android WebView that fallback could run a `javascript:` link from weather data inside Isobar's own page. Only http and https links leave the app now.
* The release workflow passes the tag name to its scripts through the environment instead of pasting it into them.
* Notification memory (`notify-seen.json`) moves from the cache folder to the settings folder. Android clears an app's cache when storage runs low, and "Clear cache" does too, and either one meant a repeat ping for every alert still active. A copy in the old place is moved over once.
* Widgets keep the last good forecast for up to 6 hours, so a failed refresh no longer turns them into "--" and "Forecast unavailable". The update time on the widget shows how old it is.
* The widget's hours row starts from the clock instead of the forecast's own time, so a kept or cached forecast never starts the row in the past. Alerts that already ended are left off the widget.
* Settings are read from disk once and reused until the file changes. Every server lookup used to re-read and re-check the whole file, several times per refresh.
* The UI's own files carry an ETag, so starting the app checks them with bodiless 304s instead of re-sending every script.
* Radar playback stops when the window or app goes to the background. On Android the page's timers pause with the app too, since WebView keeps JavaScript running otherwise.
* The version moves to 2.0.0, along with the server relay, since the server image workflow checks both.

Why: A full review of the app and server for bugs, security faults and wasted work, released together as 2.0.

## 2026.12.17 - v1.11.0 - Server reliability fix

* Fixed: a server that was only slow got marked "key not answering" and skipped until its key was edited, which outlived app restarts and only cleared by clearing the app's cache. A forecast for a new place, or alerts before the server has its zone shapes, can take a server 10 to 25 seconds while it fetches upstream. The app waits 5 seconds, then asked /v1/ping, which answers at once, and blamed the key. Now it also asks a keyed /v1/status, which the server answers from memory without waiting on upstream. If that answers, the key works and the server was slow, which counts as an ordinary failure.
* A key marked not answering is tried again after 30 minutes instead of never, and the mark clears the moment the server answers. A bad key still costs one wait, now once per 30 minutes instead of once per edit. The saved marks from 1.10.0 and older load as marked at start, so they get the same 30 minute recheck.
* The refresh button clears server cooldowns, so a server that came back is asked on that tap instead of after up to 5 minutes. A 429's wait still stands, since the server asked for it. The 10 minute refresh and resuming the app don't clear anything.
* "No server answered" now says why for each source, for example "/v1/forecast: no server answered (VPS: key not answering; direct: api.open-meteo.com/v1 is backing off for 300s)", instead of only that nothing answered.
* Server request timeouts in servers.py are read when each request is made, not when the module loads.
* The version moves to 1.11.0, along with the server relay, since the server image workflow checks both.

Why: The Android app sat on "Forecast unavailable" with "no server answered" for both forecast and alerts, refresh did nothing, and only force stopping the app and clearing its cache brought the server back.

## 2026.12.09 - v1.10.0 - Linux packaging fix

* The Linux builds (AppImage and `.tar.gz`) no longer carry the build runner's copies of libstdc++, libgcc_s, libgbm, libva, fontconfig, freetype, harfbuzz, libX11 and the rest of the AppImage project's excludelist. `HOST_LIBS` in `isobar.spec` drops them, so the user's own system provides them.
* Fixes a crash on start (SIGABRT after "GLOzone not found for unknown") on rolling distros such as openSUSE Tumbleweed. The old bundled libstdc++ was loaded first, so the system's Mesa driver failed to load (`GLIBCXX_3.4.32 not found`), EGL and Vulkan both failed, and Qt WebEngine aborted. `--software-gl` didn't help, since Mesa's software renderer needs the same libstdc++.
* The wall of Fontconfig "invalid attribute" and "invalid constant" warnings on start is gone, since the system's fontconfig now reads its own config.
* The version moves to 1.10.0, along with the server relay, since the server image workflow checks both.

Why: Isobar 1.9.0 crashed on start on a fresh Tumbleweed install with an AMD GPU.

## 2026.12.05 - v1.9.0 - Outlooks fix

* Outlook tabs now go by the date each outlook covers instead of SPC's day number, one tab per date, oldest first. Before, the tabs could read "Today, Today, Sun, Today, Sun" because SPC's numbered files don't all update at once: right after 06Z the new Day 1 and yesterday's Day 2 cover the same date, and the Day 4-8 files can lag a day or more.
* When two outlooks cover the same date, the most recently issued one gets the tab. An outlook whose period already ended is dropped.
* The outlook panel shows when SPC issued the outlook on screen, in red with "over a day old" when the file is past 30 hours.
* The Now view's risk chip and the 10-day list pick their outlook the same way, so a lagging file can't stand in for a newer one.
* A Day 4-8 file with no areas used to have no times at all, so its tab date was guessed from the clock. It now takes its dates from the other Day 4-8 files, which come out as one issuance.
* The version moves to 1.9.0, along with the server relay, since the server image workflow checks both.

Why: The Outlooks tabs showed "Today" three times and Sunday twice, each with a different map.

## 2026.11.24 - Documentation

* No app changes. The README now opens with screenshots of the Now, Forecast and Outlooks views (Android, dark theme, Atlanta, Georgia), stored under docs/screenshots/.

Why: The README described every view but showed none of them.

## 2026.11.23 - V1.8.0 - Server images for ARM

* No app changes. The version moves to 1.8.0 because the server image workflow checks the tag against both the app and relay versions.
* Release steps in the README now describe the server images building for x86 and ARM.

Why: The server stack wouldn't pull on an ARM box. See Server/CHANGELOG.md for the details.

## 2026.11.20 - V1.7.0 - Isobar Server support, Radar fix

* Settings, Servers: add one or more Isobar Servers (label, address, key, on or off), reorder them by dragging on the desktop or with the arrows on Android, and Test each one. Test tells apart "the server is down" from "the server is up but isn't answering this key", since a server never says "wrong key".
* Forecasts, place search, air quality, alerts, observations and the map's warning shapes walk the server list in order before going direct: 5 seconds per server, a fresh answer wins, a stale one is held while the next server is tried, three failures in a row put a server in a 5 minute cooldown, a 429 is waited out, and a key that isn't answering is skipped until it's edited. With no servers set, Isobar makes exactly the same requests as 1.6.0.
* "Go direct when every server fails", on by default. Off makes Isobar use servers only. If nothing fresh comes back, the freshest copy seen stays on screen with its age.
* Every panel that came from a server says so: "Updated 3 min ago, via VPS" or "direct", in red once it's past the source's stale threshold. Alerts get a banner when a server's alert feed is stale ("Alert feed unavailable since 9:10 PM. New warnings may be missing.") or coming from its IEM backup.
* Radar falls back to MRMS reflectivity from the first server that runs radar when IEM's radar fails (a frame with no tile after 6 seconds, two failed frames in a row, or a newest scan over 15 minutes old), shows "Radar: MRMS via <server>" while switched, and tries IEM again every 5 minutes. The MRMS tiles use IEM's own colors, so the palette and cutoff settings still work.
* Notifications recognize the same alert by its VTEC event when its id changes, so switching between the NWS feed, a server's backup feed or NWWS-OI doesn't ping twice.
* Fixed: every radar product drew nothing. IEM moved its tiles off mesonet1 to mesonet3 onto mesonet.agron.iastate.edu, and the old hosts answer with a redirect that carries no CORS header, which broke both the direct load and the proxy retry. Tiles now load from the one host.
* Every radar product (not only reflectivity) now retries a failed tile through Isobar's proxy, and the proxy follows redirects that stay on agron.iastate.edu, so the next host move slows radar down instead of breaking it.
* A radar frame where most tiles failed is marked failed instead of loaded: the timeline says so, "Radar tiles failed to load" shows next to it, and the console names the URL and why.
* The Isobar Server itself lives under Server/, with its own README, maintenance.md and CHANGELOG.md, and its images build with their own workflow.

Why: Upstream weather endpoints keep going down, and the app could only say "Can't connect". Servers turn an outage into slightly old data. The radar fix ships with this release because the MRMS fallback switches on failed frames, and Leaflet's load event couldn't tell a failed frame from a loaded one. Note that a server's forecast stitches NOAA's own models, so its numbers can differ a little from the direct Open-Meteo numbers; the source line says which you're looking at.

## 2026.11.15 - V1.6.0 - Android widgets, Network reliability

* Home screen widgets for the Android app: a small one (temperature, conditions, place, the most serious warning or watch) and a wide one that adds high and low, feels like, rain chance, last update time and the next five hours. Tapping opens the app; tapping the alert line opens Alerts.
* Widget settings, under Settings, Widgets on Android: the widget's place (same as the app, or any starred place), its theme (same as the app, matching the phone, or any app theme), a solid, see-through or no background, and whether to show alerts, details and the hours row.
* Widgets refresh after each background alert check (about every 15 minutes), whenever the app loads the forecast or a widget setting changes, and when Android asks (every 30 minutes at most). The last data is kept so Android can redraw them without starting Python.
* Weather icons for the widgets as Android vector drawables, matching the app's icon set.
* Weather data requests (JSON and text) open a fresh connection every time instead of reusing a kept-open one. Map tiles still reuse connections.
* Separate timeouts: 10 seconds to connect, 15 seconds of silence while waiting for data.
* A request that times out, loses its connection, or stops partway through the body is retried once on a fresh connection before it counts as a failure. Only a request that fails twice in a row starts a backoff.
* Fixed: a connection that stalled partway through a response raised a raw error that skipped the stale-copy fallback, so the UI showed an error even when a recent copy was available.
* Fixed: long checkbox labels in the settings drawer dropped below their checkbox since 1.5.0.

Why: After 1.5.0 the Android app showed "Forecast unavailable" with a ReadTimeout from Open-Meteo for a while, even though Open-Meteo answered the PC and the phone's browser instantly. The likely cause is kept-open connections that died while the phone slept or switched networks; 1.5.0 opened two Open-Meteo connections per refresh, leaving more of them to go stale. Fresh connections plus one retry make a single stall invisible. Widgets were asked for, for the phone.

## 2026.11.14 - V1.5.0 - Alerts overhaul, Radar performance, Android notifications, Release workflow

* The 1.4.1 changes that had been uploaded to the repo root (stacked-polygon popups on the radar, the radar product panel remembering whether it's open) are now in `isobar/` where the build picks them up. The stray root copies are gone.
* Backoff is now kept per service path (host plus first path segment), so a failing NWS forecast endpoint no longer blocks NWS alerts. Plain 500s from the NWS API no longer trigger backoff at all; 429 and 503 still do.
* Alerts are requested for any point inside the NWS coverage area even when the NWS /points lookup fails, instead of the Alerts view claiming there's no coverage.
* Alerts and the forecast carry the time they were last confirmed upstream. Alerts show a notice when they failed to load or are more than 5 minutes old, and the top bar says "Forecast from N min ago" in red when Open-Meteo stops answering.
* Alert requests ask for status=actual, so test messages never notify.
* Alerts carry the NWS impact tags (tornado radar indicated or observed, hail size, peak gust, damage threat) and flag Tornado Emergency, Flash Flood Emergency and PDS. They sort most dangerous first.
* Notifications: tiers (critical, high, normal), a sound and a notification that stays up for tornado and extreme wind warnings, emergencies and PDS warnings, quiet hours that only critical alerts get through, notifications for saved places with the bell on, a single "can't reach the NWS" notice after 15 minutes of failures, and an update that gets worse notifies again.
* What's already been notified is saved to disk (notify-seen.json in the cache folder), so a restart doesn't repeat every active warning.
* Only one copy of the desktop app runs per user. A second launch raises the first window.
* Without a tray, notifications go through notify-send when it's installed, instead of only flashing the task bar.
* New --hidden option and a "Start at login, hidden in the tray" setting, using each system's own autostart (Linux .desktop file, Windows Run key, macOS LaunchAgent).
* Window title and tray tooltip show the place, temperature and active warnings. The tray icon gets a yellow or red dot for watches and warnings.
* A warning strip under the top bar on every view, with an "expires in N min" countdown for alerts within 3 hours of expiring. Countdowns also show on banners and alert cards.
* Refreshes no longer jump the Now, Forecast, Alerts or Discussion views back to the top, and opened 10-day rows stay open.
* SPC risk on Now, the 10-day list and the outlook day tabs is matched by date, so the hour or two after midnight no longer shows yesterday's outlook as today.
* Watch and warning queries are split at the antimeridian.
* The JSON cache has a byte cap (48 MB of response bodies).
* CIG1 intensity areas are labeled "Intensity level 1", like CIG2 and CIG3.
* Radar refreshes keep frames already loaded and only add the newest scan. Frames load one or two at a time, the one on screen first, and zooming reloads the other frames in turn instead of all at once. Play waits briefly for a frame that's still loading.
* The wind and temperature maps ask Open-Meteo for at most 48 points per request, down from 99.
* Radar overlays (warnings, watches, advisories, discussions, reports, storm cells, tropical, outlook) show as chips above the timeline. A failed one turns red, the layers button gets a red dot, and it retries after 30 seconds.
* New overlays: NEXRAD storm cells from IEM (TVS, mesocyclone, hail, with 30 minute motion arrows), NHC hurricane cones and tracks, and optional TO/SV/FF labels on warning shapes.
* Future radar (HRRR) names its model run, so every frame shows its real valid time and starts on the frame closest to now.
* Satellite is now a loop from NOAA NESDIS's 24 hour GOES East archive (infrared, GeoColor, water vapor), falling back to IEM's latest image.
* Pointer readout on the radar: dBZ under the mouse and the distance and direction from your place.
* The radar's newest-frame time turns red when the scan is more than 15 minutes old.
* Now shows when rain or snow starts or stops in the next 3 hours (Open-Meteo 15 minute data) and how the temperature compares with the same hour yesterday.
* The forecast discussion marks paragraphs that are new or changed since the previous issuance, with a toggle.
* Android: background alert checks every 15 minutes with three notification channels, a notification permission prompt on Android 13 and later, tapping a notification opens Alerts, "Use my location" and "Follow my location" with coarse location only.
* Themes: verdigris, Kawaii Light and Kawaii Dark.
* Keyboard: "?" opens a list of shortcuts, "r" refreshes. The settings drawer and the shortcuts dialog keep Tab inside them and give focus back when they close.
* Release workflow: builds only run by hand (workflow_dispatch). Pushes to main and pull requests run the checks: tests, Python compile, JS parse and shellcheck. The release job refuses a branch, a missing release or a tag that doesn't match the version, and uploads with `gh release upload --clobber` instead of a third-party action.
* The Android APK gets a signed SLSA build provenance attestation, attached next to it as a .sigstore.json bundle.
* AppRun uses APPDIR from the AppImage runtime instead of `readlink -f`. Both packaging scripts follow the shell conventions (bash, printf, command checks) and pass shellcheck.
* Added maintenance.md and this file.

Why: A code review found that the 1.4.1 work never shipped, that one NWS forecast error could silence alerts for up to 15 minutes, and that a failed /points lookup told US users they had no alert coverage. The rest is the feature, performance and UI work from that review, plus bringing the release flow in line with how releases are made.
