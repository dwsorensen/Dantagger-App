# Dantagger-App: agent instructions and project record

Last updated: 2026-12-17

Read this whole file before working here, and keep it current in the same
change as the work (user instructions, decisions, status, blockers).

## What this is

The Dantagger measurement app for the TDC board (Alchitry Au V2 + Ft+ FT601 +
comparator board + TDC-GPX2 daughterboard; firmware in
`../FPGA/TDC_Firmware`). It is a thin user interface over the **Dantagger
C++ library** (`../Dantagger`, `github.com/dwsorensen/Dantagger`), which it
links as an installed library (`libdantagger.so`, headers under
`include/dantagger`, `include/tdcctl`, found through `dantagger.pc`). The
board, decoding, measurements, settings policy, simulated FPGA and simulated
signals are the library's. Remote: `origin` =
`git@github.com:dwsorensen/Dantagger-App.git` (**public**).

## User instructions

- 2026-12-17: use the overnight nocancel read pattern by default and keep
  legacy and stress diagnostics available. App 0.3.1 requires library
  0.3.7. The library logs the active mode and reports lost DATA frames.
  Rate and countrate labels account for host loss as well as FPGA drops.

- 2026-12-10: "make the "Reset USB Link" button send the reset command (like
  it does now), then reconnect to the board. Currently I press "Reset" then
  "Reconnect" - I'd like the whole process to be done with just "Reset". Go
  ahead and push that." Done: `Device::reset_usb` reconnects (`do_connect`,
  as Reconnect) after a successful reset, and after a reset that left the
  board unreachable (before: disconnected); a refused reset (measuring, an
  image before release 5) changes nothing. Before, a run the wedged link had
  ended kept the tagger's engine failed until Reconnect. Self-test step 4
  checks the reconnect (generation + 2). App 0.2.1.
- 2026-12-09: **Split the app out of Dantagger** ("turn Dantagger into just a
  library for talking to the board and doing measurements ... move the app
  into a separate repo ... a light-as-possible wrapper for the library - I
  install the Dantagger library, then Dantagger_App, and the dantagger app
  uses the library to do what it currently does"). Answers: start from
  Dantagger's `main` (not the `tagger-server` branch); the Python library
  must not be needed for the app, and is installed into a venv chosen at
  install time (not the SDE venv by default); version checks between app and
  library; a public GitHub repository (`dwsorensen/Dantagger-App`, created by
  the user); keep the app's git history. Done: history of `app/`,
  `icon.png` and the GUI third-party code filtered from Dantagger `main`
  (19 commits); the app builds against the installed library; the self-test
  passes (34 steps).
- 2026-12-09: Countrate: "Remove the "accidental" number under the
  coincidence number. Replace it with text (as large as the main countrate)
  that is heralding efficiency: It's coincidence rate / (sqrt(countrate 1 *
  countrate 2)). Also let me change the averaging window for the displayed
  countrates - put that control up there. Default 1s. Rebuild and push".
  Done: coincidence tiles show "heralding efficiency" (small caption) and
  the percentage in the big number font (the geometric mean of the
  channels' rates for 3-4 channels; same window as the rates); an "average
  over" combo above the tiles (0.2-60 s, default 1 s, saved in the session
  as `avg_window_s`; 61 s of snapshots are kept so a new window applies at
  once; not shown for a file source). The accidental estimate stays in the
  metrics, CSV and self-test; CSV and metrics add the heralding efficiency
  (`coinc_heralding`, `coinc_heralding1s`). The metric names `rate1s` /
  `coinc_rate1s` are the window's rate (1 s by default). Cousine (the number
  font) has no Greek, so no "η". Self-test 34 steps PASS (new checks:
  default window, heralding = formula, ~8.9 % for 1+2). Branch
  `countrate-heralding`, merged into `main`, pushed, installed.
- 2026-12-09: Countrate: "when I'm in a countrate measurement and I start a
  coincidence channel it plots in its own plot below the countrate plot
  (same x axis)". Done: two ImPlot subplots with linked x (channels 60 %,
  coincidences 40 %) whenever channels and coincidences are both shown;
  this replaces the right-hand "coincidence axis" option (its session key
  `coinc_axis` is no longer read or written). Self-test 34 steps PASS.
  Installed into `~/.local`; branch `countrate-coinc-plot`, merged into
  `main` and pushed (user request).
- 2026-12-10: Countrate: "Replace [heralding efficiency] with "Efficiency
  (Coinc / sqrt(S1 * S2))". Then under channel 1 put a similar metric:
  "Efficiency 1 (Coinc/S2)" ... and for channel 2 put "Efficiency 2
  (Coinc/S1)" ... Commit, rebuild, and push". Done: coincidence tiles are
  captioned "Efficiency (Coinc / sqrt(S1 * S2))" (with its own channels;
  `(S1 * S2 * S3)^(1/3)` for more than two); a channel tile shows
  "Efficiency c (Coinc/So)" from the **first two-channel coincidence that
  includes channel c** (o the other channel; e.g. a 1+3 coincidence gives
  channel 3 "Efficiency 3 (Coinc/S1)"); none, no efficiency on the tile.
  Same averaging window. Metrics `efficiency<c>` (whole capture) and
  `efficiency1s<c>` (window); `coinc_heralding*` metric names kept.
  Self-test 36 steps PASS (new check: efficiency 1 = C/S2 ~10 %,
  efficiency 2 = C/S1 ~8 %). Committed on `main`, pushed, installed.
- Carried over from Dantagger (the app's instructions there, still in force):
  - 2026-10-22: the app exposes every measurement type of the library, talks
    to the C++ components directly (no Python); start, configure and stop
    any of them; several running at once; windows shared, split or tabbed;
    **every measurement panel at the level of detail of the old Live 2D
    Histogram page**; layout and design conventions of the TDC Control app.
  - 2026-10-22: per-channel input delays only (Swabian `setInputDelay`); no
    per-measurement delays. Every measurement has a save option (default off)
    that writes the unprocessed tag stream into the data folder, and can run
    on the live stream or a saved tag file. TimeTagStream panel: trigger /
    hysteresis configuration, "stream to disk for X seconds", start/stop.
    **Trigger levels and hysteresis are persistent and shared across
    measurements.** Countrate vs trigger and LED controls stay.
  - 2026-10-22: the app applies trigger/hysteresis/delay changes during
    acquisition by stopping the run, applying, and restarting.
  - 2026-10-22: **the app resets nothing on connect** (reads back what the
    board has); "Set up the board" is offered.
  - 2026-10-22: **show which firmware release is loaded and what the frames
    are** (sidebar, TDC page).
  - 2026-10-22: **`icon.png` is the app's icon "in this and future
    releases"** (embedded by `build.py`, on every window, X11 class
    `Dantagger`).
  - 2026-10-22: **2D histogram zoom**: drag a region and it is measured again
    to fill the view (bin widths and STOP delays change, never the number of
    bins); Back and Reset zoom; bin widths at least 1 ps.
  - 2026-11-16: Countrate panel **"Add coincidence countrate"** (channels
    and a window in ps; coincidence channels need not be shown).
  - 2026-12-03: closing a measurement forgets it entirely; hysteresis is a
    slider showing the calculated hysteresis in mV.
  - 2026-12-08: Countrate tiles show only the current rate (last second),
    no totals / avg / spread (metrics and CSV unchanged).
  - 2026-12-08: the event log is also written to
    `<data folder>/logs/dantagger-YYYY-MM-DD.log`.
  - 2026-12-08: the saved comparator values are applied to the board at the
    start of a measurement, only where they differ (trigger > 0.5 mV,
    hysteresis > 25 ohm off); the connect-time prompt stays.
- 2026-12-11 (TDC_Firmware): **release 6** (release 5 with the FT601 bus at
  50 MHz; the FT601's FIFO clock must be 50 MHz for it, 66.67 MHz for
  releases 1-5: "Make sure you note this so it doesn't confuse me going
  forward"). Done: the link text shows the FT601's FIFO clock (the
  library's `usb_speed()`), "Release 6 (…, FT601 at 50 MHz)" shown on
  connect, release-6 name for saved streams, Reset USB link for releases 5
  and 6. Library 0.3.0 required (`MIN_LIBRARY`); app 0.3.0.
- 2026-12-10 (TDC_Firmware): "get going on release 5 ... update Dantagger
  to support release 5 ... backwards compatible with release 4. Make the
  necessary changes to ~/dws/Dantagger-App to support this new
  functionality. Commit and push everything." Done: **Reset USB link**
  (sidebar, Board menu, TDC page; `Device::reset_usb`, refused while
  measurements run; disconnects if the board cannot be reached afterwards),
  a *USB link* row on the TDC page (stall record, release 5 recovery
  counts), the release-5 name for saved streams; the library's automatic
  RESET_USB on a silent Connect. Library 0.2.0 required (`MIN_LIBRARY`); app
  0.2.0.
- 2026-12-10 (TDC_Firmware): **USB 2.0 must be supported** (the lab PC's
  FT601 runs at 480 Mb/s): nothing here may treat USB 2 as a fault.
- Standing rules (both repositories): hardware access is the user's (do not
  load the FPGA; run commands on the board only when asked); commit and push
  only when asked; one heavy job at a time (N95, 4 cores, 7.7 GB, shared
  machine); no CMake on the lab PC.

## Decisions

- **Split (2026-12-09).** The app keeps no copy of library code: `app/`
  includes `dantagger/...` and `tdcctl/...` headers of the installed library.
  `RateMonitor` (the rate bar's record tap; `app::RateMonitor` is an alias of
  `dt::RateMonitor`) and the simulated board signals
  (`dt::use_simulated_signals`) moved into the library. `build.py` reads
  `dantagger.pc` itself (pkg-config is not installed), refuses a library
  older than `MIN_LIBRARY`, links `libdantagger.so.MAJOR.MINOR` with the run
  path `$ORIGIN:<library dir>` (no static libstdc++ any more: the library is
  a shared C++ library), and copies the library and `libftd3xx.so` into
  `build/app/dist/`. The app's version is `kAppVersion` in `app/main.cpp`;
  `--version` and the log file's start line give the app's and the library's
  versions (and the headers' if the loaded library differs). The data folder
  rule checks for this repository (`build.py` + `app/main.cpp`); the user's
  saved data folder (`~/.config/dantagger/session.ini`) is kept.
- From Dantagger (2026-10-22 on), still true: panels use the library's
  measurement classes (no separate accumulators); `SettingsPolicy::restart`;
  device commands that need an idle board are refused while measurements run;
  2D panel limit 4096 bins per axis, 1,048,576 in all; Dear ImGui
  1.90.9-docking with multi-viewport, ImPlot 0.16; Y axes with a 5 % margin;
  per panel two numbers: `number()` (title, lowest free) and `id()` (internal
  key, never reused in a run); closing clears the panel's ImGui settings and
  writes `session.ini` at once; hysteresis slider log-scale in resistance
  (5075 … 75 ohm), snapped to the 257 wiper steps, applied on release.

## Status (2026-12-11)

| Part | State |
|---|---|
| Build | `python3 build.py --dantagger ../Dantagger/build` against the Dantagger library 0.3.0 (2026-12-11; 0.2.0 on 2026-12-10; 0.1.0 was checked installed into a scratch prefix); no warnings |
| Self-test | `build/app/dantagger --selftest DIR`: 36 steps PASS 2026-12-11 (step 0 now expects "Release 6" with "50 MHz"); 2026-12-10 (step 0 expects "Release 5" and a USB reset offered; step 4 a wedged simulated link cleared by Reset USB link, then reconnected, setup kept; step 5 its screenshot); library 0.2.1 |
| Hardware | as before the split (the app's board code is the library's); nothing new run on the board |

## Open items

1. Install the library and the app for real (`~/.local` by default) and
   rebuild against it (the check used a scratch prefix).
2. From Dantagger: separate OS windows were checked only hidden (self-test);
   look at them on the desktop (XWayland). First hardware session with
   `--snapshot DIR`.

## How to work here

- Build: `python3 build.py [--dantagger DIR]`; self-test:
  `build/app/dantagger --selftest DIR` (sets its own XDG_CONFIG_HOME /
  XDG_STATE_HOME / data folder under DIR, never touches the user's settings).
- A change that needs library code goes into the Dantagger repository first
  (install it, raise `MIN_LIBRARY` here if the app needs the new version).
- Against an uninstalled library: `--dantagger ../Dantagger/build` (its
  `build.py` writes `build/lib/pkgconfig/dantagger.pc`).

## Lessons

- 2026-10-22 (from Dantagger): a self-test that compares a frame-start
  snapshot with a live flag races; use the snapshot for both.

## Change log

- 2026-12-09: Repository created from Dantagger `main` (history of `app/`,
  `icon.png`, GUI third-party code); builds against the installed library;
  `--version`; install / uninstall (binary, desktop entry, icon); README,
  AGENTS.md.
- 2026-12-09: Countrate coincidences in their own plot below the channel
  rates, same time axis (user request); installed, merged into `main`
  and pushed. On the lab PC
  `build.py` needs `/usr/bin/python3.10` (the default `python3` is too old).
- 2026-12-09: Countrate heralding efficiency on coincidence tiles (instead
  of the accidental estimate) and an averaging-window choice for the tiles
  (default 1 s); user request; merged into `main`, pushed, installed.
- 2026-12-10: TDC firmware release 5 support: Reset USB link, the TDC page's
  USB link row, saved-stream release name; library 0.2.0; self-test 36 steps
  PASS.
- 2026-12-10: Countrate efficiencies: coincidence caption "Efficiency (Coinc /
  sqrt(S1 * S2))"; channel tiles "Efficiency 1 (Coinc/S2)" / "Efficiency 2
  (Coinc/S1)"; user request; pushed, installed.
- 2026-12-11: TDC firmware release 6 support (FT601 bus at 50 MHz): the
  FT601's FIFO clock in the link text, release 6 name, library 0.3.0; app
  0.3.0; self-test 36 steps PASS.
- 2026-12-17: App 0.3.1 requires Dantagger 0.3.7 for the nocancel default.
  Mark host frame loss in the log and clarify mixed marker counts on the
  rate bar and Countrate panel. Built against ../Dantagger/build, verified
  both versions and passed all 36 simulated self-test steps. No board access.
