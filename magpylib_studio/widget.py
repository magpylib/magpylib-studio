"""The studio's 3D view, in a notebook cell.

The same three.js scene graph the VS Code panel draws, wrapped as an
`anywidget` so that a notebook can hold it::

    import magpylib as magpy
    from magpylib_studio.widget import SceneWidget

    SceneWidget(magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(1, 1, 1)))

`anywidget` is the widget protocol rather than a frontend, so the same object
draws in marimo, Jupyter, VS Code's notebooks and Colab. What marimo adds is
that the widget is *reactive*: a slider rebuilds the scene and the view
redraws, and a click in the view is a value the next cell reads -- which is
the parameter binding the studio's own GUI is heading for, with no protocol in
the middle, because the notebook already re-runs the cell.

Read only by default, and for the same reason `backend.py` is: what a view
can offer to edit is what the host can put back, and here the host is a cell
that has already run. Selection is the exception -- it is a value, not an
edit -- and `picked` gives back the magpylib objects that were clicked.

``editable=True`` is the other way round: the objects are copied into a
studio session in the kernel rather than left to the cell, so an edit has
somewhere to be kept. Dragged there, a magnet moves in the session, can be
undone, and comes back out as code. A scene written in code, or a path -- a
script's objects, or a scene the studio saved -- is a session already, and
the view shows that session itself, nothing copied, with the handles away
until asked.

The pencil among the view's tools asks: it puts the handles out. On a view
of a session, that is all it does. On a view of the cell's own objects, the
objects are copied into a session first, under the cell's names for them,
and ``editable`` reads True from that moment -- the one way a view changes
what it shows after it is made.

Imported only when a widget is actually drawn: the entry point magpylib
resolves while it is importing names `backend.py`, which stays down to
magpylib and numpy, and reaches this module from inside `show`. Nobody who
never draws a widget pays for ipywidgets.
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import html
import json
import math
import os
import pathlib
import string
import sys
import time
import warnings

import anywidget
import numpy as np
import traitlets

from magpylib_studio import threejs
from magpylib_studio.viewer import STATIC

#: How tall the scene is drawn when nobody says; see `threejs.DEFAULT_HEIGHT`.
DEFAULT_HEIGHT = threejs.DEFAULT_HEIGHT

#: What the export button saves the file as, before the browser asks.
EXPORT_NAME = "magpylib-scene.html"

#: The ways `SceneWidget.axes` says the scene's scale.
AXES = ("cube", "box", "none")
#: What an end of a measurement is, as the view's ruler names it.
_FEATURES = ("corner", "edge", "face", "surface", "curve")


def _named_end(end):
    """Whether `end` names a feature as a view does -- its kind, part and
    index -- or as `SceneWidget.measure` does, by a point in metres near it,
    which the view turns into one."""
    if not isinstance(end, dict) or end.get("objectId") is None:
        return False
    near = end.get("near")
    if "kind" not in end and isinstance(near, list | tuple) and len(near) == 3:
        return all(isinstance(x, int | float) and math.isfinite(x) for x in near)
    return (
        end.get("kind") in _FEATURES
        and isinstance(end.get("part"), int)
        and isinstance(end.get("index"), int)
    )


#: A saved view: the widget itself, run against a model this page holds. The
#: bundle and the scene travel gzipped and in base64 -- a third of the size,
#: and nothing in them can close the script element they sit in -- and are
#: unpacked with what every current browser has. Written without `$`, which
#: is `string.Template`'s.
_PAGE = string.Template("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>$title</title>
<style>
  :root { color-scheme: light dark; }
  body {
    margin: 0;
    padding: 12px;
    font: 13px/1.4 system-ui, sans-serif;
    background: #ffffff;
    color: #1f2328;
  }
  @media (prefers-color-scheme: dark) {
    body { background: #1e1e1e; color: #d4d4d4; }
  }
$css
</style>
</head>
<body>
<div id="magpy-root"></div>
<script type="text/plain" id="magpy-widget">$bundle</script>
<script type="text/plain" id="magpy-scene">$data</script>
<script type="text/plain" id="magpy-kernels">$kernels</script>
<script type="module">
// Saved by magpylib-studio (SceneWidget.write_html): the notebook widget and
// the scene it was showing, with nothing to fetch and no notebook behind it.
async function unpack(id) {
  const text = document.getElementById(id).textContent.trim();
  const bytes = Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
  const stream = new Blob([bytes])
    .stream()
    .pipeThrough(new DecompressionStream("gzip"));
  return new Response(stream).text();
}
const [source, scene] = await Promise.all([
  unpack("magpy-widget"),
  unpack("magpy-scene"),
]);
const { state, run, variants, arrays } = JSON.parse(scene);

// Each mesh's arrays, held once in `arrays` and named by their place there.
const SHARED = ["position", "index", "uv", "back_uv"];
(function share(value) {
  if (Array.isArray(value)) {
    if (value.length && typeof value[0] !== "object") return; // numbers
    for (const item of value) if (item && typeof item === "object") share(item);
  } else if (value.kind === "mesh") {
    for (const key of SHARED) {
      if (typeof value[key] === "number") value[key] = arrays[value[key]];
    }
  } else if (value.kind === "fieldsheet") {
    for (const key of ["triangles", "charge_densities"]) {
      if (typeof value[key] === "number") value[key] = arrays[value[key]];
    }
  } else {
    for (const item of Object.values(value)) {
      if (item && typeof item === "object") share(item);
    }
  }
})({ state, run, variants });

// The scene's variants, when the page carries them: each a scene drawn ahead,
// what they share held once, in `pool`, and named by its place there.
const decoded = (drawn) => {
  const payload = { ...drawn.values };
  for (const [key, places] of Object.entries(drawn.items)) {
    payload[key] = places.map((at) => variants.pool[at]);
  }
  return payload;
};
if (variants) state.payload = decoded(variants.start);
let variant = variants ? variants.panel.variant : null;
// The frames that answer: the start's run, or the variant's shown, pooled.
let frames = run;
let pooled = false;

// The model the widget is written against, held here. A frame of the run --
// what the widget would ask python for -- is answered from the run this file
// carries, so a saved path still plays; and a variant, from those it carries.
const listeners = {};
function emit(event, value) {
  for (const listener of listeners[event] || []) listener(value);
}
function ids(tree, into = new Set()) {
  for (const node of tree) {
    into.add(node.id);
    ids(node.children, into);
  }
  return into;
}
// A variant's scene in place of the one drawn, keeping what is selected,
// hidden and faded where those objects still are, as a view with python does.
function use(name) {
  const drawn = variants.scenes[name];
  variant = name;
  const kept = ids(drawn.tree);
  frames = drawn.run || [];
  pooled = true;
  model.set("tree", drawn.tree);
  model.set("frames", drawn.frames || 1); // read as the scene is drawn
  model.set("payload", decoded(drawn));
  for (const key of ["selected", "hidden"]) {
    model.set(key, state[key].filter((id) => kept.has(id)));
  }
  for (const key of ["faded", "color_range"]) {
    const entries = Object.entries(state[key]).filter(([id]) => kept.has(id));
    model.set(key, Object.fromEntries(entries));
  }
}
function answer({ id, method, params }) {
  let reply;
  if (variants && method === "get_variables") {
    reply = { result: { ...variants.panel, variant } };
  } else if (variants && method === "use_variant" && variants.scenes[params.name]) {
    use(params.name);
    reply = { result: { ok: true } };
  } else if (variants && method === "variant_scene" && variants.scenes[params.name]) {
    // a tile of the grid of variants: the variant's scene, or a step of its run
    const drawn = variants.scenes[params.name];
    const step = (drawn.run || [])[params.frame ?? -1];
    const scene = decoded(step || drawn);
    reply = { result: { ok: true, scene, tree: drawn.tree, frames: drawn.frames || 1 } };
  } else {
    const message = "a saved page has no python to answer " + method;
    reply = { error: { type: "MethodError", message } };
  }
  setTimeout(() => emit("msg:custom", { kind: "rpc", id, ...reply }));
}
const model = {
  get: (key) => state[key],
  set(key, value) {
    state[key] = value;
    emit("change:" + key, value);
  },
  save_changes() {},
  on(event, listener) {
    (listeners[event] ||= []).push(listener);
  },
  off() {},
  send(message) {
    if (message.kind === "rpc") return answer(message);
    if (message.kind !== "frame" || !frames.length) return;
    const at = Math.max(0, Math.min(message.index, frames.length - 1));
    if (!frames[at]) return; // the payload's own step, never asked for
    const frame = pooled ? decoded(frames[at]) : frames[at];
    setTimeout(() =>
      emit("msg:custom", { kind: "frame", ...frame, runId: message.runId }),
    );
  },
};

// As tall as the window, less the margins.
const fit = () => model.set("height", Math.max(240, innerHeight - 26));
fit();
addEventListener("resize", fit);

const url = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
const bundle = await import(url);
// A sensor dragged here has its lines drawn again by the page itself, from
// material-response's compiled kernels, where the page carries them (#176).
if (document.getElementById("magpy-kernels").textContent.trim()) {
  try {
    const kernels = JSON.parse(await unpack("magpy-kernels"));
    model.pageEditor = await bundle.pageEditor(model, kernels);
    window.magpyPageEditor = model.pageEditor; // as window.scene3d, for a look in
  } catch (error) {
    console.warn("magpylib-studio: the field kernels did not load", error);
    // said on the page's pencil, greyed (`showComputes` in widget.mjs)
    model.pageFailure = String(error?.message ?? error);
  }
}
bundle.default.render({ model, el: document.getElementById("magpy-root") });
</script>
</body>
</html>
""")


def _packed(text):
    """`text`, gzipped and in base64. `mtime=0`, so one scene is one file."""
    raw = gzip.compress(text.encode("utf-8"), mtime=0)
    return base64.b64encode(raw).decode("ascii")


#: The arrays of a mesh a page holds once (`_compacted`).
_SHARED = ("position", "index", "uv", "back_uv")
#: The digits a page keeps of a mesh's coordinates, counted from its largest:
#: as many as the engine sends them with (`threejs.COORDINATE_DIGITS`), past
#: the seven of the float32 buffer the view draws, so a snap on a page still
#: lands where the engine put it, and short of float64's noise --
#: ``0.08030000000000001`` for 0.0803 -- which compresses poorly.
_POSITION_DIGITS = threejs.COORDINATE_DIGITS
#: The decimals a page keeps of a mesh's colour coordinate: its place on a
#: table of `threejs.LUT_SIZE` colours, forty times finer than a step.
_UV_DECIMALS = 4


def _rounded(values, digits=None, decimals=None):
    """`values` rounded to `decimals`, or to `digits` counted from the
    largest of them; as they are where one is a pen lift (None)."""
    array = np.asarray(values, dtype=float)
    if not array.size or np.isnan(array).any():
        return values
    if decimals is None:
        largest = float(np.abs(array).max())
        if largest == 0:
            return values
        decimals = digits - int(np.ceil(np.log10(largest)))
    return np.round(array, decimals).tolist()


class _Shared:
    """Mesh arrays held once, as a page holds them (`_compacted`), and how
    much a page weighs as values are added to it (`weight`)."""

    def __init__(self):
        self.arrays, self.places = [], {}
        self.added = 0  # the JSON of the arrays held, in characters

    def _place(self, values):
        # by a digest of its JSON, not the JSON: one array's text at a time
        text = json.dumps(values, allow_nan=False)
        key = hashlib.blake2b(text.encode(), digest_size=16).digest()
        if key not in self.places:
            self.places[key] = len(self.arrays)
            self.arrays.append(values)
            self.added += len(text) + 1
        return self.places[key]

    def _mesh(self, item):
        item = dict(item)
        if item.get("position") is not None:
            item["position"] = _rounded(item["position"], digits=_POSITION_DIGITS)
        for key in ("uv", "back_uv"):
            if item.get(key) is not None:
                item[key] = _rounded(item[key], decimals=_UV_DECIMALS)
        for key in _SHARED:
            if isinstance(item.get(key), list):
                item[key] = self._place(item[key])
        return item

    def compacted(self, value):
        """`value` with its meshes' arrays named by their place in `arrays`,
        which holds each once. `value` is left as it was."""
        if isinstance(value, dict):
            if value.get("kind") == "mesh":
                return self._mesh(value)
            if value.get("kind") == "fieldsheet":
                # a sheet's arrays for a page's field (#176): the triangles
                # are the same at every step, the charges where it stood still
                return {
                    **value,
                    **{
                        k: self._place(value[k])
                        for k in ("triangles", "charge_densities")
                    },
                }
            return {key: self.compacted(v) for key, v in value.items()}
        if isinstance(value, list):
            if value and isinstance(value[0], (int, float, str)):
                return value  # numbers, or names: no mesh in them
            return [self.compacted(v) for v in value]
        return value

    def weight(self, value):
        """What `value` adds to a page holding what was weighed before, as
        JSON: itself, its arrays named, and the arrays it was first to hold."""
        before = self.added
        text = json.dumps(self.compacted(value), allow_nan=False)
        return len(text) + self.added - before


def _compacted(saved):
    """`saved` as a page holds it (#137): each mesh's arrays held once, in
    ``arrays``, and named by their place there, which the page puts back --
    a plate no step moves is the same in every frame of every variant, and
    gzip, its window 32 KB, does not see it repeated. Their float64 noise is
    rounded off first, so equal arrays read equal and the rest compress.
    `saved` is left as it was: its payload is the view's own."""
    shared = _Shared()
    return {**shared.compacted(saved), "arrays": shared.arrays}


def _weigher(page):
    """What `limit` weighs a view's run and variants by: their JSON, as the
    studio's panel is handed them -- or for a page, as it holds them, each
    mesh's arrays once (`_Shared.weight`), often a third of that."""
    if page:
        return _Shared().weight
    return lambda value: len(json.dumps(value, allow_nan=False))


def _pooled(payload, pool, places):
    """`payload` for a page that holds several: each list of items as their
    places in `pool`, which holds each item once, and the rest as it is.
    `places` is where each item already is, by its JSON."""
    items, values = {}, {}
    for key, value in payload.items():
        if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
            values[key] = value
            continue
        at = items[key] = []
        for item in value:
            text = json.dumps(item, sort_keys=True, allow_nan=False)
            if text not in places:
                places[text] = len(pool)
                pool.append(item)
            at.append(places[text])
    return {"items": items, "values": values}


def _said_of_frames(session):
    """Warn where a run's frames could not be solved at their own step
    (`frames_not_solved`): a page has nobody to tell when it is played."""
    said = session.frames_not_solved()
    if said:
        warnings.warn(
            f"magpylib-studio: a run's sheets are not solved at each step: {said}",
            stacklevel=4,
        )


class _Progress:
    """How far writing a page from a cell has got, `total` steps of work --
    a variant drawn, a frame solved and drawn -- said to `view` as it goes:
    the kernel is busy writing it, seconds for a run beside variants, and
    the view would otherwise sit still. Said only once it has taken a
    moment, and no more than ten times a second. Not to be cancelled from
    the view, which the busy kernel would not hear: the view's own export
    is written a piece at a time instead (`SceneWidget._export_more`)."""

    _AFTER = 0.3
    _EVERY = 0.1

    def __init__(self, view, total):
        self.view, self.total, self.count = view, max(int(total), 1), 0
        self.started = time.perf_counter()
        self.said = None  # when it last said, None before the first

    def tick(self, name=None):
        self.count += 1
        # a variant whose run is longer than the scene's
        self.total = max(self.total, self.count)
        now = time.perf_counter()
        if now - self.started < self._AFTER:
            return
        if self.said is not None and now - self.said < self._EVERY:
            return
        self.said = now
        self.view.send(_progress(self.count, self.total, name))

    def done(self):
        if self.said is not None:
            # said as done, which no count is taken for: a variant whose
            # run is longer than the scene's reaches its total early
            self.view.send(
                {
                    "kind": "progress",
                    "done": self.count,
                    "total": self.count,
                    "final": True,
                }
            )


def _progress(done, total, name=None, job=None):
    """A message telling the view how far writing a page has got: `job`
    names the view's own export, which the view may cancel."""
    said = {
        "kind": "progress",
        "done": done,
        "total": total,
        "text": "Writing…" + (f" {name}" if name else ""),
    }
    if job is not None:
        said["job"] = job
    return said


def _snapshot(session):
    """Copies of `session` as it is now, one per call: what a page is
    written from, so that the view's own session is left as it is -- and a
    page written a piece at a time, between edits, holds the scene as it was
    when it was asked for."""
    from magpylib_studio.session import MagpylibStudioSession

    doc = json.dumps(session.to_dict())
    base, follower = session._base_dir, session.follower
    # what the sheets were solved for is the view's, not the page's start
    solved_for = {
        key: dict(seen) for key, seen in getattr(session, "_solved_for", {}).items()
    }

    def copy():
        made = MagpylibStudioSession()
        made.load_scene(json.loads(doc), base)
        made.follower = follower
        made._solved_for = {key: dict(seen) for key, seen in solved_for.items()}
        made._stale = None
        return made

    return copy


def _finished(steps):
    """What the generator `steps` returns, run to its end."""
    while True:
        try:
            next(steps)
        except StopIteration as done:
            return done.value


def _page_field(session):
    """`_page_field_why`'s field alone."""
    return _page_field_why(session)[0]


def _page_field_why(session):
    """What a page's scene carries for a sensor dragged in it (#176,
    `page_field_why`), and why it carries nothing where it draws lines: only
    where the page can carry the compiled kernels too, which
    magpylib-material-response ships from 0.15.0 -- without them, bytes the
    page could not use."""
    from magpylib_studio import fieldlines

    if not session.draws_field:
        return None, None  # no lines, nothing to draw again
    kernels = fieldlines.page_kernels()
    if kernels is None:
        field, why = session.page_field_why(fieldlines.PAGE_KERNELS)
        if field is None and why is None:
            return None, None  # no sensor to drag
        # whatever the scene holds, the page could compute none of it
        return None, "material-response's compiled field kernels were not found"
    # kernels of before they had wires or balls speak the same API: what
    # they have is what their glue exports
    computes = frozenset(
        name for name in fieldlines.PAGE_KERNELS if f"function {name}(" in kernels[0]
    )
    return session.page_field_why(computes)


def _drawing_ahead(copy, names, payload, runs=True, keep=None, page=False):
    """The variants `names` of the scene of `copy`, a copy of the view's
    session (`_snapshot`), each as a click on a page with no python behind
    it draws it (#118): its scene and its tree, with `payload`, what the
    page opens on, pooled with them -- a mesh no variant moves is held once.
    Each from the scene as it is now -- a variant naming fewer variables
    than the scene has leaves the others as they are here, whichever was
    clicked before -- and solved again as an edit would solve it, by the
    view's own `follow_edits` if it has one (`followed`). One the scene
    cannot use is left out: the row says why, as the panel does. Each
    carries its run, unless `runs` is False -- of its steps those `keep`
    names (`_within`), where it names some. For a `page`, each variant's
    scene carries what a sensor dragged in it needs (`page_field`). A
    generator, which yields the variant's name after each variant drawn and
    each frame, and returns what the page holds."""
    pool, places = [], {}
    start = _pooled(payload, pool, places)
    panel = copy.get_variables()  # as the scene is, before any variant
    # the page's row offers only the variants it carries
    for key in ("variants", "unusable"):
        if key in panel:
            panel[key] = {k: v for k, v in panel[key].items() if k in names}
    if panel.get("variant") not in names:
        panel["variant"] = None
    scenes = {}
    for name in names:
        result = copy.followed(lambda name=name: copy.use_variant(name))
        yield name
        if result.get("ok"):
            drawn = copy.get_scene()
            field = _page_field(copy) if page else None
            if field is not None:
                drawn = {**drawn, "page_field": field}
            scenes[name] = {**_pooled(drawn, pool, places), "tree": copy.object_tree()}
            steps = copy.path_steps() if runs else 1
            if steps > 1:
                # its own run, each frame drawn ahead -- its sheets solved and
                # its lines drawn at its step -- and pooled with the rest; the
                # step the scene draws needs none
                scenes[name]["frames"] = steps
                run = scenes[name]["run"] = []
                for i in range(steps):
                    if i == drawn.get("step") or not _within(i, keep):
                        run.append(None)  # drawn from its payload, or cut
                        continue
                    run.append(_pooled(copy.get_scene(frame=i), pool, places))
                    yield name
                _said_of_frames(copy)
        if copy.get_history()["undo"]:
            copy.undo()  # the next from the scene as it is now
    return {
        "pool": pool,
        "start": start,
        "scenes": scenes,
        "panel": panel,
    }


def _kept(steps, frames):
    """`steps`, the ``(first, last)`` of a run of `frames` a page keeps, as
    two steps it has -- or None for the whole of it, or no run."""
    if steps is None or frames <= 1:
        return None
    try:
        first, last = (int(step) for step in steps)
    except (TypeError, ValueError):
        raise ValueError(
            f"steps is (first, last), two steps of the run: not {steps!r}"
        ) from None
    if not 0 <= first <= last < frames:
        raise ValueError(
            f"steps {first}..{last} are not a stretch of the run's {frames} "
            f"steps, 0..{frames - 1}"
        )
    return None if (first, last) == (0, frames - 1) else (first, last)


def _within(step, keep):
    """Whether `step` is one of those `keep` names, the whole run for None."""
    return keep is None or keep[0] <= step <= keep[1]


def _cut(saved, first, last):
    """`saved`, a page's (`SceneWidget._saving`), holding only the steps
    `first` to `last` of its run, and its variants' runs as far as they go:
    their frames, the paths and poses that play them, and the overlaps at
    each, counted again from 0. A payload whose own step is cut away draws
    none of those kept, `step` -1, and the view asks for the first. The
    view's own payload is left as it was; what is cut is copied."""
    state = saved["state"]
    whole = state["frames"]
    if whole <= 1:
        return  # carried still after all: too big to carry its run
    kept = last - first + 1
    state["frames"] = kept
    if state.get("duration"):
        state["duration"] = state["duration"] * (kept - 1) / (whole - 1)
    if state.get("payload") is not None:
        state["payload"] = _cut_drawn(state["payload"], first, last, whole)
    if state.get("step") is not None and not (state.get("payload") or {}).get(
        "path_indices"
    ):
        # counted from the first kept, as the frames are; a run that names
        # its steps (`path_indices`) keeps their names
        state["step"] = min(max(state["step"] - first, 0), kept - 1)
    saved["run"] = _cut_run(saved["run"], first, last, kept, whole)
    variants = saved.get("variants")
    if not variants:
        return
    start = variants["start"]
    variants["start"] = {
        **start,
        "values": _cut_drawn(start["values"], first, last, whole),
    }
    for name, scene in variants["scenes"].items():
        steps = scene.get("frames", 1)
        if steps <= 1:
            continue
        at, to = min(first, steps - 1), min(last, steps - 1)
        variants["scenes"][name] = {
            **scene,
            "values": _cut_drawn(scene["values"], at, to, steps),
            "run": _cut_run(scene["run"], at, to, to - at + 1, steps),
            "frames": to - at + 1,
        }


def _cut_run(run, first, last, kept, whole):
    """A run's frames `first` to `last`, numbered again; a run the payload
    carries as motion has none (``[]``)."""
    if len(run) != whole:
        return run
    out = []
    for i, frame in enumerate(run[first : last + 1]):
        if frame is not None:
            if "items" in frame:  # pooled with a variant's (`_pooled`)
                values = {**frame["values"], "frame": i, "frames": kept}
                frame = {**frame, "values": values}
            else:
                frame = {**frame, "frame": i, "frames": kept}
        out.append(frame)
    return out


def _cut_drawn(payload, first, last, whole):
    """A payload of a run of `whole` steps, as `_cut` keeps it: each pose,
    change, path and step's overlaps from `first` to `last`, and its own step
    counted from `first` -- -1 once that is cut away."""
    payload = dict(payload)

    def kept(steps):
        if not steps:
            return steps
        return [steps[min(i, len(steps) - 1)] for i in range(first, last + 1)]

    for key in ("tracks", "changes"):
        if payload.get(key):
            payload[key] = [kept(steps) for steps in payload[key]]
    if payload.get("paths"):
        payload["paths"] = {
            key: {part: kept(steps) for part, steps in path.items()}
            for key, path in payload["paths"].items()
        }
    by_step = payload.get("overlaps_by_step")
    if by_step:
        # held a few steps apart, as the view reads them (`overlapsAt`)
        span = max(whole - 1, 1)
        payload["overlaps_by_step"] = [
            by_step[round(i * (len(by_step) - 1) / span)]
            for i in range(first, last + 1)
        ]
    elif last < whole - 1 and payload.get("overlaps"):
        payload["overlaps"] = []  # those of the last step, which is cut
    # a session's payload draws its last step, a captured run's its first
    drawn = payload.get("step") or 0
    payload["step"] = drawn - first if first <= drawn <= last else -1
    if payload.get("path_indices"):
        payload["path_indices"] = payload["path_indices"][first : last + 1]
    return payload


def _drawn_step(payload):
    """The step of the path `payload` draws, as `SceneWidget.step` counts:
    a captured run's first, a session's last -- in a run magpylib kept fewer
    frames of, the path's step that frame is."""
    drawn = max(payload.get("step") or 0, 0)
    steps = payload.get("path_indices")
    return steps[min(drawn, len(steps) - 1)] if steps else drawn


def _positions(tree, at=""):
    """Each node's id, and where it sits: ``"0"``, ``"0/1"``, ``"0/1/3"``.

    The same addressing the legend folds by.
    """
    for i, node in enumerate(tree):
        path = f"{at}/{i}" if at else str(i)
        yield node["id"], path
        yield from _positions(node["children"], path)


class SceneWidget(anywidget.AnyWidget):
    """A magpylib scene as a three.js scene graph.

    Built from the `Scene` a display backend is handed, so everything
    magpylib draws -- magnets, currents, sensors, field arrows, paths,
    `style.model3d` extras -- arrives the way `show` composed it.
    """

    _esm = STATIC / "widget.js"
    _css = STATIC / "widget.css"

    #: The scene as buffers. Replacing it redraws, keeping the camera.
    payload = traitlets.Dict().tag(sync=True)
    #: Which objects are outlined, by the ids `payload` uses. Written by a
    #: click in the view or the legend and readable from the notebook -- and
    #: the other way about: assigning to it moves the outline.
    selected = traitlets.List(traitlets.Unicode()).tag(sync=True)
    #: Which objects are not drawn, by the same ids. Written by the legend's
    #: eye, and assignable from the notebook like `selected`.
    hidden = traitlets.List(traitlets.Unicode()).tag(sync=True)
    #: How faintly objects are drawn, by the same ids: the share of their own
    #: opacity, from 0.1 to below 1; an object not named is drawn whole.
    #: Written by sliding the legend's eye, assignable from the notebook. A
    #: view setting: the scene's own style is not touched.
    faded = traitlets.Dict(
        value_trait=traitlets.Float(), key_trait=traitlets.Unicode()
    ).tag(sync=True)
    #: The range each sensor's colours span, by its id: ``[low, high]`` of
    #: |field| in SI -- tesla for B -- cut from what its pixels read, its
    #: colormap stretched over it and the field past either end in that end's
    #: colour; a sensor not named spans all it reads. Its pixels and field
    #: lines alike. Written by the colour bar's handles, which show for a
    #: sensor the field colours, assignable from the notebook. A view
    #: setting, as `faded` is, kept by an export.
    color_range = traitlets.Dict(
        value_trait=traitlets.List(traitlets.Float(), minlen=2, maxlen=2),
        key_trait=traitlets.Unicode(),
    ).tag(sync=True)
    #: One colour scale for the sensors that can share one -- the same
    #: colormap and scaling: each coloured over what they read together, or
    #: one cut of `color_range` given to them all, so that their colours
    #: compare. One colour bar stands for them. The bar's switch; a view
    #: setting, kept by an export.
    color_shared = traitlets.Bool(False).tag(sync=True)
    #: How the scene's scale is said: ``"cube"``, the default, a scale bar and
    #: a cube to look from a side by, in a corner; ``"box"``, the graduated box
    #: round it; or ``"none"``. A cell can put it away for a clean picture, and
    #: an export keeps it that way. ``True`` and ``False``, which it took
    #: before there was a choice, are the box and none.
    axes = traitlets.Union(
        [traitlets.Enum(AXES), traitlets.Bool()], default_value="cube"
    ).tag(sync=True)
    #: Whether currents and field lines flow: pulses running along a wire,
    #: down a strip or over a sheet the way the current runs, and along a
    #: field line the way the field points -- whether a run plays or not,
    #: and still for whoever asks the system for less motion. While currents
    #: flow, the arrows magpylib draws to say the same are away, unless a
    #: style asked for them. Off, the arrows are back and the field lines
    #: stand; an export keeps it.
    flow = traitlets.Bool(True).tag(sync=True)
    #: Light or dark. ``"auto"`` wears whatever the view sits on -- the
    #: notebook's output area, which is not always the page's theme -- and
    #: the system's setting when nothing behind it says.
    theme = traitlets.Enum(("auto", "light", "dark"), default_value="auto").tag(
        sync=True
    )
    #: The objects `identify` was given, as their Collection hierarchy: nodes
    #: of ``{id, label, kind, children}``. What the legend draws.
    tree = traitlets.List().tag(sync=True)
    height = traitlets.Int(DEFAULT_HEIGHT).tag(sync=True)
    #: Steps in the run, how long it should take, and whether it starts over
    #: at the end -- magpylib's own animation settings. One frame means there
    #: is nothing to play and the view shows no controls for it.
    frames = traitlets.Int(1).tag(sync=True)
    duration = traitlets.Float(5.0).tag(sync=True)
    repeat = traitlets.Bool(False).tag(sync=True)
    #: The step of the path the view shows: the row of ``sensor.getB(...)``
    #: for that moment of the run, which a plot beside the view follows with
    #: ``view.observe(..., "step")``. The view says it when the run stops on
    #: one -- paused, at its end, scrubbed to, a few times a second while the
    #: thumb moves -- and not at each frame it plays. Set from code, the view
    #: stops there. In a run magpylib kept fewer frames of
    #: (``animation_maxframes``) it is the nearest step kept, and the counter
    #: under the view counts the path's steps too. A new scene starts at the
    #: step it is drawn at -- a capture's first, a session's last -- or at one
    #: given to the constructor, and a page saved opens on it.
    step = traitlets.Int(0).tag(sync=True)
    #: Whether the view's handles are out. Out, its objects are a studio
    #: session's, which keeps what a drag does to them -- see `objects`:
    #: ``SceneWidget(..., editable=True)`` from the start, or the pencil among
    #: the view's tools later, which is ``view.editable = True`` from code. A
    #: view of the cell's own objects copies them into a session at that
    #: moment; one of a scene written in code, or of a path, has a session
    #: already and only puts the handles out. A view of nothing refuses,
    #: having nothing to edit. Set back -- the pencil pressed again -- the
    #: handles go away; the session, and the edits in it, stay. ``None`` is
    #: a view for looking only: no pencil, and the trait refuses to turn on.
    editable = traitlets.Bool(False, allow_none=True).tag(sync=True)
    #: Counts the edits the notebook has been told of, in an editable view: a
    #: drag's end, an undo, a redo, a `set` or a `set_variable` -- each that
    #: changed something. A cell that reads the widget in marimo re-runs when
    #: it changes, and ``observe(..., "revision")`` hears of each in Jupyter.
    #: Not the poses in between, which would be once a frame.
    revision = traitlets.Int(0).tag(sync=True)
    #: What the edit `revision` counted was: ``{"by": "drag" | "set" | "undo" |
    #: "redo", "objects": [...], "changed": {id: {field: value}}}`` for a drag
    #: or a `set`, and for an undo or a redo the step it took back or put back,
    #: by the session's name for it (``"step"``); for a `set_variable`,
    #: ``{"by": "set_variable", "variable": name, "value": value}``. Set
    #: before `revision`, so a callback on that reads this one's news.
    last_edit = traitlets.Dict().tag(sync=True)
    #: The scene's variables as resolved, ``{name: value}``, in a view with a
    #: scene of its own: what the view's own sliders set -- the variables
    #: panel among its tools, with the handles -- and what a cell reads to
    #: follow them. Changes once per settled edit, with `revision`. Empty for
    #: a view of the cell's own objects, which has no variables.
    #:
    #: Assignable, like `selected`: ``view.variables = {"n": 12}`` sets what
    #: differs, as one edit, and the trait reads the scene back, every
    #: variable included. So another control's trait can be tied to it both
    #: ways with ``traitlets.link`` -- a wigglystuff call expression, say --
    #: and the two move together; the view's model is the one that owns the
    #: numbers. A name the scene has no variable of is refused.
    variables = traitlets.Dict().tag(sync=True)
    #: The scene's variants, by name, in a view with a scene of its own: a
    #: row of them along the foot of the view, a click each setting their
    #: values as one edit, as `use_variant` does. A page saved from the view
    #: carries them (`to_html`). Empty in a view made for looking only, whose
    #: scene a click would edit. Follows the scene; not for assigning.
    variants = traitlets.List(traitlets.Unicode()).tag(sync=True)
    #: The variants shown each in a pane beside the scene's, in the order
    #: they are laid out: a chip dragged up into the view, or the grid
    #: button at the foot, adds to it, a pane's x takes away. A cell reads it
    #: to follow what is on screen -- a curve for each, say, from
    #: ``session.variant_session(name)``, the copy the pane is drawn from.
    #:
    #: Assignable: ``view.panes = ["wide"]`` opens those, laid out as the
    #: grid button lays them, and closes the others; ``[]`` is the scene
    #: alone. The variant the scene is at is in the scene's own pane, so
    #: opens none, and twelve panes is the most, the scene's included: the
    #: trait then reads what the view opened. A name the scene has no
    #: variant of is refused.
    panes = traitlets.List(traitlets.Unicode()).tag(sync=True)
    #: The variants selected, in the order they were: a click on a variant's
    #: chip at the foot of the view, or on a pane's name, selects it alone,
    #: Ctrl-click or Cmd-click adds it or takes it out. A click on a chip
    #: also sets the scene to the variant, a Ctrl-click does not, and a
    #: pane's name never does: the selection is apart from the variant the
    #: scene is at. A cell reads it to plot what was picked -- a curve for
    #: each, from ``session.variant_session(name)``.
    #:
    #: Assignable: ``view.selected_variants = ["wide", "narrow"]`` marks
    #: those; ``[]`` marks none. A name the scene has no variant of is
    #: refused.
    selected_variants = traitlets.List(traitlets.Unicode()).tag(sync=True)
    #: The ruler's measurements (#125), in the order they were made: each a
    #: dict of its two ends, ``"a"`` and ``"b"`` -- which feature of which
    #: drawn object, as the view names it -- and what it reads in the scene's
    #: view: ``"length"`` in metres, or ``"angle"`` in degrees where two
    #: edges or faces meet, the other None. A cell reads it once a
    #: measurement is made or taken away, and once the scene settles after
    #: an edit moved one. A page saved from the view carries them
    #: (`to_html`), drawn as it opens.
    #:
    #: Assignable: ``[]`` takes them all away, and a list read from this
    #: view, or one showing the same objects, puts those back; what they read
    #: comes back from the view. `measure` adds one from a script, its ends
    #: named by points at their features.
    measurements = traitlets.List(traitlets.Dict()).tag(sync=True)
    #: Prototype (#45): lines of the field through the pixels of each sensor
    #: that reads it, drawn while a drag moves the magnets. An editable view's.
    #: Its switch in the view is the eye on each sensor's field lines, a row
    #: beneath it in the legend: one shown turns them on, all hidden off.
    field_lines = traitlets.Bool(False).tag(sync=True)
    #: A map of |field| on each such sensor's plane, from the grid its lines
    #: are drawn from: its eye is the map's row beneath the sensor, as the
    #: lines' is theirs.
    field_map = traitlets.Bool(False).tag(sync=True)
    #: Whether a page saved from the view can carry material-response's
    #: field kernels (`fieldlines.kernel_files`), for its sensors to be
    #: dragged in it (#176): where not, the export does not offer it.
    _page_kernels = traitlets.Bool(False).tag(sync=True)
    #: The panel an editable view opens with, docked beside it:
    #: ``"variables"``, a slider per variable, or ``"object"``, the
    #: selection's properties. None, the default, opens neither: the toggles
    #: at the foot of the edit column do.
    open_panel = traitlets.Enum(
        ("variables", "object"), default_value=None, allow_none=True
    ).tag(sync=True)

    #: What an editable view may ask of its session: a drag, and undoing one;
    #: the variables, to list and to set, with a typed value read through
    #: `quantity` and the expression help. Nothing that runs a file -- a
    #: script or a scene to load -- which the view has no need of.
    VIEW_CALLS = frozenset(
        {
            "begin_interaction",
            "end_interaction",
            "apply_edits",
            "undo",
            "redo",
            "reset",
            "get_scene",
            "get_variables",
            "set_variable",
            "restore_variable",
            # a variant from the panel's dropdown: its values, as one edit
            "use_variant",
            # and each variant's scene, for the grid of them (#127)
            "variant_scene",
            "drop_variant_copies",
            "quantity",
            "expression_help",
            # the object panel: the selection's parameters and pose
            "list_objects",
            "get_params",
            "get_transform",
            "read_values",
            "set_param",
            "set_transform",
            # and its style tree: the schema its widgets are built from, the
            # values they show, a property set and one reset
            "get_schema",
            "get_values",
            "apply_edit",
            "reset_style",
            # the legend: an overlap marked as meant, and the gap between two
            # objects selected
            "set_overlap_intended",
            "get_gap",
            # a sensor's field region: its ↺ in the object panel
            "get_field_region",
            "set_field_region",
        }
    )
    #: The calls after which the scene is settled, and the notebook is told.
    _SETTLES = frozenset({"end_interaction", "undo", "redo"})
    #: The object panel's writes: settled each, as `set` from code is.
    _OBJECT_EDITS = frozenset(
        {"set_param", "set_transform", "apply_edit", "reset_style", "set_field_region"}
    )
    #: The calls that edit a variable: settled too, unless the message says
    #: the value is a preview -- the pointer still on the slider -- in which
    #: case the release settles, as a drag's does.
    _VARIABLE_EDITS = frozenset({"set_variable", "restore_variable"})
    #: A variant used from the panel: its values set as one edit, settled.
    _VARIANT_EDITS = frozenset({"use_variant"})
    #: An overlap marked as meant, or warned about again: settled.
    _OVERLAP_EDITS = frozenset({"set_overlap_intended"})

    def __init__(self, *objects, animation=False, **kwargs):
        """A view of `objects` -- or of nothing yet, to `update` later.

        Takes what `magpylib.show` takes: ``animation=True`` captures the
        paths so the view can play them, and anything else is passed through.
        And, as any widget does, the starting value of its traits --
        ``height``, ``theme``, ``axes``, ``flow``, ``open_panel``. A keyword
        that names a trait is the widget's; the rest are magpylib's, and the
        two share no names.

        Returned rather than displayed, which is what a notebook wants from
        the last line of a cell. In marimo, wrap it in ``mo.ui.anywidget(...)``
        to have the cell's value follow the selection.

        ``editable=True`` puts out the studio's handles -- W moves, E turns,
        R resizes, P aims a polarization, L swaps the world's axes for the
        object's own -- and undoes a drag at a time (Cmd/Ctrl+Z). The objects
        are copied into a studio session, named after the variables that hold
        them, and edited there: the cell that made them is left as it was, and
        running it again does not take the edits away. `objects` are the
        objects as edited, and `to_script` what was done. One path in place of
        the objects is a magpylib script, run to find its objects, or a
        ``.magpy.json`` scene the studio saved. A scene function -- under
        ``@scene``, or a plain function whose parameters are the variables --
        is built into a session of its own, and the document it built
        (`magpylib_studio.build.Scene`) is edited as it is, not copied: read
        its field off `objects`, and build it once yourself, ``s =
        ring.build()``, where several cells are to share one session.

        A scene function or its document, or a path, given without
        ``editable`` is shown as it is -- its own session, the handles away --
        and the pencil
        among the view's tools puts them out. On a view of the cell's own
        objects the pencil first copies them into a session, under the names
        the cell gave them, and `editable` reads True from that moment.
        ``view.editable = True`` is the pencil from code. ``editable="never"``
        is a view for looking only, a figure handed to someone else: no
        pencil, and `editable` refuses to turn on; ``None`` says the same.
        """
        traits, kwargs = self._split(kwargs)
        editable = traits.pop("editable", False)
        if editable == "never":
            editable = None  # the word for it; the trait holds None
        # named variants are checked against the scene's, once it is in, and
        # a step against its run, which a new scene sets
        later = {
            key: traits.pop(key)
            for key in ("panes", "selected_variants", "step")
            if key in traits
        }
        super().__init__(**traits)
        from magpylib_studio import fieldlines

        self._page_kernels = fieldlines.kernel_files() is not None
        #: The captured run, kept only when there is one that motion cannot
        #: play -- see `_adopt`. Every frame holds every trace of the scene
        #: as computed at that step, so this is the megabytes the payload
        #: deliberately does not carry. Frames are served from here one at a
        #: time, as the panel serves them.
        self._scene = None
        self._objects = {}
        #: The parameters of the scene function the view's scene was built
        #: from, by name, or None: what `save_variant` hands back to paste.
        self._parameters = None
        #: The studio session an editable view's objects belong to; None for a
        #: view of the cell's own.
        self._session = None
        #: Where the view was last looking, as it reported: a message, not a
        #: trait, for the reason given where the view sends it. Kept for
        #: `to_html`, so a file saved from a cell opens on the same view.
        self._camera = None
        #: The objects the view was last pointed at, and the caller's names
        #: for them: what a session is made of when editing is asked for
        #: after the view is made -- the pencil, or `editable = True`.
        self._given = []
        self._named = {}
        #: The page the view asked for, being written a piece at a time
        #: (`_export_more`): its job number, its steps, how many there are
        #: about and how many are done.
        self._export = None
        self.on_msg(self._on_message)
        # The caller's names -- its own variables, then its module's -- so the
        # script that comes back out says `ring` where the cell did. Read here,
        # while the caller is the frame above.
        named = _names_above()
        given = list(threejs._given(objects))
        # The function itself is its document: `SceneWidget(ring)` builds
        # it, as `ring.build()` would.
        given = [_built(obj) for obj in given]
        # A scene written in code, or a path, is a session of its own: the
        # view shows that session, drawn by the engine, and nothing else
        # beside it -- the cell's objects would have no place in it.
        own = [
            obj
            for obj in given
            if _is_built(obj) or isinstance(obj, (str, os.PathLike))
        ]
        if own and len(given) > 1:
            raise TypeError(
                "a scene written in code, or a path, is shown on its own: "
                "SceneWidget(scene)"
            )
        if editable or own:
            if animation or kwargs:
                words = ", ".join(["animation"] * bool(animation) + list(kwargs))
                raise TypeError(
                    f"a view of a scene's session takes objects and traits, not {words}"
                )
            if not given:
                raise TypeError(
                    "nothing to edit: SceneWidget(*objects, editable=True), "
                    "or a script or a saved scene in their place"
                )
            if isinstance(given[0], (str, os.PathLike)):
                self._edit(_session_from(pathlib.Path(given[0])), handles=editable)
            elif _is_built(given[0]):
                # Its own session, not a copy: the scene the code wrote is the
                # one the view edits, so a drag shows in `to_dict()` after.
                self._edit(given[0].session, handles=editable)
                built_from = given[0]._built_from
                if built_from is not None:
                    self._parameters = [s["name"] for s in built_from.parameters]
            else:
                self._edit(_session_of(given, named))
        elif objects:
            # The traits again, after the scene: drawing one sets the run's
            # length, pace and repeat from what magpylib says, and a `repeat`
            # given here is the caller's word, not magpylib's.
            self._repoint(objects, named, animation, {**kwargs, **traits})
        elif kwargs:
            # Nothing to draw them with, and dropped quietly they would look
            # like they had been ignored when the objects came.
            raise TypeError(f"no objects to draw with {', '.join(kwargs)}")
        if editable is None and self._session is None:
            self.editable = None  # never: a session's view said so in `_edit`
        if (self.field_lines or self.field_map) and self._session is None:
            # asked for when the view was made, before there were objects
            asked = "field_lines" if self.field_lines else "field_map"
            self._field_lines_asked_for({"new": True, "name": asked})
        for key, value in later.items():
            setattr(self, key, value)

    @classmethod
    def _split(cls, kwargs):
        """`kwargs` as the widget's traits, and the rest: magpylib's."""
        names = cls.class_trait_names()
        own = {key: value for key, value in kwargs.items() if key in names}
        return own, {key: value for key, value in kwargs.items() if key not in own}

    @classmethod
    def _from_scene(cls, scene):
        """A view of `scene`: what ``magpy.show(..., backend="widget")`` is.

        Named by the objects magpylib hands over with the scene
        (`Panel.objects`): they are what the legend's nesting and a click's
        object come from, which no trace can carry -- see `identify`. And by
        the names the cell that called `show` gave them, which the pencil
        names them by in the session it copies them into: without them it
        named a cell's `magnet` and `sensor` `obj` and `obj_2`.
        """
        widget = cls()
        widget._adopt(scene)
        objects = [obj for panel in scene.panels for obj in panel.objects]
        if objects:
            widget.identify(*objects)
            widget._keep_names(_names_of_caller())
        return widget

    def _adopt(self, scene):
        """Draw `scene`, in one update.

        `hold_sync` because these are five traits and the view reads them
        together: sent one at a time, a payload can arrive at a browser that
        still believes the last scene's frame count, and the playback controls
        are drawn from it.
        """
        # A run that is its first frame moved about travels as the motion, and
        # what changes as it goes is carried with it: the view plays it, kernel
        # or none. Only a run too big to carry is kept here, to be served a
        # frame at a time.
        payload, served = threejs.run_payload(scene)
        with self.hold_sync():
            self._scene = served
            self.frames = len(scene.frames)
            self.duration = float(scene.animation.time)
            self.repeat = bool(scene.animation.repeat)
            self.payload = payload
            self.step = _drawn_step(payload)

    def update(self, *objects, animation=False, **kwargs):
        """Point this view at `objects`.

        The alternative to making a new widget, and the reason to prefer it in
        a reactive notebook: a slider re-runs the cell it is read in, so a
        widget made there is a *new* one on every drag -- a new element,
        a bar rebuilt from nothing, and a camera that goes back to the framing
        it started with, losing whatever the user had zoomed in on. Updating
        one that is already on the page replaces the drawn objects and leaves
        the view alone.

        Takes what the constructor takes, traits too; a scene is re-captured
        whole, because that is what magpylib composes.

        Returns nothing, deliberately. This is the last line of a cell, and a
        cell's value is its last expression: returning `self` -- which is a
        widget, and renders -- draws a *second* live view of the same scene
        under the one being updated.
        """
        self._repoint(objects, _names_above(), animation, kwargs)

    def _repoint(self, objects, named, animation, kwargs):
        """`update`, with the caller's names for the objects already read."""
        # `_capture` is what `scene_payload` uses for the same reason: it is
        # the one path that hands back the `Scene` a display backend is given,
        # with the capabilities this view declares, without a second widget
        # (and a second comm) being made to throw away.
        # One message, not two: sent apart, the browser would draw the new
        # scene against the old tree, and the legend would list objects that
        # are no longer there beside ones it cannot name.
        self._not_editable("update")
        traits, kwargs = self._split(kwargs)
        with self.hold_sync():
            self._adopt(threejs._capture(objects, animation=animation, **kwargs))
            self.identify(*objects)
            # after `identify`, so that a selection given here is not carried
            for name, value in traits.items():
                setattr(self, name, value)
        self._keep_names(named)

    def _keep_names(self, named):
        """Hold `named`'s names for the objects shown, to name them by when
        they are copied into a session. Only theirs: the rest of the
        namespace is the notebook's, and a view that held it would hold
        everything in it."""
        self._named = {
            name: obj for name, obj in named.items() if str(id(obj)) in self._objects
        }

    def identify(self, *objects):
        """Name the objects the scene was drawn from, and return self.

        The payload keys traces by ``id(obj)``, which is an address: it says
        which traces belong together, and nothing else. Handing the objects
        back turns it into an identity -- `picked` resolves a click to the
        magpylib object, and the view can say what it is called -- and holding
        them here is also what keeps the address meaning what it meant.

        What was selected, hidden or faded carries over to these objects: an object
        passed again keeps its place in both, and one that is not moves to
        whatever now sits where it sat in the tree. That second case is the
        usual one in a reactive notebook -- a slider rebuilds the objects, so
        they are new ones at new addresses -- and "the lower ring" means the
        ring in that place, not the address it happened to be at. It is how
        the legend keeps what is folded, for the same reason. Whatever has
        nowhere to go is dropped.
        """
        self._not_editable("identify")
        given = list(threejs._given(objects))
        before = dict(_positions(self.tree))
        # its sensors' parts where their pixels are drawn apart: `_mark_pixels`
        apart = {
            item["object_id"]
            for item in self.payload.get("pixels", [])
            if "part" in item
        }
        tree, objects = threejs.object_tree(objects, apart)
        after = {path: key for key, path in _positions(tree)}

        def moved(key):
            # An id among the new objects is the same object: the old ones
            # are still held in `_objects`, so no new one can have been
            # given an old one's address.
            return key if key in objects else after.get(before.get(key))

        def carried(ids):
            out = []
            for key in map(moved, ids):
                if key is not None and key not in out:
                    out.append(key)
            return out

        # What overlaps, keyed as the payload draws them: a view nobody edits
        # -- a notebook's `show()` -- still says that a magnet sits in another.
        found = _overlaps_of(objects)
        with self.hold_sync():
            self.tree = tree
            self.selected = carried(self.selected)
            self.hidden = carried(self.hidden)
            self.faded = {
                moved(key): level
                for key, level in self.faded.items()
                if moved(key) is not None
            }
            self.color_range = {
                moved(key): cut
                for key, cut in self.color_range.items()
                if moved(key) is not None
            }
            payload = self.payload or {}
            if any(payload.get(key) != value for key, value in found.items()):
                self.payload = {**payload, **found}
        self._objects = objects
        self._given = given
        return self

    @property
    def picked(self):
        """The objects that are selected, in the order they were clicked.

        Empty when the widget was not given the objects (`identify`), which is
        the case for a bare ``magpy.show(..., backend="widget")`` on a
        magpylib that does not hand them to its backends: the ids are still
        there in `selected`, but there is nothing to resolve them to.
        """
        objects = self.objects
        return [objects[key] for key in self.selected if key in objects]

    @property
    def objects(self):
        """The objects in the view, by the ids `selected` and `hidden` use.

        In an editable view, the session's, as edited: live magpylib objects
        to compute with, rebuilt by every edit -- so keep the widget rather
        than these. In any other, the objects it was given.
        """
        if self._session is None:
            return dict(self._objects)
        entries = self._session.list_objects(copies="count")
        return {entry["id"]: self._session._objs[entry["id"]] for entry in entries}

    def to_script(self):
        """An editable view's scene as a magpylib script: what was built, and
        every edit."""
        return self._editing("to_script").to_script()

    def measure(self, a, b):
        """Measure between two objects, as two clicks with the ruler do, and
        return self: a script's way to a measurement a saved page opens with.

        Each end is ``(obj, point)``: an object in the view, or its id as
        `selected` names it, and a point in metres at the feature meant. The
        view takes that object's feature nearest the point -- a corner the
        point is at, else an edge it is on, else a face, a round surface or a
        wire's curve -- so ``(magnet, (0, 0, 0.005))`` is the face of a 10 mm
        cube at the origin that the point is on, its top. Added to
        `measurements`, which then names the feature the view took; a pair
        measured already is not measured again.
        """
        objects = self.objects
        ends = []
        for end in (a, b):
            try:
                obj, point = end
                near = [float(x) for x in np.asarray(point, dtype=float).reshape(3)]
                if not all(math.isfinite(x) for x in near):
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError(
                    f"an end is (object, point in metres), not {end!r}"
                ) from None
            if isinstance(obj, str) and obj in objects:
                key = obj
            else:
                key = next((k for k, o in objects.items() if o is obj), None)
            if key is None:
                raise ValueError(f"{obj!r} is not an object in this view")
            ends.append({"objectId": key, "near": near})
        given = [(each["a"], each["b"]) for each in self.measurements]
        if tuple(ends) not in given and tuple(ends[::-1]) not in given:
            self.measurements = [*self.measurements, {"a": ends[0], "b": ends[1]}]
        return self

    def set(self, object_id, *, position=None, orientation=None, **params):
        """Edit an object from the notebook, as a drag in the view does.

        `position` is where it goes, in world coordinates, and `orientation`
        how it is turned, as a rotation vector in degrees -- the pose a drag
        reports. Any other keyword is a parameter by its magpylib name:
        ``dimension=``, ``polarization=``, ``current=``. All of it is one
        step to undo, drawn, and told to the notebook as a drag's end is.

        A value the object already has -- exactly: a slider hands back the
        number it was given -- is no edit at all. That is what lets a slider
        and the view follow each other: the slider sets a value, the view's
        `revision` moves the slider to it, and the slider's own echo of that
        changes nothing and records nothing.

        Refused, it changes nothing and raises, saying why.
        """
        from magpylib_studio.session import _plain

        session = self._editing("set")
        obj = session._objs[object_id]
        now = {
            "position": np.atleast_2d(obj.position)[-1],
            "orientation": np.atleast_2d(obj.orientation.as_rotvec(degrees=True))[-1],
        }
        changed = {
            key: _plain(value)
            for key, value in (("position", position), ("orientation", orientation))
            if value is not None and not _same(value, now[key])
        }
        calls = []
        if changed:
            calls.append(
                {
                    "method": "set_transform",
                    "params": {"object_id": object_id, **changed},
                }
            )
        for name, value in params.items():
            if not _same(value, getattr(obj, name, None)):
                changed[name] = _plain(value)
                call = {"object_id": object_id, "name": name, "value": _plain(value)}
                calls.append({"method": "set_param", "params": call})
        result = session.followed(
            lambda: session.apply_calls(calls, f"set {object_id}"), from_host=False
        )
        if not result.get("ok", True):
            raise ValueError(f"{object_id}: {result.get('error')}")
        edit = {"by": "set", "objects": [object_id], "changed": {object_id: changed}}
        self._show(edit)

    def set_variable(self, name, value):
        """Change a variable of an editable view's scene, as the studio's
        Variables panel does: everything written in it follows, and it is one
        step to undo. A slider wired here drives the scene the way the
        panel's does. Refused, it changes nothing and raises, saying why."""
        from magpylib_studio.session import _plain

        session = self._editing("set_variable")
        result = session.followed(
            lambda: session.set_variable(name, _plain(value)), from_host=False
        )
        if not result.get("ok", True):
            raise ValueError(f"{name}: {result.get('error')}")
        self._show({"by": "set_variable", "variable": name, "value": _plain(value)})

    def follow_edits(self, answer):
        """Have `answer` keep what follows an edit made in the view, in place
        of the engine, which solves a sheet again that keeps its part
        (docs/decisions.md#0048-the-engine-solves-a-sheet-again).

        ``answer(objects)`` is called after each edit made in the view, every
        step of a drag and of a slider included, with `objects`, and returns
        what follows as ``{id: {parameter: value}}``, or nothing. It is set in
        the edit's own step, so one undo takes back the magnet and the solve
        that went with it, and an undo calls nothing: it comes back to a scene
        already whole. `answer` runs while the pointer waits, so it has to be
        quick. Pass None to put it away.

        Raised, what it raised is said in the view, and the edit stays. Edits
        made from code, `set` and `set_variable`, are the code's to answer.
        """
        session = self._editing("follow_edits")
        session.follower = answer
        # the variants' copies were followed by the one before: made again
        session.drop_variant_copies()

    def save_variant(self, name):
        """Keep the variables as they are now under `name`: a variant of this
        view's scene, which the sliders panel lists at once and sets them back
        to in one step. Saved over one of the same name, it replaces it.

        Returns its values -- the variables that hold a number or a choice,
        never a formula -- ready to paste into the scene function's
        `@scene(variants=...)`, where it outlives the cell: of a scene a
        function built, its parameters' alone, since the mark holds nothing
        else, and a warning names a variable the view's variant also holds.
        Until it is in the mark it lives in this view's scene as a dragged
        slider does: kept by `save` and a build from that file, gone when
        the cell runs again. Refused, it changes nothing and raises, saying
        why."""
        session = self._editing("save_variant")
        result = session.save_variant(name)
        if not result.get("ok", True):
            raise ValueError(f"{name}: {result.get('error')}")
        self._show({"by": "save_variant", "variant": name})
        values = dict(result["values"])
        if self._parameters is not None:
            left = [key for key in values if key not in self._parameters]
            if left:
                warnings.warn(
                    f"{', '.join(left)}: in the view's variant {name!r}, and "
                    "no parameter of the scene function, so not in what this "
                    "returns for its mark",
                    stacklevel=2,
                )
            values = {k: v for k, v in values.items() if k in self._parameters}
        return values

    def undo(self):
        """Take back an editable view's last edit -- a whole drag at a time.
        Returns whether there was one. Stops where this view's editing
        started: a built scene's own building, or a session's steps from
        before the view, are not the view's to undo."""
        return self._step("undo")

    def reset(self):
        """Take the scene back to where this view's editing started -- every
        drag, undo, redo and `set` since -- in one step, which `undo` takes
        back. Returns whether there was anything to take back."""
        return self._reset() and self._show({"by": "reset"})

    def _reset(self):
        session = self._editing("reset")
        if json.dumps(session.doc, sort_keys=True, default=str) == self._start:
            return False
        result = session.restore(json.loads(self._start))
        if not result.get("ok", True):
            raise ValueError(f"reset: {result.get('error')}")
        return True

    def redo(self):
        """Put back what `undo` took. Returns whether there was anything."""
        return self._step("redo")

    def _step(self, which):
        session = self._editing(which)
        waiting = session.get_history()[which]
        if not getattr(session, which)()["ok"]:
            return False
        return self._show({"by": which, "step": waiting[-1] if waiting else None})

    def save(self, file):
        """Write an editable view's scene as a ``.magpy.json`` document, as
        the VS Code studio saves one -- and opens."""
        text = self._document(self._editing("save"))
        pathlib.Path(file).write_text(text, encoding="utf-8")

    @property
    def document(self):
        """An editable view's scene as the text of a ``.magpy.json``
        document: what `save` writes. A host that keeps the file itself -- the
        JupyterLab scene tab -- reads it after each settled edit, which
        `revision` counts."""
        return self._document(self._editing("document"))

    @staticmethod
    def _document(session):
        return json.dumps(session.to_dict(), indent=2) + "\n"

    def take_document(self, text):
        """Put the scene of a ``.magpy.json`` document's `text` in the view,
        as one step that `undo` takes back: the file reverted, or changed on
        disk. Returns whether the scene changed; the same scene written
        another way -- other spacing, another order of keys -- is no change,
        and no step. A document this package cannot read -- not a scene, or
        written by a newer one -- is refused, and the scene stays as it was."""
        session = self._editing("take_document")
        scene = json.loads(text)
        if scene == session.to_dict():
            return False
        # What the file holds, as the session reads it -- an older version
        # migrated, a mesh's hash stamped -- may be the scene it has: then no
        # step, and the steps to redo kept.
        before = json.dumps(session.doc, sort_keys=True, default=str)
        undo, redo = len(session._undo), list(session._redo)
        result = session.replace_scene(scene, label="changed on disk")
        if not result.get("ok"):
            raise ValueError(f"take_document: {result.get('error')}")
        if json.dumps(session.doc, sort_keys=True, default=str) == before:
            del session._undo[undo:]
            session._redo[:] = redo
            return False
        return self._show({"by": "replace"})

    def moved(self, folder):
        """Say the scene's file moved to `folder` -- absolute, or relative to
        the folder it was in -- as a Save As or a rename moves it: each
        relative mesh path is rewritten to name the same file from there, as
        the VS Code studio does, and the view tells of it as of an edit, so a
        host that keeps the file writes it again. No step to undo: the scene
        is the same, spelled from elsewhere. Returns how many paths were
        rewritten."""
        session = self._editing("moved")
        was = session._base_dir or os.getcwd()
        result = session.set_base_dir(
            os.path.normpath(os.path.join(was, folder)), rebase=True
        )
        if not result.get("ok", True):
            raise ValueError(f"moved: {result.get('error')}")
        self._show({"by": "moved"})
        return result.get("rebased", 0)

    @classmethod
    def from_document(cls, text, base_dir=None, **traits):
        """An editable view of the scene a ``.magpy.json`` document's `text`
        holds: what a host that keeps the file itself -- the JupyterLab scene
        tab -- hands over rather than a path, saved or not. `base_dir` is the
        folder the file is in, which a relative mesh path is relative to.
        Undo starts here, as for any view."""
        from magpylib_studio.build import Scene

        session = _loaded(
            lambda session: session.load_scene(json.loads(text), base_dir=base_dir),
            [],
            "the document",
        )
        return cls(Scene(session), editable=True, **traits)

    @traitlets.observe("variables")
    def _variables_assigned(self, change):
        """`variables` assigned -- from a cell, or by a `traitlets.link` from
        another control's trait: every variable given a value other than the
        scene's is set, together (`set_variables`): one rebuild and one edit
        for them all, checked as the combination they make. The trait then
        reads the scene back, every variable included. The view's own drawing
        writes the scene's values, and so sets nothing. Refused -- a name the
        scene has no variable of, a value past its limits -- it sets nothing,
        reads the scene back, and raises."""
        from magpylib_studio.session import _plain

        wanted = change["new"] or {}
        if self._session is None:
            if wanted:
                self._editing("variables")  # raises, naming what has a scene
            return
        current = _values_of(self._session)
        unknown = [name for name in wanted if name not in current]
        if unknown:
            self.variables = current
            raise ValueError(
                f"no variable {unknown[0]!r} in the scene: a variable is a "
                "parameter of the scene function, or made with set_variable"
            )
        changed = {
            name: _plain(value)
            for name, value in wanted.items()
            if not _equal(_plain(value), current[name])
        }
        if not changed:
            if wanted != current:
                self.variables = current  # every variable, as the scene has them
            return
        session = self._session
        # One step to undo -- and none, for values that come to the scene it
        # already was: the group's close takes back a step that changed
        # nothing, and gives back the redo it would have cost.
        session.begin_interaction()
        result = session.followed(
            lambda: session.set_variables(changed), from_host=False
        )
        session.end_interaction()
        if not result.get("ok", True):
            self.variables = current
            error = result.get("error")
            # Which one was refused, where the engine's words do not say.
            if len(changed) == 1 or not any(name in error for name in changed):
                error = f"{', '.join(changed)}: {error}"
            raise ValueError(error)
        if len(changed) == 1:
            ((name, value),) = changed.items()
            edit = {"by": "set_variable", "variable": name, "value": value}
        else:
            edit = {"by": "set_variables", "values": changed}
        if not self._show(edit):
            # Nothing came of it -- a formula a variable already had, a
            # number as text: the trait says the scene as it is, not what
            # was assigned.
            self.variables = _values_of(self._session)

    @traitlets.validate("panes", "selected_variants")
    def _variants_named(self, proposal):
        # Each once, and each a variant the scene has: a pane of none would
        # draw nothing, and say so only in the view.
        names = list(dict.fromkeys(proposal["value"]))
        unknown = [name for name in names if name not in self.variants]
        if unknown:
            raise traitlets.TraitError(
                f"no variant {unknown[0]!r} in the scene: its variants are "
                f"{', '.join(self.variants) or 'none'}"
            )
        return names

    @traitlets.validate("measurements")
    def _measurements_named(self, proposal):
        # each its two ends, as the view names a feature: a pair without
        # them would draw nothing, and say so only in the view
        kept = []
        for each in proposal["value"]:
            ends = [each.get(key) if isinstance(each, dict) else None for key in "ab"]
            if not all(_named_end(end) for end in ends):
                raise traitlets.TraitError(
                    "a measurement is a dict of two ends, 'a' and 'b', each "
                    "the feature a view names, as `measurements` reads them: "
                    f"not {each!r}"
                )
            kept.append(
                {
                    "a": dict(ends[0]),
                    "b": dict(ends[1]),
                    "length": each.get("length"),
                    "angle": each.get("angle"),
                }
            )
        return kept

    @traitlets.validate("axes")
    def _axes_named(self, proposal):
        # One of AXES, whichever way it was asked for: the view, a saved page
        # and a reader of the trait then meet one value, not two spellings.
        value = proposal["value"]
        if isinstance(value, bool):
            return "box" if value else "none"
        return value

    @traitlets.validate("editable")
    def _something_to_edit(self, proposal):
        # Handles over nothing would reach nothing that keeps an edit: every
        # drag would end in "no answer from Python". And a view made for
        # looking only stays that: whoever made it said so.
        if proposal["value"] and self.editable is None:
            raise traitlets.TraitError(
                'a view made with editable="never" is never edited: make another, '
                "with editable=False for the pencil"
            )
        if proposal["value"] and self._session is None and not self._given:
            raise traitlets.TraitError(
                "nothing to edit: SceneWidget(*objects, editable=True), or "
                "point the view at objects first"
            )
        return proposal["value"]

    @traitlets.validate("step")
    def _valid_step(self, proposal):
        """A step the view can show: from 0 to the path's last, and in a run
        magpylib kept fewer frames of, the nearest it kept -- the earlier of
        two as near, as the view picks -- so the trait and the picture agree."""
        value = int(proposal["value"])
        steps = (self.payload or {}).get("path_indices")
        if steps:
            return min(steps, key=lambda kept: abs(kept - value))
        return min(max(value, 0), max(self.frames - 1, 0))

    @traitlets.observe("editable")
    def _editing_asked_for(self, change):
        """The handles asked for after the view was made -- the pencil among
        its tools, or ``view.editable = True``. A view of a session has them
        out from here on, and nothing else changes. A view of the cell's own
        objects copies them into a session now, under the names the cell
        gave them, as it would have at the start; a run it was playing is
        left behind with the capture, and the session draws the objects,
        paths and all."""
        if not change["new"] or self._session is not None:
            return
        session = self._copied("editable", "Not editable")
        if session is None:
            return
        with self.hold_sync():
            self._scene = None
            self.frames = 1
            self._edit(session)

    def _copied(self, asked, refusal):
        """The cell's objects copied into a session -- or None when they
        cannot be, with `asked` put back and the view told why, after
        `refusal`. Raised here instead, from a press in the view, the error
        reached the kernel's log and no further, and the view said "Editing"
        with nothing behind it."""
        try:
            return _session_of(self._given, self._named)
        except Exception as error:  # noqa: BLE001 - said in the view, not lost
            setattr(self, asked, False)
            self.send({"kind": "refused", "message": f"{refusal} — {error}"})
            return None

    def _edit(self, session, handles=True):
        """Make this the view of `session`'s scene, with its handles out --
        or away, until the pencil; or, `handles=None`, for looking only."""
        self._session = session
        #: The document as last drawn, to tell an edit from a gesture or an
        #: undo that changed nothing.
        self._shown = None
        #: The edits of the drag in progress, as the view last sent them.
        self._dragged = None
        # Lines asked for when the view was made are part of where editing
        # starts, not an edit; a document that has them on shows them.
        if self.field_lines and not session.field_lines:
            session.set_field_lines(True)
        if self.field_map and not session.field_map:
            session.set_field_map(True)
        # Where editing starts: undo stops here, and `reset` comes back here.
        # What the session did before the view -- a scene function's build,
        # steps made from code -- is its starting point, not edits. Its sheets
        # are solved for the scene as it opens, not as some cell solved them,
        # once: a build has done it.
        said = session.forget_history()
        if said:
            warnings.warn(
                f"magpylib-studio: the sheets are not solved for the scene as "
                f"the view opens: {said}",
                stacklevel=3,
            )
        self._start = json.dumps(session.doc, sort_keys=True, default=str)
        self.editable = handles
        self._show(None)

    @traitlets.observe("field_lines", "field_map")
    def _field_lines_asked_for(self, change):
        """The lines asked for, or put away -- or the map: the legend's eye,
        or ``view.field_lines``, ``view.field_map``. The document keeps the
        choice, as one step to undo (`set_field_lines`, `set_field_map`), and
        the trait follows the document back -- see `_show`. They are computed
        by a session, so a view of the cell's own objects copies them into
        one now, as the pencil does, with the handles left away -- the view
        stays one to look at."""
        name = change.get("name", "field_lines")
        session = getattr(self, "_session", None)
        if session is not None:
            if bool(change["new"]) != getattr(session, name):
                getattr(session, f"set_{name}")(change["new"])
                self._show({"by": name, "on": bool(change["new"])})
        elif change["new"] and getattr(self, "_given", None):
            if self.editable is None:
                return  # made for looking only: no session, so no lines
            refusal = "No field lines" if name == "field_lines" else "No field map"
            session = self._copied(name, refusal)
            if session is None:
                return
            with self.hold_sync():
                self._scene = None
                self.frames = 1
                self._edit(session, handles=False)

    def _show(self, edit):
        """Draw the session's scene as it is now, keeping what is selected,
        hidden and faded where those objects still are, and tell the notebook what
        `edit` was. Returns whether anything had changed: a drag that ended
        where it began, or an undo with nothing to undo, is no news."""
        doc = json.dumps(self._session.doc, sort_keys=True, default=str)
        if doc == self._shown:
            return False
        solves = self._session.take_solves()
        if solves:
            edit = {**(edit or {}), "solves": solves}
        # the sheets this leaves solved for another arrangement: none can
        # be solved again here (#89)
        stale = self._session.stale_solves()
        if stale:
            edit = {**(edit or {}), "stale": list(stale)}
        first = self._shown is None
        self._shown = doc
        payload = self._session.get_scene()
        tree = self._session.object_tree()
        ids = {key for key, _ in _positions(tree)}
        with self.hold_sync():
            self.payload = payload
            # a scene with paths plays them, a step served at a time
            self.frames = self._session.path_steps()
            self.step = _drawn_step(payload)
            self.tree = tree
            self.selected = [key for key in self.selected if key in ids]
            self.hidden = [key for key in self.hidden if key in ids]
            self.faded = {k: v for k, v in self.faded.items() if k in ids}
            self.color_range = {k: v for k, v in self.color_range.items() if k in ids}
            self.variables = _values_of(self._session)
            self.variants = (
                list(self._session.doc.get("variants") or {})
                if self.editable is not None
                else []
            )
            # a variant renamed or taken away takes its pane along
            self.panes = [name for name in self.panes if name in self.variants]
            self.selected_variants = [
                name for name in self.selected_variants if name in self.variants
            ]
            # an undo or a redo can turn the lines on or off
            self.field_lines = self._session.field_lines
            self.field_map = self._session.field_map
            if not first:
                self.last_edit = edit or {}
                self.revision += 1
        return True

    def _editing(self, what):
        """The session, for what only an editable view can do."""
        if self._session is None:
            raise TypeError(
                f"{what} is for a view with a scene of its own: a scene written "
                "in code, a path, SceneWidget(..., editable=True), or the pencil "
                "among the view's tools"
            )
        return self._session

    def _not_editable(self, what):
        if self._session is not None:
            raise TypeError(
                f"a view with a scene of its own is not re-pointed: no {what}(). "
                "Its objects are a studio session's -- a scene written in code, "
                "a path, editable=True, or the pencil among the view's tools -- "
                "so make another view for other objects. A view a notebook "
                're-points from controls of its own is made with editable="never", '
                "which offers no pencil."
            )

    def to_html(self, title="magpylib scene", variants=True, run=True, steps=None):
        """This view as one HTML file that needs nothing else.

        The widget itself, not a picture of it: orbit, legend, keys and the
        selection and hiding as they are now, running against a model the
        page holds. A captured run travels with it -- as its motion, or every
        frame of one that changes shape -- so a path still plays.

        A scene with variants carries them, each drawn ahead with its field
        lines and solved again as an edit would solve it: a row of them along
        the foot of the page, and a click draws that one. `variants` is
        `False` for none, or the names of those to carry. Each carries its
        run, where the scene has one, every step solved and drawn.

        `run` is `False` for a page without the run: it holds the step the
        scene is drawn at -- a session's last, a captured run's first -- and
        its variants theirs. `steps`, ``(first, last)`` counted from 0 as
        `step` counts them, keeps that stretch of the run alone, the
        variants' too, and opens on the step kept nearest the one the view
        shows; ``(k, k)`` is the one step, still. In a run magpylib kept
        fewer frames of, each end is the frame nearest it, as `step` is.

        It opens where the view was looking, as the view last said -- which a
        view says once it stops moving. One never drawn has not said, and the
        page frames the scene.
        """
        steps = self._frames_of(steps)
        return self._page(title, variants=variants, run=run, steps=steps)

    def _frames_of(self, steps):
        """`steps`, a stretch of the path's steps as `step` counts them, as
        the frames that show it: in a run magpylib kept fewer frames of, each
        end the frame nearest it, the earlier of two as near, as
        `_valid_step` picks. As given otherwise -- `_kept` says what is wrong
        with it -- and where the frames are the path's steps."""
        path = (self.payload or {}).get("path_indices")
        if steps is None or not path:
            return steps
        try:
            first, last = (int(step) for step in steps)
        except (TypeError, ValueError):
            return steps
        if not 0 <= first <= last <= path[-1]:
            raise ValueError(
                f"steps {first}..{last} are not a stretch of the path's "
                f"{path[-1] + 1} steps, 0..{path[-1]}"
            )
        frames = range(len(path))
        return tuple(
            min(frames, key=lambda frame, k=k: abs(path[frame] - k))
            for k in (first, last)
        )

    def _page(
        self, title="magpylib scene", limit=None, variants=True, run=True, steps=None
    ):
        """`to_html`, with a run past `limit` shown as its first step, and
        variants past it left out: for a page nobody asked for by name, which
        should not be hundreds of megabytes because a script said `show`."""
        saved = self._saved(limit, variants, page=True, run=run, steps=steps)
        return self._page_of(saved, title)

    @staticmethod
    def _page_of(saved, title="magpylib scene"):
        """The page that holds `saved` (`_saving`), and the compiled field
        kernels where a scene in it lets a sensor be dragged (#176)."""
        data = json.dumps(_compacted(saved), allow_nan=False)
        kernels = ""
        if '"page_field": {' in data:
            from magpylib_studio import fieldlines

            found = fieldlines.page_kernels()
            if found is not None:
                glue, wasm = found
                kernels = _packed(
                    json.dumps(
                        {"glue": glue, "wasm": base64.b64encode(wasm).decode("ascii")}
                    )
                )
        return _PAGE.substitute(
            title=html.escape(title),
            css=(STATIC / "widget.css").read_text(encoding="utf-8"),
            bundle=_packed((STATIC / "widget.js").read_text(encoding="utf-8")),
            data=_packed(data),
            kernels=kernels,
        )

    def _saved(self, limit=None, variants=True, page=False, run=True, steps=None):
        """`_saving` in one go, how far it has got said to the view as it
        goes (`_Progress`)."""
        total, pieces = self._saving(limit, variants, page, run, steps)
        progress = _Progress(self, total)
        while True:
            try:
                progress.tick(next(pieces))
            except StopIteration as done:
                progress.done()
                return done.value

    def _saving(
        self,
        limit=None,
        variants=True,
        page=False,
        run=True,
        steps=None,
        draggable=True,
    ):
        """What a saved page holds: the model's state as it is now, and --
        for a run the payload does not carry as motion and changes -- every
        frame of it, which the page answers for itself. Past `limit`, when
        there is one, the page shows the first step, still, instead -- each
        weighed as a page holds it for `page`, else as the panel is handed
        it (`_weigher`). And
        the variants named, as `_drawing_ahead` draws them. Without `run`,
        the step the scene is drawn at alone, the variants' too; with
        `steps`, that stretch of the run (`_kept`, `_cut`). All of it from
        the scene as it is at this call, in a copy of the session
        (`_snapshot`).

        ``(total, steps)``: `steps` a generator that yields after each frame
        and each variant, `total` of them about, the variant's name or None
        -- a run beside variants is solved at every step of each, seconds of
        work -- and returns what the page holds."""
        frames = self.frames if run else 1
        keep = _kept(steps, frames)
        names = self._variants_carried(variants)
        session = getattr(self, "_session", None)
        own = self._scene is None and session is not None
        drawn = frames if keep is None else keep[1] - keep[0] + 1
        total = (max(drawn - 1, 0) if own else 0) + len(names) * max(drawn, 1)
        step = self.payload.get("step")
        copy = _snapshot(session) if session is not None else None
        state = threejs.saved_state(
            self.payload,
            self.tree,
            frames,
            self.duration,
            self.repeat,
            selected=self.selected,
            hidden=self.hidden,
            faded=self.faded,
            color_range=self.color_range,
            color_shared=self.color_shared,
            axes=self.axes,
            flow=self.flow,
            theme=self.theme,
            height=self.height,
            camera=self._camera,
            measurements=self.measurements,
        )
        state["step"] = self.step  # where the page opens
        why = None
        # a page's sensors dragged in it, unless the export said only to show
        drags = page and draggable
        if drags and session is not None:
            # its sensors dragged in the page, lines computed there (#176) --
            # or why not, which the view's export says (`_export_more`)
            field, why = _page_field_why(session)
            if field is not None:
                state["payload"] = {**state["payload"], "page_field": field}
                if field.get("fixed"):
                    state["page_fixed"] = field["fixed"]
        elif page and session is not None and session.draws_field:
            why = "it was saved to only show"
        if page and why:
            # for the page's pencil to say, greyed (`showComputes`), and the
            # view's export (`_export_more`)
            state["page_why"] = why
        if not run:
            state["frames"] = 1  # the step drawn, still
        pieces = self._steps(
            state, frames, step, names, copy, limit, page, keep, drags=drags
        )
        return total, pieces

    def _steps(
        self, state, frames, step, names, copy, limit, page=False, keep=None, drags=None
    ):
        """The steps of `_saving`, from the view's `state` as it was asked
        for, its session's `copy` and the rest. One frame is the step on
        screen alone, its variants' with no run either; `keep`, the stretch
        of steps kept, the rest not drawn; `drags`, whether a variant's
        sensors are dragged in the page, as a `page`'s are unless said."""
        runs = frames > 1 or self.frames <= 1
        if self._scene is not None and frames <= 1 < self.frames:
            run = []
        elif self._scene is not None:
            run = threejs.whole_run(self._scene, limit)
        elif frames > 1 and copy is not None:
            # a session's run, served a step at a time -- but the step its
            # payload draws, which the view draws from that. From the view's
            # own session, whose frames a run played has already drawn, while
            # it stands as it did -- the same captured run, the same lines --
            # and from a copy of the scene as it was once an edit between
            # pieces has moved it on.
            live, source, seen = self._session, None, None
            # frame by frame, each with its field lines: past `limit`, the
            # rest are not drawn to be left out
            run, size, weigh = [], 2, _weigher(page)
            for i in range(frames):
                if i == step or not _within(i, keep):
                    scene = None  # drawn from the payload, or cut
                else:
                    if source is None and seen is not None:
                        now = (
                            live._animated,
                            live.field_lines,
                            live.field_map,
                            live.field_regions,
                        )
                        if now[0] is not seen[0] or now[1:] != seen[1:]:
                            source = copy()
                    scene = (source or live).get_scene(frame=i)
                    if seen is None:
                        seen = (
                            live._animated,
                            live.field_lines,
                            live.field_map,
                            live.field_regions,
                        )
                    yield None
                run.append(scene)
                if limit is not None:
                    size += weigh(scene) + 2
                    if size > limit:
                        run = None
                        break
            if run is not None:
                _said_of_frames(source or live)
        else:
            run = []
        if run is None:
            threejs.too_big_to_carry(frames)
            frames, run = 1, []
            state["frames"] = 1
        saved = {"state": state, "run": run}
        if names:
            # each variant's sensors dragged in the page, as the scene's
            if drags is None:
                drags = page
            drawn = yield from _drawing_ahead(
                copy(), names, state["payload"], runs=runs, keep=keep, page=drags
            )
            if limit is not None and _weigher(page)(drawn) > limit:
                # their runs left out first, as the scene's own is
                drawn = _finished(
                    _drawing_ahead(
                        copy(), names, state["payload"], runs=False, page=drags
                    )
                )
            if limit is not None and _weigher(page)(drawn) > limit:
                warnings.warn(
                    f"magpylib-studio: this scene's {len(names)} variants are "
                    "more than a page nobody named can carry, so it shows the "
                    "scene as it is. Write it with write_html, which carries "
                    "them.",
                    stacklevel=3,
                )
            else:
                state["payload"] = None  # the page's from `drawn["start"]`
                state["variants"] = list(drawn["scenes"])  # the row's
                saved["variants"] = drawn
        if keep is not None:
            _cut(saved, *keep)
        return saved

    def _variants_carried(self, variants):
        """The variants a page is to carry: every one the scene has for
        `True`, none for `False`, else those named -- each with its run, where
        the scene has one (`_drawn_ahead`)."""
        session = getattr(self, "_session", None)
        known = list((session.doc.get("variants") or {}) if session else ())
        if variants is True:
            names = known
        elif variants is False or variants is None:
            names = []
        else:
            names = [variants] if isinstance(variants, str) else list(variants)
            unknown = [name for name in names if name not in known]
            if unknown:
                has = f"it has {', '.join(known)}" if known else "it has none"
                raise ValueError(f"the scene has no variant {unknown[0]!r}: {has}")
        return names

    def write_html(
        self, file, title="magpylib scene", variants=True, run=True, steps=None
    ):
        """Write `to_html` to `file`: a path, or anything open for writing.

        Named and shaped as Plotly's `Figure.write_html` is, and like it
        returns nothing -- so, as the last line of a cell, it shows nothing.
        """
        page = self.to_html(title, variants, run, steps)
        if hasattr(file, "write"):
            file.write(page)
        else:
            pathlib.Path(file).write_text(page, encoding="utf-8")

    def _on_message(self, _widget, content, _buffers):
        """Answer the view: one frame of the run, or the view as a file --
        or keep where it says it is looking.

        Frames are asked for one at a time rather than handed over in one go,
        for the reason the panel does: the whole run is every trace of every
        step, and one frame is all anyone is looking at.
        """
        kind = content.get("kind") if isinstance(content, dict) else None
        if kind == "rpc":
            self._answer(content)
        elif kind == "frame" and (
            self._scene is not None or getattr(self, "_session", None) is not None
        ):
            index = content.get("index", 0)
            frame = (
                threejs.frame_payload(self._scene, index)
                if self._scene is not None
                else self._session.get_scene(frame=index)
            )
            said = self._scene is None and self._session.frames_not_solved()
            if said:
                self.send(
                    {"kind": "refused", "message": f"Not solved at each step: {said}"}
                )
            # Said back as asked: the view drops a frame of a run it has
            # since been re-pointed away from.
            self.send({"kind": "frame", **frame, "runId": content.get("runId")})
        elif kind == "camera":
            self._camera = content.get("camera")
        elif kind == "export":
            self._camera = content.get("camera") or self._camera
            if self._export is not None:
                self._export["steps"].close()
                self._export = None
            job = content.get("job", 0)
            try:
                # what the foot chose: the variants by name, or all or none,
                # and the stretch of the run's steps
                variants = content.get("variants", True)
                if not isinstance(variants, list):
                    variants = bool(variants)
                total, steps = self._saving(
                    variants=variants,
                    page=True,  # a page: its sensors dragged in it (#176)
                    run=bool(content.get("run", True)),
                    # unless the foot asked for one that only shows
                    draggable=bool(content.get("editable", True)),
                    steps=content.get("steps"),
                )
            except Exception as e:
                self.send({"kind": "progress", "job": job, "failed": str(e)})
                raise
            self._export = {"job": job, "steps": steps, "total": total, "done": 0}
            self._export_more(job)
        elif kind == "export-more":
            self._export_more(content.get("job"))
        elif (
            kind == "export-cancel"
            and self._export is not None
            and self._export["job"] == content.get("job")
        ):
            self._export["steps"].close()
            self._export = None

    #: How long the view's export works before it lets the kernel hear the
    #: view again, in seconds.
    _EXPORT_PIECE = 0.2

    def _export_more(self, job):
        """Write the next piece of the page the view asked for, `job`: steps
        of it for `_EXPORT_PIECE`, then how far it has got, for the view to
        ask for more. Between pieces the kernel is free, so the view's
        cancel is heard, and an edit made meanwhile is left out of the page,
        which is written from the scene as it was when asked for
        (`_saving`). The page, when done."""
        export = self._export
        if export is None or export["job"] != job:
            return  # cancelled, or another asked for since
        ended = time.perf_counter() + self._EXPORT_PIECE
        saved = None
        try:
            try:
                while True:  # a step at least, whatever the piece's length
                    name = next(export["steps"])
                    export["done"] += 1
                    # a variant whose run is longer than the scene's
                    export["total"] = max(export["total"], export["done"])
                    if time.perf_counter() >= ended:
                        break
            except StopIteration as done:
                saved = done.value
            if saved is not None:
                self._export = None
                page = self._page_of(saved)
                # tagged, so a page asked for before a cancel or another
                # export is not saved for it
                self.send(
                    {
                        "kind": "export",
                        "html": page,
                        "filename": EXPORT_NAME,
                        "job": job,
                        # why its sensors cannot be dragged in it, if so
                        "note": saved["state"].get("page_why"),
                        # or why its magnets and coils stay where they are
                        "fixed": saved["state"].get("page_fixed"),
                    }
                )
                return
        except Exception as e:
            self._export = None
            self.send({"kind": "progress", "job": job, "failed": str(e)})
            raise
        self.send(_progress(export["done"], export["total"], name, job))

    def _answer(self, content):
        """Answer what an editable view asks of its session -- see
        `VIEW_CALLS` -- as the studio's panel is answered, and tell the
        notebook when an edit is settled."""
        answer, edit, settles = self._reply(content)
        # The answer first: telling the notebook runs its callbacks, and one
        # that takes a while -- or raises -- must not keep the view waiting
        # for an answer it would give up on.
        self.send({"kind": "rpc", **answer})
        if settles:
            self._show(edit)

    def _reply(self, content):
        """What a call of this view's session comes to -- from the view, or
        from a panel of its own (`ScenePanel`), which sends the answer under
        its own model: ``(answer, edit, settles)``, the answer as the view
        takes it, and whether the notebook is to be told of `edit` once the
        answer is sent (`_show`)."""
        from magpylib_studio import rpc

        method = content.get("method")
        if self._session is None or method not in self.VIEW_CALLS:
            refusal = f"the view may not call {method!r}"
            answer = {
                "id": content.get("id"),
                "error": {"type": "MethodError", "message": refusal},
            }
            return answer, None, False
        if method == "reset":
            # Not a session call: the view's own start is what it goes back
            # to. Answered first, as below, and the notebook told after.
            try:
                changed = self._reset()
            except ValueError as e:
                answer = {"error": {"type": "ValueError", "message": str(e)}}
            else:
                answer = {"result": {"ok": True, "changed": changed}}
            answer = {"id": content.get("id"), **answer}
            return (
                answer,
                {"by": "reset"},
                bool(answer.get("result", {}).get("changed")),
            )
        params = content.get("params") or {}
        # A value the pointer is still on: applied, and the view redraws
        # itself; the notebook is told at the release, as for a pose mid-drag.
        preview = bool(content.get("preview"))
        edit = None
        if method in ("undo", "redo"):
            waiting = self._session.get_history()[method]
            edit = {"by": method, "step": waiting[-1] if waiting else None}
        elif method == "end_interaction":
            edit = _drag_news(self._dragged)
            self._dragged = None
        elif method in self._VARIABLE_EDITS and not preview:
            edit = {"by": method, "variable": params.get("name")}
            if method == "set_variable":
                edit["value"] = params.get("value")
        elif method in self._VARIANT_EDITS and not preview:
            edit = {"by": method, "variant": params.get("name")}
        elif method in self._OVERLAP_EDITS:
            edit = {
                "by": method,
                "objects": [params.get("a"), params.get("b")],
                "intended": params.get("intended", True),
            }
        elif method in self._OBJECT_EDITS:
            target = params.get("object_id")
            if method == "set_param":
                changed = {params.get("name"): params.get("value")}
            elif method == "apply_edit":
                # a style property, by its path under `style`
                changed = {f"style.{params.get('path')}": params.get("value")}
            elif method == "reset_style":
                # back to magpylib's default, which None is; every path, with
                # no path named
                path = params.get("path")
                changed = {f"style.{path}" if path else "style": None}
            else:
                changed = {
                    k: v for k, v in params.items() if k not in ("object_id", "define")
                }
            edit = {"by": "set", "objects": [target], "changed": {target: changed}}
        answer = rpc.handle(self._session, content)
        said = answer.get("result")
        # a pane's copy left unsolved says so on its tag: not again in a
        # toast for every frame it is drawn
        if (
            isinstance(said, dict)
            and said.get("not_followed")
            and method != "variant_scene"
        ):
            self.send(
                {"kind": "refused", "message": f"Not followed: {said['not_followed']}"}
            )
        if method == "begin_interaction":
            # what the view is showing, for the gesture's steps to be drawn
            # against from the first: the scene it was last sent
            self._session.shows(self.payload)
        if method == "apply_edits":
            self._dragged = params.get("edits")
        # The scene with the answer, when the view asks for it: a preview
        # wants to redraw, and one message where there were two is half the
        # wait on a host whose every message costs (marimo's, measured in
        # decision 0010). Not a trait: nothing is told per frame.
        if content.get("scene") and isinstance(answer.get("result"), dict):
            # a step of a gesture: past its first, only what it moves
            answer["result"]["scene"] = self._session.get_scene(partial=True)
        settles = (
            method in self._SETTLES
            or method in self._OBJECT_EDITS
            or (method in self._VARIANT_EDITS and not preview)
            or method in self._OVERLAP_EDITS
            or (method in self._VARIABLE_EDITS and not preview)
        )
        return answer, edit, settles

    def panel(self, kind="variables"):
        """A panel of this view's editor as a widget of its own, for a host
        that places outputs apart: ``"variables"``, the slider per variable,
        or ``"object"``, the selection's pose, parameters and style. Put it
        beside the view -- an ipywidgets ``HBox``, a marimo column, a sidecar
        -- and it edits the view's scene through the view, which draws and
        tells the notebook as it does for its own panels. For an editable
        view with a scene of its own."""
        self._editing("A panel of its own")
        return ScenePanel(self, kind)


class ScenePanel(anywidget.AnyWidget):
    """A panel of a view's editor as a widget of its own -- the variables,
    or the selection's properties -- for a host that places outputs apart:
    an ipywidgets box beside the view, a marimo column, a sidecar. Made by
    `SceneWidget.panel`. It edits the view's scene through the view: a call
    is answered under this widget's model, and the view draws and tells the
    notebook as it does for its own panels. The view's revision, selection
    and theme are mirrored here, so the panel follows them (decision 0025).
    """

    _esm = STATIC / "panel.js"
    _css = STATIC / "widget.css"

    #: Which panel: ``"variables"`` or ``"object"``.
    kind = traitlets.Enum(("variables", "object")).tag(sync=True)
    #: The view's, mirrored: the panel reads the scene again when it moves.
    revision = traitlets.Int(0).tag(sync=True)
    #: The view's selection, mirrored, which the object panel follows.
    selected = traitlets.List(traitlets.Unicode()).tag(sync=True)
    #: The view's theme choice, mirrored, worn as the view wears it.
    theme = traitlets.Enum(("auto", "light", "dark"), default_value="auto").tag(
        sync=True
    )

    def __init__(self, view, kind="variables", **kwargs):
        super().__init__(kind=kind, **kwargs)
        self._view = view
        for name in ("revision", "selected", "theme"):
            traitlets.dlink((view, name), (self, name))
        self.on_msg(self._on_message)

    def _on_message(self, _widget, content, _buffers):
        if not isinstance(content, dict) or content.get("kind") != "rpc":
            return
        view = self._view
        answer, edit, settles = view._reply(content)
        self.send({"kind": "rpc", **answer})
        if settles:
            view._show(edit)
        elif content.get("preview") and view._session is not None:
            # A value the pointer is still on: the view's own panel redraws
            # from the answer; a panel apart has no view to hand it to, so
            # the view is given the scene. Not told to the notebook: that is
            # the release's, as for a pose mid-drag.
            result = answer.get("result")
            if isinstance(result, dict) and result.get("ok", True):
                view.payload = view._session.get_scene()


def _equal(value, current):
    """Whether `value` is what `current` already is, a name or a number: a
    choice holds a name ('z'), which `_same` cannot read as a number."""
    if isinstance(value, str) or isinstance(current, str):
        return value == current
    return _same(value, current)


def _same(value, current):
    """`same_value`, with the engine loaded only once a view has edits to make."""
    from magpylib_studio.session import same_value

    return same_value(value, current)


def _values_of(session):
    """The session's variables as resolved, by name: what `variables` holds."""
    return {v["name"]: v["value"] for v in session.get_variables()["variables"]}


def _drag_news(edits):
    """What a drag did, from the edits its view sent last: which objects,
    and what each was left with."""
    if not edits:
        return {"by": "drag", "objects": [], "changed": {}}
    changed = {}
    for edit in edits:
        fields = {
            k: edit[k] for k in ("position", "orientation", "polarization") if k in edit
        }
        if edit.get("shape"):
            fields[edit["shape"]["attr"]] = edit["shape"]["value"]
        changed[edit["objectId"]] = fields
    return {"by": "drag", "objects": list(changed), "changed": changed}


def _names_above():
    """The variables of whoever called the widget's method that called this:
    its own, then its module's. What the objects are named by in a session
    made of them, so the script that comes back out says `ring` where the
    cell did."""
    caller = sys._getframe(2)
    return {**caller.f_globals, **caller.f_locals}


def _names_of_caller():
    """The variables of the code that called magpylib's `show`: its own, then
    its module's -- the first frame out of magpylib and this package, however
    deep `show` goes before it reaches the backend."""
    frame = sys._getframe(1)
    while frame is not None and frame.f_globals.get("__name__", "").startswith(
        ("magpylib.", "magpylib_studio.")
    ):
        frame = frame.f_back
    return {} if frame is None else {**frame.f_globals, **frame.f_locals}


def _is_built(obj):
    """Whether `obj` is a scene written in code (`magpylib_studio.build`)."""
    from magpylib_studio.build import Scene

    return isinstance(obj, Scene)


def _built(obj):
    """`obj`, or the document a scene function builds: `SceneWidget(ring)` is
    `SceneWidget(ring.build())`. A plain function is a scene function here
    without the mark -- handed to the view, it is built the same way. `@scene`
    is for a file, where the mark says which function is the scene, and for
    `build()` without a view."""
    import inspect

    from magpylib_studio.recording import SceneFunction, scene

    if inspect.isfunction(obj):
        obj = scene(obj)
    return obj.build() if isinstance(obj, SceneFunction) else obj


def _session_of(objects, namespace):
    """A studio session holding `objects`, named from `namespace`."""
    from magpylib_studio import importer

    doc, said = importer.document_from_objects(objects, namespace, script=False)
    return _loaded(lambda session: session.load_scene(doc), said, "these objects")


def _session_from(path):
    """A studio session holding the scene `path` holds: a script's, or a
    saved scene's."""
    if path.suffix == ".py":
        return _loaded(lambda session: session.load_script(str(path)), [], path)
    return _loaded(lambda session: session.load_scene(str(path)), [], path)


def _loaded(load, said, what):
    from magpylib_studio.session import MagpylibStudioSession

    session = MagpylibStudioSession()
    loaded = load(session)
    if not loaded.get("ok", True):
        raise ValueError(f"could not load {what}: {loaded.get('error')}")
    # What running a script had to flatten, or naming objects could not
    # name, or a saved step that no longer applies (a mesh file that moved):
    # said once, where the view was asked for.
    skipped = [
        f"a step no longer applies, and is left out: {broken.get('error')}"
        for broken in loaded.get("broken") or []
    ]
    for text in [*said, *(loaded.get("warnings") or []), *skipped]:
        warnings.warn(f"magpylib-studio: {text}", stacklevel=4)
    return session


def display(widget):
    """Put `widget` in the cell's output, in whichever notebook this is.

    marimo first, because it is also importable in a Jupyter kernel and only
    it can say whether it is the one running. Returns whether either took
    it; when neither did, the caller shows it the way a script can -- see
    `backend._outside_a_notebook`.

    Looked up, not imported: a notebook marimo runs has imported it already,
    and importing it only to hear "no" cost a Jupyter kernel's first view
    some 130 ms wherever marimo is installed.
    """
    marimo = sys.modules.get("marimo")
    if marimo is not None and marimo.running_in_notebook():
        marimo.output.append(widget)
        return True
    try:
        from IPython.core.getipython import get_ipython
        from IPython.display import display as ipy_display

        shell = get_ipython()
        # A terminal IPython -- `ipython script.py`, or its REPL -- has no cell
        # to draw in, and would only print the widget's name.
        if shell is not None and type(shell).__name__ != "TerminalInteractiveShell":
            ipy_display(widget)
            return True
    except ImportError:
        pass
    return False


def _overlaps_of(objects):
    """The overlaps among a read-only view's objects, keyed as its payload
    is: ``{"overlaps", "overlap_depths"}``, and the pairs at each step where
    something moves. Nothing when the check fails: a picture is not refused
    for a warning it could not work out."""
    import magpylib as magpy

    from magpylib_studio import collisions

    # a sealed collection's parts under its key, as the payload draws them,
    # and what overlaps inside it left to it
    leaves = [
        (key, each)
        for key, obj in objects.items()
        for each in (obj.children_all if threejs.is_sealed(obj) else (obj,))
        if not isinstance(each, magpy.Collection)
    ]
    plain = [obj for _, obj in leaves]
    try:
        keys = [key for key, _ in leaves]
        found = collisions.find_overlaps(plain, depths=True, groups=keys)
        # a sealed collection overlaps once, however many of its parts do, as
        # a session says it (`Session.get_overlaps`)
        named = {}
        for i, j, depth in found:
            key = (keys[i], keys[j])
            # its parts each meet the other: the deepest says how deep it goes
            if depth is None:
                named.setdefault(key, None)
            else:
                known = named.get(key)
                named[key] = depth if known is None else max(known, depth)
        out = {
            "overlaps": [list(pair) for pair in named],
            "overlap_depths": [None if d is None else float(d) for d in named.values()],
        }
        if collisions.path_length(plain) > 1:
            out["overlaps_by_step"] = [
                [
                    list(pair)
                    for pair in dict.fromkeys((keys[i], keys[j]) for i, j in step)
                ]
                for step in collisions.overlaps_along(plain, groups=keys)
            ]
    except Exception:  # noqa: BLE001 - an optional check must not cost the picture
        return {}
    return out
