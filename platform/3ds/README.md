# Nintendo 3DS build guide

The published stable release is [v1.0](https://github.com/EstebanPdN/legend-of-doom-3ds/releases/tag/v1.0). It targets New Nintendo 3DS, New Nintendo 3DS XL and New Nintendo 2DS XL, and uses `hardware-hybrid`. See the [main README](../../README.md) for installation and player controls.

## Requirements

- devkitPro/devkitARM, libctru and the devkitPro 3DS CMake toolchain.
- CMake, Python 3, Git, cURL, UnZip and a native C/C++ toolchain.
- SDL2 development files for the native host tools (`libsdl2-dev` in Linux CI).
- `makerom` and `bannertool` for CIA packaging. Pinned Linux x86_64 binaries are downloaded when needed. On macOS, supply native tools; `makerom-macos` and `bannertool-macos` are detected in the tools directory. On Windows (MSYS2/Git Bash), makerom is the fixed build that `tools/fetch-makerom.sh` downloads once (devkitPro's `makerom.exe` 0.19.0 drops the title version's minor number, 3DSGuy/Project_CTR#169) and bannertool is devkitPro's `bannertool.exe`. The CIA's title version (shown by FBI and the HOME Menu) is the build's `X.Y.Z` without its `-dev`/`+hash` suffix, passed as makerom's `-major/-minor/-micro` (micro clamped to 15, 0.0.0 when the version does not parse); the updater compares the port's version string, never the title version.

### Windows

`./build_3ds.sh` and `./platform/3ds/build.sh` run from devkitPro's MSYS2 shell or from Git Bash (which hands the build to devkitPro's MSYS2 bash, `C:\devkitPro\msys2\usr\bin\bash.exe`, or `LOD3DS_DKP_BASH`). Nothing beyond devkitPro is installed into MSYS2; [tools/windows-host.sh](tools/windows-host.sh) finds the rest:

- **Python 3** from Windows (`py -3`, or the `python3`/`python` on the Windows PATH; `LOD3DS_PYTHON` names one), wrapped as `python3` in `build-3ds/host-bin/`. MSYS2 has none of its own.
- **ffmpeg** on the Windows PATH (`winget install Gyan.FFmpeg.Essentials`), for the music; `LOD3DS_FULL_MUSIC=1` does without it.
- The host tools (ZMusic, `re2c`, `lemon`, `zipdir`) are built with MSYS2's own GCC and CMake (`-include cstdint` added for GCC 15). MSYS2 has no SDL2 development files, so GZDoom's configure gets the fetched SDL2 headers as a stand-in: none of those tools uses SDL. `SDL2DIR` still names a real one.
- No `unzip` or `patch` in MSYS2: Freedoom is unpacked with `cmake -E tar` and the updater's patches go through `git apply`.
- The 3DS configures use CMake's own dependency scanner (`CMAKE_DEPENDS_USE_COMPILER=OFF`): devkitARM's GCC writes `C:/` paths into its dependency files, which MSYS2's make cannot read on the next build.
- `.gitattributes` keeps `*.sh` and `*.patch` LF under `core.autocrlf=true`, and the dependencies are cloned with `core.autocrlf=false`: CRLF patches do not apply. A checkout made before that gets LF copies once the files are deleted and checked out again (`rm platform/3ds/patches/*.patch && git checkout -- platform/3ds/patches`, the same for the `.sh` files), and its `build-3ds/_deps` must be deleted.
- The build folder must have no space in its path (the updater's curl build); `LOD3DS_BUILD_ROOT` moves it.

Dependency revisions and checksums are pinned in [dependencies.sh](dependencies.sh). The scripts fetch SDL2, ZMusic, minimp3, OpenAL Soft/NDSP, NovaGL, Freedoom and Legend of Doom, then apply the 3DS patches. Updater dependencies are described in [update-dependencies/README.md](update-dependencies/README.md).

## Build profiles

| Profile | Purpose |
|---|---|
| `hardware-hybrid` | Published renderer: SoftPoly world rendering on CPU0/CPU2, OpenAL/NDSP audio, and the PICA200 for the 2D, the overlays and the bottom screen (`gpu_3ds.cpp`). |
| `hardware-safe` | Default build and GitHub Actions profile. CPU-only recovery renderer at 320×200 with SDL/libctru presentation and OpenAL/NDSP audio. |
| `release` | Legacy NovaGL world-renderer experiment. The name does not mean this is the published v1.0 profile. |
| `hardware-candidate` | NovaGL hardware investigation with audio, telemetry and automatic MAP01 startup. |
| `hardware-diagnostic` | The same diagnostic world-renderer path with audio disabled. |

Build the renderer profile used by the published release:

```sh
./platform/3ds/build.sh hardware-hybrid
```

Build the default recovery profile:

```sh
./platform/3ds/build.sh
```

A profile can also be selected through the environment:

```sh
LOD3DS_BUILD_PROFILE=hardware-hybrid ./platform/3ds/build.sh
```

The profile argument takes precedence over `LOD3DS_BUILD_PROFILE`.

The version comes from git ([tools/version.sh](tools/version.sh)): `X.Y.Z` on a `vX.Y.Z` tag, `X.Y.Z-dev.N[.M]+hash` on or off `release/vX.Y.Z`. The upstream port's version this fork is based on is [upstream_version.txt](upstream_version.txt). Both, the channel, the debug-tools switch and the build ID go into the generated `build-3ds/game/generated/lod3ds_version.h`, which only a few files include, so a new commit rebuilds those files and not the engine.

`./build_3ds.sh` at the repository root is a build assistant around this script: a menu, or flags (`--profile`, `--mode debug|prod`, `--ftp IP`), and an upload of the CIA to the console's FTP server (ftpd or FBI, port 5000) as `cias/legend-of-doom-3ds-<version>.cia`.

## Configuration and outputs

| Variable | Purpose / default |
|---|---|
| `DEVKITPRO` | devkitPro root; `/opt/devkitpro`. |
| `DEVKITARM` | devkitARM root; `$DEVKITPRO/devkitARM`. |
| `LOD3DS_BUILD_ROOT` | Out-of-tree build directory; `build-3ds` at the repository root. |
| `LOD3DS_JOBS` | Parallel build jobs; `4`. |
| `LOD3DS_VERSION` | Overrides the version from git (the release workflow sets it). |
| `LOD3DS_CHANNEL` | `release`, `beta` or `dev` (default): baked into the binary for the updater and the version label. |
| `LOD3DS_DEBUG_TOOLS` | `1`/`0`: debug tools (PLAN Phase 1); default `1` except on the `release` channel. |
| `LOD3DS_TOOLS_ROOT` | Directory with packaging tools; `../Tools/bin` relative to the repository. |
| `MAKEROM`, `BANNERTOOL` | Explicit packaging executable paths. |
| `LOD3DS_OPENAL_SOURCE_DIR` | Optional existing OpenAL Soft/NDSP checkout. |
| `LOD3DS_SKIP_CIA=1` | Build the 3DSX and SD ZIP without the CIA. |
| `LOD3DS_FULL_MUSIC=1` | Keep the mod's MP3 music instead of converting it to IMA ADPCM, 22 kHz mono, with `ffmpeg` (needed otherwise; the Old 3DS cannot decode the MP3s in time, #16). |
| `LOD3DS_SCRIPT_VALIDATOR` | Optional native engine executable for the packaged game-script check. |
| `LOD3DS_FULL_IWAD=1` | Ship `freedoom2.wad` whole instead of the slim copy (below). |

The distribution directory is `$LOD3DS_BUILD_ROOT/dist/`, or `build-3ds/dist/` by default. Local builds use a stem such as:

```text
legend-of-doom-3ds-v1.0-hardware-hybrid-<12-digit-build-id>
```

The generated files include `.3dsx`, `.cia` (unless skipped), `-sd.zip`, `-debug-symbols.zip`, `BUILD-MANIFEST.txt` and `SHA256SUMS.txt`. Public release assets use the shorter filenames linked from the main README.

The packages carry a slim `freedoom2.wad` (`tools/slim-iwad.py`, PLAN P4.9): Freedoom without the levels, demos, textures, flats, patches and sprites Legend of Doom never uses, since the engine makes an object for each one and the Old 3DS spent 44 s reading them at startup. It keeps the engine's base lumps, the sounds, the music, MAP01 (the IWAD check asks for it) and the sprites listed in the script. The script fails the build if a map of the pk3 names a texture it dropped, or a script names a dropped sprite; a sprite or texture the engine looks up by name (a `Unknown texture` line in the console when a level loads) goes into its keep lists.

The CIA embeds the matching engine and game data in RomFS. The 3DSX needs the matching SD ZIP's `3ds/Legend of Doom 3DS/data/` directory. Configuration, saves, logs and dumps use `sdmc:/3ds/Legend of Doom 3DS/` for both formats. The console's DSP firmware must be dumped separately to `sdmc:/3ds/dspfirm.cdc`.

## Renderer and runtime

The hybrid profile is the one releases ship. Since v0.2.0 the PICA200 draws the 3D world (walls, flats and sprites of the visible set, with stereoscopic 3D) and the 2D; the SoftPoly canvas is no longer the path for gameplay. Menus use native 400×240. OpenAL/NDSP handles audio on CPU1. NovaGL is linked but not initialized in this profile. The notes below on the SoftPoly canvas describe the CPU fallback and the pre-v0.2.0 design.

The PICA200 side is `src/common/platform/3ds/gpu_3ds.cpp` (one citro3d context, the shader `gpu_3ds.v.pica`, assembled by picasso at build time). Each frame it stretches the SoftPoly canvas (the 3D view) to the top LCD with bilinear filtering, then draws the engine's 2D over it at 400×240 (title pictures, HUD, wipes: the F2DDrawer commands, with SoftPoly's 2D shading reproduced in the TEV), then the port's overlays (FPS counter, crosshair, the top automap). A drawer using something the GPU path does not do, and the frames whose 2D the port needs inside the canvas pixels (a native menu's first frame, the keyboard route, a wipe's new screen), still go through SoftPoly; the cvar `lod3ds_gpu_2d 0` sends all of it there, for comparisons. The bottom screen's interface is still drawn by the CPU code in `diagnostics_3ds.cpp`, into a buffer in the framebuffer's layout that the GPU copies to its own target only when it changed; the map's terrain, lines and player arrow are GPU triangles drawn every frame over it. Without a presented frame for a while (a level load, a dump) the bottom buffer goes to the framebuffer through the CPU.

The 3D world itself is drawn by the PICA200 in every build (`gpu_world_3ds.cpp`): the swrenderer only walks the BSP for the visible set and the sprites, and the GPU draws walls, flats and sprites with depth, in stereo with the 3D slider. Debug builds can turn it off with `lod3ds_gpu_world 0` (not saved: every start is on the GPU) to compare against the CPU path; stable builds cannot. Not on an Old 3DS / 2DS in MAP01: the CPU path builds software copies of the world's textures that do not fit, and the game closes out of memory a few seconds later (2026-10-18). MAP01's caves (a BLACK floor under a sky ceiling, whose sky is the SkyViewpoint the port does not draw) stay black, ceiling and the gap above their mouths, as the CPU path leaves them. Light is the swrenderer's, per vertex: the sector's level, the walls' fake contrast and the fading with depth (`LightLevelToShade`, `WallVis`), with MAP01's outdoor distance fog fading to its colour through a second TEV stage (the vertex alpha); long walls are cut into 128-unit pieces and flats fanned from their centre so the light follows the depth. The sky is a cylinder around the eye drawn first with no depth, mapped as `r_skyplane.cpp` maps it (1024 texels around, row 100 of a 128-high sky on the horizon), over the sky's top cap colour. Sprites keep their render style (`RenderSprite::Project` classifies it): translucent, additive and stencil ones (the hit flash) are drawn after the opaque world, far to near, with a constant blend alpha and no depth write; invisible ones (alpha 0) are not drawn. Not drawn by it yet: translucent walls, 3D floors, portals, coloured sector light (P2.3).

Rendering is uncapped and display-synchronized; Doom simulation remains at 35 Hz. A 60 Hz LCD does not establish a 60 FPS gameplay result. Record physical-console measurements separately from host and emulator results, and include the build ID, profile and display settings.

The CPU-only recovery profile uses a 320×200 canvas mapped to the top LCD through SDL/libctru linear framebuffers. It does not initialize NovaGL or Citro3D. Both CPU-renderer profiles start at the normal title menu, preserve SD saves/configuration and provide the diagnostic button chords below.

For the built-in CIA updater, its release format, TLS checks, host harness and console test procedure, see [UPDATER.md](UPDATER.md).

## Diagnostics and verification

| Button chord | Operation |
|---|---|
| `L + R + A` | Quick diagnostic capture: both screens, engine state, sanitized configuration, logs and build identity; no full RAM payload. |
| `L + R + X` | Full diagnostic capture including readable memory mappings. Use only when needed; it can exceed 130 MiB. |
| `L + R + Y` | Delete the diagnostic folders under `sdmc:/3ds/Legend of Doom 3DS/dumps/`. Saves and configuration are outside this cleanup. |

Attach the complete quick folder for ordinary bug reports. For updater failures, include `sdmc:/3ds/Legend of Doom 3DS/update.log`. Keep the matching manifest and debug symbols for address resolution; review full memory dumps before sharing them.

Logs in the game's folder, written straight to the SD card (all builds):

- `startup.log`: one line per checkpoint with the heap, linear and VRAM figures. Besides the boot stages it gets `level-freed` (after the old map is freed and a full GC: the baseline between two maps), `level-built`, `level-loaded MAPxx` and `level-loaded-gc MAPxx` on every map load (`gc=` is the engine's own count, `GC::AllocBytes`), and `realloc <bytes> caller 0x...` whenever an engine array grows past 256 KB. Heap that climbs from one `level-freed` to the next is a leak.
- `startup-previous.log`: the run before this one, kept at the next start so a crash's log survives the relaunch (quick captures copy it too).
- `fatal.log`: the last fatal error, then a line with the heap at that moment. Out-of-memory errors name the request and its caller (`caller 0x...`); resolve it with `arm-none-eabi-addr2line -f -C -i -e gzdoom-<build id>.elf 0x...` from the debug symbols of that build. A failure with plenty of `heap_free` is fragmentation, not exhaustion.

Useful local checks:

```sh
git diff --check
./platform/3ds/test-patches.sh
```

The build script also validates the patch files, banner structure and banner audio. GitHub Actions checks clean source, pinned patch application, package contents, public-file boundaries and output checksums, and builds `hardware-safe`. A successful CI build establishes package/build checks; gameplay and performance still require console evidence.

## Console link (debug builds)

Debug builds (`LOD3DS_DEBUG_TOOLS=1`: dev builds and betas) carry an FTP server inside the game, on port 5000, switched on with **OPTIONS -> DEVELOPER -> FTP SERVER** or with the FTP START / STOP button of the developer overlay's STATUS box. The setting is saved, so the server comes back after a relaunch; with no Wi-Fi it retries every two seconds. Its address shows in the developer overlay's STATUS box (DEVELOPER -> OVERLAY WITH SELECT, then SELECT anywhere: in a level, or over the title and its menus before a game starts), and `build_3ds.sh` finds it by scanning the LAN. It is ported from `../mzm` (`ftp_server_3ds.c`, `debug_link_3ds`, `cia_install_3ds.c`, `net_3ds.c` under `src/common/platform/3ds/`).

- **Files.** The whole SD card is `/`; the game's folder is `/3ds/Legend of Doom 3DS/`. Login in `src/common/platform/3ds/ftp_credentials_3ds.h` (also in `CLAUDE.md`), one client at a time, passive mode. FileZilla, WinSCP, curl and lftp work.
- **Install over the running game.** `SITE INSTALL <path>` installs a CIA of this title from the SD card and relaunches into it 10 s later (jumping at once crashed the system loader, issue #1); a toast on the top screen says so meanwhile. `./build_3ds.sh --install [IP]` builds, uploads to `update/dev.cia` and sends the command.
- **Remote control.** `platform/3ds/tools/lod-link.py` drives the game through `SITE` commands: `state`, `keys`/`press` (buttons), `stick` (Circle Pad / C-Stick), `touch`, `shot` (both screens as PNG), `console` (any GZDoom console command: `map`, `give`, `save`...), `cvar`, `dump`, `peek`/`poke` (by address or ELF symbol), `get` and `run FILE`. `lod-link.py --help` lists them.
- **Stopping it.** Turning FTP SERVER off waits up to 3 s for the server thread (a remote-control request waiting for the game gives up at once). A thread that does not end is left running: the STATUS box shows `STUCK, RESTART THE GAME` in place of the address and no new server starts until the game is restarted, because freeing it, or the network service under it, froze the Minish Cap port. The socket service stays up once started (closing it with a client still connected never returned). `startup.log` in the game's folder, written straight to the SD card so it survives switching the console off, records each stop (`ftp stop: server thread <what it was doing>`, `ftp stop: done`, or `ftp stop: thread did not end in 3 s (...)`) and a command busy for 30 s (`WATCHDOG: ftp server thread busy: command CONSOLE for 30.1 s`). The server polls its sockets without blocking, sleeping 10 ms between polls, and sends in 8 KB pieces: libctru runs every socket call of the process through one SOC session, so a blocking wait held up the updater's downloads.

- **Memory census.** `lod3ds_memcensus [label]` (console command, debug builds) writes `memory-census-<label>.txt` to the data folder: mallinfo, the GC's allocation counter, cached lumps, the TArray pool, the map-load reserve, newlib's malloc chunks by size (free and in use), the largest free blocks, a 64-cell map of the heap and the GC objects by class (`src/common/platform/3ds/memory_census_3ds.cpp`). With `census-on-load.txt` in the data folder one is also taken after every map load (`<MAP>-loaded`). `lod-link.py console lod3ds_memcensus title` then `lod-link.py get memory-census-title.txt`.
- **Perf recorder.** `lod3ds_perf start|stop|status` (console command, debug builds) records one row per presented frame and writes `debug/perf-NNNN.csv` on stop: interval and the time of each part (logic tics, 3D view, SoftPoly raster wait, 2D, compositor, PICA200 present, limiter, bottom screen, input with the console link, sound, frame start, HUD, the rest), game state, menu and canvas size (`src/common/platform/3ds/perf_3ds.h`). `platform/3ds/tools/perf-analyze.py FILE --by-state` summarises it; `lod-link.py perf SECONDS` does all three from the PC.
- **Force 3D.** OPTIONS -> DEVELOPER -> FORCE 3D (`lod3ds_force_stereo`, not saved) draws both eyes as with the 3D slider all the way up, on any console: a 2DS, whose slider is always down, then measures what an Old 3DS pays in 3D.
- **Sections.** `lod3ds_sections [reset]` (console command, debug builds) prints named timings as ms a presented frame: `F3DSSection section("name");` times a scope, `I_3DSSectionAdd("name", ticks)` a stretch measured by hand (`perf_3ds.h`). The world's render carries some (view setup, viewport, walk, the GPU capture's stages, player sprites); add more where a part needs splitting.
- **More measures** (console commands, debug builds): `lod3ds_mapprofile [reset]`, where the touch screen map's build spends its time (cull, sort, emit, collision lines; subsectors in view); `lod3ds_musicstats [reset]`, music stream underruns and the decoder's share of the CPU; `lod3ds_audiocpu [PERCENT]`, reads or sets core 1's time limit for the application (the RSF allows up to 80); `lod3ds_maploadshot`, shows the map-change loading box for two seconds and saves both screens to `debug/shot-*.bmp`.

Stable builds have no FTP server unless `dev-ftp.txt` exists in `/3ds/Legend of Doom 3DS/` (created over FTP while a debug build is installed): then they start an install-only server that reaches only `update/` and has no remote control, enough for `--install`.

## Menus and languages

The menus are drawn natively on the touch screen (`src/common/platform/3ds/native_menu_3ds.inc`, included by `diagnostics_3ds.cpp`): the game's NES font (the `SMALLFNT` lump of `LegendOfDoom.pk3`, decoded at run time) at x2 for the short list menus and x1 elsewhere, NES colours, touch zones per item. The engine keeps each menu's logic (selection, what a button does, cvars, sounds); only the drawing moved. While such a menu is open the top screen keeps the menu's first frame, dimmed, and `D_Display` renders nothing (`I_3DSNativeMenuFrozen`). OPTIONS is one screen with four tabs, the `Legend*Options` menus of the game patch's MENUDEF (L/R switch them in its ZScript `LegendSplitOptionMenu`). A menu the renderer does not know falls back to the older route (`DrawNativeMenuBottomFrame`: the engine draws it on the top canvas and it is copied down); only the text keyboard still does.

**Frames.** OPTIONS -> VIDEO -> FRAMES (`lod3ds_frames`, `DFrameBuffer::FPSLimit`): AUTO draws at most 60 frames a second (the LCD's rate), LOCK 30 at most 30, NO SKIP is uncapped. The game logic always runs at 35 Hz and runs several tics before a frame when it is behind, so a slow frame is drawn late, never dropped. The FPS counter on the top screen and the PERFORMANCE box of the developer overlay show the same figure: the frames of the last whole second and their mean time. Under it the PERFORMANCE box splits that second's frames by who drew them: `3D GPU n CPU n` (the GPU world, or the CPU's canvas) and `2D GPU n CPU n` (the 2D recorded for the GPU, or rasterised by SoftPoly).

**Old 3DS / 2DS.** The game runs there since release/v0.2.5 (PLAN P4: the memory, music and speed work); the start-up screen that turned them away (`allow-old3ds.txt` / `force-old3ds.txt`) is gone. `no-audio.txt` in the data folder (debug builds) still starts without audio.

**A smaller memory mode than asked for.** A console sometimes starts the game with less application memory than the RSF asks for (#27: a New 3DS in 64 MB instead of 124, `startup.log`: `app_total=67108864`); reopening it from HOME keeps it, only powering the console off and on restores it, and loading a map then runs out of memory. So before anything loads, a console below its own mode (124 MB on the New 3DS family, 80 MB on the Old 3DS / 2DS, where the game runs in 80) gets a top-screen message with both sizes and, after 5 s (A / START: at once, B: leave), restarts the console straight into the game in its full mode (`NS_RebootToTitle`; `LowMemoryScreen`, `diagnostics_3ds.cpp`). That start does not go through HOME, so every system module has to be in the RSF's `Dependency` list: with a short list the Old 2DS froze on a black screen. HOME is not running after it either, until the player presses HOME: quitting from inside the game then restarts the console, which ends in HOME (`I_3DSLeaveWithoutHome`, at the end of `main`; `leaving: ...` lines in `startup.log`), instead of a black screen. If NS refuses, the whole console restarts (`APT_HardwareResetAsync`) and the player opens the game again. It tries once: `memory-restart.txt` in the data folder marks the restart, and a console that comes back still low, refuses it or runs the 3DSX from the Homebrew Launcher gets the old message, to power it off and on. `startup.log` gets a `low-memory-restart-...` line for each step and `low-memory-screen` for the old message. A debug build shows it when `force-low-memory.txt` exists in the data folder (once: the file is removed, as the screen comes before the game's FTP server).

**Languages.** OPTIONS -> VIDEO -> LANGUAGE sets GZDoom's `language` cvar: `auto` (SYSTEM, the 3DS system language), `en` or `es`. The port's own text is English in the source and goes through `Tr("ENGLISH TEXT")`, which looks up `LOD_ENGLISH_TEXT` (letters and digits joined by `_`) in `language.csv`, added to the game pk3 by `platform/3ds/patches/legend-of-doom-3ds.patch`; with no row the English shows. MENUDEF labels and option texts are translated the same way when the native renderer draws them. To add a text: write it in English through `Tr()` (or as a MENUDEF label), add its row to the `language.csv` hunk of the game patch (Spanish in the last column, upper case) and fix the hunk's line count; `test_language_contract.py` fails while a `Tr("...")` literal has no Spanish row. The NES font has capitals only; lower case is drawn with them, and the Spanish capitals (Á É Í Ó Ú Ñ Ü ¿ ¡) are drawn in its style with the mark above the cell.

The game's own text is translated too. The NPCs' dialogue lives in Legend of Doom's compiled ACS (`NpcDialog` in `acs/lod.acs`), so the engine passes every ACS `Print`/`HudMessage` through `Tr()` (`src/playsim/p_acs.cpp`); its rows key on the English line the same way. Pickup messages, obituaries and level names are `$LOD_...` keys in the game patch (`Inventory.PickupMessage`, `Obituary`, ZMAPINFO `lookup`), with the English in the row's first column. The game's fonts (SMALLFNT, BIGFONT, ZeldFNT2) only hold characters 32-95; `platform/3ds/tools/spanish-game.py`, run by `build.sh` on the package before it is zipped, extends them to 255 with the Spanish letters drawn inside the cell (a six-row capital under a one-row mark: FON2 has a single height) and each lower-case or accented letter mapped to its capital. The same step draws the Spanish variants of the two pages with English text in the picture, the story (`ZSTORY`) and the ending (`ENDR`), as `localized/textures/<NAME>.es.png`; GZDoom swaps them in while the language (or, for SYSTEM, the console's) is Spanish.

## Historical notes

The earlier version-by-version implementation notes are preserved in [history/README-before-v1.0.md](history/README-before-v1.0.md). The [August technical roadmap](../../docs/history/ROADMAP-2026-08-27.es.md), [v0.31 review](CODE-REVIEW-v031.es.md), [performance audit](PERFORMANCE-AUDIT.es.md) and versioned fix notes describe their original candidates and measurements. Use this guide and the published build manifest for the current release profile.
