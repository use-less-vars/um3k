#!/usr/bin/env python3
"""Render the "waves exploration" visual set from an existing ``emfit.vis/2`` dump.

WHAT THIS IS
    A renderer, and nothing else. It reads ONE already-dumped field volume, draws
    one y-cut animation (the pulse travelling along the strip), one x-cut
    animation (the cross-section at the load plane) and a handful of stills, and
    burns an "unvalidated" banner into every image it writes. It runs no solver,
    loads no mask, fits nothing, and extracts no S-parameter. The fields it draws
    are the fields the solver dumped; nothing here re-derives or checks them.

WHAT THESE IMAGES ARE NOT
    Not a physics result, not quotable, not validated. The banner burned into
    every frame says so, and ``README.md`` beside the outputs says so at length.

USAGE
    python3 scripts/render_waves_exploration.py \
        --npz artifacts/reference_sim_volume.npz \
        --outdir artifacts/waves_exploration

CONVENTIONS REUSED, NOT INVENTED HERE
    * ``cmap="RdBu_r"`` with a symmetric ``vmin=-p, vmax=+p`` scale, and the
      extent taken from the dump's own mm axis vectors --
      ``evidence/termination/render_fields.py``, ``scripts/export_playback_video.py``.
    * the viewer's step sentence ``Step {step} / {max_step} (Stride {stride})``
      with ``max_step = steps.max()`` -- ``scripts/export_playback_video.py``
      (``STEP_FMT`` / ``max_step_of``); the denominator is the last step the
      record actually reaches, so a numerator can never exceed it.
    * symmetric colour limits from the 99.5th percentile of |field| over the
      frames actually drawn -- ``scripts/export_playback_video.py:default_clim``.
    * ONE npz member at a time: ``np.load`` members are lazy, so the whole file
      is never materialised (peak memory stays near a single 2-D plane).

DETERMINISM
    No timestamp, no hostname, no random seed, no ``tight_layout``. Colour limits
    are a percentile of the drawn frames, so they are fixed by the input; the same
    npz and the same arguments give the same bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

# --------------------------------------------------------------------------
# the banner: reproduced VERBATIM, as one unwrapped line, in every image.
# The figure width below is what makes that fit at a legible size; the text is
# never broken, shrunk below BANNER_PT, or paraphrased.
BANNER = (
    "UNVALIDATED - visual exploration only. S-parameters are not yet quotable until "
    "C12 closes and C9 passes. These fields are correct as computed by the solver; "
    "the numbers extracted from them are not yet certified."
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_NPZ = "artifacts/reference_sim_volume.npz"
DEFAULT_OUTDIR = "artifacts/waves_exploration"
DEFAULT_STRUCTURES = "structures.json"

CMAP = "RdBu_r"
DPI = 100
FIG_W_IN = 16.0       # wide enough for the unwrapped banner at BANNER_PT
BANNER_PT = 7.5
PROV_PT = 7.0
BODY_PT = 7.8
CLIM_PCT = 99.5
FOOTER_H_IN = 0.62    # inches reserved for the banner + provenance band
INFO_BAND_MARGIN = 0.035  # figure fractions of clear space kept above that band

# y-cut animation window. 720 covers the whole propagating epoch of the run this
# set was built from, and is justified by measured field content (README):
# injection ~step 75-180, first load arrival ~step 325, reflection back at the
# port ~step 476, second bounce at the load ~step 650. Past ~step 720 the plane
# is ring-down (max |Ez| under 10 V/m against a 150 V/m peak) and animating it
# would be 1680 frames of an empty picture. The step label states the real
# denominator (2400), so the truncation is visible in the image itself.
DEFAULT_YCUT_HI = 720
DEFAULT_YCUT_STRIDE = 8
DEFAULT_YCUT_FPS = 15
DEFAULT_XCUT_STRIDE = 20
DEFAULT_XCUT_FPS = 12
DEFAULT_STILL_STEPS = (151, 251, 331, 476, 1200)
DEFAULT_XCROP_MM = 6.0


# --------------------------------------------------------------------------
# small utilities
def sha256_file(path, chunk=1 << 20):
    """sha256 of a file, read in fixed blocks (the dump is 40 MB)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def window_indices(steps, lo, hi, stride):
    """Indices of the frames whose recorded step is in ``[lo, hi]``, every ``stride``.

    Indexing starts at ``lo`` and steps by ``stride`` in RECORDED-STEP space, not
    in frame space, so the selection means the same thing whatever decimation the
    dump itself used on that axis.
    """
    if stride < 1:
        raise ValueError("stride must be >= 1")
    return [i for i, s in enumerate(np.asarray(steps).ravel().tolist())
            if lo <= int(s) <= hi and (int(s) - lo) % stride == 0]


def symmetric_clim(reader, indices, pct=CLIM_PCT):
    """Symmetric colour limits from the ``pct`` percentile of |field| over drawn frames."""
    vals = np.concatenate([np.abs(np.asarray(reader(i), dtype=np.float64)).ravel()
                           for i in indices])
    peak = float(np.percentile(vals, pct))
    if not np.isfinite(peak) or peak <= 0.0:
        peak = 1.0
    return -peak, peak


def step_sentence(step, max_step, stride):
    """The viewer's grammar, copied: ``Step s / m (Stride k)``.

    ``scripts/export_playback_video.py`` refuses to render a numerator above its
    own denominator; so does this.
    """
    step, max_step, stride = int(step), int(max_step), int(stride)
    if not 1 <= step <= max_step:
        raise ValueError(f"step {step} outside 1..{max_step}: refusing to render "
                         f"a step label whose numerator exceeds its denominator")
    return f"Step {step} / {max_step} (Stride {stride})"


def panel_rect(box, fig_w_in, fig_h_in, data_aspect):
    """Fit an equal-aspect panel into ``box`` (figure fractions), anchored left.

    Done by hand rather than with ``aspect="equal"`` + ``adjustable="box"`` so the
    axes box is known BEFORE the figure is drawn: the colourbar rect depends on it
    and nothing is allowed to move between frames.
    """
    bx, by, bw, bh = box
    avail_w, avail_h = bw * fig_w_in, bh * fig_h_in
    if avail_w * data_aspect <= avail_h:
        pw, ph = avail_w, avail_w * data_aspect
    else:
        pw, ph = avail_h / data_aspect, avail_h
    py = by + (bh - ph / fig_h_in) / 2.0
    return [bx, py, pw / fig_w_in, ph / fig_h_in]


# --------------------------------------------------------------------------
# provenance
def structures_entry(structures_path, npz_path):
    """The ``structures.json`` entry whose ``field_dump.path`` is this npz, or None."""
    p = Path(structures_path)
    if not p.is_file():
        return None
    doc = json.loads(p.read_text(encoding="utf-8"))
    target = str(npz_path)
    for entry in doc.get("structures", []):
        fd = entry.get("field_dump") or {}
        if fd.get("path") and str(fd["path"]) == target:
            return entry
    return None


def provenance_lines(npz_rel, n_bytes, digest, array_key, shape_desc,
                     entry, n_frames, nt, nsteps, script_rel):
    """The two footer lines under the banner. Derived from the record, not typed in."""
    line1 = (f"source: {npz_rel} | {n_bytes} B | sha256 {digest} | "
             f"array {array_key} {shape_desc}")
    if entry is None:
        status = "no structures.json entry names this file"
        sid = "-"
        mismatch = "-"
    else:
        sid = entry.get("id", "-")
        mismatch = str(bool(entry.get("mismatch", False))).lower()
        status = str(entry.get("status", ""))
    full = (n_frames == nt == nsteps)
    steps_word = ("full length: %d frames = nt %d = nsteps %d, no partial-step record"
                  % (n_frames, nt, nsteps)) if full else (
                  "PARTIAL: %d frames vs nt %d / nsteps %d" % (n_frames, nt, nsteps))
    line2 = (f"structures.json entry '{sid}' ({status}): mismatch={mismatch}; "
             f"{steps_word} | script: {script_rel}")
    return [line1, line2]


# --------------------------------------------------------------------------
# figure scaffolding
def build_figure(figsize, footer_lines):
    """A white figure with the banner band at the bottom and the banner in it."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    fig = plt.figure(figsize=figsize, dpi=DPI, facecolor="white")
    footer_frac = FOOTER_H_IN / figsize[1]
    band = Rectangle((0.0, 0.0), 1.0, footer_frac, transform=fig.transFigure,
                     facecolor="#efefef", edgecolor="#7f7f7f", linewidth=0.8,
                     zorder=0.0, clip_on=False)
    fig.add_artist(band)

    # banner on top, the provenance lines immediately below it
    lines = list(footer_lines)
    if not lines or lines[0] != BANNER:
        lines = [BANNER] + lines
    rest = lines[1:]
    slots = [0.185, 0.015] if len(rest) <= 2 else [
        0.185 - i * 0.085 for i in range(len(rest))]
    layout = [(lines[0], 0.415, BANNER_PT)] + [
        (text, y, PROV_PT) for text, y in zip(rest, slots)]
    arts = []
    for text, y_in, size in layout:
        arts.append(fig.text(0.006, y_in / figsize[1], text, fontsize=size,
                             family="monospace", color="#101010",
                             ha="left", va="bottom", zorder=1.0))
    return fig, footer_frac, arts


def check_footer(fig, footer_frac, arts, info_arts=()):
    """Fail loudly if any banner line would be clipped or spill out of its band."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    w_px, h_px = fig.canvas.get_width_height()
    band_top = footer_frac * h_px
    for art in arts:
        bb = art.get_window_extent(renderer)
        if bb.x0 < 0 or bb.x1 > w_px or bb.y0 < 0 or bb.y1 > band_top:
            raise RuntimeError(
                "footer text does not fit the figure (clipped banner): "
                f"x0={bb.x0:.1f} x1={bb.x1:.1f} y0={bb.y0:.1f} y1={bb.y1:.1f}; "
                f"figure {w_px}x{h_px}px, band top {band_top:.1f}px; "
                f"text starts {art.get_text()[:48]!r}. Widen the figure or raise "
                f"FOOTER_H_IN - do not shrink the banner.")
    # nothing informational may reach into the band: the band is the banner's alone.
    info_bottom = None
    for art in info_arts:
        bb = art.get_window_extent(renderer)
        info_bottom = bb.y0 if info_bottom is None else min(info_bottom, bb.y0)
        if bb.x0 < 0 or bb.x1 > w_px or bb.y0 < band_top or bb.y1 > h_px:
            raise RuntimeError(
                "info text intrudes into the footer band: "
                f"x0={bb.x0:.1f} x1={bb.x1:.1f} y0={bb.y0:.1f} y1={bb.y1:.1f}; "
                f"figure {w_px}x{h_px}px, band top {band_top:.1f}px; text starts "
                f"{art.get_text()[:48]!r}. Shorten the caption or move the block "
                f"up - the band carries the banner and its provenance only.")
    return {"figure_px": [w_px, h_px], "band_top_px": round(band_top, 1),
            "info_bottom_px": None if info_bottom is None else round(info_bottom, 1),
            "footer_text_px": [[round(a.get_window_extent(renderer).x1, 1),
                                round(a.get_window_extent(renderer).y1, 1)] for a in arts]}


def style_axes(ax, xlabel, ylabel):
    ax.tick_params(labelsize=7, length=2.5, pad=1.5)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    for spine in ax.spines.values():
        spine.set_linewidth(0.7)


def info_block(fig, lines, x=0.720, y_top=0.86, dy=0.049, size=BODY_PT):
    """A static text block in the right-hand column. Returns the text artists.

    The pitch is compressed when the block is long enough that the default one
    would push its last line into the footer band: the block's lowest line is
    kept ``INFO_BAND_MARGIN`` above the band top. It refuses to compress below
    the height of a line rather than let two lines overlap.
    """
    band_top_frac = FOOTER_H_IN / float(fig.get_figheight())
    y_bottom = band_top_frac + INFO_BAND_MARGIN
    if len(lines) > 1:
        dy = min(dy, (y_top - y_bottom) / (len(lines) - 1))
    if dy * fig.get_figheight() * DPI < size * 1.28:
        raise RuntimeError(
            f"info block does not fit above the footer band: {len(lines)} lines at "
            f"{size} pt need {dy * fig.get_figheight() * DPI:.1f} px of pitch, a "
            f"{size} pt line is {size * 1.28:.1f} px. Shorten the caption lines or "
            f"widen the right-hand column - do not overlap the banner.")
    arts = []
    for k, line in enumerate(lines):
        arts.append(fig.text(x, y_top - k * dy, line, fontsize=size,
                             family="monospace", color="#222222",
                             ha="left", va="top"))
    return arts


def gif_frame_converter():
    """RGB frame -> P frame against ONE adaptive palette, so colour is stable.

    The palette is fixed by the first frame drawn and reused for every later
    frame: per-frame palettes make the colour field shimmer between frames even
    where the field itself did not change. Converting each frame immediately also
    keeps peak memory near one RGB frame plus the saved P frames, instead of
    holding every RGB frame at once.
    """
    from PIL import Image

    dither_none = getattr(getattr(Image, "Dither", Image), "NONE", 0)
    state = {"ref": None}

    def convert(rgb):
        if state["ref"] is None:
            state["ref"] = Image.fromarray(rgb).convert(
                "P", palette=Image.ADAPTIVE, colors=255)
            return state["ref"]
        return Image.fromarray(rgb).quantize(palette=state["ref"], dither=dither_none)

    return convert


def save_gif(images, path, fps):
    """Write already-quantised P frames as an animated GIF."""
    images[0].save(path, format="GIF", save_all=True, append_images=images[1:],
                   duration=max(1, int(round(1000.0 / float(fps)))), loop=0,
                   optimize=True, disposal=1)
    return len(images)


# --------------------------------------------------------------------------
# renderers
def render_ycut_gif(npz, out, args, geom, footer_lines):
    """Animate ``ez_ycut`` over the propagating epoch."""
    import matplotlib.pyplot as plt

    data = npz[args.ycut_array]
    steps = np.asarray(npz["frame_index"]).astype(np.int64)
    t_ns = np.asarray(npz["t_ns"], dtype=np.float64)
    xs, zs = geom["xs"], geom["zs"]

    idx = window_indices(steps, args.ycut_lo, args.ycut_hi, args.ycut_stride)
    if len(idx) < 2:
        raise ValueError("y-cut window selects fewer than two frames")
    lo, hi = symmetric_clim(lambda i: data[i], idx)
    max_step = int(steps.max())
    extent = [float(xs[0]), float(xs[-1]), float(zs[0]), float(zs[-1])]

    figsize = (FIG_W_IN, 5.4)
    fig, footer_frac, arts = build_figure(figsize, footer_lines)
    ax, cax, rect = _panel(fig, [0.035, 0.20, 0.60, 0.66], figsize,
                           (extent[3] - extent[2]) / (extent[1] - extent[0]))
    # AXIS ORDER: the dump stores ``ez_ycut`` as (frame, x, z) -- axis 1 is the
    # 62-sample propagation axis x (0..24.4 mm), axis 2 is the 22-sample z axis.
    # ``imshow`` puts row index 0 on the VERTICAL axis, so the plane is transposed
    # for drawing: ``.T`` puts x on the horizontal axis where ``extent[0:2]`` says
    # it is, and z on the vertical axis matching ``extent[2:4]``.
    im = ax.imshow(data[idx[0]].T, origin="lower", extent=extent, aspect="equal",
                   cmap=CMAP, vmin=lo, vmax=hi, interpolation="nearest")
    _marks(ax, geom, extent)
    style_axes(ax, "x [mm]  along the line  (port %.1f, load %.1f)"
               % (geom["port_x"], geom["load_x"]), "z [mm]  grid normal")
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Ez [V/m]", fontsize=8)
    cb.ax.tick_params(labelsize=7)
    label = fig.text(0.035, 0.895, "", fontsize=10, family="monospace",
                     color="#111111", ha="left", va="bottom")
    info = info_block(fig, _ycut_info(geom, lo, hi, len(idx), args))
    check_footer(fig, footer_frac, arts, info)

    convert = gif_frame_converter()
    images = []
    for k, i in enumerate(idx):
        im.set_data(data[i].T)
        label.set_text("%s   t = %.1f ps   frame %d / %d"
                       % (step_sentence(steps[i], max_step, args.ycut_stride),
                          t_ns[i] * 1000.0, k + 1, len(idx)))
        fig.canvas.draw()
        images.append(convert(np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()))
    n = save_gif(images, out, args.ycut_fps)
    width, height = images[0].size
    plt.close(fig)
    return {"path": out, "kind": "gif", "frames": n, "fps": args.ycut_fps,
            "width": width, "height": height,
            "steps": [int(steps[i]) for i in idx], "stride": args.ycut_stride,
            "clim": [lo, hi], "array": args.ycut_array}


def render_xcut_gif(npz, out, args, geom, footer_lines):
    """Animate one x-cut plane: the cross-section perpendicular to the line."""
    import matplotlib.pyplot as plt

    data = npz[args.xcut_array]
    steps = np.asarray(npz["frame_index_xcut"]).astype(np.int64)
    ymm, zmm = geom["ys"], geom["zs"]
    t_ns = np.asarray(npz["t_ns"], dtype=np.float64)
    centre = geom["strip_centre_mm"]
    y_lo, y_hi = centre - args.xcrop_mm, centre + args.xcrop_mm
    rows = np.where((ymm >= y_lo) & (ymm <= y_hi))[0]
    if rows.size < 2:
        raise ValueError("x-cut y-window selects fewer than two rows")

    idx = window_indices(steps, args.xcut_lo, args.xcut_hi, args.xcut_stride)
    if len(idx) < 2:
        raise ValueError("x-cut window selects fewer than two frames")
    lo, hi = symmetric_clim(lambda i: data[i][rows, :], idx)
    max_step = int(steps.max())
    extent = [float(ymm[rows[0]]), float(ymm[rows[-1]]),
              float(zmm[0]), float(zmm[-1])]

    figsize = (FIG_W_IN, 5.4)
    fig, footer_frac, arts = build_figure(figsize, footer_lines)
    ax, cax, rect = _panel(fig, [0.035, 0.20, 0.60, 0.66], figsize,
                           (extent[3] - extent[2]) / (extent[1] - extent[0]))
    # AXIS ORDER: ``ez_xcut_*`` is (frame, y, z) -- axis 1 is the 212-sample y axis
    # (index 106 = y 42.4 mm is where the field lives, see README), axis 2 is the
    # 22-sample z axis. Same transpose as the y-cut: y on the horizontal axis,
    # z on the vertical.
    im = ax.imshow(data[idx[0]][rows, :].T, origin="lower", extent=extent,
                   aspect="equal", cmap=CMAP, vmin=lo, vmax=hi,
                   interpolation="nearest")
    style_axes(ax, "y [mm]  transverse  (strip centre %.1f; window %.1f-%.1f of %.1f)"
               % (centre, y_lo, y_hi, float(ymm[-1])), "z [mm]  grid normal")
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Ez [V/m]", fontsize=8)
    cb.ax.tick_params(labelsize=7)
    label = fig.text(0.035, 0.895, "", fontsize=10, family="monospace",
                     color="#111111", ha="left", va="bottom")
    info = info_block(fig, _xcut_info(geom, lo, hi, len(idx), args, y_lo, y_hi,
                                     rows.size))
    check_footer(fig, footer_frac, arts, info)

    convert = gif_frame_converter()
    images = []
    for k, i in enumerate(idx):
        im.set_data(data[i][rows, :].T)
        label.set_text("%s   t = %.1f ps   frame %d / %d"
                       % (step_sentence(steps[i], max_step, args.xcut_stride),
                          np.asarray(t_ns[i]) * 1000.0, k + 1, len(idx)))
        fig.canvas.draw()
        images.append(convert(np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()))
    n = save_gif(images, out, args.xcut_fps)
    width, height = images[0].size
    plt.close(fig)
    return {"path": out, "kind": "gif", "frames": n, "fps": args.xcut_fps,
            "width": width, "height": height,
            "steps": [int(steps[i]) for i in idx], "stride": args.xcut_stride,
            "clim": [lo, hi], "array": args.xcut_array,
            "y_window_mm": [float(y_lo), float(y_hi)]}


def render_ycut_still(npz, out, step, args, geom, footer_lines):
    """One still of ``ez_ycut`` at one recorded step, with a colourbar."""
    import matplotlib.pyplot as plt

    data = npz[args.ycut_array]
    steps = np.asarray(npz["frame_index"]).astype(np.int64)
    t_ns = np.asarray(npz["t_ns"], dtype=np.float64)
    xs, zs = geom["xs"], geom["zs"]
    hits = np.where(steps == int(step))[0]
    if hits.size != 1:
        raise ValueError(f"step {step} does not occur exactly once in frame_index")
    i = int(hits[0])
    clim = args._ycut_clim
    extent = [float(xs[0]), float(xs[-1]), float(zs[0]), float(zs[-1])]

    figsize = (FIG_W_IN, 5.4)
    fig, footer_frac, arts = build_figure(figsize, footer_lines)
    ax, cax, rect = _panel(fig, [0.035, 0.20, 0.60, 0.66], figsize,
                           (extent[3] - extent[2]) / (extent[1] - extent[0]))
    # same transpose as render_ycut_gif: ``ez_ycut`` is (frame, x, z)
    im = ax.imshow(data[i].T, origin="lower", extent=extent, aspect="equal",
                   cmap=CMAP, vmin=clim[0], vmax=clim[1], interpolation="nearest")
    _marks(ax, geom, extent)
    style_axes(ax, "x [mm]  along the line  (port %.1f, load %.1f)"
               % (geom["port_x"], geom["load_x"]), "z [mm]  grid normal")
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Ez [V/m]", fontsize=8)
    cb.ax.tick_params(labelsize=7)
    fig.text(0.035, 0.895,
             "%s   t = %.1f ps   still, not animated"
             % (step_sentence(steps[i], int(steps.max()), geom["dump_stride"]),
                t_ns[i] * 1000.0),
             fontsize=10, family="monospace", color="#111111", ha="left", va="bottom")
    info = info_block(fig, _ycut_info(
        geom, clim[0], clim[1], None, args,
        extra=f"peak |Ez| here = {float(np.abs(data[i]).max()):.2f} V/m"))
    check_footer(fig, footer_frac, arts, info)
    fig.canvas.draw()
    fig.savefig(out, dpi=DPI, format="png",
                metadata={"Software": None,
                          "Description": "\n".join(
                              [BANNER] + [t for t in list(footer_lines)[:2] if t != BANNER])})
    width, height = fig.canvas.get_width_height()
    plt.close(fig)
    return {"path": out, "kind": "png", "frames": 1, "width": int(width),
            "height": int(height), "steps": [int(step)], "clim": list(clim),
            "array": args.ycut_array, "t_ps": round(float(t_ns[i]) * 1000.0, 2)}


# --------------------------------------------------------------------------
# geometry / annotation helpers
def _panel(fig, box, figsize, data_aspect):
    rect = panel_rect(box, figsize[0], figsize[1], data_aspect)
    ax = fig.add_axes(rect)
    cax = fig.add_axes([rect[0] + rect[2] + 0.012,
                        rect[1] + 0.10 * rect[3], 0.010, 0.80 * rect[3]])
    return ax, cax, rect


def _marks(ax, geom, extent):
    """Thin guides at the dump's own recorded port and load positions."""
    for x, name in ((geom["port_x"], "port"), (geom["load_x"], "load")):
        ax.axvline(x, color="#404040", linestyle=":", linewidth=0.9, alpha=0.75)
        ax.text(x + 0.15, extent[3] - 0.35, "%s %.1f" % (name, x),
                fontsize=6, color="#303030", ha="left", va="top")


def _ycut_info(geom, lo, hi, n_frames, args, extra=None):
    lines = [
        "ez_ycut: a y-cut plane (x-z), i.e. a side view along the strip",
        "plane index j_cut = %d  ->  y = %.1f mm" % (geom["j_cut"], geom["strip_centre_mm"]),
        "domain x %.1f mm, y %.1f mm, z %.1f mm" % (geom["x_mm"][-1], geom["y_mm"][-1],
                                                    geom["z_mm"][-1]),
        "cell %.2f mm | dt %.4f ps | nt %d" % (geom["cell_mm"], geom["dt_ps"], geom["nt"]),
        "port x = %.1f mm | load x = %.1f mm | load %.0f ohm"
        % (geom["port_x"], geom["load_x"], geom["load_ohm"]),
        "colour: +/- %.1f V/m, symmetric, p%.1f of drawn frames"
        % (hi, CLIM_PCT),
        "",
        "x and z extents are the dump's own mm axis vectors",
        "(x_mm, z_mm), not cells relabelled as physics.",
        "",
        "guides are dotted: the dump's port_x_mm and load_x_mm",
        "extent runs centre-to-centre, so it is 1 cell shorter",
        "than the physical domain in each direction.",
    ]
    if n_frames is not None:
        lines.append("")
        lines.append("frames drawn: %d, every %d steps, steps %d-%d"
                     % (n_frames, args.ycut_stride, args.ycut_lo, args.ycut_hi))
        lines.append("the remaining steps %d-%d are ring-down and are"
                     % (args.ycut_hi + 1, geom["nt"]))
        lines.append("deliberately not animated (see README).")
    if extra:
        lines.append("")
        lines.append(extra)
    return lines


def _xcut_info(geom, lo, hi, n_frames, args, y_lo, y_hi, n_rows):
    lines = [
        "ez_xcut_near: a plane of constant x at %.1f mm," % geom["xcut_near_mm"],
        "i.e. %.1f mm past the dump's load at %.1f mm -" % (geom["xcut_near_mm"] - geom["load_x"],
                                                           geom["load_x"]),
        "the cross-section at the load plane.",
        "",
        "plane spans y (transverse) and z (grid normal).",
        "domain y 0.0-%.1f mm, z 0.0-%.1f mm" % (geom["y_mm"][-1], geom["z_mm"][-1]),
        "cells spanned by this plane: %d (y) x %d (z)" % (geom["y_mm"].size, geom["z_mm"].size),
        "",
        "CROP: y limited to %.1f-%.1f mm (%d of %d rows)"
        % (y_lo, y_hi, n_rows, geom["y_mm"].size),
        "around the strip centre %.1f mm. The full y extent is"
        % geom["strip_centre_mm"],
        "mostly empty; the largest |Ez| outside this band, over",
        "every frame of this array, is %.2f V/m against this"
        % geom["xcut_outside_max"],
        "array's peak %.2f V/m. See README." % geom["xcut_peak"],
        "",
        "cell %.2f mm | dt %.4f ps | nt %d" % (geom["cell_mm"], geom["dt_ps"], geom["nt"]),
        "this cut-plane record stops at step %d, not %d"
        % (geom["xcut_last_step"], geom["nt"]),
        "",
        "colour: +/- %.1f V/m, symmetric, p%.1f of drawn frames" % (hi, CLIM_PCT),
        "",
        "frames drawn: %d, every %d steps, steps %d-%d"
        % (n_frames, args.xcut_stride, args.xcut_lo, args.xcut_hi),
    ]
    return lines


def read_geometry(npz, args):
    """Every number that reaches an axis label or a caption, read from the dump."""
    xs = np.asarray(npz["x_mm"], dtype=np.float64)
    ys = np.asarray(npz["y_mm"], dtype=np.float64)
    zs = np.asarray(npz["z_mm"], dtype=np.float64)
    geom = {
        "xs": xs, "ys": ys, "zs": zs,
        "x_mm": xs, "y_mm": ys, "z_mm": zs,
        "j_cut": int(npz["j_cut"]),
        "dump_stride": int(npz["dump_stride"]) if "dump_stride" in npz else 1,
        "cell_mm": float(npz["cell_m"]) * 1e3,
        "dt_ps": float(npz["dt_s"]) * 1e12,
        "nt": int(npz["nt"]),
        "port_x": float(npz["port_x_mm"]),
        "load_x": float(npz["load_x_mm"]),
        "load_ohm": float(npz["load_ohm"]),
        "xcut_near_mm": float(npz["xcut_near_mm"]),
        "xcut_far_mm": float(npz["xcut_far_mm"]),
    }
    geom["strip_centre_mm"] = float(ys[geom["j_cut"]])
    # the x-cut record's own limits, and how much the y crop actually hides
    xcut = npz[args.xcut_array]
    xsteps = np.asarray(npz["frame_index_xcut"]).astype(np.int64)
    geom["xcut_last_step"] = int(xsteps.max())
    geom["xcut_peak"] = float(np.abs(xcut).max())
    rows_out = np.ones(ys.size, dtype=bool)
    centre = geom["strip_centre_mm"]
    keep = (ys >= centre - args.xcrop_mm) & (ys <= centre + args.xcrop_mm)
    rows_out[keep] = False
    geom["xcut_outside_max"] = float(np.abs(xcut[:, rows_out, :]).max())
    return geom


# --------------------------------------------------------------------------
def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--npz", default=DEFAULT_NPZ, help="field dump (default: %(default)s)")
    p.add_argument("--outdir", default=DEFAULT_OUTDIR, help="output dir (default: %(default)s)")
    p.add_argument("--structures", default=str(REPO_ROOT / DEFAULT_STRUCTURES),
                   help="structures.json used for the provenance line "
                        "(default: %(default)s)")
    p.add_argument("--ycut-array", default="ez_ycut", help="y-cut member (default: %(default)s)")
    p.add_argument("--xcut-array", default="ez_xcut_near",
                   help="x-cut member (default: %(default)s)")
    p.add_argument("--ycut-lo", type=int, default=1, help="first drawn step (default: %(default)s)")
    p.add_argument("--ycut-hi", type=int, default=DEFAULT_YCUT_HI,
                   help="last drawn step (default: %(default)s)")
    p.add_argument("--ycut-stride", type=int, default=DEFAULT_YCUT_STRIDE,
                   help="steps between drawn y-cut frames (default: %(default)s)")
    p.add_argument("--ycut-fps", type=int, default=DEFAULT_YCUT_FPS,
                   help="y-cut GIF frames per second (default: %(default)s)")
    p.add_argument("--xcut-lo", type=int, default=1, help="first drawn step (default: %(default)s)")
    p.add_argument("--xcut-hi", type=int, default=DEFAULT_YCUT_HI,
                   help="last drawn step (default: %(default)s)")
    p.add_argument("--xcut-stride", type=int, default=DEFAULT_XCUT_STRIDE,
                   help="steps between drawn x-cut frames (default: %(default)s)")
    p.add_argument("--xcut-fps", type=int, default=DEFAULT_XCUT_FPS,
                   help="x-cut GIF frames per second (default: %(default)s)")
    p.add_argument("--xcrop-mm", type=float, default=DEFAULT_XCROP_MM,
                   help="half-width of the y window drawn on the x-cut plane, mm "
                        "(default: %(default)s; see README and the caption)")
    p.add_argument("--stills", default=",".join(str(s) for s in DEFAULT_STILL_STEPS),
                   help="comma-separated recorded steps to draw as PNG "
                        "(default: %(default)s)")
    return p.parse_args(argv)


def main(argv=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: F401  (backend must be set first)

    args = parse_args(argv)
    npz_path = Path(args.npz)
    outdir = Path(args.outdir)
    if not npz_path.is_file():
        raise SystemExit(f"[waves] npz not found: {npz_path}")
    outdir.mkdir(parents=True, exist_ok=True)

    npz_rel = npz_path.as_posix()
    script_rel = "scripts/" + Path(__file__).name
    n_bytes = npz_path.stat().st_size
    digest = sha256_file(npz_path)
    entry = structures_entry(args.structures, npz_rel)
    plt.rcParams["font.family"] = "monospace"

    products = []
    with np.load(npz_path, allow_pickle=False) as npz:
        for key in (args.ycut_array, "frame_index", "t_ns", "x_mm", "y_mm", "z_mm",
                    args.xcut_array, "frame_index_xcut"):
            if key not in npz:
                raise SystemExit(f"[waves] {npz_rel} has no member {key!r}")
        geom = read_geometry(npz, args)

        schema_doc = str(npz["schema"]) if "schema" in npz else None
        n_frames = int(npz[args.ycut_array].shape[0])
        nt = int(npz["nt"])
        nsteps = int(npz["nsteps"]) if "nsteps" in npz else nt
        shape_desc = "x".join(str(s) for s in npz[args.ycut_array].shape) + \
            " " + str(npz[args.ycut_array].dtype)
        footer = provenance_lines(npz_rel, n_bytes, digest, args.ycut_array,
                                  shape_desc, entry, n_frames, nt, nsteps, script_rel)
        for line in footer:
            if len(line) > 240:
                raise RuntimeError(f"provenance line too long to fit at {PROV_PT}pt: {len(line)}")

        # one colour scale for every y-cut image, taken from the y-cut GIF frames
        ycut_idx = window_indices(np.asarray(npz["frame_index"]).astype(np.int64),
                                  args.ycut_lo, args.ycut_hi, args.ycut_stride)
        args._ycut_clim = symmetric_clim(lambda i: npz[args.ycut_array][i], ycut_idx)

        products.append(render_ycut_gif(npz, outdir / "ez_ycut_propagation.gif",
                                        args, geom, footer))
        products.append(render_xcut_gif(npz, outdir / "ez_xcut_near_x20.4mm.gif",
                                        args, geom, footer))
        for step in [int(s) for s in args.stills.split(",") if s.strip()]:
            products.append(render_ycut_still(
                npz, outdir / f"ez_ycut_still_step{step:04d}.png", step, args,
                geom, footer))

    # ------------------------------------------------------------------
    # MANIFEST.json: everything a reader needs to reproduce and to distrust us
    for p in products:
        p["path"] = Path(p["path"]).name
        p["bytes"] = (outdir / p["path"]).stat().st_size
        p["sha256"] = sha256_file(outdir / p["path"])
    manifest = {
        "schema": "waves_exploration/1",
        "what_this_is": ("renders of ONE pre-existing emfit.vis/2 field dump. "
                         "No solver was run, nothing was fitted, no S-parameter "
                         "was extracted. Not a validated result; not quotable."),
        "banner": BANNER,
        "script": script_rel,
        "regenerate": (f"python3 {script_rel} --npz {npz_rel} --outdir {outdir.as_posix()}"),
        "source": {
            "path": npz_rel,
            "bytes": n_bytes,
            "sha256": digest,
            "npz_members_used": [args.ycut_array, "frame_index", "t_ns",
                                 args.xcut_array, "frame_index_xcut",
                                 "x_mm", "y_mm", "z_mm", "cell_m", "dt_s", "nt",
                                 "nsteps", "j_cut", "port_x_mm", "load_x_mm",
                                 "load_ohm", "xcut_near_mm", "xcut_far_mm"],
            "schema": schema_doc,
            "structures_json_entry": None if entry is None else {
                "id": entry.get("id"),
                "status": entry.get("status"),
                "mismatch": bool(entry.get("mismatch", False)),
                "run": (entry.get("field_dump") or {}).get("run"),
            },
        },
        "frame_range": {
            "ycut": {"steps": [args.ycut_lo, args.ycut_hi], "stride": args.ycut_stride,
                     "n_frames": len(products[0]["steps"]), "fps": args.ycut_fps},
            "xcut": {"steps": [args.xcut_lo, args.xcut_hi], "stride": args.xcut_stride,
                     "n_frames": len(products[1]["steps"]), "fps": args.xcut_fps},
            "stills": [int(s) for s in args.stills.split(",") if s.strip()],
            "dump_nt": int(geom["nt"]), "xcut_last_step": int(geom["xcut_last_step"]),
        },
        "outputs": products,
        "geometry_mm": {
            "x": [float(geom["xs"][0]), float(geom["xs"][-1])],
            "y": [float(geom["ys"][0]), float(geom["ys"][-1])],
            "z": [float(geom["zs"][0]), float(geom["zs"][-1])],
            "cell_mm": geom["cell_mm"], "port_x_mm": geom["port_x"],
            "load_x_mm": geom["load_x"], "j_cut": geom["j_cut"],
            "strip_centre_y_mm": geom["strip_centre_mm"],
            "xcut_near_mm": geom["xcut_near_mm"], "xcut_far_mm": geom["xcut_far_mm"],
        },
        "xcut_crop": {
            "y_window_mm": products[1]["y_window_mm"],
            "max_abs_ez_outside_window_v_per_m": geom["xcut_outside_max"],
            "array_peak_abs_ez_v_per_m": geom["xcut_peak"],
        },
    }
    (outdir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                         encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "outputs"} | {
        "outputs": [{kk: vv for kk, vv in p.items() if kk != "steps"} for p in products],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
