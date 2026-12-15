"""Headless proof that the ANIMATION page's |E| volume layer says what it claims.

REAL, not simulated: ``run_web_vis`` boots for real (state, controller, every
``@ctrl.set(...)`` is the shipped decorator, the plotter is the page's own
``pyvista.Plotter``) and the handler exercised below is the object the page's
``NEXT >>`` button calls.  ``_draw_volume_layer`` is a closure inside
``run_web_vis``, so it is read out of the live closure cells - the function run
here IS the function the button runs, closed over the SHIPPED ``handles``,
``page`` and ``plotter``, not a copy and not a re-implementation.

DOUBLED: the OpenGL / client-push boundary only - ``pyvista.Plotter.render`` and
``update`` on the view ``plotter_ui`` returns.  This image has no EGL, no
libOSMesa and no X server, so a real ``render()`` segfaults the interpreter.
Everything that decides what is in the scene (``add_volume``, ``add_mesh``,
``remove_actor``, the mapper's ``scalar_range``) is the real thing, which is what
lets these tests read the colour range OFF THE ACTOR rather than off a promise.

THE DUMP: a synthetic ``emfit.vis/2`` file whose ``e_abs_volume`` is saved on a
DELIBERATELY IRREGULAR step axis (``e_abs_volume_step_index = [1, 3, 7, 11]`` at
``e_abs_volume_stride = 3``) and whose frames differ by a factor 1e6 in
amplitude.  Both are chosen so a wrong implementation is visible, not merely
different: ``step // stride`` and the recorded step axis disagree at two of the
four frames, and a per-frame colour range differs from the whole-recording one
by three decades.
"""
from __future__ import annotations

import contextlib
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "server")):
    if _p not in sys.path:
        # the same two entries tests/test_poc_playback.py adds, so `import
        # poc_app` resolves from server/poc_app.py
        sys.path.insert(0, _p)

# In this image pyvista/trame/vtk live in the repo's own venv (its bin/python is
# broken, the site-packages tree is not).  Inert where they are installed
# normally.
_VENV_SITE = REPO_ROOT / ".venv" / "lib" / "python3.12" / "site-packages"
if _VENV_SITE.is_dir() and str(_VENV_SITE) not in sys.path:
    sys.path.append(str(_VENV_SITE))

pytest.importorskip("pyvista", reason="the volume layer is drawn with pyvista")
pytest.importorskip("trame.app", reason="trame serves the page")
pytest.importorskip(
    "trame.ui.vuetify3", reason="trame.ui.vuetify3 is what run_web_vis builds"
)

import poc_app as app  # noqa: E402  (after the importorskip guards)
import trame.app as trame_app  # noqa: E402  (ditto; trame.app is guarded above)
import trame_server.core as trame_server  # noqa: E402  (where Server.start lives)

#: The pristine callables, captured at import before anything here has patched
#: them.  The teardown check below compares against these by IDENTITY.
PRISTINE_GET_SERVER = trame_app.get_server
PRISTINE_SERVER_START = trame_server.Server.start

@pytest.fixture(scope="module", autouse=True)
def _the_volume_layer_is_on():
    """Opt this module in to the |E| layer it exists to test.

    ``SHOW_VOLUME_LAYER_DEFAULT`` (server/poc_app.py:892) keeps the 3-D |E|
    volume off the page by default: no volume, no cut sheets, no |E| bar and no
    |E| half of the step counter.  Every draw asserted below is an assertion
    ABOUT that layer, so the ONE thing this module needs is the layer turned on
    - the switch's own opt-in clause, monkeypatched for the whole module so it
    also covers the ``scope="module"`` boots.  Not one assertion moves.
    """
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(app, "SHOW_VOLUME_LAYER_DEFAULT", True)
        yield


#: id(server) -> (server, the instance-level ``start`` it had before we booted),
#: so the teardown check can look inside the very instance the page used.
_BOOTED_SERVERS: dict = {}

#: The animation's own axes.  ``frame_index`` is what the volume's step axis is
#: mapped THROUGH, so it is the array the two mappings under test disagree on.
NT, NX, NY, NZ, NT_X = 4, 8, 6, 5, 3
FRAME_INDEX = (0, 3, 6, 9)
FRAME_INDEX_XCUT = (0, 9, 18)

#: The recorded |E| volume axis: four samples of a 12-step run, saved every 3rd
#: step.  Irregular on purpose (``1, 3, 7, 11`` - the 5th and 6th steps were
#: never written), so ``step // 3`` and this array answer differently.
VOLUME_STEPS = (1, 3, 7, 11)
VOLUME_STRIDE = 3

#: The stored |E| frame whose peak is 1e3 above the rest, and the one 1e6 below
#: it.  BOTH are frames the player can actually HOLD, which is what keeps the two
#: colour-range branches reachable from a drawable position: a stored sample is
#: on screen from its capture until the next one, so the position axis this dump
#: runs (steps 0, 3, 6, 9) holds samples 0, 1, 1 and 2 of the recorded axis
#: (1, 3, 7, 11) - the last capture at or before the step, never the next.  The
#: quiet sample is therefore 2 (captured at step 7, held at the last position,
#: step 9), while sample 3 was captured at step 11, past the end of the film: no
#: position can honestly show it.
LOUD_FRAME = 1
QUIET_FRAME = 2

FPS = 25
TRIGGER_NAME = "step_fwd"

#: A SECOND dump whose |E| volume is saved every 15th step, so the FIVE
#: consecutive frame-slider positions 0..4 (steps 2, 5, 8, 11, 14) all map onto
#: ONE stored volume frame and every draw after the first is a CACHE HIT.
#: The steps are deliberately not ``index + 1``: the volume layer's step mapping
#: is a lookup through ``frame_index``, and a mapping that hardcoded ``index + 1``
#: would answer 1, 2, 3, 4, 5 here - wrong on every one of these positions.
BUCKET_NT = 6
BUCKET_FRAME_INDEX = (2, 5, 8, 11, 14, 17)
BUCKET_DUMP_STRIDE = 3
BUCKET_VOLUME_STEPS = (2, 17)
BUCKET_VOLUME_STRIDE = 15


class _Stop(Exception):
    """Unwinds ``run_web_vis`` just before it enters the event loop."""


def _payload(*, with_volume: bool) -> dict:
    """A minimal ``emfit.vis/2`` dump, the field set tests/test_poc_playback.py uses.

    ``with_volume=False`` is the same file minus the three ``e_abs_volume*`` keys:
    the shape ``load_vis`` reads as "this dump carries no volume", which is the
    normal case (only a run asked for with ``--volume-stride`` writes one).
    """
    rng = np.random.default_rng(0)
    payload = {
        "schema": app.VIS_SCHEMA,
        "ez_ycut": rng.normal(size=(NT, NX, NZ)),
        "ez_xcut_near": rng.normal(size=(NT_X, NY, NZ)),
        "ez_xcut_far": rng.normal(size=(NT_X, NY, NZ)),
        "t_ns": np.arange(NT) * 1e-3,
        "frame_index": np.array(FRAME_INDEX),
        "frame_index_xcut": np.array(FRAME_INDEX_XCUT),
        "x_mm": np.linspace(0.0, 7.0, NX),
        "y_mm": np.linspace(-1.0, 1.0, NY),
        "z_mm": np.linspace(0.0, 2.0, NZ),
        "nx": np.array(NX),
        "ny": np.array(NY),
        "nz": np.array(NZ),
        "nt": np.array(NT),
        "nt_x": np.array(NT_X),
        "dt_s": np.array(1e-13),
        "cell_m": np.array(1e-5),
        "j_cut": np.array(3),
        "dump_stride": np.array(VOLUME_STRIDE),
        "nsteps": np.array(12),
        "f_ref_hz": np.array(1e10),
        "f_pulse_hz": np.array(1e10),
        "xcut_near_mm": np.array(1.0),
        "xcut_far_mm": np.array(5.0),
        "port_x_mm": np.array(0.5),
        "load_x_mm": np.array(6.5),
        "substrate_h_mm": np.array(0.5),
        "strip_w_mm": np.array(1.0),
        "eps_r": np.array(10.0),
        "v_analytic_m_s": np.array(1.5e8),
        "v_measured_m_s": np.array(1.5e8),
        "t_traverse_ns": np.array(0.05),
        "v_measured_reliable": np.array(1.0),
        "velocity_note": np.array("probe"),
    }
    if with_volume:
        # |E| on the NODE grid, (n, nx, ny, nz) - see load_vis's validation.
        volume = np.abs(rng.normal(size=(len(VOLUME_STEPS), NX, NY, NZ))) * 1e-3
        volume[LOUD_FRAME] *= 1e3
        volume[QUIET_FRAME] *= 1e-6
        payload["e_abs_volume"] = volume.astype(np.float32)
        payload["e_abs_volume_step_index"] = np.array(VOLUME_STEPS, dtype=int)
        payload["e_abs_volume_stride"] = np.array(VOLUME_STRIDE)
    return payload


def _bucket_payload() -> dict:
    """``_payload``'s dump, with ONE volume bucket spanning five slider positions.

    ``e_abs_volume_step_index = (2, 17)`` at ``e_abs_volume_stride = 15`` means
    the steps 2..16 are all shown by stored volume frame 0, so five CONSECUTIVE
    frame-slider positions (``frame_index = 2, 5, 8, 11, 14``) share one cache
    key.  That is the shape ``--volume-stride`` produces on a real run, and it
    is the only shape in which the layer's early-return path is taken at all.
    """
    payload = _payload(with_volume=False)
    rng = np.random.default_rng(1)
    payload["nt"] = np.array(BUCKET_NT)
    payload["t_ns"] = np.arange(BUCKET_NT) * 3e-3
    payload["ez_ycut"] = rng.normal(size=(BUCKET_NT, NX, NZ))
    payload["frame_index"] = np.array(BUCKET_FRAME_INDEX)
    payload["dump_stride"] = np.array(BUCKET_DUMP_STRIDE)
    payload["nsteps"] = np.array(BUCKET_FRAME_INDEX[-1] + 1)
    volume = np.abs(rng.normal(size=(len(BUCKET_VOLUME_STEPS), NX, NY, NZ))) * 1e-3
    payload["e_abs_volume"] = volume.astype(np.float32)
    payload["e_abs_volume_step_index"] = np.array(BUCKET_VOLUME_STEPS, dtype=int)
    payload["e_abs_volume_stride"] = np.array(BUCKET_VOLUME_STRIDE)
    return payload


def _foreign_get_server_holders() -> list:
    """Loaded modules holding a ``get_server`` that is not the real one.

    ``trame_pyvista.ui`` and ``trame_pyvista.ui.base_viewer`` do ``from trame.app
    import get_server`` when they are first imported - which happens inside a
    boot - and go on calling that cached name.  Whatever a previous module left
    in those names is what this boot would resolve through.
    """
    holders = []
    for mod in list(sys.modules.values()):
        held = getattr(mod, "get_server", None)
        if held is not None and held is not PRISTINE_GET_SERVER:
            holders.append(mod)
    return holders


def _boot(
    tmp_path: Path, *, with_volume: bool, payload: dict | None = None
) -> SimpleNamespace:
    """Run ``run_web_vis`` up to the point it would call ``server.start``.

    Same recipe as artifacts/verify_wd.py and tests/test_poc_playback.py: let
    the page build its server for real, and make ``start`` raise so the event
    loop is never entered.  The server object is not hunted for separately: it
    is whatever ``start`` was called on.

    WHY the double goes on the CLASS and not on ``trame.app.get_server``: this
    page reaches the server through ``trame_pyvista.ui.get_viewer``, and that
    module does ``from trame.app import get_server`` at ITS import time - which
    lands on the first boot here - then calls that cached reference forever
    after.  A fake installed on the module attribute is therefore out of reach
    of this function: ``trame_pyvista`` keeps it, hands it back on every later
    boot, re-installs its stop-double on the shared server AFTER the caller has
    installed its own, and the caller's ``contextlib.suppress(_Stop)`` is a
    different module's ``_Stop`` so it has to miss it.  That is how a double
    left here used to break tests/test_poc_playback.py from the outside.
    ``Server.start`` is resolved on the class at call time, so one patch covers
    every server object and every cached reference, and it is undone
    unconditionally on the way out.
    """
    payload = _payload(with_volume=with_volume) if payload is None else payload
    path = tmp_path / ("volume.npz" if with_volume else "no_volume.npz")
    np.savez(path, **payload)
    info = app.load_vis(path)

    stopped: list = []

    def _no_start(*_a, **_k):
        stopped.append(True)
        raise _Stop()

    srv = trame_app.get_server()
    #: Whatever another module left parked on the instance before we booted, put
    #: back untouched on the way out.
    shadow = vars(srv).get("start")

    # pytest's own MonkeyPatch: everything ``setattr`` touched is put back when
    # the block exits, exception or not.  The ``monkeypatch`` fixture is not
    # usable here because ``volume_page`` is module-scoped and boots from this
    # helper.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(trame_server.Server, "start", _no_start)
        # Third-party modules bind ``get_server`` at THEIR import time and call
        # that name forever after (``trame_pyvista.ui`` and its ``base_viewer``
        # both do).  A module that booted the page before this one can leave its
        # own ``get_server`` double cached there, and that double would install
        # ITS stop-double mid-boot, over the top of ours.  Point them at the real
        # accessor for the duration; MonkeyPatch puts each one back.
        for holder in _foreign_get_server_holders():
            patch.setattr(holder, "get_server", PRISTINE_GET_SERVER)
        # An INSTANCE attribute shadows the class attribute, and a module that
        # booted the page before this one may still have its own stop-double
        # parked there - the class double would then never be reached and ITS
        # ``_Stop``, which the ``suppress`` below cannot know, would escape.
        # Doubling the instance as well covers that; MonkeyPatch puts back the
        # object it found.
        patch.setattr(srv, "start", _no_start)
        with contextlib.suppress(_Stop):
            app.run_web_vis(info, "127.0.0.1", 8999, fps=FPS)

    # MonkeyPatch memorised the INSTANCE attribute with ``getattr``, i.e. through
    # the MRO: what it recorded for ``srv`` was the CLASS double installed just
    # above, and its undo wrote that back onto the instance once the class was
    # restored - leaving ``srv.start`` doubled forever, because an INSTANCE
    # attribute shadows the restored class member.  Put the instance back exactly
    # as it was found, which normally means not having a ``start`` at all.
    if shadow is None:
        vars(srv).pop("start", None)
    else:
        srv.start = shadow

    assert stopped, (
        "run_web_vis never reached server.start(): it returned early (missing "
        "web dependency) so the volume layer was never built"
    )
    _BOOTED_SERVERS[id(srv)] = (srv, shadow)
    return _live(srv)


@pytest.fixture(autouse=True)
def _nothing_is_left_patched():
    """Fail HERE, in the module that leaked, not two files later.

    The trame server is process-wide and ``trame_pyvista.ui`` calls a
    ``get_server`` reference it cached at import, so anything still doubled
    when a test here ends follows the page into the next module: that is
    exactly how a stop-double left on ``start`` made the page raise this
    module's ``_Stop`` inside tests/test_poc_playback.py, where nothing could
    catch it.  Identity comparison against the references captured at import.
    """
    yield
    assert trame_app.get_server is PRISTINE_GET_SERVER, (
        "trame.app.get_server was left patched by a test in this module; the "
        "page - and trame_pyvista.ui, which caches its own reference to it - "
        "would keep calling the double in every later module"
    )
    assert trame_server.Server.start is PRISTINE_SERVER_START, (
        "trame_server.Server.start is still doubled after the test; every "
        "later module that boots the page would raise this module's _Stop"
    )
    for srv, shadow in _BOOTED_SERVERS.values():
        assert vars(srv).get("start") is shadow, (
            "a stop-double was left as an INSTANCE attribute on the shared "
            f"trame server {srv!r}: it shadows Server.start for every later "
            "module and does not go away with this one"
        )


def _closure_cells(fn) -> dict:
    cells = getattr(fn, "__closure__", None) or ()
    return dict(zip(fn.__code__.co_freevars, [c.cell_contents for c in cells]))


def _registered_trigger(ctrl, name):
    """The raw function registered by ``@ctrl.set(name)`` on the live controller."""
    holder = getattr(ctrl, name, None)
    assert holder is not None, (
        f"the controller exposes no {name!r} trigger; the NEXT button binding is "
        "not registered, so there is nothing for the browser to call"
    )
    fn = getattr(holder, "func", holder)  # ControllerFunction -> the function
    fn = getattr(fn, "func", fn)
    assert callable(fn), f"{name!r} unwrapped to a non-callable: {fn!r}"
    return fn


def _live(srv) -> SimpleNamespace:
    """The live page objects, read out of the shipped closures.

    ``_draw_volume_layer`` is not reachable by name from outside - it is a
    closure inside ``run_web_vis`` - so it is taken from ``_show``'s cells (the
    trigger's own cells hand over ``_show``), and its cells then hand over the
    page dict, the plotter and ``handles`` it actually uses.  Each of those is
    the object the page runs with; nothing here builds a stand-in.
    """
    show = _closure_cells(_registered_trigger(srv.controller, TRIGGER_NAME))["_show"]
    draw = _closure_cells(show)["_draw_volume_layer"]
    cells = _closure_cells(draw)
    for name in ("handles", "page", "plotter", "state"):
        assert name in cells, (
            f"_draw_volume_layer is not closed over {name!r} "
            f"(freevars: {sorted(cells)}) - cannot assert on the live layer"
        )
    return SimpleNamespace(
        draw=draw,
        show=show,
        trigger=_registered_trigger(srv.controller, TRIGGER_NAME),
        handles=cells["handles"],
        page=cells["page"],
        plotter=cells["plotter"],
        state=cells["state"],
        view=cells["handles"].get("view"),
    )


@contextlib.contextmanager
def _render_doubled():
    """``pyvista.Plotter.render`` doubled: this image has no OpenGL device.

    The draw COUNT is not what these tests assert, so a no-op is enough; every
    scene-building call around it (``add_volume``, ``add_mesh``,
    ``remove_actor``) stays the real one, which is what lets the assertions
    above read the colour range off the actor.
    """
    import pyvista

    real_render = pyvista.Plotter.render
    pyvista.Plotter.render = lambda self, *a, **k: None  # no OpenGL here
    try:
        yield
    finally:
        pyvista.Plotter.render = real_render


def _silence_view(live) -> None:
    """Stop the module pushing frames at a browser that is not there."""
    view = live.view
    if view is not None and hasattr(view, "update"):
        view.update = lambda *_a, **_k: None


def _layer_entry(live) -> dict:
    entry = live.handles.get("volume_layer")
    assert isinstance(entry, dict), (
        "the page recorded no volume_layer entry: the layer either never drew "
        f"(handles: {sorted(live.handles)}) or was dropped"
    )
    return entry


def _panel(live, axis: str) -> dict:
    """The layer's cut panel for one axis ("y" or "z"), out of its own list."""
    panels = _layer_entry(live)["panels"]
    for panel in panels:
        if panel["axis"] == axis:
            return panel
    raise AssertionError(
        f"the layer drew no {axis} cut panel "
        f"(panels: {sorted(one['axis'] for one in panels)})"
    )


def _panel_samples(live, axis: str) -> np.ndarray:
    """The samples the layer's ``axis`` panel is actually painted on, flattened.

    Read off the panel's OWN grid and in the order that grid stores them, so the
    comparisons that use it are against the picture, not a restated array.
    """
    grid = _panel(live, axis)["grid"]
    return np.asarray(grid.point_data[app.CUT_PANEL_SCALARS], dtype=float).ravel()


def _volume_actor(live):
    """The layer's one ``pyvista.Volume`` actor, which it no longer draws.

    The field layer draws two cut PANELS with ``add_mesh`` on ``ImageData``
    grids (``_build_field_layer``) and adds no volume at all, so this selector
    finds nothing to return.  Its only caller is ``_lattice_cell``, reached from
    one xfail's failure message, and the assertion below is left exactly as it
    was rather than rewritten here.
    """
    import pyvista

    actors = _layer_entry(live)["actors"]
    volumes = [actor for actor in actors if isinstance(actor, pyvista.Volume)]
    assert len(volumes) == 1, (
        "the layer drew "
        f"{len(volumes)} volume actors, expected exactly ONE: two volumes over "
        "one slab occlude each other, which _draw_volume_scene refuses"
    )
    return volumes[0]


def _scalar_ranges(live) -> set:
    """Every colour range the layer's actors are actually painted on."""
    ranges = set()
    for actor in _layer_entry(live)["actors"]:
        mapper = getattr(actor, "mapper", None)
        span = getattr(mapper, "scalar_range", None) if mapper is not None else None
        if span is not None:
            ranges.add(tuple(float(v) for v in span))
    return ranges


def _draw(live, index: int, mode: str = "ycut"):
    """Draw the layer for one frame slider position, forgetting the clim memo.

    ``handles`` is cleared first because the entry it holds is also the cache of
    the colour range (``_draw_volume_layer`` REUSES it while the source volume is
    the same object).  This test is about where that range is measured, so the
    cache is emptied on purpose: every call below re-measures, which is what a
    freshly loaded page does.
    """
    live.handles.pop("volume_layer", None)
    live.draw(index, mode)


@pytest.fixture(scope="module")
def volume_page(tmp_path_factory):
    """A page serving a dump that CARRIES an |E| volume, booted for real."""
    with _render_doubled():
        live = _boot(tmp_path_factory.mktemp("vol"), with_volume=True)
        _silence_view(live)
        assert live.page["info"]["e_abs_volume"] is not None, (
            "the fixture dump lost its |E| volume: nothing below would test the "
            "volume layer at all"
        )
        yield live


@pytest.fixture(scope="module")
def bucket_page(tmp_path_factory):
    """A page whose |E| volume buckets FIVE consecutive slider positions at once."""
    with _render_doubled():
        live = _boot(
            tmp_path_factory.mktemp("bucket"),
            with_volume=True,
            payload=_bucket_payload(),
        )
        _silence_view(live)
        assert live.page["info"]["e_abs_volume"] is not None, (
            "the bucket fixture dump lost its |E| volume: the cache-hit path "
            "below would never be taken"
        )
        yield live


@pytest.fixture
def no_volume_page(tmp_path_factory):
    """A page serving the same dump with every ``e_abs_volume*`` key absent."""
    with _render_doubled():
        live = _boot(tmp_path_factory.mktemp("novol"), with_volume=False)
        _silence_view(live)
        yield live


def test_the_volume_clim_is_the_whole_recording_not_the_frame(volume_page):
    """Every frame is painted on the range of the WHOLE clip, not its own.

    WHY this is the assertion and not "the colours look right": a range measured
    per frame renormalises each frame to its own peak, so the recorded decay -
    the whole point of an animation - is painted away, and each frame silently
    claims to fill the scale.  The dump here decays by 1e6 across the clip, so
    the two answers are three decades apart and cannot be confused.

    WHAT is painted now: the layer paints two cut PANELS, not a volume, so the
    range is read off both panels' own mappers.  Each panel is one window onto
    the same recording, so both must carry the recording's range - and both are
    drawn with the clim cache EMPTIED first, so the number read below is one
    this call measured, not one an earlier frame left behind.
    """
    live = volume_page
    volume = live.page["info"]["e_abs_volume"]
    peak = float(np.max(volume))
    whole = (peak * 1e-3, peak)
    assert app._volume_abs_global_clim(volume) == pytest.approx(whole, rel=1e-12), (
        "the resolver does not answer (peak * 1e-3, peak) over the whole volume, "
        "so the test's own expectation is wrong before the page is asked"
    )

    # The bite: on BOTH frames below, a per-frame range would be at least 100x
    # away from the whole-recording one.
    for frame in (0, 2):
        frame_peak = float(np.max(volume[frame]))
        assert frame_peak * 100.0 < peak, (
            f"volume frame {frame} peaks at {frame_peak!r} against a whole-clip "
            f"peak of {peak!r}: the two ranges are not far enough apart for this "
            "test to tell a per-frame clim from a global one"
        )

    for index in (0, 3):
        _draw(live, index)
        entry = _layer_entry(live)
        drawn = tuple(float(value) for value in entry["clim"])
        assert drawn == pytest.approx(whole, rel=1e-9), (
            f"frame slider {index} was painted on {drawn}, but the recording's "
            f"own range is {whole}: a range per frame paints the recorded decay "
            "away and makes every frame claim the top of the scale"
        )
        for axis in ("y", "z"):
            actor = _panel(live, axis)["actor"]
            panel_span = tuple(float(value) for value in actor.mapper.scalar_range)
            assert panel_span == pytest.approx(whole, rel=1e-9), (
                f"the {axis} cut panel of frame slider {index} is painted on "
                f"{panel_span}, but the recording's own range is {whole}: a "
                "range per frame paints the recorded decay away"
            )
            recorded = tuple(float(value) for value in entry["cut_clims"][axis])
            assert recorded == pytest.approx(whole, rel=1e-9), (
                f"the {axis} panel's recorded clim {recorded} is not the "
                f"recording's {whole}: the range the picture is graded on and "
                "the range the layer reports have parted"
            )


def test_both_cut_panels_are_painted_on_the_recordings_range(volume_page):
    """The two cut panels grade on the |E| VOLUME's range, not their own slice's.

    ``_draw_volume_layer`` resolves ONE range - the whole recording's, through
    ``_volume_abs_global_clim`` - and paints BOTH panels with it.  The rejected
    alternative is what ``build_cut_sheets`` does for the plane view: measure
    each sheet's samples and give each sheet its own range.  That is right for
    two independent planes and wrong here: the two panels are two windows onto
    ONE field, so a range per panel paints the same sample in two colours and
    invents a contrast between the cuts that the field does not have.

    The numbers below are read off the actors' own mappers, and each panel's own
    samples are peeked at too, so the dump is shown to decay far enough for a
    per-panel range to be a visible difference.
    """
    live = volume_page
    info = live.page["info"]
    volume = info["e_abs_volume"]
    peak = float(np.max(volume))
    whole = (peak * 1e-3, peak)

    _draw(live, 3)
    painted = _scalar_ranges(live)

    assert any(span == pytest.approx(whole, rel=1e-9) for span in painted), (
        "no actor of the layer is painted on the |E| volume's own range "
        f"{(whole[0], whole[1])}; the layer drew {sorted(painted)} - the clim "
        "the layer resolved never reached a panel"
    )

    for axis in ("y", "z"):
        actor = _panel(live, axis)["actor"]
        panel_span = tuple(float(value) for value in actor.mapper.scalar_range)
        assert panel_span == pytest.approx(whole, rel=1e-9), (
            f"the {axis} cut panel is painted on {panel_span}, not on the "
            f"recording's {whole}: the panel renormalises itself to its own "
            "slice, so one sample is two colours across the two windows"
        )
        # THE TRANSFORM ITSELF, not the title that names it: the bar reads
        # "|E| at the cuts [V/m] (Log)", and a title is a string a linear ramp
        # can wear while lying about the picture under it.  The log lives on the
        # LOOKUP TABLE - ``add_mesh(..., log_scale=True)`` forwards it to
        # ``LookupTable.SetScale`` - so the table is where it is read off.  It
        # has to be log, because ``whole`` above is a 60 dB window
        # (peak * 1e-3 .. peak): a linear ramp spends 99.9 % of ``turbo`` on
        # values within 3x of the peak and paints everything else black.
        # 1 == VTK_SCALE_LOG10
        assert int(actor.mapper.lookup_table.GetScale()) == 1, (
            f"the {axis} cut panel's lookup table is NOT log-scaled (GetScale "
            f"answers {int(actor.mapper.lookup_table.GetScale())}, and 1 is "
            f"VTK_SCALE_LOG10): the bar titled {app.CUT_BAR_TITLE!r} claims "
            f"(Log) over a linear ramp, so the {whole[0]!r} .. {whole[1]!r} "
            "60 dB window is painted linearly and 99.9 % of it lands in black"
        )
        # And the other half, the one a refactor that took ``np.log10`` of the
        # SAMPLES would break in silence: the table's range is still the DATA
        # window in V/m, so the tick labels are V/m values and not log units of
        # them.  A table ranged on the log of the field would tick 0 .. 2.2.
        table_span = tuple(
            float(value) for value in actor.mapper.lookup_table.GetRange()
        )
        assert table_span == pytest.approx(whole, rel=1e-9), (
            f"the {axis} cut panel's lookup table is ranged on {table_span}, "
            f"not on the data window {whole}: the bar says V/m, so a table "
            "ranged on log10 of the samples ticks in units nobody measured"
        )
        own_peak = float(np.max(_panel_samples(live, axis)))
        assert own_peak * 100.0 < whole[1], (
            f"the {axis} panel's own samples peak at {own_peak!r} against the "
            f"recording's {whole[1]!r}: a per-panel range would be within 100x "
            "of the recording's, so this dump cannot tell the two apart"
        )


def test_the_volume_frame_is_looked_up_not_step_over_stride(volume_page):
    """The slider's step is mapped through the RECORDED step axis, not divided.

    ``e_abs_volume`` holds every ``e_abs_volume_stride``-th step and records
    WHICH steps those are.  ``step // stride`` agrees with that array only while
    the cadence is complete and uniform; this dump's is neither, so the two
    answers differ at two of the four frames - and the test states both, so a
    regression to arithmetic fails here instead of quietly drawing a different
    slice of time.

    The panels are painted from the two captures BRACKETING the requested step
    (``shown`` names them and the weight between them), so what is asserted is
    which two captures those are AND that the samples really are a blend of
    them: one sample off each of the two, at the weight the entry reports.
    """
    live = volume_page
    volume = live.page["info"]["e_abs_volume"]

    def slice_of(frame: int, axis: str, panel: dict):
        """The recording's own samples for one panel at one STORED frame."""
        data = np.abs(np.asarray(volume[frame], dtype=float))
        if axis == "y":
            return data[:, panel["j"], :].ravel(order="F")
        return data[:, :, panel["k"]].ravel(order="F")

    cases = ((3, FRAME_INDEX[3], 2), (2, FRAME_INDEX[2], 1))
    for index, step, expected_frame in cases:
        assert step == FRAME_INDEX[index]
        assert step // VOLUME_STRIDE != expected_frame, (
            f"step {step} at stride {VOLUME_STRIDE} divides to "
            f"{step // VOLUME_STRIDE} and the recorded axis answers "
            f"{expected_frame}: this case cannot tell the two apart"
        )
        _draw(live, index)
        entry = _layer_entry(live)
        assert entry["step"] == step, (
            f"frame slider {index} read step {entry['step']} out of the dump's "
            f"frame_index, expected {step}"
        )
        assert entry["frame"] == expected_frame, (
            f"step {step} drew volume frame {entry['frame']}, but the last frame "
            f"recorded at or before step {step} is frame {expected_frame} "
            f"(steps {VOLUME_STEPS}); step // {VOLUME_STRIDE} answers "
            f"{step // VOLUME_STRIDE}, which is a different slice of time"
        )
        for axis in ("y", "z"):
            panel = _panel(live, axis)
            shown = panel["shown"]
            assert shown is not None, (
                f"the {axis} panel recorded no bracketing captures at all"
            )
            lower, upper, weight = shown
            assert (lower, upper) == (expected_frame, expected_frame + 1), (
                f"the {axis} panel blends captures {lower} and {upper} at step "
                f"{step}, but the recorded frame is {expected_frame}: the "
                "picture is blended across the wrong pair of captures"
            )
            assert 0.0 < weight < 1.0, (
                f"the {axis} panel's blend weight is {weight}: it is painted "
                "from a single capture, so the layer stutters between stored "
                "frames instead of moving with the sim time"
            )
            first = slice_of(lower, axis, panel)
            second = slice_of(upper, axis, panel)
            blended = first + (second - first) * weight
            on_panel = _panel_samples(live, axis)
            assert np.allclose(on_panel, blended, rtol=1e-6, atol=0.0), (
                f"the {axis} panel does not hold the blend of captures "
                f"{lower} and {upper} at {weight}, the weight the entry "
                "reports: the picture and the bookkeeping name different time"
            )


def test_a_cache_hit_still_reports_the_step_being_asked_for(bucket_page):
    """A CACHE HIT must still name the step the frame slider is asking for.

    ``_draw_volume_layer`` caches on ``(page, volume frame, load, port)``, and
    ONE stored volume frame covers a whole BUCKET of animation steps
    (``dump_stride * volume_stride`` of them).  So the early return is not an
    edge case - it is every frame of a recorded clip except one in a hundred -
    and ``step``, which names the SIM TIME this layer is showing, has to be
    rewritten on that path exactly as a rebuild would write it.

    The bug this pins: the entry kept the step of the FIRST draw in the bucket,
    so a readout fed from ``entry['step']`` froze while the animation advanced.
    The assertion is on the SECOND..FIFTH draw of one bucket, all reached
    through the early return; it fails on any implementation that returns
    before refreshing the field.
    """
    live = bucket_page
    info = live.page["info"]
    requested = [int(step) for step in info["frame_index"][:5]]
    assert requested == [2, 5, 8, 11, 14], requested

    # The premise, stated so a fixture change cannot make this test vacuous:
    # all five positions resolve to the SAME stored volume frame, so the draws
    # below are one rebuild followed by four cache hits.
    # OBSOLETE as written: this used to call ``_volume_frame_for_step``, which
    # no longer exists. The mapping is the timeline's volume layer, and its
    # sample-and-hold is the one and only answer to "which stored frame shows
    # at this step".
    layer = app._timeline_for(info).layer(app._timeline.VOLUME_LAYER)
    assert layer is not None, (
        "the dump carries an |E| volume, so the timeline must carry its axis"
    )
    frames = {layer.index_for(step) for step in requested}
    assert frames == {0}, (
        f"the five slider positions mapped to volume frames {sorted(frames)}, "
        "not to ONE bucket: the early-return path would never be taken"
    )
    for index, step in enumerate(requested):
        assert step != index + 1, (
            f"slider {index} happens to ask for step {index + 1}: a step mapping "
            "hardcoded to index + 1 would pass this case, so the dump cannot "
            "tell it from the real one"
        )

    # The cache is dropped ONCE, on purpose: ``_draw`` (used elsewhere) empties
    # it before every call, which is exactly the rebuild path and never this one.
    live.handles.pop("volume_layer", None)
    live.draw(0, "ycut")
    first = _layer_entry(live)
    assert first["step"] == requested[0], (
        f"the first draw of the bucket recorded step {first['step']!r}, expected "
        f"{requested[0]} (frame_index[0]); the rebuild path is wrong too"
    )

    for index in range(1, 5):
        live.draw(index, "ycut")
        entry = _layer_entry(live)
        assert entry is first, (
            f"slider {index} rebuilt the layer instead of hitting the cache (a "
            "new entry object): this test is about the early-return path"
        )
        assert entry["step"] == requested[index], (
            f"cache hit at slider {index} left entry['step'] = {entry['step']!r} "
            f"while the frame slider asks for step {requested[index]} "
            f"(frame_index[{index}]): a readout fed from this entry names the "
            f"step of the FIRST draw in the bucket ({requested[0]}) instead of "
            "the frame on screen"
        )


def test_a_dump_without_a_volume_is_left_as_it_was(no_volume_page):
    """No volume, no layer: the page is not touched at all.

    Most dumps carry no |E| volume (only ``--volume-stride`` writes one), so
    this is the normal path.  Its contract is negative - no actor, no memo, no
    bookkeeping entry - and the only way to test a negative is to compare the
    page against itself.
    """
    live = no_volume_page
    info = live.page["info"]
    assert info["e_abs_volume"] is None, (
        "the fixture dump carries a volume, so this is not the no-volume path"
    )

    before = list(live.plotter.actors)
    live.draw(0, "ycut")

    assert list(live.plotter.actors) == before, (
        "the layer drew an actor for a dump that carries no |E| volume "
        f"(before {len(before)} actors, after {len(live.plotter.actors)}): a "
        "picture of a field this run never recorded"
    )
    assert "volume_layer" not in live.handles, (
        f"a layer entry was recorded for a no-volume dump: "
        f"{sorted(live.handles)}"
    )
    assert info.get(app.VOLUME_ABS_KEY) is None, (
        "the |E| grid memo was seeded for a dump that carries no |E| volume; the "
        "cut sheets and the plane markers resolve their lattice through it and "
        "would now be sized from a frame that does not exist"
    )


def test_the_layer_cannot_grow_with_the_number_of_frames_watched(volume_page):
    """Eight frame steps leave the scene exactly the size it was.

    A rebuild per frame is deliberate (a frame IS a different image), but it must
    be a REPLACEMENT: the entry is dropped before the new one is built, and a
    redraw that lands on the frame already on screen rebuilds nothing.  If either
    half regressed, watching a clip would pile up one image per frame - and the
    last one to leave also removes exactly its own actors and nothing else.

    The drop takes the layer's BAR with it, and a bar is an actor on the
    plotter, so the scene left behind is the baseline minus the layer's own
    actors minus that one bar.
    """
    live = volume_page
    info = live.page["info"]
    volume = info["e_abs_volume"]
    live.handles.pop("volume_layer", None)
    live.draw(0, "ycut")

    baseline = len(live.plotter.actors)
    watched = []
    for _ in range(2 * NT):
        live.trigger()
        assert len(live.plotter.actors) == baseline, (
            f"the scene grew from {baseline} to {len(live.plotter.actors)} "
            f"actors after {len(watched) + 1} frame steps: the volume layer is "
            "not being replaced"
        )
        watched.append(_layer_entry(live)["frame"])
    assert len(set(watched)) >= 3, (
        f"the volume frame never changed over {len(watched)} steps "
        f"(frames seen: {sorted(set(watched))}): the actor count above is "
        "constant because nothing was redrawn, which proves nothing"
    )

    dropped = len(_layer_entry(live)["actors"])
    assert dropped, "the layer records no actors while it is on the plotter"

    try:
        info["e_abs_volume"] = None
        live.trigger()
        assert "volume_layer" not in live.handles, (
            "the layer survived a dump with no |E| volume: the entry and the "
            "screen no longer agree"
        )
        assert CUT_BAR not in live.plotter.scalar_bars, (
            f"the bar titled {CUT_BAR!r} outlived the layer: it grades a range "
            "nothing on the plotter is painted on"
        )
        assert len(live.plotter.actors) == baseline - dropped - 1, (
            f"dropping the layer left {len(live.plotter.actors)} actors, "
            f"expected {baseline - dropped - 1} ({baseline} minus the {dropped} "
            "the layer owned, minus the actor its bar took): it removed more or "
            "less than its own"
        )
    finally:
        info["e_abs_volume"] = volume


def _only_the_layers_volume(live) -> None:
    """Forget the clim memo AND take the old picture OFF the plotter.

    WHY the second half is not optional: ``_draw_volume_layer`` never leaves the
    previous picture beside the new one - ``_volume_layer_drop`` takes it off
    first - so a test that pops ``handles`` to force a rebuild has to take the
    orphan off itself, or it measures the old actors beside the new ones.  The
    ``pyvista.Volume`` sweep below is a net rather than the point now: the field
    layer draws two cut PANELS with ``add_mesh`` and adds no volume at all
    (``_build_field_layer``), but a scene holding two volumes would share ONE
    volume scalar range between them (measured on pyvista 0.49.2) and read back
    the UNION of the two, which is no picture this page ever draws.
    """
    import pyvista

    entry = live.handles.pop("volume_layer", None)
    if isinstance(entry, dict):
        for actor in entry.get("actors", ()):
            live.plotter.remove_actor(actor, render=False)
    for actor in list(live.plotter.actors.values()):
        if isinstance(actor, pyvista.Volume):
            live.plotter.remove_actor(actor, render=False)
    # The bar goes with the picture: a colour bar is a reading of a layer that is
    # no longer on the plotter, and a stale bar's TITLE names the RAMP it was
    # drawn with, so it is not one the next draw replaces.  ``_volume_layer_drop``
    # does sweep every spelling, but only once the handle above is still there,
    # and popping it is what this helper is for - so the orphan is this helper's
    # to take off, exactly like the actors.
    for stale_title in app._volume_bar_titles():
        app._remove_scalar_bar(live.plotter, stale_title)



# ---------------------------------------------------------------------------
# THE VOLUME'S OWN CLOCK, INSIDE THE PLANE'S.  A dump written with
# ``--volume-stride`` saves the |E| volume on a COARSER grid than the cut planes,
# so the page carries two clocks - and the timeline is the PLANE family's: one
# position is one recorded plane frame, i.e. one solver step, and the volume is a
# decimated LAYER painted at the position's HELD capture.  The rejected
# alternative - counting positions in the volume's frames - offered this dump
# three positions for twelve recorded steps and left nine of them, the tail
# included, unreachable.  Both halves come out of ONE index space,
# ``_volume_player_plan``, and these tests pin it on the player the page's own
# buttons call, never on a re-implementation.
# ---------------------------------------------------------------------------

#: Twelve plane frames against three |E| captures: one volume frame every 4th
#: step.  ``frame_index`` is the IDENTITY so a mapping that is off by a stride
#: reads as "step k shown at frame k" instead of hiding behind arithmetic.
DESYNC_NT = 12
DESYNC_FRAME_INDEX = tuple(range(DESYNC_NT))
DESYNC_VOLUME_STEPS = (0, 4, 8)
DESYNC_VOLUME_STRIDE = 4
#: Position -> stored |E| capture, now that the positions ARE the twelve plane
#: steps, under SAMPLE AND HOLD: capture k owns every step from the one it was
#: taken at up to the step before capture k+1, so steps 0..3 show capture 0,
#: 4..7 capture 1 and 8..11 capture 2.  Written out because it is the evidence:
#: a layer that rounded to the NEAREST capture would read 0, 1, 1, 1, 2, ...
#: (and, from step 2 on, be half a stride early - data from the future).
DESYNC_VOLUME_HOLD = (0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2)


def _desync_payload() -> dict:
    """``_payload``'s dump with the |E| volume saved every 4th step.

    The three volume frames are scaled by 1e3 apiece, so a per-frame colour
    range NAMES the frame it was measured on: a window measured on the wrong
    frame is a different pair of numbers, not a rounding difference.
    """
    payload = _payload(with_volume=False)
    rng = np.random.default_rng(2)
    payload["nt"] = np.array(DESYNC_NT)
    payload["t_ns"] = np.arange(DESYNC_NT) * 2e-3
    payload["ez_ycut"] = rng.normal(size=(DESYNC_NT, NX, NZ))
    payload["frame_index"] = np.array(DESYNC_FRAME_INDEX)
    payload["dump_stride"] = np.array(1)
    payload["nsteps"] = np.array(DESYNC_FRAME_INDEX[-1] + 1)
    volume = np.abs(rng.normal(size=(len(DESYNC_VOLUME_STEPS), NX, NY, NZ))) * 1e-3
    for frame in range(1, len(DESYNC_VOLUME_STEPS)):
        volume[frame] *= 1e3**frame
    payload["e_abs_volume"] = volume.astype(np.float32)
    payload["e_abs_volume_step_index"] = np.array(DESYNC_VOLUME_STEPS, dtype=int)
    payload["e_abs_volume_stride"] = np.array(DESYNC_VOLUME_STRIDE)
    return payload


@pytest.fixture(scope="module")
def desync_page(tmp_path_factory):
    """A page whose |E| volume is the COARSER recording: 3 captures, 12 planes."""
    with _render_doubled():
        live = _boot(
            tmp_path_factory.mktemp("desync"),
            with_volume=True,
            payload=_desync_payload(),
        )
        _silence_view(live)
        info = live.page["info"]
        assert info["e_abs_volume"] is not None, (
            "the desync fixture dump lost its |E| volume: nothing below would "
            "test the two clocks at all"
        )
        assert int(info["nt"]) > len(DESYNC_VOLUME_STEPS), (
            f"the desync dump has {int(info['nt'])} plane frames against "
            f"{len(DESYNC_VOLUME_STEPS)} volume frames: the volume is not the "
            "coarser recording, so there is no desynchronisation to test"
        )
        yield live


def _drawn_plane_frame(live, key: str = "ez_ycut") -> int:
    """WHICH stored plane frame the sheet is showing, read off the lattice.

    ``_show`` writes the selected frame into ``ez_abs`` on the sheet's own grid,
    so the drawn array IS one of the dump's frames and the index it matches is
    the frame on screen - the same evidence the volume layer leaves in
    ``handles["volume_layer"]["frame"]``, taken from the other half of the pair.
    """
    entry = _closure_cells(live.show)["sheets"][key]
    drawn = np.asarray(entry["grid"].point_data["ez_abs"], dtype=float)
    stored = np.abs(np.asarray(live.page["info"][key], dtype=float))
    for frame in range(stored.shape[0]):
        if np.array_equal(drawn, stored[frame].ravel(order="F")):
            return frame
    raise AssertionError(
        f"the {key} sheet is showing an array matching no stored frame: the "
        "picture on screen is not one of the dump's frames at all"
    )


def test_every_player_position_draws_one_time_step(desync_page):
    """Position k is ONE recorded plane frame, hence ONE solver step.

    THE BUG the other design had, which this pins the fix against: counting the
    timeline in the VOLUME's frames gave this dump three positions for twelve
    recorded steps, so nine plane frames - the tail included - could be reached
    by no slider position at all. The position is the plane family's own frame
    now, so every stored step is reachable, and the volume answers a DIFFERENT
    question: which stored capture the clock is HOLDING at this step - the last
    one taken at or before it. A viewer reading physics off the picture must
    not be shown a capture from the future, and the price of that honesty is
    that a coarse layer lags the clock by up to one decimation window: that is
    the truth about a decimated layer, not a defect. That is why the two
    indices are checked against the PLAN, never against each other - the old
    ``frame_index[plane] == steps[volume]`` would demand that the decimated layer
    advance in lockstep with the clock, i.e. hand the coarse grid the timeline
    back, which IS the defect. Counted on the RECORDED steps, not on the pixels:
    the sheet must be the instant the label names, and the layer must be the
    capture the plan names for that same instant.
    """
    live = desync_page
    info = live.page["info"]
    plan = app._volume_player_plan(info, "ycut")
    assert plan is not None, (
        "the desync dump carries an |E| volume, so the player must have a plan; "
        "without one there is no capture at or before the playhead to hold on "
        "the plane's clock"
    )
    steps = plan["steps"]
    assert plan["frames"] == DESYNC_NT, (
        f"the player steps {plan['frames']} positions for {DESYNC_NT} stored "
        "plane frames: a position IS one recorded plane frame, so the two "
        "counts are one number"
    )
    assert live.state.frame_max == DESYNC_NT - 1, (
        f"the slider's maximum is {live.state.frame_max}, not {DESYNC_NT - 1}: "
        "it is counted on the volume's captures, so most of the dump's steps "
        "cannot be reached from the input"
    )
    # OBSOLETE as written: ``_frame_span_max`` took the family on screen and the
    # refactor deleted it. The range is the timeline's last position, ONE number
    # for both families.
    assert app._frame_max_for(info) == DESYNC_NT - 1, (
        f"the scrubber's range is {app._frame_max_for(info)!r}, not "
        f"{DESYNC_NT - 1}: it is the timeline's last position"
    )
    assert plan["plane"] == tuple(range(DESYNC_NT)), (
        f"the plan maps the positions onto plane frames {plan['plane']}: the "
        "position IS that family's stored frame, so the map is the identity"
    )
    assert plan["volume"] == DESYNC_VOLUME_HOLD, (
        f"the plan paints the volume as {plan['volume']}, not "
        f"{DESYNC_VOLUME_HOLD}: the layer is the capture HELD at the position's "
        "step - the last one taken at or before it, never a later one"
    )
    assert list(plan["volume"]) == sorted(plan["volume"]), (
        f"the layer visits the volume as {plan['volume']}: it may hold one "
        "capture and then advance, but it can never snap back to an earlier one"
    )

    frame_index = [int(value) for value in info["frame_index"]]
    t_ns = np.asarray(info["t_ns"], dtype=float)
    drawn = []
    with _render_doubled():
        for position in range(plan["frames"]):
            live.show(position, "ycut")
            plane_frame = _drawn_plane_frame(live)
            volume_frame = int(_layer_entry(live)["frame"])
            assert frame_index[plane_frame] == steps[position], (
                f"position {position} drew the cut plane at step "
                f"{frame_index[plane_frame]}, not the step {steps[position]} it "
                "is counted on: the sheet is not the instant the slider names"
            )
            assert volume_frame == plan["volume"][position], (
                f"position {position} painted volume frame {volume_frame}, not "
                f"the held capture {plan['volume'][position]}: the layer and "
                "the clock disagree about which capture this instant is"
            )
            assert live.state.t_label == f"sim time: t = {t_ns[plane_frame]:.6f} ns", (
                f"position {position} printed {live.state.t_label!r} beside a "
                f"cut plane at step {frame_index[plane_frame]} "
                f"(t = {t_ns[plane_frame]!r}): the label is a third clock"
            )
            drawn.append(plane_frame)
    assert drawn == list(range(DESYNC_NT)), (
        f"the player drew plane frames {drawn}: every stored frame is a "
        "position, so none may be skipped and none shown twice"
    )


def test_a_dump_without_a_volume_keeps_the_plane_clock(no_volume_page):
    """No volume, no plan: every position is still its own plane frame.

    The negative half of the fix, and the reason it can land at all - most dumps
    carry no |E| volume (only ``--volume-stride`` writes one), and for them the
    player must behave byte-for-byte as it did: the slider spans ``nt`` frames,
    position k draws plane frame k, and the label names that frame's time.
    """
    live = no_volume_page
    info = live.page["info"]
    assert app._volume_player_plan(info, "ycut") is None, (
        "a dump with no |E| volume was given a player plan: there is no second "
        "clock to reconcile, so nothing may be remapped"
    )
    assert app._volume_player_plan(info, "xcut") is None
    nt = int(info["nt"])
    assert live.state.frame_max == nt - 1, (
        f"the slider's maximum is {live.state.frame_max}, not {nt - 1}: a page "
        "with no volume must keep its plane clock"
    )

    t_ns = np.asarray(info["t_ns"], dtype=float)
    with _render_doubled():
        for position in range(nt):
            live.show(position, "ycut")
            assert _drawn_plane_frame(live) == position, (
                f"position {position} drew plane frame "
                f"{_drawn_plane_frame(live)}: the position is no longer the frame"
            )
            assert live.state.t_label == (
                f"sim time: t = {t_ns[position]:.6f} ns"
            ), (
                f"position {position} printed {live.state.t_label!r}, not that "
                "frame's own recorded time"
            )


def test_the_plan_maps_the_boundaries_and_the_tail(desync_page):
    """The plan's arrays, checked at the boundaries and at the TAIL it reaches.

    ``plane`` is the whole content of the fix: position k IS plane frame k, the
    identity, because a position is one recorded plane frame. The TAIL is the
    half the other design lost: with the positions counted in the volume's
    frames the timeline ended at the last capture's step, so every plane frame
    recorded after it - nine of these twelve, the whole last quarter of the run -
    was unreachable from the player. Here the last position is the last stored
    plane frame and the last capture is merely PAINTED at it, which is why both
    ends are asserted: a reachable tail that never shows the end of the film
    would be the same lost frame at the other end.
    """
    info = desync_page.page["info"]
    nt, nt_x = int(info["nt"]), int(info["nt_x"])
    plan = app._volume_player_plan(info, "ycut")
    assert plan is not None, (
        "the desync dump carries an |E| volume, so a plan is expected; None "
        "here means the volume would have to be drawn off some other index"
    )
    axis = [int(value) for value in info["frame_index"]]
    assert plan["steps"] == tuple(axis), (
        f"the plan's steps are {plan['steps']}, not the recorded {tuple(axis)}: "
        "a position is one recorded plane frame, so the steps ARE that axis"
    )
    assert plan["frames"] == DESYNC_NT == nt, (
        f"the plan counts {plan['frames']} positions where the file holds {nt} "
        "plane frames: the timeline is that family's own recorded frames"
    )
    assert plan["plane"] == tuple(range(plan["frames"])), (
        f"the plan walks the plane as {plan['plane']}: position k IS plane "
        "frame k"
    )
    assert plan["plane"][-1] == DESYNC_NT - 1, (
        f"the last position maps to plane frame {plan['plane'][-1]}, not to the "
        f"last stored frame {DESYNC_NT - 1}: the tail of the timeline is "
        "unreachable again"
    )
    assert plan["volume"][-1] == len(DESYNC_VOLUME_STEPS) - 1, (
        f"the last position paints volume frame {plan['volume'][-1]}, not the "
        f"last capture {len(DESYNC_VOLUME_STEPS) - 1}: the end of the film is "
        "never shown"
    )
    assert app._position_count(info) == nt == plan["frames"], (
        f"the timeline holds {app._position_count(info)} positions where the "
        f"file stores {nt} plane frames and the plan walks {plan['frames']}: "
        "one clock, the plane family's, and the coarser |E| volume shortens "
        "nothing"
    )


# ---------------------------------------------------------------------------
# THE TWO COLOUR BARS.  The plane sheets and the |E| cut panels are two
# DIFFERENT readings - the sheets on the dump's own ``color_range``, the panels
# on the recording's |E| range - so each needs its own bar, and, because a title
# is pyvista's
# KEY for a bar, "own bar" is a claim about the title as much as about the
# numbers: a second bar added under an existing title is MERGED with it, and the
# range becomes the UNION of both mappers'.  Everything below reads the bar off
# the real plotter; the lookup table ``add_scalar_bar(mapper=...)`` hands it IS
# the mapper's own, so the range read here is the range the bar grades.
# ---------------------------------------------------------------------------


# The layer's own bar grades the two cut PANELS on the recording's range; its
# title is the module's constant here (test 5 writes both titles out as
# literals, which is where a rename is caught).
CUT_BAR = app.CUT_BAR_TITLE


def _bar(live, title: str):
    """The bar standing under ``title``, or a failure that names what IS there."""
    bars = live.plotter.scalar_bars
    assert title in bars, (
        f"no colour bar titled {title!r} is on the page; it stands "
        f"{sorted(bars.keys())}"
    )
    return bars[title]


def _bar_range(live, title: str) -> tuple:
    """The range the bar for ``title`` actually grades.

    ``add_scalar_bar(mapper=...)`` gives the bar that mapper's OWN lookup table,
    so this reads what the bar shows - not what a call was asked for.
    """
    lut = _bar(live, title).GetLookupTable()
    assert lut is not None, f"the bar titled {title!r} carries no lookup table"
    return tuple(float(value) for value in lut.GetRange())


def _bar_span(bar) -> tuple:
    """A bar's horizontal footprint in normalised viewport coordinates."""
    left = float(bar.GetPosition()[0])
    return (left, left + float(bar.GetWidth()))



def test_the_page_stands_exactly_two_bars_named_for_the_two_fields(tmp_path):
    """TWO bars, titled for the two fields - at boot and after.

    The |E| bar grades the two CUT PANELS on the recording's own range, and its
    title says which cuts it is a reading of - and, since the panels are painted
    through a LOG lookup table from this commit on, which TRANSFORM they are graded
    through: linear was a leftover from before the volume view went log, and over a
    60 dB window it put 99.9 % of the ramp into black. The suffix goes at the END,
    exactly as the volume bar's ``|E| (Log)`` does, so the two readings of |E|
    cannot disagree about which transform they are telling the reader about.

    WHY the titles are written out as literals here: they are what a reader of
    the picture sees, and they are pyvista's keys.  Asserting them against the
    module's own constants would pin nothing - a renamed constant would move the
    bar with it and the test would still pass.

    WHY after a draw too: the boot picture is one frame, and every later frame
    rebuilds the volume layer (and, on a plane switch, the plane's bar).  A bar
    added per draw without being removed first is how this page would end up
    with three, or with two bars unioned into one.
    """
    with _render_doubled():
        live = _boot(tmp_path, with_volume=True)
        _silence_view(live)

        assert set(live.plotter.scalar_bars.keys()) == {
            app.PLANE_BAR_TITLE,
            CUT_BAR,
        }, (
            "the first picture the page draws stands "
            f"{sorted(live.plotter.scalar_bars.keys())}, not one bar for the "
            "planes and one for |E|"
        )
        assert set(live.plotter.scalar_bars.keys()) == {
            "Ez (Log)",
            "|E| at the cuts [V/m] (Log)",
        }, (
            "the bars are titled "
            f"{sorted(live.plotter.scalar_bars.keys())}, not "
            '{"Ez (Log)", "|E| at the cuts [V/m] (Log)"}: a title is the '
            "key pyvista stores a bar under, and it is what the reader is told "
            "the colours mean"
        )

        for index in (0, 3):
            _only_the_layers_volume(live)
            live.draw(index, "ycut")
            assert set(live.plotter.scalar_bars.keys()) == {
                app.PLANE_BAR_TITLE,
                CUT_BAR,
            }, (
                f"after drawing frame slider {index} the page stands "
                f"{sorted(live.plotter.scalar_bars.keys())}: a draw added or "
                "dropped a bar"
            )

    # Explicitly positioned bars consume NO auto-placement slot, so a page that
    # ever falls back to the theme's slot engine would collide with itself.
    slots = getattr(live.plotter, "_scalar_bar_slot_lookup", None)
    assert slots == {}, (
        f"the two bars took {slots!r} of pyvista's auto-placement slots; both "
        "are placed by explicit position and must take none"
    )



def test_the_volume_bar_never_touches_the_plane_bar(volume_page):
    """|E| draws change the |E| bar and leave the PLANE bar exactly as it was.

    WHY identity and not just the number: the plane bar is ONE object the page
    keeps for the whole plane family, placed from the sheet on screen.  A volume
    draw that removed and re-created it under the same title would merge its
    range with the volume's mappers - the plane bar would then grade the plane
    colours on a range that includes a field 2053x smaller, i.e. not at all.
    """
    live = volume_page
    vmin, vmax = live.page["info"]["color_range"]

    _only_the_layers_volume(live)
    live.draw(0, "ycut")
    plane = _bar(live, app.PLANE_BAR_TITLE)
    plane_range = _bar_range(live, app.PLANE_BAR_TITLE)
    assert plane_range == pytest.approx(
        (float(vmin), float(vmax)), rel=1e-9
    ), (
        f"the plane bar grades {plane_range}, not the sheets' fixed "
        f"{(float(vmin), float(vmax))}: nothing below could then show that the "
        "volume leaves it alone"
    )

    volume_bar = _bar(live, CUT_BAR)
    assert volume_bar is not plane, (
        "the plane and the |E| volume share ONE bar object: two fields on two "
        "scales cannot be read off one scale"
    )
    assert volume_bar.GetLookupTable() is not plane.GetLookupTable(), (
        "the two bars share a lookup table, so each one's range moves with the "
        "other's"
    )

    for index in (1, 2, 3):
        _only_the_layers_volume(live)
        live.draw(index, "ycut")

    assert _bar(live, app.PLANE_BAR_TITLE) is plane, (
        "a volume draw replaced the plane bar: the new one is bound to whatever "
        "mappers the volume brought, so the plane colours are now graded on a "
        "range that is not the sheets'"
    )
    assert _bar_range(live, app.PLANE_BAR_TITLE) == pytest.approx(
        plane_range, rel=1e-12
    ), (
        "the plane bar's range moved from "
        f"{plane_range} to {_bar_range(live, app.PLANE_BAR_TITLE)} while only "
        "the |E| volume was being drawn"
    )


def test_watching_the_clip_piles_up_neither_bars_nor_actors(volume_page):
    """Eight frame steps: still TWO bars, still the same scene, still apart.

    WHY both halves: a bar per frame is the same leak as an actor per frame, only
    harder to notice - the picture looks right and the third bar sits on top of
    the first.  The footprints are checked as well because two bars placed over
    each other would be one readable bar and one hidden, whatever their count.
    """
    live = volume_page
    _only_the_layers_volume(live)
    live.draw(0, "ycut")

    actors = len(live.plotter.actors)
    bars = len(live.plotter.scalar_bars)
    for step in range(2 * NT):
        live.trigger()
        assert len(live.plotter.scalar_bars) == bars, (
            f"{step + 1} frame steps left "
            f"{len(live.plotter.scalar_bars)} bars on the page, not {bars}: a "
            "draw adds a bar without removing the one it replaces"
        )
        assert set(live.plotter.scalar_bars.keys()) == {
            app.PLANE_BAR_TITLE,
            CUT_BAR,
        }, (
            f"after {step + 1} frame steps the page stands "
            f"{sorted(live.plotter.scalar_bars.keys())}"
        )
        assert len(live.plotter.actors) == actors, (
            f"the scene grew from {actors} to {len(live.plotter.actors)} actors "
            f"after {step + 1} frame steps"
        )

    plane_span = _bar_span(_bar(live, app.PLANE_BAR_TITLE))
    volume_span = _bar_span(_bar(live, CUT_BAR))
    assert (
        plane_span[1] <= volume_span[0] or volume_span[1] <= plane_span[0]
    ), (
        f"the two bars overlap: the plane bar covers {plane_span} and the |E| "
        f"bar {volume_span} of the viewport width - whichever is behind the "
        "other is unreadable"
    )
    for name, span in (
        (app.PLANE_BAR_TITLE, plane_span),
        (CUT_BAR, volume_span),
    ):
        assert 0.0 <= span[0] < span[1] <= 1.0, (
            f"the bar titled {name!r} spans {span} of the viewport, which is "
            "not on screen"
        )



def test_the_frame_label_counts_the_positions_the_player_steps(desync_page):
    """The step sentence's denominator is the count the player actually steps.

    ``_frame_label`` is the only place that sentence is composed, and it is what
    ``_show`` prints, so the denominator a reader sees must be the number of
    positions the scrubber can reach - twelve here, NOT the volume's three: a
    label reading "Step 1 / 3" beside a slider that runs to 11 offers three
    positions for twelve recorded steps, which is the coarse timeline speaking.

    On THIS dump the sentence is the position-counted one, and that is the
    recorded truth rather than a gap: ``frame_index`` is ZERO-BASED here, and a
    solver step is 1-based in every dump on disk, so ``TimeAxis`` refuses to
    name a step for it (0 is a broken record, not step zero) and the fallback
    counts the POSITION instead. Asserted, not fixed: the first position prints
    as "Step 1 / 12" - the count of positions on screen, never the record's
    step 0, which the file does not claim.
    """
    live = desync_page
    nt = int(live.page["info"]["nt"])
    assert nt == DESYNC_NT, (
        f"the fixture stores {nt} plane frames, not {DESYNC_NT}: the denominator "
        "below would not be the count under test"
    )
    assert app._frame_label(0, nt) == f"Step 1 / {nt}", (
        f"the label composes {app._frame_label(0, nt)!r}, not 'Step 1 / {nt}'"
    )
    assert app._frame_label(nt - 1, nt) == f"Step {nt} / {nt}", (
        "the LAST position no longer prints as the last frame: "
        f"{app._frame_label(nt - 1, nt)!r}"
    )
    assert app._frame_label(0, None) is None, (
        "a page with no timeline composed a label instead of leaving it ABSENT: "
        "None is 'no timeline', never 'Step 1 / None'"
    )

    with _render_doubled():
        live.show(0, "ycut")
    axis = live.page["info"].get(app.TIME_AXIS_KEY)
    named = None if axis is None else axis.label(1)
    assert axis is not None and named is None, (
        f"the zero-based frame_index is being labelled as a solver step "
        f"({named!r}): a step axis that starts at 0 is a broken record, so the "
        "sentence has to fall back instead of quoting it"
    )
    assert live.state.frame_label == f"Step 1 / {nt}", (
        f"the player printed {live.state.frame_label!r} on a timeline of {nt} "
        f"positions: the denominator is the dump's {nt} plane frames - the "
        "volume's captures are a layer on that clock, not the clock"
    )


#: A one-step-per-frame run: 2400 recorded plane frames, one solver step each,
#: ``frame_index`` counting 1..2400, and a header claiming the same 2400 steps.
ONE_STEP_NT = 2400


def _one_step_payload() -> dict:
    """``_payload``'s dump as a full, undecimated run, of the reference's length.

    The frames are ONE solver step apart and ONE-BASED - the only shape in which
    the label can name a step at all - so a sentence that counts slider
    positions, or that takes its denominator from a frame count, has nowhere to
    hide on this page.
    """
    payload = _payload(with_volume=False)
    rng = np.random.default_rng(3)
    payload["ez_ycut"] = rng.normal(size=(ONE_STEP_NT, NX, NZ))
    payload["t_ns"] = np.arange(ONE_STEP_NT) * 1e-3
    payload["frame_index"] = np.arange(1, ONE_STEP_NT + 1)
    payload["nt"] = np.array(ONE_STEP_NT)
    payload["nsteps"] = np.array(ONE_STEP_NT)
    payload["dump_stride"] = np.array(1)
    return payload


@pytest.fixture()
def one_step_page(tmp_path):
    """A page whose planes are recorded once per solver step, 2400 of them."""
    with _render_doubled():
        live = _boot(tmp_path, with_volume=False, payload=_one_step_payload())
        _silence_view(live)
        assert int(live.page["info"]["nt"]) == ONE_STEP_NT, (
            "the fixture booted a page that is not the run below: the step "
            "sentences would be someone else's"
        )
        yield live


def test_the_last_frame_of_a_one_step_run_names_the_last_solver_step(one_step_page):
    """What a finished run leaves on screen: "Step 2400 / 2400 (Stride 1)".

    THE END OF THE RUN IS THE HARD CASE, and it is read off the page's own
    ``_show`` - the closure the player's buttons run - not off a
    re-implementation of the sentence.  A denominator taken from the last
    position (``max_step - 1``) ends the page at "2400 / 2399"; one taken from
    the frame count, or a numerator that counted positions, would read the same
    "2400" only until the first frame the dump records at a step of its own. The
    first position is asserted too, because a zero-based numerator hides there
    instead: it prints "Step 0 / 2400" and every later frame is off by one.
    """
    live = one_step_page
    info = live.page["info"]
    assert int(info["nstep"]) == ONE_STEP_NT, (
        f"the header claims {int(info['nstep'])} solver steps, not "
        f"{ONE_STEP_NT}: a denominator equal to the frame count here would be "
        "the frame count under another name"
    )
    with _render_doubled():
        live.show(0, "ycut")
    assert live.state.frame_label == f"Step 1 / {ONE_STEP_NT} (Stride 1)", (
        f"the first position printed {live.state.frame_label!r}: the numerator "
        "is the step the frame was recorded at (1), not the slider position (0) "
        "and not a one-based count of frames"
    )
    with _render_doubled():
        live.show(ONE_STEP_NT - 1, "ycut")
    assert live.state.frame_label == (
        f"Step {ONE_STEP_NT} / {ONE_STEP_NT} (Stride 1)"
    ), (
        f"the LAST position printed {live.state.frame_label!r}: the denominator "
        f"is the run's {ONE_STEP_NT} solver steps and the numerator the step "
        "that frame was recorded at - a label ending at 2399 is counting "
        "positions, not steps"
    )


def test_the_state_dump_counts_the_frames_the_player_steps(desync_page):
    """``_animation_block`` must not drift from the player's clock, ``_position_count``.

    The state document is what an operator reads to check what the page
    believes, so its two counts - and the wall clock built from them - are
    claims. Both are now each family's OWN recorded frames (twelve y-cut, three
    x-cut here), because a position is a plane frame and the |E| volume is a
    layer painted on that clock: reporting three would claim the y-cut slider
    ends at the last capture, i.e. throw away the nine steps after it - the
    coarse timeline the design change removed.

    The wall clock is those counts over ``fps``, which is ONE TIME STEP PER FRAME
    - the BASE stride, the one reading that stays true whichever speed the player
    bar's select is on. The loop advances ``app._play_stride(base, rate)`` time
    steps per painted frame - the base stride at the opening rate
    (``app.DEFAULT_PLAY_RATE``, 1), base x rate afterwards - so the time the page
    really takes is that base reading divided by the total stride;
    ``app._play_caption`` is the ONE place that division is written down, beside
    the select. So the cross-check below goes through ``app.DEFAULT_PLAY_RATE``
    and ``app._play_caption`` rather than a typed-in 8: a change to the rate or to
    the caption's arithmetic has to fail here instead of leaving the state dump
    quietly describing the old speed. The REJECTED alternative - publishing the
    CURRENT rate's playing time in the dump - would make a still document depend
    on a live UI control, so two dumps of one page would disagree about how long
    the recording is.
    """
    info = desync_page.page["info"]
    nt, nt_x = int(info["nt"]), int(info["nt_x"])
    assert app._position_count(info) == nt, (
        f"the timeline holds {app._position_count(info)} positions where the "
        f"fixture stores {nt} plane frames, so the counts below cannot be read "
        "as the player's"
    )
    assert nt == DESYNC_NT > len(DESYNC_VOLUME_STEPS), (
        f"the fixture stores {nt} plane frames over "
        f"{len(DESYNC_VOLUME_STEPS)} captures: the volume is not the coarser "
        "recording, so nothing below can tell the two counts apart"
    )

    block = app._animation_block(info)
    assert block["frames"] == nt, (
        f"the state dump says the animation has {block['frames']} frames, not "
        f"{nt}: the y-cut timeline is that family's own recorded frames"
    )
    assert block["frames_xcut"] == nt_x, (
        f"the x-cut count is {block['frames_xcut']}, not {nt_x}: each "
        "family's count is its own, and the volume touches neither"
    )
    assert block["wall_clock_s"] == pytest.approx(
        block["frames"] / block["fps"], rel=1e-12
    ), (
        f"the wall clock is {block['wall_clock_s']} s: it is the "
        f"{block['frames']} positions the player steps over {block['fps']} "
        "fps, i.e. at one position per tick"
    )
    assert app.DEFAULT_PLAY_RATE in app.PLAY_RATES, (
        f"the page opens on {app.DEFAULT_PLAY_RATE} time steps per frame, which "
        f"the select does not offer ({app.PLAY_RATES}): a page would open on a "
        "speed it could never be put back on"
    )
    sweep_s = block["frames"] / (app.DEFAULT_PLAY_RATE * block["fps"])
    caption = app._play_caption(block["frames"], app.DEFAULT_PLAY_RATE, block["fps"])
    assert caption.endswith(f"- {sweep_s:.1f} s per sweep"), (
        f"the player bar prices one sweep at {sweep_s:.1f} s on this dump, but "
        f"its caption reads {caption!r}: the dump publishes the one-time-step-per-"
        "frame reading and the caption is the only place the selected speed's "
        "division is written down, so the two no longer describe one advance"
    )
    assert block["planes"][0]["frames"] == nt, (
        "the stored ez_ycut plane is reported as holding "
        f"{block['planes'][0]['frames']} frames, not the {nt} it holds: a "
        "plane entry states a fact about the FILE, not about the timeline"
    )


def test_the_left_panel_header_counts_the_frames_the_player_steps(tmp_path):
    """The LEFT column's header line and the state dump tell ONE frame count.

    ``build_left_panel`` prints ``state.page_source_text`` (um3k_panels.py:38) and
    ``run_web_vis`` fills it from ``_page_source_text(info, nt)`` with the ``nt``
    the timeline fence has already re-synced (poc_app.py:10047, then 10292) - a
    DIFFERENT expression from the state dump's ``_animation_block``, so the two
    can drift apart. What the timeline answers - ``_position_count`` - and
    therefore what both must say on the desync dump, is the PLANE family's
    twelve frames:
    the player steps one plane position per step, and the |E| volume's three
    captures are a decimated layer ON that clock, not a clock of their own
    (``_volume_player_plan`` reports the same twelve). A header reading "3 of
    12 frames on ez_ycut" would name the volume's three-value grid as the
    timeline the scrubber runs on - the very misreading this change removes -
    so on this dump the plain one-number form is the correct one, quoting the
    twelve the player actually steps.

    The helper's two-number branch is NOT dead: it still fires whenever the
    player's timeline and the stored array disagree, which the pure call below
    exercises directly rather than through a boot.

    Booted HERE instead of read off the module-scoped ``desync_page``: the frame
    server is process-wide (see ``_boot``), so ``state`` is shared and every
    later boot in this file would overwrite ``page_source_text`` under the test -
    the desync dump has to be the LAST write.
    """
    three = len(DESYNC_VOLUME_STEPS)
    with _render_doubled():
        live = _boot(tmp_path, with_volume=True, payload=_desync_payload())
        _silence_view(live)
        info = live.page["info"]
        nt, nt_x = int(info["nt"]), int(info["nt_x"])
        assert nt > three, (
            f"the desync dump has {nt} plane frames against {three} volume "
            "frames: the volume is not the coarser recording, so there is no "
            "desynchronisation to test"
        )
        assert app._position_count(info) == nt, (
            f"the timeline holds {app._position_count(info)} positions, not the "
            f"{nt} the plane family records: the header below would then be "
            "quoting a clock the plane family does not hold"
        )
        assert app._volume_player_plan(info, "ycut")["frames"] == nt, (
            "the player does not step the plane family's frames on this dump, "
            "so the header cannot agree with the scrubber beside it"
        )
        text = live.state.page_source_text
        assert f"animation, {nt} frames on ez_ycut" in text, (
            f"the left panel prints {text!r}, not 'animation, {nt} frames on "
            "ez_ycut': the player steps the plane family's own frames, so the "
            "header must quote the count the scrubber reaches"
        )
        assert " of " not in text, (
            f"the left panel printed {text!r}: the 'of' form is for a page "
            "whose player timeline and stored array DIFFER, and on this dump "
            "both are the plane family's twelve frames"
        )
        # The two-number branch the header keeps for a page where the player's
        # timeline and the stored array really do differ - still reachable, so
        # it is asserted through the pure helper.
        assert app._page_source_text(info, three).endswith(
            f"animation, {three} of {nt} frames on ez_ycut"
        ), (
            f"quoting a {three}-frame timeline over a {nt}-frame array printed "
            f"{app._page_source_text(info, three)!r}: a header that quotes only "
            "one of two differing numbers names the wrong one for the other"
        )

    # A page with no |E| volume: one clock, so the plain form must be untouched.
    with _render_doubled():
        plain = _boot(tmp_path, with_volume=False)
        _silence_view(plain)
        n = int(plain.page["info"]["nt"])
        plain_text = plain.state.page_source_text
    assert f"animation, {n} frames on ez_ycut" in plain_text, (
        f"a dump with no |E| volume prints {plain_text!r}, not 'animation, {n} "
        "frames on ez_ycut': its timeline and its stored array are one clock, "
        "so the plain form must be untouched"
    )
    assert " of " not in plain_text, (
        f"a page whose two frame counts agree printed {plain_text!r}: the "
        "'of' form is for a page where they DIFFER"
    )

# ---------------------------------------------------------------------------
# THE CUT SLIDERS MOVE THE SHEETS, AND THE PAGE ALONE CAN SWITCH THE LAYER ON
#
# Two things the |E| layer promises beyond the frame it paints: the two cut
# sheets follow ``state.cut_y`` / ``state.cut_z`` (the sliders wired at
# poc_app.py:15910), and the page's OWN answer - published at :15873 - is
# enough to draw the layer even while the module constant stays False.  Both
# are asserted against the live page: the sheet is found among the layer's
# actors and its position is read off the dataset's own bounds, never off a
# number the test restated.
# ---------------------------------------------------------------------------


def _lattice_cell(live) -> float:
    """The |E| lattice's cell, in mm, read off the drawn image's OWN bounds.

    Taken from the drawn image rather than restated as a constant: a test that
    hard-coded the spacing would keep passing if the dump or the colocation
    changed it.  ``bounds`` spans ``(n - 1)`` cells on x, so the spacing is that
    span over the point count minus one.

    STALE BODY: the grid is taken through ``_volume_actor``, and the field layer
    draws no ``pyvista.Volume`` any more, so the call below finds nothing.  Only
    ``test_the_drawn_sheet_is_half_a_cell_from_the_labelled_coordinate``'s
    failure message reaches it, and that test is the xfail whose own assert
    carries the diagnosis.
    """
    dataset = _volume_actor(live).mapper.dataset
    bounds = tuple(float(value) for value in dataset.bounds)
    points = int(dataset.dimensions[0])
    assert points > 1, (
        f"the |E| volume has {points} samples on x: its cell size is not "
        "readable off its own bounds"
    )
    return (bounds[1] - bounds[0]) / (points - 1)


def _cut_sheet_plane(live, axis: str) -> float:
    """The ``y`` (axis "y") or ``z`` (axis "z") cut sheet's constant, in mm.

    The layer's two panels are ``ImageData`` grids from ``_cut_panel_lattice``,
    one sample thick on the axis each cuts: the y panel is a cut at one ``j``
    and the z panel at one ``k``.  WHICH axis a sheet is flat on is read
    off the dataset's own ``bounds`` and not off ``dimensions``: ``add_mesh``
    hands the actor a PolyData, so ``dimensions`` is not there any more, while
    a one-sample-thick sheet still reports a DEGENERATE extent (``min == max``)
    on the axis it is a cut on.  So the test is: x is NOT degenerate (an axes
    triad, and two of the three port markers, are), and exactly ONE of y / z is
    (the S21 marker is degenerate on both, and "exactly one" rejects it).  The
    position is then that degenerate axis's own min, in mm.  A missing sheet,
    or two of them, is a failure here rather than a wrong number later.
    """
    import pyvista

    index = 1 if axis == "y" else 2
    found = []
    for actor in _layer_entry(live)["actors"]:
        if isinstance(actor, pyvista.Volume):
            continue
        dataset = getattr(getattr(actor, "mapper", None), "dataset", None)
        bounds = getattr(dataset, "bounds", None)
        if bounds is None or len(bounds) != 6:
            continue
        if float(bounds[0]) == float(bounds[1]):
            continue
        thin = [
            i
            for i in (1, 2)
            if float(bounds[2 * i]) == float(bounds[2 * i + 1])
        ]
        if thin != [index]:
            continue
        found.append(float(bounds[2 * index]))
    assert len(found) == 1, (
        f"the layer holds {len(found)} cut sheets matching the {axis} test "
        "(x not degenerate in bounds, and exactly one of y / z degenerate), "
        "expected exactly ONE: the slider below can only be read against the "
        "sheet it moves"
    )
    return found[0]


def test_dragging_the_cut_slider_moves_the_sheet(volume_page):
    """The cut is part of the cache KEY, so a moved slider REPAINTS the panel.

    THE TRAP this pins: the layer caches on the frame it paints AND on both cut
    indices.  A cut that stayed out of that key would make the second draw below
    a CACHE HIT - the early return keeps the panels where the first draw put
    them, and the slider looks dead until the frame slider reaches another
    stored volume frame.  So ``handles`` is deliberately LEFT ALONE between the
    draws: the only thing that changes is the cut index.

    Both ends of each slider are set EXPLICITLY: the default cut is already the
    middle of the lattice, so a test that compared the default against the
    middle would be comparing one draw with itself and asserting nothing.
    Position and samples are both read off the panel's OWN grid.
    """
    live = volume_page
    info = live.page["info"]
    index = 3
    layout = app._cut_layout(info, 0, 0)
    assert layout["source"] == "volume", (
        f"the cut layout was measured against {layout['source']!r}, not the |E| "
        "volume: the sample counts below are the wrong lattice"
    )
    cell = float(layout["cell_mm"])
    n_j = int(layout["n_j"])
    n_k = int(layout["n_k"])
    was_y = getattr(live.state, "cut_y", None)
    was_z = getattr(live.state, "cut_z", None)
    try:
        # --- the z cut -----------------------------------------------------
        live.state.cut_z = n_k - 1
        live.draw(index, "ycut")
        last = _layer_entry(live)
        assert _panel(live, "z")["k"] == n_k - 1, (
            f"cut_z = {n_k - 1} drew the z panel at k = {_panel(live, 'z')['k']}"
        )
        plane_last = float(_panel(live, "z")["grid"].origin[2])
        samples_last = _panel_samples(live, "z").copy()
        y_samples = _panel_samples(live, "y").copy()

        live.state.cut_z = 0
        live.draw(index, "ycut")
        assert _layer_entry(live) is not last, (
            "moving the z cut reused the layer entry instead of rebuilding it: "
            "cut_z does not participate in the cache key, so the next draw of "
            "this same frame is a HIT and the panel never moves"
        )
        assert _panel(live, "z")["k"] == 0, (
            f"cut_z = 0 drew the z panel at k = {_panel(live, 'z')['k']}"
        )
        plane_first = float(_panel(live, "z")["grid"].origin[2])
        assert plane_first < plane_last, (
            f"cut_z = 0 drew the z panel at z = {plane_first} mm and cut_z = "
            f"{n_k - 1} drew it at {plane_last} mm: a LARGER k must be a larger "
            "coordinate, so the two cut axes are swapped"
        )
        assert plane_last - plane_first == pytest.approx(
            (n_k - 1) * cell, abs=1e-9
        ), (
            f"the z panel went from z = {plane_first} mm at cut_z = 0 to "
            f"z = {plane_last} mm at cut_z = {n_k - 1}: {n_k - 1} slider step(s)"
            f" on a {cell} mm lattice is a move of {(n_k - 1) * cell} mm, so the"
            " panel is not travelling one cell per step"
        )
        assert not np.array_equal(_panel_samples(live, "z"), samples_last), (
            "the z panel sits at a different cut but carries the SAME samples: "
            "the slider moved the shell and left the field it cuts"
        )
        assert np.array_equal(_panel_samples(live, "y"), y_samples), (
            "moving the z cut changed the y panel's samples: the two sliders "
            "are not independent of each other"
        )

        # --- the y cut -----------------------------------------------------
        live.state.cut_z = was_z
        live.draw(index, "ycut")
        before_y = _layer_entry(live)
        y_samples = _panel_samples(live, "y").copy()
        live.state.cut_y = 0
        live.draw(index, "ycut")
        assert _layer_entry(live) is not before_y, (
            "moving the y cut reused the layer entry: cut_y is not in the cache "
            "key, so the y panel cannot move"
        )
        assert _panel(live, "y")["j"] == 0, (
            f"cut_y = 0 drew the y panel at j = {_panel(live, 'y')['j']}"
        )
        plane_y = float(_panel(live, "y")["grid"].origin[1])
        live.state.cut_y = n_j - 1
        live.draw(index, "ycut")
        assert _panel(live, "y")["j"] == n_j - 1, (
            f"cut_y = {n_j - 1} drew the y panel at j = "
            f"{_panel(live, 'y')['j']}"
        )
        plane_y_last = float(_panel(live, "y")["grid"].origin[1])
        assert plane_y_last > plane_y, (
            f"cut_y = 0 drew the y panel at y = {plane_y} mm and cut_y = "
            f"{n_j - 1} drew it at {plane_y_last} mm: a LARGER j must be a "
            "larger coordinate, so the two cut axes are swapped"
        )
        assert plane_y_last - plane_y == pytest.approx(
            (n_j - 1) * cell, abs=1e-9
        ), (
            f"the y panel went from y = {plane_y} mm at cut_y = 0 to "
            f"y = {plane_y_last} mm at cut_y = {n_j - 1}: {n_j - 1} slider"
            f" step(s) on a {cell} mm lattice is a move of {(n_j - 1) * cell} mm,"
            " so the panel is not travelling one cell per step"
        )
        assert not np.array_equal(_panel_samples(live, "y"), y_samples), (
            "the y panel sits at a different cut but carries the SAME samples: "
            "the slider moved the shell and left the field it cuts"
        )
    finally:
        live.state.cut_y = was_y
        live.state.cut_z = was_z


# RECORDED DEFECT, not a wish: the cut LABEL and the drawn SHEET disagree by
# half a lattice cell, and this test exists to hold that number where a run
# will read it.  It is expected to FAIL today.  ``strict=True`` on purpose:
# the day the app is fixed it XPASSes, which is a FAILURE, so the suite says
# so rather than quietly gaining a test nobody notices.
@pytest.mark.xfail(
    strict=True,
    reason=(
        "DR-half-cell: the cut label prints _cut_layout's *_mm, which adds "
        "0.5*cell, while a decimated volume's sheet is drawn at k*cell "
        "(poc_app.py:9020-9022 vs the decimated image origin). See "
        "docs/design/defect_register.md."
    ),
)
def test_the_drawn_sheet_is_half_a_cell_from_the_labelled_coordinate(volume_page):
    """The number on the label against the number on the plotter.

    ``_cut_layout`` reports the cut at ``k * cell + 0.5 * cell`` (the cell
    CENTRE), and that is what the label prints; the sheet actually drawn on a
    decimated |E| volume sits at ``k * cell`` (the image's own origin is 0).
    One number, both sides, no exploration.
    """
    live = volume_page
    info = live.page["info"]
    n_k = app._cut_layout(info, 0, 0)["n_k"]
    k = n_k // 2
    was_z = getattr(live.state, "cut_z", None)
    try:
        live.state.cut_z = k
        live.draw(3, "ycut")
        drawn = _cut_sheet_plane(live, "z")
    finally:
        live.state.cut_z = was_z
    labelled = app._cut_layout(info, 0, k)["z_mm"]
    assert drawn == pytest.approx(labelled, abs=1e-6), (
        f"DR-half-cell: the z label prints z = {labelled} mm "
        f"(_cut_layout, which adds 0.5*cell) but the sheet is DRAWN at "
        f"z = {drawn} mm for k = {k} - half a {_lattice_cell(live)} mm cell "
        "apart. Until this is fixed the suite asserts the sheet's MOVEMENT "
        "only; delete the xfail marker when the two numbers agree"
    )


def test_a_page_policy_alone_draws_the_layer(tmp_path):
    """The page's own answer switches the layer ON with the constant off.

    ``_volume_layer_enabled`` asks, in order: the runtime box, ``POC_SHOW_VOLUME``,
    the PAGE policy ``run_web_vis`` publishes (:15873), and only then the
    module constant.  A vis dump carries ``e_abs_volume`` and at most one
    station, so the page's policy is True - and the layer must be drawn with
    ``SHOW_VOLUME_LAYER_DEFAULT = False`` and no environment variable.  The
    converse is asserted the other way round, through ``_show``: the box
    speaking OFF must take the layer and its panels OFF the plotter.
    """
    before = dict(app._VOLUME_LAYER_STATE)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(app, "SHOW_VOLUME_LAYER_DEFAULT", False)
        patch.delenv("POC_SHOW_VOLUME", raising=False)
        app._VOLUME_LAYER_STATE.clear()
        app._VOLUME_LAYER_STATE.update({"on": None, "page": False})
        try:
            with _render_doubled():
                live = _boot(tmp_path, with_volume=True)
                _silence_view(live)
            assert live.page["info"]["e_abs_volume"] is not None, (
                "the booted dump lost its |E| volume: there is no layer to "
                "switch on"
            )
            assert app._volume_layer_enabled() is True, (
                "with the constant False, POC_SHOW_VOLUME unset and the box "
                "silent, _volume_layer_enabled() is False - the page's own "
                "policy (published at poc_app.py:15873) never beat the "
                "constant, so a vis dump draws no layer on a bare run"
            )
            entry = _layer_entry(live)
            assert entry["actors"], (
                "the page recorded a volume_layer entry with no actors: the "
                "policy said draw and nothing was drawn"
            )
            assert [panel["axis"] for panel in entry["panels"]] == ["y", "z"], (
                "the policy drew the layer without its two cut panels: "
                f"{[panel['axis'] for panel in entry['panels']]}"
            )
            drawn = list(entry["actors"])
            on_screen = list(live.plotter.actors.values())
            assert all(actor in on_screen for actor in drawn), (
                "the layer recorded actors that are not on the plotter: the "
                "entry and the screen disagree about what the policy drew"
            )
            for axis in ("y", "z"):
                samples = _panel_samples(live, axis)
                assert samples.size > 1, (
                    f"the {axis} panel carries {samples.size} sample(s): "
                    "nothing of the field is painted on it"
                )
            # ... and it survives a redraw at another frame slider position.
            live.draw(1, "ycut")
            axes = [panel["axis"] for panel in _layer_entry(live)["panels"]]
            assert axes == ["y", "z"], (
                f"redrawing at another position left the panels {axes}: a panel "
                "the policy drew was lost"
            )

            # THE CONVERSE, last: the box speaking OFF wins over the page.
            # ``_show`` is the caller here on purpose - it is the gate
            # (:17291-17299), and it is the path a tick takes.
            app._VOLUME_LAYER_STATE["on"] = False
            assert app._volume_layer_enabled() is False
            live.show(1, "ycut")
            assert "volume_layer" not in live.handles, (
                "with the runtime switch OFF the layer is still in handles: "
                f"{sorted(live.handles)} - the off path must DROP the layer, "
                "not leave it on the plotter"
            )
            stray = [
                actor for actor in drawn if actor in live.plotter.actors.values()
            ]
            assert not stray, (
                f"{len(stray)} actor(s) of the dropped layer are still on the "
                "plotter after the switch went OFF: they would keep painting "
                "the |E| layer the page says is off"
            )
        finally:
            app._VOLUME_LAYER_STATE.clear()
            app._VOLUME_LAYER_STATE.update(before)
