"""Builds the Dantagger app against the installed Dantagger C++ library
(CMake is not installed on the lab PC; g++ is driven directly).

    python3 build.py                  # build/app/dantagger (portable copy in build/app/dist/)
    python3 build.py --install [--prefix DIR]     # + bin/dantagger, a desktop entry and the icon (default ~/.local)
    python3 build.py --uninstall [--prefix DIR]
    build/app/dantagger --selftest /tmp/dt-selftest   # the app against the simulated FPGA (screenshots)

The library is found through its dantagger.pc: --dantagger DIR or
$DANTAGGER_PREFIX (an install prefix, or a Dantagger source tree's build/
folder), else ~/.local, /usr/local, /usr.  Install it first, in the Dantagger
repository: python3 build.py --install.  No Python is needed.

Objects are cached in build/obj and rebuilt when their source, their flags or
any header (the app's, the library's) changed; third-party objects only when
their source did.  Flags: -O3 -march=x86-64-v3 (AVX2).  The PC is shared: -j
defaults to 2.
"""

import argparse
import concurrent.futures
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
BUILD = ROOT / "build"
TP = ROOT / "third_party"
IMGUI = TP / "imgui" / "1.90.9-docking"
IMPLOT = TP / "implot" / "0.16"
GLFW = TP / "glfw" / "3.4"
PFD = TP / "portable-file-dialogs" / "0.1.0"
APP = sorted((ROOT / "app").glob("*.cpp"))
WARN = ["-Wall", "-Wextra"]
MIN_LIBRARY = (0, 3, 0)   # the oldest Dantagger library this app builds against

LIB = {}   # the library: version, include_dirs, lib_dirs, libs, pc (filled by find_library)
_newest_header = None


def find_library(explicit):
    env = explicit or os.environ.get("DANTAGGER_PREFIX", "")
    prefixes = [pathlib.Path(env).expanduser()] if env else [
        pathlib.Path.home() / ".local", pathlib.Path("/usr/local"), pathlib.Path("/usr")]
    for p in prefixes:
        pc = p / "lib" / "pkgconfig" / "dantagger.pc"
        if pc.exists():
            break
    else:
        raise SystemExit("Dantagger library not found (no lib/pkgconfig/dantagger.pc in "
                         + ", ".join(str(p) for p in prefixes)
                         + "). Install it first: python3 build.py --install in the Dantagger repository "
                         "(https://github.com/dwsorensen/Dantagger); for another prefix: --dantagger DIR.")
    variables, fields = {}, {}
    expand = lambda v: re.sub(r"\$\{(\w+)\}", lambda m: variables.get(m.group(1), ""), v)
    for line in pc.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(\w[\w.]*)\s*=\s*(.*)$", line)
        if m:
            variables[m.group(1)] = expand(m.group(2))
        elif (m := re.match(r"^([\w.]+)\s*:\s*(.*)$", line)):
            fields[m.group(1)] = expand(m.group(2))
    version = tuple(int(x) for x in fields["Version"].split("."))
    if version < MIN_LIBRARY:
        raise SystemExit(f"the Dantagger library in {pc.parent.parent.parent} is {fields['Version']}; this app needs "
                         f"{'.'.join(map(str, MIN_LIBRARY))} or newer (update and reinstall the library)")
    cflags, libs = shlex.split(fields.get("Cflags", "")), shlex.split(fields.get("Libs", ""))
    LIB.update(version=fields["Version"], pc=pc,
               include_dirs=[f[2:] for f in cflags if f.startswith("-I")],
               lib_dirs=[f[2:] for f in libs if f.startswith("-L")],
               libs=[f for f in libs if f.startswith("-l")])
    print(f"Dantagger library {LIB['version']} ({pc})")


def newest_header():
    global _newest_header
    if _newest_header is None:
        hs = list((ROOT / "app").rglob("*.hpp"))
        for d in LIB.get("include_dirs", []):
            for sub in ("dantagger", "tdcctl", "au2ft601"):
                hs += list((pathlib.Path(d) / sub).glob("*.hpp"))
        _newest_header = max((h.stat().st_mtime for h in hs), default=0)
    return _newest_header


def compile_one(src, obj, flags, project=True):
    lang = "gcc" if src.suffix == ".c" else "g++"
    deps = max(src.stat().st_mtime, newest_header() if project else 0)
    flag_file = obj.with_suffix(".flags")
    if obj.exists() and obj.stat().st_mtime > deps and flag_file.exists() and flag_file.read_text() == " ".join(flags):
        return obj
    obj.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([lang, *flags, "-c", str(src), "-o", str(obj)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit(f"compile failed: {src}")
    if r.stderr.strip():
        sys.stderr.write(r.stderr)
    flag_file.write_text(" ".join(flags))
    return obj


def compile_all(sources, tag, flags, jobs, project=True):
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = [ex.submit(compile_one, s, BUILD / "obj" / tag / (s.stem + ".o"), flags, project) for s in sources]
        return [f.result() for f in futs]


def link(objs, out, extra):
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["g++", *[str(o) for o in objs], "-o", str(out), *extra], capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit(f"link failed: {out}")


def fonts_source():
    out = BUILD / "gen" / "fonts_data.cpp"
    srcs = [IMGUI / "fonts" / "Roboto-Medium.ttf", IMGUI / "fonts" / "Cousine-Regular.ttf"]
    if out.exists() and out.stat().st_mtime > max(s.stat().st_mtime for s in srcs):
        return out
    parts = ["// Generated by build.py from third_party/imgui/1.90.9-docking/fonts.\n#include <cstddef>\n"]
    for sym, src in zip(("roboto", "cousine"), srcs):
        data = src.read_bytes()
        parts.append(f"extern const unsigned char k_font_{sym}[] = {{{','.join(str(b) for b in data)}}};\n"
                     f"extern const std::size_t k_font_{sym}_size = {len(data)};\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(parts))
    return out


ICON = ROOT / "icon.png"   # the app's icon (user, 2026-10-22: this and future releases)
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def _png_rgba(path):
    """(width, height, RGBA bytes) of an 8-bit RGB/RGBA non-interlaced PNG, without Pillow."""
    import struct
    import zlib
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path} is not a PNG")
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or colour not in (2, 6) or interlace:
                raise SystemExit(f"{path}: only 8-bit RGB/RGBA non-interlaced PNGs are supported without Pillow")
            bpp = 3 if colour == 2 else 4
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    stride = w * bpp
    out = bytearray(w * h * 4)
    prev = bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                p_ = a + b - c
                pa, pb, pc = abs(p_ - a), abs(p_ - b), abs(p_ - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        for x in range(w):
            o = (y * w + x) * 4
            out[o:o + 3] = line[x * bpp:x * bpp + 3]
            out[o + 3] = line[x * bpp + 3] if bpp == 4 else 255
        prev = line
    return w, h, bytes(out)


def _box_resize(w, h, px, n):
    """Area-average resize of RGBA `px` (w x h) to n x n."""
    def axis(size):
        s = size / n
        spans = []
        for i in range(n):
            a, b = i * s, (i + 1) * s
            spans.append([(k, min(b, k + 1) - max(a, k)) for k in range(int(a), min(size, int(b) + 1)) if min(b, k + 1) > max(a, k)])
        return spans, s
    xs, sx = axis(w)
    ys, sy = axis(h)
    rows = []   # horizontal pass: h rows of n pixels
    for y in range(h):
        base = y * w * 4
        row = []
        for spans in xs:
            acc = [0.0, 0.0, 0.0, 0.0]
            for k, wt in spans:
                o = base + k * 4
                for c in range(4):
                    acc[c] += px[o + c] * wt
            row.append([v / sx for v in acc])
        rows.append(row)
    out = bytearray(n * n * 4)
    for j, spans in enumerate(ys):
        for i in range(n):
            acc = [0.0, 0.0, 0.0, 0.0]
            for k, wt in spans:
                for c in range(4):
                    acc[c] += rows[k][i][c] * wt
            o = (j * n + i) * 4
            out[o:o + 4] = bytes(min(255, int(v / sy + 0.5)) for v in acc)
    return bytes(out)


def icon_source():
    """build/gen/icon_data.cpp: the icon at ICON_SIZES as RGBA arrays (window icons)."""
    out = BUILD / "gen" / "icon_data.cpp"
    if out.exists() and out.stat().st_mtime > max(ICON.stat().st_mtime, pathlib.Path(__file__).stat().st_mtime):
        return out
    images = {}
    try:
        from PIL import Image
        img = Image.open(ICON).convert("RGBA")
        for n in ICON_SIZES:
            images[n] = img.resize((n, n), Image.LANCZOS).tobytes()
    except ImportError:   # pure Python: decode once, then shrink step by step
        w, h, px = _png_rgba(ICON)
        for n in sorted(ICON_SIZES, reverse=True):
            px = _box_resize(w, h, px, n)
            w = h = n
            images[n] = px
    parts = ["// Generated by build.py from icon.png (the app icon).\n#include <cstddef>\n"]
    for n in ICON_SIZES:
        parts.append(f"static const unsigned char k_icon_{n}[] = {{{','.join(str(b) for b in images[n])}}};\n")
    parts.append(f"extern const int k_icon_count = {len(ICON_SIZES)};\n")
    parts.append("extern const int k_icon_sizes[] = {" + ", ".join(str(n) for n in ICON_SIZES) + "};\n")
    parts.append("extern const unsigned char* const k_icon_pixels[] = {" + ", ".join(f"k_icon_{n}" for n in ICON_SIZES) + "};\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(parts))
    return out


def build_app(jobs):
    glfw_src = [GLFW / "src" / f"{f}.c" for f in (
        "context", "init", "input", "monitor", "platform", "vulkan", "window", "egl_context", "osmesa_context",
        "null_init", "null_monitor", "null_window", "null_joystick", "posix_module", "posix_time", "posix_thread",
        "posix_poll", "x11_init", "x11_monitor", "x11_window", "xkb_unicode", "glx_context", "linux_joystick")]
    glfw = compile_all(glfw_src, "glfw", ["-O2", "-D_GLFW_X11", "-D_DEFAULT_SOURCE", f"-I{GLFW / 'include'}"], jobs,
                       project=False)
    gui_src = [IMGUI / f"{f}.cpp" for f in ("imgui", "imgui_draw", "imgui_tables", "imgui_widgets")] + [
        IMGUI / "backends" / "imgui_impl_glfw.cpp", IMGUI / "backends" / "imgui_impl_opengl3.cpp",
        IMPLOT / "implot.cpp", IMPLOT / "implot_items.cpp"]
    gui = compile_all(gui_src, "imgui", ["-std=c++17", "-O2", f"-I{IMGUI}", f"-I{IMPLOT}", f"-I{GLFW / 'include'}"],
                      jobs, project=False)
    base = ["-std=c++17", "-O3", "-march=x86-64-v3", "-pthread", "-DNDEBUG", *WARN,
            *[f"-I{d}" for d in LIB["include_dirs"]]]
    inc = [f"-isystem{p}" for p in (IMGUI, IMGUI / "backends", IMPLOT, GLFW / "include", PFD)] + [f"-I{ROOT / 'app'}"]
    app = compile_all(APP, "app", base + inc + ["-Wpedantic", "-Wconversion"], jobs)
    fonts = compile_all([fonts_source(), icon_source()], "app_gen", ["-std=c++17", "-O1"], 2, project=False)
    out = BUILD / "app" / "dantagger"
    # $ORIGIN first: the portable copy in dist/ carries the libraries beside it.
    rpath = ":".join(["$ORIGIN", *LIB["lib_dirs"]])
    link(app + fonts + gui + glfw, out,
         [*[f"-L{d}" for d in LIB["lib_dirs"]], *LIB["libs"], f"-Wl,-rpath,{rpath}", "-pthread", "-ldl", "-lm"])
    dist = BUILD / "app" / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out, dist / "dantagger")
    for d in LIB["lib_dirs"]:   # the library and FTDI's beside the copy (same Linux and libstdc++ needed)
        for name in ("libdantagger.so", "libftd3xx.so"):
            p = pathlib.Path(d) / name
            if p.exists():
                real = p.resolve()
                target = dist / (subprocess.run(["readelf", "-d", str(real)], capture_output=True, text=True).stdout
                                 .split("Library soname: [")[1].split("]")[0] if name == "libdantagger.so" else name)
                shutil.copy2(real, target)
    print(f"built {out.relative_to(ROOT)} (portable copy in {dist.relative_to(ROOT)}/)")
    return out


def default_prefix():
    return pathlib.Path.home() / ".local"


DESKTOP = """[Desktop Entry]
Type=Application
Name=Dantagger
Comment=TDC board measurements
Exec={exe}
Icon=dantagger
Terminal=false
Categories=Science;Education;
StartupWMClass=Dantagger
"""


def install(prefix):
    prefix = prefix.expanduser().resolve()
    manifest = prefix / "share" / "dantagger-app" / "install-manifest.txt"
    if manifest.exists():
        uninstall(prefix, quiet=True)
    files = []

    def put(src, dst, mode):
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.is_symlink() or dst.exists():
            dst.unlink()
        shutil.copy2(src, dst)
        dst.chmod(mode)
        files.append(dst)

    exe = prefix / "bin" / "dantagger"
    put(BUILD / "app" / "dantagger", exe, 0o755)
    put(ICON, prefix / "share" / "icons" / "hicolor" / "256x256" / "apps" / "dantagger.png", 0o644)
    desktop = prefix / "share" / "applications" / "dantagger.desktop"
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(DESKTOP.format(exe=exe))
    files.append(desktop)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("".join(f"{f}\n" for f in files))
    print(f"installed the Dantagger app into {prefix}: {exe} (+ desktop entry and icon)")


def uninstall(prefix, quiet=False):
    prefix = prefix.expanduser().resolve()
    manifest = prefix / "share" / "dantagger-app" / "install-manifest.txt"
    if not manifest.exists():
        raise SystemExit(f"no Dantagger app installation in {prefix} (no {manifest})")
    n = 0
    for line in manifest.read_text().splitlines():
        f = pathlib.Path(line)
        if f.is_symlink() or f.exists():
            f.unlink()
            n += 1
    manifest.unlink()
    try:
        manifest.parent.rmdir()
    except OSError:
        pass
    if not quiet:
        print(f"removed the Dantagger app from {prefix} ({n} files)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dantagger", default="", help="the library's prefix (default $DANTAGGER_PREFIX, ~/.local, ...)")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--prefix", type=pathlib.Path, default=default_prefix(), help="install prefix (default ~/.local)")
    ap.add_argument("-j", type=int, default=2, help="parallel compiles (the PC is shared; default 2)")
    args = ap.parse_args()
    if args.uninstall:
        uninstall(args.prefix)
        return
    find_library(args.dantagger)
    build_app(args.j)
    if args.install:
        install(args.prefix)


if __name__ == "__main__":
    main()
