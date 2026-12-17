# Dantagger-App

The Dantagger measurement app for the TDC board (Alchitry Au V2 + Ft+ FT601 +
comparator board + TDC-GPX2 daughterboard): every measurement type of the
[Dantagger library](https://github.com/dwsorensen/Dantagger) as a panel; any
number running at once on the live stream or on saved tag files; panels as
tabs, side by side, or in their own windows.

The app is a thin layer over the Dantagger C++ library: the board, the
decoding and every measurement are the library's (`dt::Tagger`, the
measurement classes, the TDC backend, the simulated FPGA); this repository
holds the user interface. It needs no Python.

## Install

1. The library, from the [Dantagger](https://github.com/dwsorensen/Dantagger)
   repository (default prefix `~/.local`):

   ```sh
   git clone git@github.com:dwsorensen/Dantagger.git && cd Dantagger
   python3 build.py --install            # libdantagger.so, headers, dantagger.pc, tdcctl
   ```

2. The app, from this repository:

   ```sh
   python3 build.py                      # build/app/dantagger (portable copy in build/app/dist/)
   python3 build.py --install            # + ~/.local/bin/dantagger, a desktop entry and the icon
   ```

   `build.py` finds the library through `lib/pkgconfig/dantagger.pc`:
   `--dantagger DIR` or `$DANTAGGER_PREFIX` (an install prefix, or a Dantagger
   source tree's `build/` folder for a library that is not installed), else
   `~/.local`, `/usr/local`, `/usr`. It refuses a library older than the app
   needs (`MIN_LIBRARY`). The app links `libdantagger.so.MAJOR.MINOR` with the
   library's folder as run path: **after updating the library to a new minor
   version, rebuild the app** (C++ has no stable binary interface between
   versions). `python3 build.py --uninstall` removes what `--install` put.

App 0.3.1 requires library 0.3.7 or newer. Launch normally for the lab
default, four one-frame USB reads without expiry. Check the connection log
for `read mode nocancel`. A missing DATA frame during acquisition is marked
and logged with its sequence and record count. The measurement continues.
The loss indicator includes both missing records and FPGA FIFO drops.

For the [link investigation](https://github.com/dwsorensen/Dantagger/tree/main/docs/investigations/link-stall)
only, use `DANTAGGER_READ_MODE=legacy dantagger` for the previous read pattern
or `DANTAGGER_READ_MODE=stress dantagger` for the stress test. Both can freeze.

To build: g++ (C++17) and `libgl-dev libx11-dev libxrandr-dev
libxinerama-dev libxcursor-dev libxi-dev`. At run time only a desktop with an
OpenGL driver (X11 or XWayland); the file dialogs use `zenity`. CMake is not
used. Another Linux computer with the same distribution: copy
`build/app/dist/` (the app, `libdantagger.so.*` and `libftd3xx.so`); the FT601
needs the same udev rule as here. Compiled for x86-64-v3 (AVX2).

## Run

```sh
dantagger                        # the board (or build/app/dantagger)
dantagger --simulate             # a simulated board: 1 MHz laser on ch 4, detectors on 1 and 2 (31.55 / 31.75 ns), Poisson on 3
dantagger --serial S             # the board with this FT601 serial (several attached)
dantagger --data DIR             # the data folder for saved tag streams and exports
dantagger --reset-layout         # the default window layout
dantagger --version              # the app's and the library's versions
dantagger --selftest DIR         # the app against the simulated FPGA: 36 steps, screenshots in DIR, exit 0 = PASS
dantagger --snapshot DIR         # the real board: STOP + STATUS only, screenshots of the setup pages
```

**Settings and data.** Channel settings, the session (open panels) and the
window layout are in `~/.config/dantagger/`; the board's calibration state is
the library's (`~/.local/state/dantagger/`, shared with Python scripts). The
data folder (saved tag streams, CSV exports, `logs/` with the event log)
is the one chosen with *File > Data folder* (saved in the session), else
`$DANTAGGER_DATA`, else `<repository>/data` when the app runs from this
repository's `build/`, else `~/Dantagger-data`.

The app and Python scripts never use the board at the same time: each says
so clearly if the FT601 is busy.


**Icon.** `icon.png` in the repository root is the app's icon: every app
build embeds it (no file is needed next to the binary), and the window class
is `Dantagger` (for a desktop launcher's `StartupWMClass`).

**Board.** Connecting changes nothing on the board. The sidebar and the
*TDC-GPX2 & LVDS* page show the firmware release and the capture format
(e.g. *Release 2 (design 0x54440002) · 24 + 18-bit frames (42 bits), DDR at
LCLKIN 250 MHz: at most 11.90 M events/s per channel*). If the board is not
configured and calibrated (after a power cycle), **Set up the board** does
what the Python library does on its first open: GPX2 configuration with the
frame policy, LVDS calibration, recorded in the same state file, so scripts
started later skip their setup. The manual GPX2 configuration, link test,
phase and LCLKIN controls of the TDC Control app are on the same page.

**Frame policy.** Release 2: a 24-bit reference index and 18 stop bits (1 ps
LSB), DDR: 11.9 M events/s per channel at 250 MHz, and a 2.1 s index wrap,
so times unwrap safely at any count rate. Release 1: SDR, 24 + 20 bits.
Python uses the same (`DANTAGGER_FRAME=REF,STOP` or `frame=` overrides it
there). The setup calibrates at the LCLKIN rate and data rate (SDR/DDR) of
the last successful calibration: a fallback chosen once on the TDC page (if
250 MHz DDR does not work on the board) stays in use, also after power
cycles and in Python. Each release has its own calibration state file
(`~/.local/state/dantagger/<serial>.json` for release 1, as SDE/Dantagger;
`<serial>.release2.json`), so switching releases loses neither.

**Channels (shared, persistent).** Trigger level, hysteresis, input delay and
dead time per channel are shared by every measurement and saved for the next
session (`~/.config/dantagger/channels.ini`). Hysteresis is a slider labelled
with the TLV3901's typical hysteresis in mV (rough, interpolated from the
datasheet); it sets the HYS rheostat (75 … 5075 Ω, log scale, snapped to the
257 steps; more mV = less resistance) and is applied when you let go. They can be changed while
measurements run: the board's run stops, the change is applied and streaming
resumes (the FPGA takes no comparator commands while it streams); the
measurements keep their data, and their capture time excludes the gap. If the
board's comparator differs from the saved values when the app connects (e.g.
after a power cycle) the app says so and offers *Apply the saved values* or
*Keep the board's values*. Starting a measurement applies the saved trigger
level and hysteresis of every channel whose board value differs (and only
those) before it takes data, and says so in the event log. Input delays use
the Swabian `setInputDelay` convention (added to every tag of the channel,
exactly, in software).

**Pulse-width mode** (TDC-GPX2 & LVDS page, *Firmware and board setup*):
the GPX2 times inputs 1 and 2 on both edges. Rising edges stay channels 1
and 2; falling edges become channels **-1** and **-2** (everywhere in the
app: pickers, channel table, rate bar, plots); inputs 3 and 4 are off (their
GPX2 channels time the falling edges). *longest pulse* (default 1 ms) is how
long tags are held back for a rising edge the GPX2 has not sent yet (it
sends one only together with its falling edge); a longer pulse is reported
in the log and its times are moved. Stop the measurements before switching.
Then use a **Pulse width** panel (below). No firmware change is involved
(the FPGA already accepts the configuration); see *Pulse widths* under the
Python library for what the numbers mean.

**Measurement panels.** *+ New measurement* (sidebar or the Measurements
menu): Countrate, Counter, Histogram, Correlation, 2D Histogram
(HistogramND), TimeTagStream, Pulse width. These are the C++ classes of the Python
library, so their numbers are the library's (bit-exact against Swabian).
Every panel has:

- **Source**: the live stream, or a saved tag file (read as fast as the
  computer can).
- **Start** (clears), **Continue** (keeps adding up), **Stop**, **Clear**;
  **Run for** *X* s of tag time (Swabian `startFor`), 0 = until Stop.
- **save raw tags** (off by default): while it runs, the unprocessed record
  stream (all channels, markers included) goes to the data folder as
  `NAME_YYYYmmdd_HHMMSS.bin` + `.bin.json`. The Python library never saves
  tags; only the app does, and only when asked.
- Settings (applied on Start, or *Apply* while running, which clears), the
  shared channel table, and the view:
  - **Countrate**: rate tiles (the rate over the last second only), rate
    history plot, CSV (counts / capture, Swabian). **Add coincidence countrate** (up to 8): the
    coincidences per second of the chosen channels (two or more) within a
    window, as a tile (with the accidental rate the inputs' rates imply,
    `Σᵢ Rᵢ ∏ⱼ≠ᵢ (1 − e^(−Rⱼ·W))`) and a line in the history plot, on its own
    right-hand axis by default (*coincidence axis*). A coincidence is a tag on
    one of the channels while every other one had a tag less than the window
    before it (Swabian `Coincidence`, below). Its channels need not be shown;
    the input delays apply first. Each is a virtual channel of the board
    (27 at a time over all panels); a warning says when one counts nothing
    although its channels count (window too narrow for their offset).
  - **Counter**: rolling trace per channel, counts or rate, statistics per
    channel (last, mean, std, min, max, var/mean — 1 for Poisson), hover
    readout, CSV.
  - **Histogram** and **Correlation**: the TDC Control app's histogram plot:
    units, log y, auto-fit / zoom, hover readout, display merging, totals and
    warnings, live Gaussian fit (tallest peak or envelope of a comb) with
    errors and χ²/dof, CSV with the fit. Correlation also normalised (g2).
  - **2D Histogram**: the TDC Control app's 2D page: heatmap, log colour,
    colour maps, hover readout, display merging, starts / stops / pairs /
    outside / abandoned, the 1D projection at any angle (slider, arrows,
    keys) with its own CSV. Drag a rectangle on the map (auto-fit on) to
    measure that region again with the same bin counts: new bin widths (at
    least 1 ps) and the STOP channels' input delays (shared, so other panels
    on those channels move too); the axes stay 0 to max. Back / Reset zoom.
  - **TimeTagStream**: *Start streaming* writes the raw stream of the chosen
    channels for *Stream for* seconds of FPGA time (or until Stop), with the
    channel table open for trigger and hysteresis; shows the recording, the
    tags per channel, the newest tags, and the session's recordings with
    *open in a new Countrate / Counter / Histogram / Correlation / 2D
    Histogram* buttons. With a saved file as source it inspects that file.
  - **Pulse width**: rising and falling channel (default 1 and -1), the
    exact mean width (full precision, ± its standard error), the spread
    (standard deviation of every pulse), count, rate, min, max, unpaired /
    replaced edges, and the histogram plot of the Histogram panel (fit, CSV).
- **Windows.** Every panel and setup page is a dockable window: drag a tab to
  dock it elsewhere, split, or pull it out into its own OS window. Presets
  (sidebar, Layout menu): **Tabs**, **Grid** (measurements side by side),
  **Windows** (each measurement in its own window). Right-click a measurement
  in the sidebar: show, own window / dock back, rename, duplicate, close.
  Panels, their settings and the layout are restored at the next start
  (`~/.config/dantagger/session.ini`, `imgui.ini`; `--reset-layout`).
  **Closing a measurement forgets it entirely**: it is stopped, removed from
  the session file at once (not only at a clean exit), its window layout is
  cleared, and the next new panel reuses its number with no state carried
  over. Raw tag files it saved in the data folder are kept.

Also from the TDC Control app: the **rate bar** (live rate per channel and
FPGA drops, whatever is running), **Comparator** (shared channel table, 1 s
count, LEDs, board status) and **Countrate vs trigger**.

The data folder is `data/` in this repository when the app runs from
`build/app/` (else `~/Dantagger-data`); File > Choose the data folder
changes it, `--data DIR` or `DANTAGGER_DATA` too.

The event log (bottom of the window) is also appended to
`<data folder>/logs/dantagger-YYYY-MM-DD.log`, one file per day, with the
date, time and level of each line and markers where the app started and closed.

When the board stops answering, the message says what reached the PC while
the app waited, which tells the likely cause:

- **"nothing at all arrived from the board"**: the USB link or the FT601 is
  not passing data (or the FPGA is not running the TDC image, or the FT601's
  FIFO clock does not match the image: releases 1-5 need 66.67 MHz, release
  6 needs 50 MHz; the message and the link text name the FT601's clock).
  With TDC firmware release 5 or 6, **Reset USB link** (sidebar, Board menu, TDC page) makes
  the FPGA reset the FT601 and reconnects, and **Connect** does it by itself
  when the board answers nothing at all; the board's settings and
  calibration are kept. With older images (or if that fails) unplug and
  replug the Ft+ USB cable: the FPGA's reset button does not reset the FT601.
- **"the USB link stalled ... discarded"** (releases 5, 6): the FT601 stopped
  taking data, the STOP ended the run at once and the data not yet sent was
  discarded; the message says how much. The TDC page's *USB link* row shows
  the FPGA's stall record.
- **"N DATA frames of run ... arrived"**: the FPGA is still streaming and has
  not acted on the command.
- **"responses to other commands arrived"**: answers are late or out of step.

A failed run is reported with its own failure first ("streaming from the TDC
board failed (after X s, N DATA frames): ..."), then what happened to the STOP
sent afterwards and to switching LCLKIN off. On connect, the log also notes
what the board reported: fault bits (e.g. "USB link was lost since the FPGA
reset"), and frames or bytes left over from a run that was still streaming.

TDC firmware release 4 (design 0x54440004) adds a **link-stall record**: the
FPGA notes every time a frame waited 0.5 s or more while the FT601 refused
data, and keeps the last one's details through unplugging the Ft+ cable and
the reset button (not through a power cycle). On connect the log then says,
for example, "on connect: the FPGA recorded 1 USB link stall since it was
configured ... The last lasted 212 s and never ended ...; a DATA frame was
waiting, 412 of its 1024 words already taken by the FT601; during a run, 5120
DATA frames into it; the PC had sent data the FPGA could not read".
`tdcctl status` prints the same as `link stalls:`. While a stall lasts, the
board's LED7 blinks opposite LED0 (the stall display, TDC_Firmware
`PROTOCOL.md` §5). Releases 1-3 have no record and work as before.

## Third-party code

| Here | Version | Source | Licence |
|---|---|---|---|
| `third_party/imgui/1.90.9-docking/` (core, `imgui_internal.h`, `backends/imgui_impl_glfw.*`, `imgui_impl_opengl3*`, `fonts/Roboto-Medium.ttf`, `Cousine-Regular.ttf`) | Dear ImGui 1.90.9-docking | `github.com/ocornut/imgui/archive/refs/tags/v1.90.9-docking.tar.gz` (SHA-256 `48e7e4e4f154ad98d0946126a84e2375f849f6a67792129a805817dd60a34330`) | MIT; fonts Apache 2.0 |
| `third_party/implot/0.16/` | ImPlot 0.16 | as in TDC_Firmware's host app, unchanged | MIT |
| `third_party/glfw/3.4/` | GLFW 3.4 | as in TDC_Firmware's host app, unchanged | zlib |
| `third_party/portable-file-dialogs/0.1.0/` | portable-file-dialogs 0.1.0 | as in TDC_Firmware's host app, unchanged | WTFPL |

The docking branch of the ImGui release the TDC Control app used (1.90.9),
so ImPlot 0.16 is unchanged; it brings docking and multi-viewport (panels in
their own OS windows).

## Files

| Path | What |
|---|---|
| `build.py` | the build and install (see above) |
| `app/` | `main.cpp` (window, docking, sidebar, rate bar, layouts, self-test), `device` (board worker over `dt::Tagger`, shared channel settings, scan, pulse-width mode), `panel` (panel base, channel table), `panel_*.cpp` (the seven types; Pulse width is in `panel_hist1d.cpp`), `pages` (setup pages), `ui_common`, `config` |
| `icon.png` | the app's icon (embedded at build time) |
| `third_party/` | Dear ImGui, ImPlot, GLFW, portable-file-dialogs |
| `data/` | the data folder when run from here (not in git) |

The history of `app/` (since 2026-10-22) came over from the Dantagger
repository, where the app lived until 2026-12-09.
