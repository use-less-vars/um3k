"""The page's clock, and the sample that clock puts on screen, in one owner.

The viewer used to answer "what time is it" and "which stored frame is on
screen" in a dozen places: the frame total was re-derived at seventeen call
sites, and the position-to-volume mapping lived in a private plan dict that one
function built and every consumer re-read. One of those answers was wrong rather
than merely scattered - the number of positions was the SELECTED family's frame
count, so y-cut carried 2400 positions and x-cut 240, and the same play rate
advanced ten times as far per tick after a plane switch. A sweep therefore took
ten times as long depending on which picture the operator was looking at.

This module makes the master clock the FINEST recorded step axis, measured in
SOLVER STEPS (the dump's own 1-based numbering), and demotes the plane family to
a VIEW of it. The position count, the step at each position and the duration of
a sweep are then properties of the recording and cannot change when the picture
does. The REJECTED alternative is the one that shipped: count positions per
family, which is not a clock at all but a per-picture scale factor.

Two clocks are kept apart on purpose and are never added or divided by each
other. :class:`Timeline` counts solver steps; :class:`Layer` counts STORED
SAMPLES of one recorded series - 2400 y-cut frames, 240 x-cut frames and 24
volume frames on the reference archive. :meth:`Layer.index_for` is the only
place the two meet.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass

import numpy as np

__all__ = ["Frame", "Layer", "Timeline", "VOLUME_LAYER", "XCUT_LAYER", "YCUT_LAYER"]

YCUT_LAYER = "ycut"
XCUT_LAYER = "xcut"
VOLUME_LAYER = "volume"


def _monotonic(values) -> tuple[int, ...] | None:
    """One recorded step axis as ints, or None when it cannot be read.

    The port of ``poc_app._monotonic_axis``, kept semantically identical because
    two readers of the same dump must not disagree about whether its axis exists:
    None for an absent, empty, non-finite or BACKWARDS axis, and non-decreasing
    otherwise. None is this module's "no mapping can be defended".

    The REJECTED alternative is to sort a backwards axis into order. That reads as
    a repair and is not one: a dump whose captures run backwards is a broken
    record, and silently reordering it pairs frame 1 with the step of frame N.
    Equal neighbours are tolerated - a restart can legitimately record the same
    step twice - but nothing here invents an order the file did not state.
    """
    if values is None:
        return None
    try:
        axis = np.asarray(values).ravel()
    except (TypeError, ValueError):
        return None
    if axis.size < 1:
        return None
    try:
        as_float = axis.astype(float)
    except (TypeError, ValueError):
        return None
    if not bool(np.all(np.isfinite(as_float))):
        return None
    if as_float.size > 1 and bool(np.any(np.diff(as_float) < 0.0)):
        return None
    return tuple(int(value) for value in as_float.astype(int))


def _positive_int(value) -> int | None:
    """``value`` as a positive int, or None - the "not recorded" of a count."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _median(values: list[int]) -> int:
    """The median of a non-empty list of ints, as an int."""
    return int(round(float(np.median(np.asarray(values, dtype=float)))))


@dataclass(frozen=True)
class Layer:
    """One recorded series and which of its stored samples a solver step shows.

    ``steps`` are the solver steps the dump says its samples were captured at,
    one entry per stored frame and in the dump's own numbering - measured, never
    ``step // stride``: a restart or a dropped capture leaves a cadence that
    arithmetic would misread, and the reference writer states a stride of 4
    beside an axis that actually runs 1, 101, 201 in steps of 100.

    ``count`` and ``decimation`` are derived, not carried: a decimation is a
    MEASURED property of the axis (the median positive difference), so a layer
    cannot claim a cadence its frames do not have.
    """

    name: str
    steps: tuple[int, ...]

    @property
    def count(self) -> int:
        """How many samples this layer stored."""
        return len(self.steps)

    @property
    def decimation(self) -> int:
        """How many solver steps ONE stored sample spans, measured.

        The median of the positive differences between consecutive steps, so one
        dropped sample or one restart cannot restate the cadence of the whole
        film. 1 when it cannot be measured - fewer than two samples - which is
        also what makes the decimation clause DISAPPEAR instead of printing a
        "x1" over an undecimated layer.
        """
        if self.count < 2:
            return 1
        diffs = sorted(
            int(b) - int(a) for a, b in zip(self.steps, self.steps[1:]) if int(b) > int(a)
        )
        if not diffs:
            return 1
        return max(1, _median(diffs))

    def index_for(self, step: int) -> int:
        """The stored sample on screen at ``step``: SAMPLE AND HOLD, clamped.

        The LAST sample captured at or before ``step``, which is what a real
        instrument displays, and 0 when the step precedes the first capture.

        The REJECTED alternative is the NEAREST capture, which is what the viewer
        did until now. It is rejected because at position 50 of the reference
        archive - step 51, with captures at 1 and 101 - nearest shows the sample
        from step 101, i.e. the picture is drawing data from the FUTURE. A viewer
        used to read physics off the picture cannot do that: a held sample says
        "the last thing I actually measured", while a nearest one says "something
        that has not happened yet" and cannot be distinguished from it by eye.
        """
        if not self.steps:
            return 0
        try:
            wanted = int(step)
        except (TypeError, ValueError):
            return 0
        found = bisect_right(self.steps, wanted) - 1
        return max(0, min(self.count - 1, found))

    def bracket(self, step: int) -> tuple[int, int, float]:
        """The two captures around ``step`` and how far between them: (lo, hi, frac).

        The rule is EVALUATE AT THE PLAYHEAD: the caller blends the two stored
        captures by ``frac``, so the field is drawn at the time the clock names
        instead of at the time some earlier capture happened to record.

        ``lo`` is the stored sample at or before ``step`` - the index
        :meth:`index_for` returns, reused rather than re-derived, so the two
        answers can never disagree about which capture is held - and ``hi`` is
        the next stored sample, ``lo + 1`` clamped to the last. ``frac`` is 0.0
        when ``step`` sits exactly on ``steps[lo]``, when there is no next sample
        to reach, and when both captures share one step (a restart records the
        same step twice: nothing here may divide by a zero gap), else
        ``(step - steps[lo]) / (steps[hi] - steps[lo])`` clamped to [0.0, 1.0].

        What that means on screen: ``frac == 0.0`` is STORED DATA - the picture is
        a capture the dump actually holds, byte for byte - and ``frac > 0.0`` is a
        COMPOSITE of two stored captures, and the page must say so rather than
        pass a blend off as a measurement.

        The old sample-and-hold snapped because that was the rule until now:
        :meth:`index_for` answers with ONE index and can hold a capture but cannot
        state where between two captures the playhead stands, so a playback that
        wanted motion between captures had nothing to blend with.
        """
        lo = self.index_for(step)
        if not self.steps:
            return (lo, lo, 0.0)
        hi = min(lo + 1, self.count - 1)
        if hi == lo:
            return (lo, hi, 0.0)
        first = int(self.steps[lo])
        last = int(self.steps[hi])
        if last == first:
            return (lo, hi, 0.0)
        try:
            wanted = int(step)
        except (TypeError, ValueError):
            return (lo, hi, 0.0)
        if wanted <= first:
            return (lo, hi, 0.0)
        frac = (wanted - first) / (last - first)
        return (lo, hi, max(0.0, min(1.0, float(frac))))

    def span(self, index: int) -> tuple[int, int]:
        """The (first_step, last_step) during which stored sample ``index`` shows.

        Under sample-and-hold a frame owns everything up to the next capture.
        The LAST frame has no successor to bound it, so it owns one decimation
        window of its own rather than an invented infinity: that is the furthest
        the clock can run before a capture the dump does not have.
        """
        if not self.steps:
            return (0, 0)
        position = max(0, min(self.count - 1, int(index)))
        first = int(self.steps[position])
        if position + 1 < self.count:
            last = int(self.steps[position + 1]) - 1
        else:
            last = first + self.decimation - 1
        return (first, max(first, last))

    def label(self, index: int) -> str:
        """The layer's half of the on-screen sentence, e.g. "Frame 2 of 24".

        The wording is the viewer's existing one, preserved byte for byte because
        dozens of tests and the operator's own reading habit match on it:
        "Frame 4 of 24, Volume Decimated x100 @ step 301". The decimation clause
        rides ONLY on a decimated layer, so an undecimated one is never labelled
        with a cadence it does not have.

        The label names the SAMPLE and its capture step, and nothing else. A
        stored sample is HELD from its capture until the next one, and
        :meth:`span` is what states that window: the hold is a fact about the
        recording, not a footnote about one position, and the sentence this
        label completes already prints the player's step beside the capture's.
        """
        if not self.steps:
            return "Frame 0 of 0"
        position = max(0, min(self.count - 1, int(index)))
        text = f"Frame {position + 1} of {self.count}"
        decimation = self.decimation
        if decimation > 1:
            noun = "Volume Decimated" if self.name == VOLUME_LAYER else "Decimated"
            text += f", {noun} \u00d7{decimation} @ step {int(self.steps[position])}"
        return text


@dataclass(frozen=True)
class Frame:
    """Everything the page needs to know about ONE player position.

    ``position`` is the slider value, ``step`` the solver step it stands on,
    ``t_s``/``t_ns`` the recorded time of that step (NaN when the dump recorded
    no usable time base), ``layer_indices`` the stored sample of every layer that
    this position puts on screen, and ``layer_changed`` which of those layers
    ADVANCE here - the one fact a redraw that rebuilds a layer needs and a
    redraw that only swaps a scalar array must not pay for.
    """

    position: int
    step: int
    t_s: float
    t_ns: float
    layer_indices: dict[str, int]
    layer_changed: dict[str, bool]


@dataclass(frozen=True)
class Timeline:
    """The page's one clock: ``nsteps`` solver positions and the layers on them.

    ``steps`` is the MASTER axis - the recorded step of each player position, in
    order - and it is the finest stored axis the dump carries, so the player
    steps the recording at the resolution it was recorded at. ``dt_s`` and
    ``t_ns`` are the recorded time base and are None when the dump recorded none:
    an invented time base would turn "no time recorded" into a number, which is
    exactly the dishonesty the label is supposed to remove.
    """

    nsteps: int
    steps: tuple[int, ...]
    dt_s: float | None = None
    t_ns: tuple[float, ...] | None = None
    layers: dict[str, Layer] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if len(self.steps) != self.nsteps:
            raise ValueError(
                f"steps has {len(self.steps)} entries but nsteps is {self.nsteps}; "
                "the axis and its length are one record"
            )
        if self.layers is None:
            object.__setattr__(self, "layers", {})

    @property
    def last_index(self) -> int:
        """The highest legal position; 0 on an axis of one."""
        return max(0, int(self.nsteps) - 1)

    @classmethod
    def from_dump(cls, info: dict) -> "Timeline | None":
        """Read a viewer ``info`` dict, or None for a page with no timeline.

        THE PRECEDENCE, in one place: ``frame_index`` (recorded every solver
        step), else ``frame_index_xcut`` (a coarser recorded cadence), else
        ``e_abs_volume_step_index`` (every hundredth), else the bare frame count
        ``nt``/``nt_x`` expanded to 1..n. The finest axis wins because it is the
        only one on which a position can mean one solver step; taking a coarser
        one would quantise the clock to a recording decision.

        None is "no timeline", NEVER "zero frames": a bare field dump records no
        frame axis at all and gets no clock, rather than a clock of length zero
        that every consumer then has to guard against dividing by.
        """
        if not isinstance(info, dict):
            return None
        axes = {
            YCUT_LAYER: _monotonic(info.get("frame_index")),
            XCUT_LAYER: _monotonic(info.get("frame_index_xcut")),
        }
        if info.get("e_abs_volume") is not None:
            axes[VOLUME_LAYER] = _monotonic(info.get("e_abs_volume_step_index"))
        else:
            axes[VOLUME_LAYER] = None
        layers = {
            name: Layer(name=name, steps=steps)
            for name, steps in axes.items()
            if steps is not None
        }
        master = axes[YCUT_LAYER] or axes[XCUT_LAYER] or axes[VOLUME_LAYER]
        if master is None:
            counted = _positive_int(info.get("nt")) or _positive_int(info.get("nt_x"))
            if counted is None:
                return None
            master = tuple(range(1, counted + 1))
        recorded_dt = info.get("dt_s")
        try:
            dt_s = float(recorded_dt)
        except (TypeError, ValueError):
            dt_s = float("nan")
        if not math.isfinite(dt_s) or dt_s <= 0.0:
            dt_s = None
        times = info.get("t_ns")
        t_ns = None
        if times is not None:
            try:
                as_float = np.asarray(times, dtype=float).ravel()
            except (TypeError, ValueError):
                as_float = None
            if as_float is not None and as_float.size == len(master):
                t_ns = tuple(float(value) for value in as_float)
        return cls(
            nsteps=len(master), steps=tuple(master), dt_s=dt_s, t_ns=t_ns, layers=layers
        )

    def clamp(self, position) -> int:
        """``position`` as a legal index: an int, never negative, never past the end.

        Tolerant on purpose, because the writers of ``state.frame`` are a slider,
        four keyboard triggers and a play loop, and a page must not die because
        one of them handed over a None or a float. Junk is 0 - the first picture -
        rather than an exception or a silent 900-frame skip.
        """
        try:
            value = int(round(float(position)))
        except (TypeError, ValueError, OverflowError):
            return 0
        return max(0, min(self.last_index, value))

    def resolve(self, position) -> Frame:
        """The :class:`Frame` at ``position``: one step, one time, every layer.

        ``layer_changed`` is True where a layer's stored sample ADVANCES, which
        includes position 0 - that is where its first sample appears. It is
        computed from the PREVIOUS position's step rather than from the index, so
        an axis with a gap in it still answers correctly.
        """
        index = self.clamp(position)
        step = int(self.steps[index])
        seconds = self._seconds(index)
        previous_step = int(self.steps[index - 1]) if index > 0 else None
        indices: dict[str, int] = {}
        changed: dict[str, bool] = {}
        for name, layer in self.layers.items():
            held = layer.index_for(step)
            indices[name] = held
            changed[name] = previous_step is None or layer.index_for(previous_step) != held
        return Frame(
            position=index,
            step=step,
            t_s=seconds,
            t_ns=seconds * 1e9,
            layer_indices=indices,
            layer_changed=changed,
        )

    def _seconds(self, index: int) -> float:
        """The recorded time of ``index`` in seconds, or NaN when none was recorded.

        The dumped ``t_ns`` wins because it is the solver's own clock; ``dt_s``
        times the number of positions elapsed is the fallback, and it is indexed
        from 0 because a dump's first capture is its zero.
        """
        if self.t_ns is not None and 0 <= index < len(self.t_ns):
            value = float(self.t_ns[index])
            if math.isfinite(value):
                return value * 1e-9
        if self.dt_s is not None:
            return float(index) * float(self.dt_s)
        return float("nan")

    def layer(self, name: str) -> Layer | None:
        """The named layer, or None when this dump does not carry it."""
        return self.layers.get(name)

    def layer_index(self, name: str, position) -> int | None:
        """The stored sample of ``name`` on screen at ``position``, or None."""
        layer = self.layers.get(name)
        if layer is None:
            return None
        return layer.index_for(int(self.steps[self.clamp(position)]))

    def layer_bracket(self, layer_name: str, index) -> tuple[int, int, float] | None:
        """The named layer's bracket at POSITION ``index``, or None for no such layer.

        Takes a player position exactly as :meth:`layer_index` does, resolves the
        solver step that position stands on, and delegates to
        :meth:`Layer.bracket` - so the bracket's arithmetic lives in one place and
        this method only says which step the playhead is at. An unknown layer name
        is None, the same answer :meth:`layer_index` and :meth:`layer_label` give.
        """
        layer = self.layers.get(layer_name)
        if layer is None:
            return None
        return layer.bracket(int(self.steps[self.clamp(index)]))

    @property
    def max_step(self) -> int:
        """The LAST solver step this recording reached - the label's denominator.

        The same rule as ``poc_app.TimeAxis.max_step``: the larger of the frame
        count and the last entry of the recorded axis, so a recorded step can
        never outrun the denominator. ``nsteps`` alone is a COUNT of positions,
        and on a decimated master axis - 24 positions spanning steps 1, 101,
        ..., 2301 - using that count as the denominator is what printed
        "step 2301 / 24": a numerator larger than its own denominator.
        """
        if not self.steps:
            return 0
        return max(int(self.nsteps), int(self.steps[-1]))

    @property
    def stride(self) -> int:
        """How many solver steps ONE position spans, measured off the axis.

        The even spacing of the recorded axis, else 1 - the rule
        ``poc_app.build_time_axis`` applies when the dump states no stride of
        its own. 1 is also what a restart or a dropped capture yields, because
        an axis with two different spacings has no single cadence to quote, and
        a layer that quoted one anyway (:attr:`Layer.decimation` takes a median)
        would be measuring the cadence of a film it does not play.
        """
        steps = self.steps
        if len(steps) < 2:
            return 1
        spacing = int(steps[1]) - int(steps[0])
        if spacing <= 0:
            return 1
        if any(int(following) - int(previous) != spacing
               for previous, following in zip(steps, steps[1:])):
            return 1
        return spacing

    def caption(self, position) -> str:
        """The clock half of the label: "Step 1001 / 2400 (Stride 1) \u00b7 t = ...".

        The step sentence is the VIEWER'S, character for character:
        :meth:`_step_sentence` composes it from the recorded step,
        :attr:`max_step` and :attr:`stride`. The REJECTED alternative is the one
        that shipped - ``f"step {frame.step} / {self.nsteps}"``, a RECORDED step
        divided by a COUNT of positions - which printed "step 2301 / 24" on the
        decimated archive: a numerator larger than its own denominator, the one
        reading a label may never produce.

        The time is the recorded one, and "not recorded" is printed rather than
        a zero that would look like a measurement. It is read through
        ``_seconds`` rather than ``resolve`` so that a page with no recorded axis
        at all still answers instead of indexing an empty tuple.
        """
        index = self.clamp(position)
        sentence = self._step_sentence(index)
        t_ns = self._seconds(index) * 1e9
        if math.isfinite(t_ns):
            tail = f"t = {t_ns:.3f} ns"
        else:
            tail = "t = not recorded"
        return f"{sentence} \u00b7 {tail}"

    def _step_sentence(self, index: int) -> str:
        """The caption's step sentence: the recorded one, else the frame count.

        Degraded to exactly ``poc_app._frame_label``'s fallback - "Step {i} /
        {n}", no parenthetical and no stride - for the two cases in which no
        step can be named: a timeline with no recorded axis at all, and a record
        whose first capture sits at step 0, a base the dump never states, so
        "Step 0 / 12" would put a zero-based number under a one-based
        denominator and misname every frame on the page. A stride printed there
        would be an invented one: nothing was recorded to measure it from.
        """
        if not self.steps or int(self.steps[0]) < 1:
            return f"Step {int(index) + 1} / {int(self.nsteps)}"
        return f"Step {int(self.steps[index])} / {self.max_step} (Stride {self.stride})"

    def layer_label(self, name: str, position) -> str | None:
        """The named layer's half of the label, or None when there is no such layer."""
        layer = self.layers.get(name)
        if layer is None:
            return None
        index = self.clamp(position)
        return layer.label(layer.index_for(int(self.steps[index])))

    def plan(self, mode: str) -> dict | None:
        """The LEGACY position-to-indices dict, or None when there is no volume.

        Exactly the keys ``poc_app._build_volume_player_plan`` returns today -
        ``steps``, ``frames``, ``plane``, ``volume`` - so the producer can be
        swapped without touching a single consumer.

        ``mode`` is accepted and deliberately ignored: it names a VIEW. Handing a
        different dict to the x-cut page is how the old code made a plane switch
        change the playback speed by ten, and no argument of this method may do
        that again. The REJECTED alternative is to keep per-mode plans, which is
        two clocks pretending to be one.
        """
        volume = self.layers.get(VOLUME_LAYER)
        if volume is None or volume.count < 1:
            return None
        master = np.asarray(self.steps, dtype=float)
        samples = np.asarray(volume.steps, dtype=float)
        held = np.clip(
            np.searchsorted(samples, master, side="right") - 1, 0, volume.count - 1
        )
        return {
            "steps": tuple(int(step) for step in self.steps),
            "frames": int(self.nsteps),
            "plane": tuple(range(int(self.nsteps))),
            "volume": tuple(int(index) for index in held),
        }
