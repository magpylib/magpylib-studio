"""Headless magpylib editing engine — the framework-agnostic core of the studio.

A `MagpylibStudioSession` owns a scene built from a structured *document* and
exposes exactly the operations any frontend (VS Code webview, Solara, a CLI…)
needs. The document is the source of truth: every edit updates both the live
magpylib object and the document, so `to_dict()` / `to_script()` always reflect
the current state and can be versioned in git.

Protocol surface (all JSON-serializable in/out):
  list_objects(copies?)                -> [{id, type, label, parent, source, ...}]
                                          copies="count": patterned copies are
                                          counted on their source, not listed
  get_schema(object_id)                -> JSON Schema of the object's style
  get_values(object_id)                -> {"set": {...}, "resolved": {...}} (style)
  get_params(object_id)                -> [{name, value, kind, doc}] (physics)
  get_figure(animation?, template?)    -> plotly figure JSON (frames if animated)
  get_field(sensor_id?, points?, field?) -> {field, unit, values, magnitude, points?}
                                          6 s.f.; "points" only when read off a sensor
  get_field_figure(output?, animation?, template?) -> 2D plotly JSON (magpylib-rendered)
  get_field_map(plane?, offset?, component?, log?, sensor_id?, …) -> heatmap JSON
  set_pixel_grid(object_id, plane?, size?, resolution?, offset?) -> {"ok": bool}
                                       (size omitted follows the scene)
  apply_edit(object_id, path, value)   -> {"ok": bool, "error"?: str}
  add_object(object_id, type, params?, style?, rotations?, parent?) -> {"ok": ...}
  remove_object(object_id)             -> {"ok": bool, ...} (subtree if Collection)
  move_object(object_id, parent?)      -> {"ok": bool, "error"?: str}
  set_param(object_id, name, value)    -> {"ok": bool, "error"?: str}
  move(object_id, displacement, start?, spacing?)  -> {"ok": bool, ...} (list = path)
  rotate(object_id, angle, axis?, anchor?, start?, spacing?) -> {"ok": ...} (list = path)
  set_transform(object_id, position?, orientation?) -> {"ok": bool, ...} (absolute)
  clear_path(object_id, index?)        -> {"ok": bool, "error"?: str}
  duplicate_around(object_id, count, axis?, anchor?, spin?) -> {"ok": bool, ...}
  duplicate_along(object_id, count, step)  -> {"ok": bool, ...} (linear pattern)
  mirror(object_id, plane?, normal?, anchor?) -> {"ok": bool, ...} (one reflection)
  get_transform(object_id)             -> {position, orientation, path_length, ...}
  inspect_mesh(source)                 -> {faces, vertices, extent, status, sha256}
  set_base_dir(path, rebase?)          -> {"ok": bool, "rebased"?: int}
                                          what a relative mesh path is relative
                                          to; `rebase` says the document moved
                                          there rather than came from there
  reset_style(object_id, path?)        -> {"ok": bool, "error"?: str}
  load_scene(scene | path, base_dir?)  -> {"ok": bool, "error"?: str}
  load_script(path, scene?)            -> {"ok", "scene", "scenes": [labels], ...}
  load_captured(scene)                 -> same (switch between captured scenes)
  apply_builder_script(path)           -> {"ok", "unchanged"?, "warnings"?, "line"?}
                                          the scene a builder script builds
                                          replaces this one (1 undo step);
                                          plain magpylib is refused
  list_examples()                      -> {"examples": [{name, label, description}]}
  load_example(name?)                  -> {"ok": bool, "error"?: str}
  clear_scene()                        -> {"ok": bool, "error"?: str}
  batch(operations)                    -> {"ok": bool, "results": [...]} (1 undo step)
  undo(steps?) / redo(steps?)          -> {"ok": bool, "error"?: str}
  get_history()                        -> {"entries": [...], "current": int, ...}
  goto_history(index)                  -> {"ok": bool, "error"?: str}
  get_variables()                      -> {"variables": [{name, expression, value}],
                                          "variants"?, "variant"?, "unusable"?}
  unknown_variables(values)            -> {"unknown": [names not defined yet]}
  expression_help()                    -> {operators, functions, constants, ...}
  check_expression(text)               -> {"ok": bool, "error"?: str}
  set_variable(name, value, unit?)     -> {"ok": bool, "error"?: str}
  set_variables(values)                -> {"ok": bool, ...} several at once: one
                                          rebuild, one step, refused whole
  set_variable_bounds(name, min?, max?, soft_min?, soft_max?) -> {"ok": bool, ...}
                                          (keeps the variable's unit)
  set_variable_unit(name, unit?)       -> {"ok": bool, ...} length, angle, field,
                                          current, dimensionless; None clears
  set_model_unit(unit?)                -> {"ok": bool, ...} m, cm, mm, µm
  set_field_unit(unit?)                -> {"ok": bool, ...} T, mT, µT
  get_units(type?)                     -> {model_unit, field_unit, shown, params?}
  quantity(name, text, unit?)          -> {"ok", "value"?} "15", "15 mm" -> SI
  read_values(terms, unit?)            -> {"ok", "values"?} one box's terms -> SI
  field_units(method, params)          -> {"units": {name: {unit, symbol}}} what a
                                          variable typed into each box measures
  unit_kinds()                         -> the kinds and the units each is typed in
  rename_variable(old, new)            -> {"ok": bool, "error"?: str}
  remove_variable(name)                -> {"ok": bool, "error"?: str}
  use_variant(name)                    -> {"ok", "untouched"?, "ignored"?} a
                                          variant's values, as one step
  save_variant(name, values?)          -> {"ok", "values"?} every variable
                                          holding a value, or those given
  rename_variant(old, new)             -> {"ok": bool, "error"?: str}
  remove_variant(name)                 -> {"ok": bool, "error"?: str}
  sweep(variable, values, sensor_id?, points?, field?) -> {"ok", "steps": [...]}
  get_sweep_figure(variable, values, …) -> plotly line-plot JSON
  goal_seek(variable, target, sensor_id?, points?, field?, component?, at?,
            within?, samples?, apply?) -> {"ok", "solutions", "applied"?, ...}
                                          the values reading `target`; the
                                          nearest set as 1 undo step
  get_events()                         -> {"events": [{index, id, target, source}]}
  edit_event(event_id, changes)        -> {"ok": bool, "error"?: str}
  remove_event(event_id)               -> {"ok": bool, "error"?: str}
  move_event(event_id, index)          -> {"ok": bool, "error"?: str}
  to_dict()                            -> the scene document
  to_script()                          -> equivalent magpylib Python code
  to_builder_script()                  -> the scene as magpylib_studio.build code
"""

from __future__ import annotations

import ast
import copy
import difflib
import functools
import hashlib
import importlib
import itertools
import json
import math
import numbers
import os
import re
import sys
import traceback
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _package_version
from warnings import warn

import magpylib as magpy
import numpy as np
import plotly.graph_objects as go
from magpylib._src.style import get_style
from scipy.spatial.transform import Rotation as R

from magpylib_studio import (
    collisions,
    expressions,
    meshes,
    threejs,
    units,
)

# Editable constructor parameters, introspected off the live object.
# `magnetization` is absent on purpose: it is derived from polarization.
#: The steps that read an object and leave copies of it behind. An edit to
#: such an object has to be recorded before the first of them, or the copies
#: are rebuilt from a version of it that no longer exists.
_PATTERN_OPS = frozenset({"duplicate_along", "duplicate_around", "mirror"})

_PARAM_ATTRS = (
    "polarization",
    "magnetization",
    "dimension",
    "diameter",
    "vertices",
    "faces",
    "current",
    "moment",
    "pixel",
)

# The unit each parameter is in, said outright rather than left inside the
# prose of _PARAM_DOCS for a UI to dig back out with a regex.
_PARAM_UNITS = {
    "polarization": "T",
    "B": "T",
    "magnetization": "A/m",
    "dimension": "m",
    "diameter": "m",
    "vertices": "m",
    "current": "A",
    "moment": "A·m²",
    "pixel": "m",
}

# What a variable typed into a box measures (`field_units`): a constructor
# parameter's box by the parameter, an operation's by its argument. The
# variable kinds of `units`, not the symbols of _PARAM_UNITS above: a
# magnetization in A/m or a moment has no kind of its own.
_PARAM_KINDS = {
    "position": "length",
    "dimension": "length",
    "diameter": "length",
    "vertices": "length",
    "pixel": "length",
    "polarization": "field",
    "B": "field",
    "current": "current",
}
_ARGUMENT_KINDS = {
    "position": "length",
    "displacement": "length",
    "anchor": "length",
    "step": "length",
    "size": "length",
    "offset": "length",
    "orientation": "angle",
    "rotvec": "angle",
    "angle": "angle",
    "spin": "angle",
}

# What the components of a vector parameter are called, where they have
# names. A dimension's do not: they depend on the shape, and its doc says so.
_PARAM_COMPONENTS = {
    "polarization": ("x", "y", "z"),
    "B": ("x", "y", "z"),
    "magnetization": ("x", "y", "z"),
    "moment": ("x", "y", "z"),
}

_PARAM_DOCS = {
    "polarization": "magnetic polarization J (T), in object coordinates",
    "B": "flux density (T), the same everywhere, in object coordinates",
    "magnetization": "magnetization M (A/m) — derived from polarization",
    "dimension": "size; Cuboid (a,b,c) m · Cylinder (d,h) m · "
    "CylinderSegment (r1,r2,h,phi1,phi2) m/deg",
    "diameter": "diameter (m)",
    "vertices": "corner/path points (m)",
    "faces": "triangle indices into vertices",
    "mesh_source": "where the mesh comes from: a file to read, or the convex "
    "hull of a point cloud. Scale converts the file's units to metres "
    "(0.001 for a CAD export in mm)",
    "current": "electrical current (A)",
    "moment": "magnetic moment (A·m²)",
    "pixel": "sensor pixel positions in local coordinates (m)",
}


# Style switches that hide an object without removing it from the figure —
# magpylib still assigns it a colour, so the others keep theirs.
_HIDE_STYLE = {"model3d.showdefault": False, "path.show": False}

#: What each kind of drag in the 3D view writes, as (create parameters,
#: recorded ops) that decide the same thing and would therefore be superseded.
_DRAG_WRITES = {
    "position": (("position",), ("move", "position")),
    "orientation": (
        ("orientation",),
        ("rotate_from_angax", "rotate_from_rotvec", "orientation"),
    ),
    "shape": (("dimension", "diameter"), ()),
    "polarization": (("polarization",), ()),
}

#: The ops that state a pose outright rather than adding to it. One of these,
#: written in numbers, is the point where a variable stops deciding a field:
#: everything said before it still replays, and is then overwritten. A `move`
#: is not among them — a numeric nudge of an expression-driven position leaves
#: the expression deciding where the nudge starts from.
_ABSOLUTE_OPS = frozenset({"position", "orientation"})


def _overwrite_param(create, name, value):
    """Write a constructor parameter on its create event, setting aside the
    expression it writes over.

    A pose a drag states outright is recorded as a step after the create, so
    the expression it overrules stays where it was and can be given back by
    dropping the step. A resize, an aim or a number typed in the Inspector
    has nowhere else to go: what an object *is* lives on the create, and the
    value is written over the expression itself. Without this the variable
    went quiet with nothing to restore, and undo was the only way back.

    So the value written over is kept under `overridden`, as it was, for as
    long as a variable it named is out of play: the most recent one that
    named something, or an older one still waiting. Writing a value that
    names them all again drops it, having nothing left to give back.
    """
    params = create.setdefault("params", {})
    aside = dict(create.get("overridden") or {})
    current = params.get(name)
    names = set(expressions.referenced_names([value]))
    if set(expressions.referenced_names([current])) - names:
        aside[name] = current
    elif not set(expressions.referenced_names([aside.get(name)])) - names:
        aside.pop(name, None)
    params[name] = value
    if aside:
        create["overridden"] = aside
    else:
        create.pop("overridden", None)


# A mirror borrows the body's own z-flip symmetry, so only shapes that have
# one can be reflected; the rest would need their vertices mirrored, which is
# a different object rather than the same one placed differently.
_MIRRORABLE = ("Cuboid", "Cylinder", "CylinderSegment", "Sphere", "Dipole", "Sensor")

_MIRROR_NORMALS = {"xy": [0, 0, 1], "xz": [0, 1, 0], "yz": [1, 0, 0]}


def reflected(source, plane="xy", normal=None, anchor=0):
    """One reflected copy of `source` across `plane`, or the plane with
    `normal`, through `anchor`: the maths of `_mirror`, for the fold and for
    a scene function called plainly (`scene.mirror`). See `_mirror` for why
    it is not a matter of flipping a sign."""
    normal = np.array(_MIRROR_NORMALS[plane] if normal is None else normal, dtype=float)
    length = np.linalg.norm(normal)
    if length < 1e-12:
        raise ValueError("a mirror plane needs a non-zero normal")
    normal = normal / length
    unanchored = anchor is None or (np.isscalar(anchor) and anchor == 0)
    anchor = np.array([0.0, 0.0, 0.0] if unanchored else anchor, dtype=float)
    reflect = np.eye(3) - 2 * np.outer(normal, normal)
    flip = np.diag([1.0, 1.0, -1.0])

    copy = source.copy()
    leaves = list(copy.children_all) if isinstance(copy, magpy.Collection) else [copy]
    for leaf in leaves:
        kind = type(leaf).__name__
        if kind not in _MIRRORABLE:
            raise ValueError(
                f"{kind} cannot be mirrored: its shape has no mirror "
                f"symmetry to borrow, so the reflection would have to "
                f"flip its vertices"
            )
    for leaf in leaves:
        if isinstance(leaf, magpy.Collection):
            continue  # its pose setter would move the children again
        position = np.array(leaf.position, dtype=float)
        leaf.position = anchor + (position - anchor) @ reflect.T
        leaf.orientation = R.from_matrix(reflect @ leaf.orientation.as_matrix() @ flip)
        polarization = getattr(leaf, "polarization", None)
        if polarization is not None:
            leaf.polarization = -(np.array(polarization, dtype=float) @ flip.T)
    return copy


def name_copy(copy, source, index):
    """Name a generated copy after the object it came from, numbered like
    its id (`r1#3` -> "Magnet 1 #3"); see `_name_copy`."""
    label = source.style.label
    copy.style.label = f"{label} #{index}" if label else None


# "no parent was given", which is not the same as "the scene root": a copy
# with no destination belongs beside what it was copied from. JSON cannot
# express this, so an RPC caller either omits the argument or names a place.
_BESIDE = object()

#: What a superquadric source is written as, since magpylib has no class for
#: one. A helper rather than the triangles it produces, for the same reason
#: the mirror below is a helper: the script stays parametric, so the shape
#: still follows the variables its size and roundness are written in.
#:
#: It returns triangles rather than vertices and faces so the call can be one
#: expression — `from_mesh` does the welding magpylib would do anyway. The
#: pole triangles are dropped here, in soup form, where a flat triangle is
#: still recognisable as one having two identical corners; after welding it
#: is a face naming a vertex twice, and `from_mesh` keeps those.
_SUPERQUADRIC_HELPER = [
    "def _superquadric(size, roundness, around, across):",
    '    """A superellipsoid as triangles: one formula for the box, the sphere,',
    "    the cylinder and everything between (Barr, IEEE CG&A 1(1), 1981).",
    "    `roundness` is (pole-to-pole, around); 1, 1 is an ellipsoid, both",
    '    small is a box, and (small, 1) is a cylinder."""',
    # `exponent`, not `e`: a bare `e` is one of the names an expression may
    # use, and `math_names_in_source` reads the finished script for them —
    # so a parameter called `e` put `from math import e` at the top of every
    # script with a superquadric in it, importing a constant nothing used.
    "    def signed(v, exponent):",
    "        return np.sign(v) * np.abs(v) ** exponent",
    "",
    "    (a, b, c) = np.asarray(size, dtype=float) / 2",
    "    e1, e2 = roundness",
    "    lat, lon = np.meshgrid(",
    "        np.linspace(-np.pi / 2, np.pi / 2, across),",
    "        np.linspace(-np.pi, np.pi, around, endpoint=False),",
    "        indexing='ij',",
    "    )",
    "    ring = signed(np.cos(lat), e1)",
    "    grid = np.stack(",
    "        [",
    "            a * ring * signed(np.cos(lon), e2),",
    "            b * ring * signed(np.sin(lon), e2),",
    "            c * signed(np.sin(lat), e1),",
    "        ],",
    "        axis=-1,",
    "    )",
    "    grid[0], grid[-1] = (0, 0, -c), (0, 0, c)  # the poles, set not computed",
    "    right = np.roll(np.arange(around), -1)",
    "    top, bottom = grid[:-1], grid[1:]",
    "    tri = np.concatenate(",
    "        [",
    "            np.stack([top, top[:, right], bottom[:, right]], axis=2),",
    "            np.stack([top, bottom[:, right], bottom], axis=2),",
    "        ]",
    "    ).reshape(-1, 3, 3)",
    "    flat = (",
    "        np.all(tri[:, 0] == tri[:, 1], axis=1)",
    "        | np.all(tri[:, 1] == tri[:, 2], axis=1)",
    "        | np.all(tri[:, 0] == tri[:, 2], axis=1)",
    "    )",
    "    return tri[~flat]",
]

# Emitted into a script that contains a mirror, since magpylib has none.
_MIRROR_HELPER = [
    "def _mirror(obj, normal, anchor=(0, 0, 0)):",
    '    """A reflected copy. Polarization is an axial vector: its component',
    "    along the normal survives and the tangential ones reverse, which is",
    '    the opposite of what the position does."""',
    "    n = np.array(normal, dtype=float)",
    "    S = np.eye(3) - 2 * np.outer(n, n) / (n @ n)",
    "    T = np.diag([1.0, 1.0, -1.0])",
    "    a = np.array(anchor, dtype=float)",
    "    copy = obj.copy()",
    "    if obj.style.label:",
    "        copy.style.label = obj.style.label + ' #1'  # copy() renames",
    "    leaves = (list(copy.children_all)",
    "              if isinstance(copy, magpy.Collection) else [copy])",
    "    for leaf in leaves:",
    "        if isinstance(leaf, magpy.Collection):",
    "            continue",
    "        leaf.position = a + (np.array(leaf.position, dtype=float) - a) @ S.T",
    "        leaf.orientation = R.from_matrix(S @ leaf.orientation.as_matrix() @ T)",
    "        if getattr(leaf, 'polarization', None) is not None:",
    "            leaf.polarization = -(np.array(leaf.polarization, dtype=float) @ T.T)",
    "    return copy",
]


# The fields magpylib can evaluate, with the unit each comes out in. B and H
# are what a scene is usually read for; J and M are zero outside a magnet and
# constant inside one, which makes them the quick way to see what a shape
# actually covers.
_FIELDS = {
    "B": ("getB", "T"),
    "H": ("getH", "A/m"),
    "J": ("getJ", "T"),
    "M": ("getM", "A/m"),
}


def _wire(values, digits=6):
    """Field numbers on their way out, at six significant figures.

    A reading carries the precision of the model, not of the float that holds
    it, and `repr` spends 17 characters saying so: -0.00774833764161989. Over
    a 400-point map that is 43% of the response, and the reader of it — a
    person, a plot, a language model paying by the token — can use none of
    those digits.

    Significant figures rather than decimals, because a field is 1e-15 in one
    place and 1e6 in another and both have to survive.

    Results only. Anything that goes *back* into the document — a position, a
    dimension, a transform — keeps every digit it came with, because that one
    is not a reading, it is the value itself.

    A reading that is no number — magpylib's NaN at a Dipole's own position,
    or on an edge it does not define the field on, and its inf — is None,
    JSON's null: NaN and Infinity are not JSON, and a reply holding them is
    one the host cannot read (#164).
    """
    array = np.asarray(values, dtype=float)
    flat = [
        float(f"{value:.{digits}g}") if np.isfinite(value) else None
        for value in array.ravel()
    ]
    return np.asarray(flat, dtype=object).reshape(array.shape).tolist()


def _field_sources():
    """Everything magpylib accepts as a pixel field source: a field letter,
    on its own or followed by the axes to combine — 'B', 'Bz', 'Bxy'."""
    return [
        f"{field}{axes}"
        for field in _FIELDS
        for axes in ("", "x", "y", "z", "xy", "xz", "yz", "xyz")
    ]


def _computes_no_field(obj):
    """A source that cannot produce a field at all, and must be left out of
    every field calculation rather than allowed to end one.

    Only a CustomSource can be in this state: its physics *is* its
    `field_func`, and a Python function is not something a document can hold,
    so one that arrives by script import is rebuilt without it. magpylib then
    raises for the whole call rather than for that object, which meant a
    single imported CustomSource took the field of every other source in the
    scene with it — including magnets that were perfectly well defined. The
    3D view still drew, so nothing looked wrong until the Field view was
    opened. Skipping it is the only answer that yields a number at all; the
    callers say which objects they skipped, because a field with a source
    left out is only honest if it names the omission.
    """
    return isinstance(obj, magpy.misc.CustomSource) and obj.field_func is None


def _skipped_note(skipped):
    """The plot's own admission that a source is missing from it, for a
    caller whose return value is a figure rather than a dict of numbers."""
    if not skipped:
        return ""
    return f" — without {', '.join(skipped)}, which cannot compute a field"


def _stretched(pixel, scale, about):
    """A sensor's pixel array, as the document writes it, spread by `scale`
    about `about` -- both per axis, in the sensor's frame -- formula and all:
    a coordinate written as an expression becomes ``about + scale * (it -
    about)``, so the variables it names go on deciding it. A grid sampled
    over its `density` keeps its density. None where the array is written in
    a form that has no coordinate to stretch one by one."""
    # the view's centre, measured off the drawing: a symmetric grid's is 0
    # give or take the last bits of a float, which is not worth writing down
    about = [0.0 if abs(c) < 1e-12 else float(c) for c in about]

    def number(x):
        return repr(float(f"{x:.12g}"))

    def coordinate(item, axis):
        s, c = scale[axis], about[axis]
        if s == 1:
            return item
        if expressions.is_expression(item):
            source = expressions.source_of(item)
            if c == 0:
                return f"={number(s)} * ({source})"
            return f"={number(c)} + {number(s)} * ({source} - {number(c)})"
        if isinstance(item, (int, float)):
            return c + s * (item - c)
        raise ValueError(item)

    def point(item):
        if expressions.is_sampled(item):
            spec = item[expressions.SAMPLED]
            return {expressions.SAMPLED: {**spec, "of": point(spec.get("of"))}}
        if not isinstance(item, list):
            raise ValueError(item)
        if len(item) == 3 and not any(isinstance(v, (list, dict)) for v in item):
            return [coordinate(v, axis) for axis, v in enumerate(item)]
        return [point(v) for v in item]

    try:
        return point(pixel)
    except ValueError:
        return None


# Operations allowed inside batch() — mutating, per-object (plus clear).
def _calls_for(edit):
    """The engine calls one edit from a view's handles comes to -- see
    `MagpylibStudioSession.apply_edits`."""
    object_id = edit["objectId"]

    def call(method, **params):
        return {"method": method, "params": {"object_id": object_id, **params}}

    calls = []
    shape = edit.get("shape")
    if shape is not None:
        attr, value = shape["attr"], shape["value"]
        if attr.startswith("style."):
            path = attr.removeprefix("style.")
            calls.append(call("apply_edit", path=path, value=value))
        else:
            calls.append(call("set_param", name=attr, value=value))
    if edit.get("polarization") is not None:
        value = edit["polarization"]
        calls.append(call("set_param", name="polarization", value=value))
    pose = {k: edit[k] for k in ("position", "orientation") if edit.get(k) is not None}
    if pose:
        calls.append(call("set_transform", **pose))
    return calls


_BATCHABLE = {
    "apply_edit",
    "add_object",
    "remove_object",
    "move_object",
    "set_param",
    "move",
    "rotate",
    "set_transform",
    "clear_path",
    "reset_style",
    "set_visible",
    "clear_scene",
    # a parametric scene is built in one go: variables, then the objects
    # written in terms of them, then the arrangements
    "set_variable",
    "remove_variable",
    "duplicate_around",
    "duplicate_along",
    "mirror",
}


def _plain(value):
    """numpy scalars/arrays -> plain Python, so the document stays JSON-safe
    (and generated scripts contain literals, not np.float64 reprs)."""
    if isinstance(value, np.generic | np.ndarray):
        return value.tolist()
    if isinstance(value, magpy.graphics.Trace3d):
        # a `model3d` trace, as the values set on it: what `add_trace` takes
        return _plain(value.set_values())
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    return value


def _style_values(obj):
    """The style set on `obj`, by dotted path, in plain Python. Not all of it
    is data: a `model3d` trace made at show time (`updatefunc`) is a
    function, which `_is_data` tells apart."""
    return {path: _plain(value) for path, value in obj.style.set_values().items()}


def _style_arg(path, value):
    """A style value from the document, as magpylib takes it: JSON has no
    tuple, and a `model3d` trace's `args` has to be one."""
    if path != "model3d.data" or not isinstance(value, list):
        return value
    return [
        {**trace, "args": tuple(trace["args"])}
        if isinstance(trace, dict) and isinstance(trace.get("args"), list)
        else trace
        for trace in value
    ]


def _is_data(value):
    """Whether a document can hold `value`: JSON's own types, nested."""
    if isinstance(value, list | tuple):
        return all(_is_data(item) for item in value)
    if isinstance(value, dict):
        return all(_is_data(item) for item in value.values())
    return value is None or isinstance(value, bool | int | float | str)


def _spec_ops(spec):
    """Transform ops to replay on a freshly built object: the spec's
    `transforms` list, plus legacy `rotations` entries (same semantics)."""
    ops = []
    for rot in spec.get("rotations", []):
        kind = "rotate_from_rotvec" if "rotvec" in rot else "rotate_from_angax"
        ops.append({"op": kind, **rot})
    return ops + list(spec.get("transforms", []))


def _whole(value, what):
    """A count of 7.3 is not a coarse 7.3, it is meaningless — and rounding it
    quietly is how a scene ends up with a magnet fewer than it says."""
    number = float(value)
    if number != int(number):
        raise ValueError(f"{what} has to be a whole number, got {number:g}")
    if int(number) < 1:
        raise ValueError(f"{what} must be at least 1, got {int(number)}")
    return int(number)


def _walk_specs(specs):
    """Depth-first over a plain document's specs (no session needed)."""
    for spec in specs:
        yield spec
        yield from _walk_specs(spec.get("children") or [])


#: The document format this engine reads and writes.
#:
#: Bump it when a document written here can no longer be understood by the
#: engine before it. A document with a *lower* version (or none at all — every
#: document written before this field existed) is migrated on load; one with a
#: *higher* version is refused, because reading it half-way and saving it back
#: would drop whatever we did not understand, which is worse than not opening
#: it. That refusal is the only reason to write the number down.
#:
#: 2: a parameter or a path may be a run of points stated as the formula that
#: draws them. Version 1 has no idea what that is — it read the template as
#: three expressions over an undefined `t`, reported the load as fine, and
#: dropped the object, which is the exact outcome the refusal exists to
#: replace. (`spacing`, from the same release, needs no bump: an engine that
#: does not know the field ignores it and builds the same scene, only writing
#: the path back out as the other of the two calls that describe it.)
#:
#: 3: a TriangularMesh may be written as `mesh_source` — the file to read or
#: the cloud to take the hull of — instead of its vertices and faces. Version
#: 2 would build the object with neither, which magpylib refuses, so the
#: object would be lost to `broken` on a document that is perfectly good; and
#: an engine that dropped the source and saved would replace a 400-byte
#: reference with the five megabytes it happened to resolve to.
DOC_VERSION = 3

#: In a script's own process (`runner`), the engine's resolved meshes, which
#: every session made there resolves through; None in the engine.
SHARED_MESH_CACHE: dict | None = None

#: How long a script may run before it is stopped, in seconds, unless the
#: caller says (`timeout`): one that never returns would hold every scene's
#: requests behind it.
SCRIPT_SECONDS = 300

#: What the script's process puts before its answer, on a line of its own:
#: whatever else reached its stdout -- a C library's output, a print without
#: its newline -- is not taken for it.
RUNNER_ANSWER = "magpylib-studio-runner: "

try:
    __version__ = _package_version("magpylib-studio")
except PackageNotFoundError:  # a source tree that was never installed
    __version__ = "0+unknown"

#: A variable's limits, in the order a document writes them.
_LIMIT_KEYS = ("min", "max", "soft_min", "soft_max", "integer", "options", "unit")

_DOC_KEYS = (
    "version",
    "generator",
    "model_unit",
    "field_unit",
    "solve_level",
    "variables",
    "variable_bounds",
    "variants",
    "objects",
    "events",
)

# What the engine itself puts on a create event and on the spec projected from
# it. Anything else on either belongs to something we do not know about — a
# newer format, a hand-written file, another tool — and is carried rather than
# dropped, so opening a document here does not quietly strip it. A sealed
# collection's `sealed` and `parts` travel the same way: on its create event,
# and on its spec, where `to_script` reads them.
_CREATE_KEYS = (
    "id",
    "op",
    "target",
    "type",
    "params",
    "style",
    "hidden_style",
    "overridden",
    "parent",
    "visible",
)
_SPEC_KEYS = (
    "id",
    "type",
    "params",
    "style",
    "hidden_style",
    "overridden",
    "visible",
    "children",
    "transforms",
    "rotations",
)


def _mesh_first(params):
    """`mesh_source` at the front of a create's params, as the script says it.

    A mesh source is not one keyword argument among others: it names the
    classmethod that makes the object, so it leads the call. A document read
    back from that script has to agree with the document that wrote it down
    to the key order, or the script tab churns on its first save.
    """
    if not isinstance(params, dict) or "mesh_source" not in params:
        return params
    return {
        "mesh_source": params["mesh_source"],
        **{k: v for k, v in params.items() if k != "mesh_source"},
    }


def _canonical(doc):
    """One spelling per value, whichever way the document was built.

    Empty `params`/`style`/`variables` are dropped, and expressions are put in
    canonical spacing — otherwise the same scene compares unequal to itself
    depending on whether it was built up through the API or read back from its
    script, and the script tab churns on the first save.
    """
    for spec in _walk_specs(doc.get("objects") or []):
        for key in ("params", "style"):
            if spec.get(key) == {}:
                del spec[key]
        if "params" in spec:
            spec["params"] = _mesh_first(expressions.normalized(spec["params"]))
    if doc.get("variables") == {}:
        del doc["variables"]
    elif "variables" in doc:
        doc["variables"] = expressions.normalized(doc["variables"])
    # limits belong to a variable and go when it does, and are written in one
    # order however they were set: the range, what it counts, what it measures
    if "variable_bounds" in doc:
        defined = doc.get("variables") or {}
        doc["variable_bounds"] = {
            name: {
                **{k: limits[k] for k in _LIMIT_KEYS if k in limits},
                **{k: v for k, v in limits.items() if k not in _LIMIT_KEYS},
            }
            for name, limits in doc["variable_bounds"].items()
            if name in defined
        }
        if not doc["variable_bounds"]:
            del doc["variable_bounds"]
    if "variants" in doc:
        order = list(doc.get("variables") or {})
        variants = {}
        for name, values in doc["variants"].items():
            values = _variant_values(values)
            if not values:
                continue  # sets nothing: no variant
            # The scene's order, whoever wrote it; an entry naming no
            # variable keeps its place after them.
            ordered = {k: values[k] for k in order if k in values}
            ordered.update({k: v for k, v in values.items() if k not in ordered})
            variants[name] = ordered
        if variants:
            doc["variants"] = variants
        else:
            del doc["variants"]
    if doc.get("events"):
        doc["events"] = expressions.normalized(doc["events"])
        for event in doc["events"]:
            if event.get("params"):
                event["params"] = _mesh_first(event["params"])
    # Every document that reaches a session comes through here, so this is
    # where it gets stamped: whatever it was written by, what we hand back is
    # ours and says so.
    doc["version"] = DOC_VERSION
    doc["generator"] = f"magpylib-studio {__version__}"
    # A fixed key order as well, so "the same document" is the same text
    # however it was assembled — read back from a script, built up through
    # the API, or written by hand.
    doc.setdefault("objects", [])  # a slot for the projection _build writes
    ordered = {key: doc[key] for key in _DOC_KEYS if key in doc}
    ordered.update({k: v for k, v in doc.items() if k not in _DOC_KEYS})
    doc.clear()
    doc.update(ordered)
    return doc


def _next_event_id(events):
    used = {e.get("id") for e in events}
    n = len(events) + 1
    while f"e{n}" in used:
        n += 1
    return f"e{n}"


def _migrate_events(doc):
    """Fold per-object `transforms`/`rotations` into the document's single
    ordered event log, in the order the old per-object build replayed them:
    depth-first, a Collection's children before the Collection itself, so a
    group transform still lands after everything it moves.

    The log is what makes an event editable — an op buried in one object's
    list has no position relative to the rest of the scene, so there is no
    "and then re-apply the later ones" to speak of.
    """
    events = list(doc.get("events") or [])
    described = {e["target"]: e for e in events if e.get("op") == "create"}
    creates, transforms = [], []

    def walk(specs, parent):
        for spec in specs:
            # `objects` is a projection: at the next build it is regenerated
            # from the create events, so anything on it we do not recognise
            # would be dropped. Its home is the create event, which is kept
            # verbatim — whether that event is already there or made here.
            unknown = {k: v for k, v in spec.items() if k not in _SPEC_KEYS}
            if spec["id"] in described:
                for key, value in unknown.items():
                    described[spec["id"]].setdefault(key, value)
            else:
                creates.append(
                    {
                        "id": None,
                        "op": "create",
                        "target": spec["id"],
                        "type": spec["type"],
                        **({"params": spec["params"]} if spec.get("params") else {}),
                        **({"style": spec["style"]} if spec.get("style") else {}),
                        **(
                            {"overridden": spec["overridden"]}
                            if spec.get("overridden")
                            else {}
                        ),
                        **({"parent": parent} if parent else {}),
                        **({"visible": False} if spec.get("visible") is False else {}),
                        **unknown,
                    }
                )
            # A parent has to exist before its children can join it, so creates
            # go depth-first from the root; the transforms keep the order the
            # per-object build replayed them in, children before parents.
            walk(spec.get("children") or [], spec["id"])
            for op in _spec_ops(spec):
                transforms.append({"id": None, "target": spec["id"], **op})
            spec.pop("transforms", None)
            spec.pop("rotations", None)

    walk(doc.get("objects") or [], None)
    events = creates + transforms + events
    used, n, numbered = {e.get("id") for e in events}, 0, []
    for event in events:
        if event.get("id") is not None:
            numbered.append(event)
            continue
        while f"e{(n := n + 1)}" in used:
            pass
        used.add(f"e{n}")
        # rebuilt rather than assigned into, so the id reads first wherever
        # the event came from — a document should not depend on that
        numbered.append(
            {"id": f"e{n}", **{k: v for k, v in event.items() if k != "id"}}
        )
    doc["events"] = numbered
    return doc


def _id_list(ids, limit=5):
    head = ", ".join(ids[:limit])
    return head if len(ids) <= limit else f"{head} (+{len(ids) - limit} more)"


def _replay(obj, ops):
    """Replay recorded magpylib transform calls on a live object.

    Transforms are stored as the magpylib calls themselves rather than as a
    derived pose — magpylib owns the semantics (paths, anchors, `start`, and
    Collections transforming their children), we only record and replay.
    """
    for op in ops:
        kind = op.get("op", "rotate_from_angax")
        kwargs = {"start": op["start"]} if "start" in op else {}
        if kind == "move":
            obj.move(op["displacement"], **kwargs)
        elif kind == "rotate_from_angax":
            obj.rotate_from_angax(
                op["angle"], op["axis"], anchor=op.get("anchor"), **kwargs
            )
        elif kind == "rotate_from_rotvec":
            obj.rotate_from_rotvec(
                op["rotvec"], degrees=True, anchor=op.get("anchor"), **kwargs
            )
        elif kind == "position":
            obj.position = op["value"]
        elif kind == "orientation":
            obj.orientation = R.from_rotvec(op["rotvec"], degrees=True)
        else:
            raise ValueError(f"unknown transform op {kind!r}")


def _lit(value):
    """Document value -> Python source. Expressions lose their `=` and go in
    unquoted, so the generated script is parametric in the same variables the
    document is; everything else is a literal."""
    if expressions.is_expression(value):
        return expressions.source_of(value)
    if isinstance(value, list):
        inner = ", ".join(_lit(v) for v in value)
        return f"({inner},)" if len(value) == 1 else f"({inner})"
    return repr(value)


#: The argument that carries a path, per kind of transform — the one the
#: script writes as a call when it can, and the one to check when deciding
#: whether the script needs numpy at all.
_PATH_ARG = {
    "move": "displacement",
    "rotate_from_angax": "angle",
    "rotate_from_rotvec": "rotvec",
}


def _linspace_lit(value):
    """`np.linspace(a, b, n)` where that reproduces the path exactly, else None.

    A path is the one thing a document holds that is long by nature: an
    animation is a hundred poses, and written out it is a hundred triples on
    one line — six thousand characters where the script that made it said
    `np.linspace((0,0,0), (0.1,0.1,0.1), 100)`. Writing the call instead is
    for whoever reads the script: the document keeps the points, and running
    the script rebuilds them.

    Exact equality is the whole guard. Reproduced, not approximated, or the
    literal stands — a path that merely looks evenly spaced is not one, and
    the document, not the script, is what the scene is built from.
    """
    if not isinstance(value, list) or len(value) < 3:
        return None
    try:
        path = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        return None  # holds expressions: it is parametric, leave it alone
    # 2-D is a path of points (a move), 1-D a path of angles (a spin); both
    # are a hundred numbers on one line, and both were made by one call.
    if path.ndim not in (1, 2):
        return None
    count = len(path)
    origin = np.zeros_like(path[0])
    # Two spellings, because paths are made two ways. A script writes
    # `linspace(a, b, n)` and its first point is where it starts. Move By…
    # and Rotate… ask for a *total* spread over n steps, so their first point
    # has already moved: that is n+1 evenly spaced points without the one at
    # the origin, and writing it any other way would not reproduce it — the
    # arithmetic differs in the last bit, and 0.55 stored is worth more than
    # 0.5499999999999999 written shorter.
    for rebuilt, ends, points, tail in (
        (np.linspace(path[0], path[-1], count), (path[0], path[-1]), count, ""),
        (
            np.linspace(origin, path[-1], count + 1)[1:],
            (origin, path[-1]),
            count + 1,
            "[1:]",
        ),
    ):
        if np.array_equal(rebuilt, path):
            first, last = (_lit(end.tolist()) for end in ends)
            return f"np.linspace({first}, {last}, {points}){tail}"
    return None


def _arange_lit(value):
    """`np.arange(n) * step` where that reproduces the path exactly, else None.

    The other way an even ramp gets built: an increment per step, rather than
    a total to divide up. Both calls make evenly spaced points and about a
    quarter of the time both describe the very same ones, so which of them to
    write is not a question the numbers can answer — the op says, in
    `spacing`, and this writes what it says.

    It earns its own spelling by being exact where the other cannot be:
    `i * step` is one multiply, the same one in every language that has
    doubles, so a path typed as an increment survives the trip through the
    script bit for bit. A linspace has to recover the step by dividing, and
    only agrees with whoever built the path if they divided the same way.
    """
    if not isinstance(value, list) or len(value) < 3:
        return None
    try:
        path = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        return None  # holds expressions: it is parametric, leave it alone
    if path.ndim not in (1, 2) or np.any(path[0]):
        return None  # a ramp of increments starts from where the object is
    count = len(path)
    # A move is a path of points and a spin a path of angles; the increment
    # broadcasts down the first axis either way, which for points means
    # saying so — `arange(n) * (dx, dy, dz)` is a shape error, not a path.
    tail = "" if path.ndim == 1 else "[:, None]"
    index = np.arange(count).reshape(-1, *([1] * (path.ndim - 1)))
    if not np.array_equal(index * path[1], path):
        return None
    return f"np.arange({count}){tail} * {_lit(path[1].tolist())}"


#: How a path was built, where knowing changes how it is written back out.
#: Absent means "a total spread over n steps", which is what everything
#: before this recorded and what a hand-written script most often says.
_SPACINGS = ("arange",)


def _spacing_error(spacing):
    """Refuse a `spacing` nobody writes, rather than silently ignoring it —
    a caller who misspells it should hear so, not get a path that quietly
    exports as something else."""
    if spacing is None or spacing in _SPACINGS:
        return None
    return {"ok": False, "error": f"unknown spacing {spacing!r}, expected 'arange'"}


#: math name -> the numpy name that means the same thing over a whole array.
#: `min` and `max` are deliberately absent: `min(a, b)` over arrays is not
#: elementwise and there is no honest vectorisation of it, so a sampled
#: template is refused if it calls one rather than exported as a lie.
_VECTORISED = {
    "abs": "np.abs",
    "round": "np.round",
    "sqrt": "np.sqrt",
    "hypot": "np.hypot",
    "sin": "np.sin",
    "cos": "np.cos",
    "tan": "np.tan",
    "asin": "np.arcsin",
    "acos": "np.arccos",
    "atan": "np.arctan",
    "atan2": "np.arctan2",
    "log": "np.log",
    "exp": "np.exp",
    "radians": "np.radians",
    "degrees": "np.degrees",
}


class _Vectorise(ast.NodeTransformer):
    """`cos(x)` -> `np.cos(x)`, and the sample under whatever name it ended up
    with, so one expression covers the whole run of points."""

    def __init__(self, sample, renamed):
        self.sample, self.renamed = sample, renamed

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id in _VECTORISED:
            node.func = ast.parse(_VECTORISED[node.func.id], mode="eval").body
        return node

    def visit_Name(self, node):
        if node.id == self.sample:
            node.id = self.renamed
        return node


def _sampled_source(value, taken):
    """A sampled node -> (the line that names its samples, the expression).

    Emitted the way it would have been written by hand: one `np.linspace` for
    the sample and one vectorised expression per coordinate. That the script
    says `np.column_stack([...])` rather than sixty rows is not compression —
    the document says the same thing, and always did. It was the row-by-row
    form that was the translation, and it was a bad one: nobody writes a helix
    as sixty rows, and the count could not be a variable because there is no
    row to put it in.
    """
    spec = value[expressions.SAMPLED]
    name = renamed = expressions.SAMPLE
    while renamed in taken:  # whatever it would shadow, it would also lose
        renamed += "_"
    start, stop = spec.get("over", [0, 1])
    # `int()` because the count is an expression like any other, and
    # `per_turn * turns + 1` is a float however whole it happens to be.
    count = _lit(spec["count"])
    if not isinstance(spec["count"], int):
        count = f"int({count})"
    sample = f"{renamed} = np.linspace({_lit(start)}, {_lit(stop)}, {count})"

    def term_source(term):
        if not expressions.is_expression(term):
            # a constant column still has to be as long as the sample
            return f"np.full_like({renamed}, {_lit(term)})"
        tree = ast.parse(expressions.source_of(term), mode="eval")
        varies = any(isinstance(n, ast.Name) and n.id == name for n in ast.walk(tree))
        source = ast.unparse(_Vectorise(name, renamed).visit(tree).body)
        # one naming no sample is one number, as long as the sample too
        return source if varies else f"np.full_like({renamed}, {source})"

    template = spec["of"]
    if not isinstance(template, list):
        return sample, term_source(template)
    return sample, f"np.column_stack([{', '.join(map(term_source, template))}])"


def _param_lit(value):
    """A constructor parameter as source, compact where it is a run of points.

    A parameter can be as long as a path and made the same way — a sensor's
    twenty-five positions — and deserves the same spelling. But only a *table*
    of points: `dimension=(1, 1, 1)` is three numbers describing one box, and
    `np.linspace(1.0, 1.0, 3)` reproduces it exactly while saying something
    absurd about it. The test that caught this is the one asserting a document
    survives its own script, because the round trip came back with 1.0 where
    the box had been built with 1.
    """
    if isinstance(value, list) and value and isinstance(value[0], list):
        return _linspace_lit(value) or _lit(value)
    return _lit(value)


def _path_call(op):
    """The one call that spells this op's path, or None if none does.

    The script writer and the question of whether the script needs numpy at
    all are the same question, so they ask it in the same place.
    """
    value = op.get(_PATH_ARG.get(op.get("op"), ""))
    if value is None:
        return None
    if op.get("spacing") == "arange":
        # Recorded as built. The fallback is not politeness: editing the step
        # of a past event can leave points no arange makes, and a path that
        # has stopped being one kind of ramp may still be the other.
        return _arange_lit(value) or _linspace_lit(value)
    return _linspace_lit(value)


def _op_path_value(op):
    """The op's path argument, whatever kind of thing it is."""
    return op.get(_PATH_ARG.get(op.get("op"), ""))


def _op_source(op, sampled=None):
    """One recorded transform op -> the magpylib call that produced it.

    `sampled` is the expression a run stated as a formula was written as,
    which the caller has to build because it comes with a line of its own —
    the sample has to be named before the call that uses it.
    """
    kind = op.get("op", "rotate_from_angax")
    if kind == "position":
        return f"position = {_lit(op['value'])}"
    if kind == "orientation":
        return f"orientation = R.from_rotvec({_lit(op['rotvec'])}, degrees=True)"
    if kind == "move":
        args = sampled or _path_call(op) or _lit(op["displacement"])
    elif kind == "rotate_from_angax":
        angle = sampled or _path_call(op) or _lit(op["angle"])
        args = f"{angle}, {_lit(op['axis'])}"
    else:  # rotate_from_rotvec
        rotvec = sampled or _path_call(op) or _lit(op["rotvec"])
        args = f"{rotvec}, degrees=True"
    anchor = op.get("anchor")
    if anchor is not None:
        args += f", anchor={_lit(anchor)}"
    if "start" in op:
        args += f", start={_lit(op['start'])}"
    return f"{kind}({args})"


def _vec(value, unit=""):
    """A vector as something to read, not as an argument list."""
    if not isinstance(value, list):
        return f"{_lit(value)}{unit}"
    if value and isinstance(value[0], list):
        return f"{len(value)} steps"
    inner = ", ".join(_lit(v) for v in value)
    return f"({inner}){unit}"


def _axis_label(value):
    """An axis to read: `z`, not `'z'` — a label is not source."""
    if expressions.is_expression(value):
        return expressions.source_of(value)
    return value if isinstance(value, str) else _vec(value)


def _in_length_unit(value, model):
    """A length, or a vector or path of them, in the scene's length unit."""
    if isinstance(value, list):
        return [_in_length_unit(v, model) for v in value]
    return units.in_shown(value, "length", model)


def _event_label(event, model=units.DEFAULT_MODEL_UNIT):
    """What an event did, named for the doing of it.

    The tree shows these, so they read as steps a person took — "orbit 36°
    about z" — rather than as the call that carried it out. The call is what
    `source` is for, and what the script tab shows. Lengths are in the unit
    the scene is shown in, `model`: "moved by (0, 0, 5) mm".
    """

    def length(value):
        return _vec(_in_length_unit(value, model), f" {model}")

    op = event.get("op", "rotate_from_angax")
    if op == "create":
        return "created"
    if op == "remove":
        return "removed"
    if op == "reparent":
        parent = event.get("parent")
        return f"moved into {parent}" if parent else "moved to the scene root"
    if op == "move":
        return f"moved by {length(event.get('displacement'))}"
    if op == "position":
        return f"placed at {length(event.get('value'))}"
    if op == "orientation":
        return f"oriented {_vec(event.get('rotvec'), '°')}"
    if op == "duplicate_around":
        return (
            f"{_lit(event.get('count', 1))} copies about "
            f"{_axis_label(event.get('axis', 'z'))}"
        )
    if op == "duplicate_along":
        return f"{_lit(event.get('count', 1))} copies every {length(event.get('step'))}"
    if op == "mirror":
        plane = event.get("plane") or _vec(event.get("normal"))
        return f"mirrored in {plane}"
    if op == "rotate_from_rotvec":
        return f"turned {_vec(event.get('rotvec'), '°')}"
    # rotate_from_angax: the anchor is what makes it an orbit rather than a spin
    kind = "orbit" if event.get("anchor") is not None else "spin"
    angle = event.get("angle")
    axis = _axis_label(event.get("axis", "z"))
    if isinstance(angle, list):
        # a path: the row says what it does, not every angle it passes through
        return f"{kind} through {len(angle)} steps about {axis}, to {_lit(angle[-1])}°"
    return f"{kind} {_lit(angle)}° about {axis}"


def _mesh_source_lit(source):
    """A mesh source -> (the classmethod that performs it, its argument).

    magpylib has no constructor for "the mesh in this file", so a script
    says it the way magpylib's own CAD example does — `from_pyvista` over
    `pv.read`, with the scale as pyvista's own `.scale()`. The export
    therefore needs pyvista where the studio itself did not (it reads STL
    without it); that is the cost of writing the source rather than fifty
    thousand numbers, and it buys a script that still says *rotor.stl*
    instead of the mesh that was in it that day.
    """
    if source.get("from") == "hull":
        return "from_ConvexHull", f"points={_lit(source.get('points') or [])}"
    if source.get("from") == "superquadric":
        return "from_mesh", (
            "mesh=_superquadric("
            f"{_lit(source.get('size'))}, {_lit(source.get('roundness'))}, "
            f"{_lit(source.get('around', 48))}, {_lit(source.get('across', 24))})"
        )
    read = f"pv.read({str(source.get('path') or '')!r})"
    scale = source.get("scale", 1)
    if scale != 1:
        read += f".scale({_lit(scale)})"
    return "from_pyvista", f"polydata={read}"


def _create_parts(params):
    """Create-event params as `key=value` script fragments.

    A `mesh_source` param is not one of those: it names a classmethod and
    supplies its argument, so it comes back separately and first.
    """
    factory, parts = "", []
    for key, value in params.items():
        if key == "mesh_source":
            name, argument = _mesh_source_lit(value)
            factory = f".{name}"
            parts.insert(0, argument)
        else:
            parts.append(f"{key}={_lit(value)}")
    return factory, parts


def _broke(event, error):
    """What the history says of an event the fold could not apply."""
    return {
        "id": event.get("id"),
        "target": event.get("target"),
        "source": _event_source(event),
        "error": f"{type(error).__name__}: {error}",
    }


def _addable(holder, child):
    """Whether magpylib's `add` takes `child` into `holder`: its own two
    refusals, asked ahead (`_add_waiting`) -- a child that has a parent, and
    a collection added into itself or into one it holds."""
    if child.parent is not None:
        return False
    return not (
        isinstance(child, magpy.Collection)
        and (child is holder or holder in child.collections_all)
    )


def _event_source(event):
    """One event as the line it stands for, for a history list."""
    op = event.get("op", "rotate_from_angax")
    target = event["target"]
    if op == "create":
        params, lead = event.get("params") or {}, []
        if event["type"] == "face_charge.ChargeSheet":
            # a solve's arrays: one line for a history list, however many
            # faces it has, as a sealed collection's parts below
            lead = [f"<{len(params.get('faces') or ())} faces>"]
            params = {key: value for key, value in params.items() if key == "position"}
        factory, args = _create_parts(params)
        args = lead + args
        if event.get("parent"):
            args.append(f"parent={event['parent']!r}")
        if event.get("parts"):
            # one line for a history list, however many parts it is made of
            args.insert(0, f"<{_parts_count(event['parts'])} parts>")
        return f"{target} = {class_call(event['type'])}{factory}({', '.join(args)})"
    if op == "remove":
        return f"remove {target}"
    if op == "reparent":
        return f"{target} joins {event.get('parent') or 'the scene root'}"
    if op == "duplicate_around":
        return (
            f"{target} × {_lit(event.get('count', 1))} about "
            f"{_lit(event.get('axis', 'z'))}"
        )
    if op == "duplicate_along":
        return (
            f"{target} × {_lit(event.get('count', 1))} every {_lit(event.get('step'))}"
        )
    if op == "mirror":
        return f"{target} mirrored in {event.get('plane') or event.get('normal')}"
    return f"{target}.{_op_source(event)}"


def _parts_source(parts, indent, over=(), lit=_lit, magpy="magpy", rotation="R"):
    """A sealed collection's parts as lines of its constructor call: one part
    a line, a collection among them with its own parts indented under it.
    Plain values, written as they are (`lit`), and a turn as the rotation it
    is. A part's style is written but where the shared one is `over` it.
    The words are a script's own: `magpy` and `rotation` as it imports them,
    for the plain script and the builder's (`build`) alike."""
    lines = []
    for part in parts:
        args = [
            f"{key}={rotation}.from_rotvec({lit(value)}, degrees=True)"
            if key == "orientation"
            else f"{key}={lit(value)}"
            for key, value in (part.get("params") or {}).items()
        ]
        own = {p: v for p, v in (part.get("style") or {}).items() if p not in over}
        if own:
            given = {p: _style_arg(p, v) for p, v in own.items()}
            args.append(f"style={_nest(given)!r}")
        if part["type"] == "Collection":
            lines.append(f"{indent}{magpy}.Collection(")
            lines += _parts_source(
                part.get("parts") or [], indent + "    ", over, lit, magpy, rotation
            )
            lines += [f"{indent}    {arg}," for arg in args]
            lines.append(f"{indent}),")
        else:
            lines.append(
                f"{indent}{class_call(part['type'], magpy)}({', '.join(args)}),"
            )
    return lines


def _apply_parts_style(collection, layer):
    """One style for a sealed collection's parts, over each part's own:
    where a part has the property, as magpylib's `set_children_styles` does,
    at a third of its cost -- which properties a kind of part has is asked
    once per kind, not of every part at every rebuild."""
    layer = {path: _style_arg(path, value) for path, value in layer.items()}
    kinds = {}
    for part in _parts_of_sealed(collection):
        paths = kinds.get(type(part.style))
        if paths is None:
            paths = [(p, v) for p, v in layer.items() if threejs.has_style(part, p)]
            kinds[type(part.style)] = paths
        for path, value in paths:
            part.style.set(path, value)


def _parts_of_sealed(obj):
    """A sealed collection's parts that are no collections, however deep."""
    return [part for part in obj.children_all if not isinstance(part, magpy.Collection)]


def _merge_properties(into, more):
    """Merge a style schema's `properties` into another's, depth first."""
    for name, spec in more.items():
        mine = into.get(name)
        if mine is None:
            into[name] = spec
        elif "properties" in mine and "properties" in spec:
            _merge_properties(mine["properties"], spec["properties"])


def _parts_turned(parts):
    """Whether any part, however deep, is turned: its script needs `R`."""
    return any(
        "orientation" in (part.get("params") or {})
        or _parts_turned(part.get("parts") or [])
        for part in parts
    )


def _parts_count(parts):
    """How many parts that are not collections there are, however deep."""
    return sum(
        _parts_count(part["parts"]) if part["type"] == "Collection" else 1
        for part in parts
    )


def _uncreated(events):
    """The first object an ordering would act on before creating it, or None.

    Reordering the log is a real edit and mostly a free one — transforms do
    not commute, so any order of them is *an* answer. A `create` is the one
    event that is not a step in an object's story but the fact that there is
    one, and nothing can happen to an object above that line.
    """
    created = {}
    for i, event in enumerate(events):
        if event.get("op") == "create":
            created.setdefault(event["target"], i)
    for i, event in enumerate(events):
        if event.get("op") != "create" and i < created.get(event["target"], -1):
            return event["target"]
    return None


#: Every class a document may name, by the name it names it by. A document
#: is data: a `type` reaches one of these and nothing else -- not a
#: function, a module or whatever magpylib imports (#34). The schema's
#: `objectType` lists the same names.
OBJECT_TYPES = (
    "magnet.Cuboid",
    "magnet.Cylinder",
    "magnet.CylinderSegment",
    "magnet.Sphere",
    "magnet.Tetrahedron",
    "magnet.TriangularMesh",
    "current.Circle",
    "current.Polyline",
    "current.TriangleSheet",
    "current.TriangleStrip",
    "misc.CustomSource",
    "misc.Dipole",
    "misc.Triangle",
    "Sensor",
    "Collection",
    "face_charge.ChargeSheet",
    "UniformField",
)

#: The names of `OBJECT_TYPES` that are not magpylib's: the module each is
#: imported from, when a document first names it, the package that holds
#: it, and its own constructor's arguments, read off an object of it
#: (`external_params`). A solved face-charge sheet is a CustomSource whose
#: field is its arrays, not a function, so a document can hold it (#100). So
#: is a uniform field, whose field is one vector (#108).
_EXTERNAL_TYPES = {
    "face_charge.ChargeSheet": (
        "magpylib_material_response.face_charge",
        "magpylib-material-response",
        (
            "vertices",
            "faces",
            "charge_densities",
            "panels",
            "mean_polarization",
            "part",
        ),
    ),
    "UniformField": (
        "magpylib_material_response",
        "magpylib-material-response",
        ("B",),
    ),
}


#: What a solve gives on a mesh it was given, of a sheet: `set_params` writes
#: them with no build.
_SOLVED_ARRAYS = frozenset({"charge_densities", "mean_polarization"})


def _object_classes():
    """Each name of `OBJECT_TYPES` that this magpylib has, to its class."""
    table = {}
    for name in OBJECT_TYPES:
        if name in _EXTERNAL_TYPES:
            continue
        module, _, cls = name.rpartition(".")
        found = getattr(getattr(magpy, module) if module else magpy, cls, None)
        if isinstance(found, type):
            table[name] = found
    return table


_CLASSES = _object_classes()


def _resolve_type(type_str):
    """'magnet.Cuboid' -> magpylib.magnet.Cuboid, from a fixed table; any
    other name is refused before anything is called. A class from beside
    magpylib is imported the first time a document names it."""
    cls = _CLASSES.get(type_str) if isinstance(type_str, str) else None
    if cls is None and type_str in _EXTERNAL_TYPES:
        module, package, _ = _EXTERNAL_TYPES[type_str]
        try:
            found = importlib.import_module(module)
        except ImportError:
            raise ValueError(
                f"{type_str} needs {package}, which is not installed here: "
                f"pip install {package}"
            ) from None
        try:
            cls = _CLASSES[type_str] = getattr(found, type_str.rpartition(".")[2])
        except AttributeError:
            raise ValueError(
                f"{type_str} needs a newer {package}: pip install -U {package}"
            ) from None
    if cls is None:
        raise ValueError(f"unknown object type {type_str!r}")
    return cls


def type_name(cls):
    """A class -> the name a document names it by, or None for one it
    cannot hold. A class from beside magpylib is named only once its module
    is imported, which an object of it has done."""
    if cls is magpy.Sensor:
        return "Sensor"
    if cls is magpy.Collection:
        return "Collection"
    for name, (module, _, _) in _EXTERNAL_TYPES.items():
        found = sys.modules.get(module)
        if found is not None and getattr(found, cls.__name__, None) is cls:
            return name
    for module in ("magnet", "current", "misc"):
        if getattr(getattr(magpy, module), cls.__name__, None) is cls:
            return f"{module}.{cls.__name__}"
    return None


def external_params(obj):
    """An object of a class from beside magpylib, as its own constructor
    takes it: the arguments it holds, in their order. Empty for any other:
    magpylib's are read as `importer._PARAM_ATTRS` says."""
    entry = _EXTERNAL_TYPES.get(type_name(type(obj)))
    if entry is None:
        return {}
    values = {name: getattr(obj, name, None) for name in entry[2]}
    out = {name: value for name, value in values.items() if value is not None}
    if "part" in out:
        # a magnet, in the form its package saves one: a document holds data
        out["part"] = _part_as_data(out["part"])
    return out


#: The steps of a gesture over this long, in seconds, that stop it solving again
#: at each step: then it does at the end. A model too large to keep a
#: factorization of, 8 n² bytes for n unknowns, does from the start.
_SLOW_STEP = 0.25
_SLOW_STEPS = 2
_KEPT_UNKNOWNS = 5000


def same_value(value, current):
    """Whether `value` is exactly what `current` already is.

    Exactly, not to a tolerance: in SI units a real edit can be a
    nanometre or a nanoampere-metre, and what this is for -- a control
    handing back the number it was given -- gives back the very number."""
    if current is None:
        return False
    try:
        return np.array_equal(
            np.asarray(value, dtype=float), np.asarray(current, dtype=float)
        )
    except (TypeError, ValueError):
        return False


def _part_as_data(part):
    """The magnet a solved sheet keeps, as magpylib-material-response's `to_json`
    writes it, which a document holds and any of its part types can come back
    from."""
    from magpylib_material_response import to_json

    (written,) = json.loads(to_json(part))
    return written


@functools.lru_cache(maxsize=4096)
def _part_from(text):
    """`_part_as_data` undone, once for each: a document is built again at every
    edit that is no pose, and a sheet takes a copy of what it is given."""
    from magpylib_material_response import from_json

    (part,) = from_json(text)
    return part


def part_source(written):
    """How a script says a sheet's part (`class_imports`): as it is saved."""
    return f"from_json({json.dumps([written])!r})[0]"


def class_call(type_str, magpy="magpy"):
    """How a script calls the class a document's `type` names: magpylib's
    through `magpy`, as the script imports it, one from beside magpylib by
    its own name, which `class_imports` imports."""
    if type_str in _EXTERNAL_TYPES:
        return type_str.rpartition(".")[2]
    return f"{magpy}.{type_str}"


#: What a script writes beside a body's `solved_by` (`threejs.solved_by_cells`).
_SOLVED_KEPT = "  # its polarization is what a solve made of it"


def _applied_field_as_source(doc):
    """Turn the attribute `H_ext` on `doc`'s create steps into a `UniformField`
    (docs/decisions.md#0060-an-old-h_ext-opens-as-a-uniform-field), and say
    what could not be: magpylib-material-response 0.15 has no `H_ext`, and
    refuses to solve an object that sets it.

    One create step for the field, after the objects', where every part that
    sets one sets the same and the scene holds no field already, which would
    count twice. Otherwise it is left out, and the warning returned names what
    each part set, to put back by hand. A field of zero did nothing, and goes
    unsaid, as does the field of a part removed since, or of what held it: its
    create step stays in the log, and its field went with it.
    """
    events = doc.get("events") or []
    if not any("H_ext" in e for e in events if e.get("op") == "create"):
        return []
    # an id given again after a removal names two parts: kept apart first,
    # or the live one's field went with the removed one's, or a field
    # removed and made again hid that one was there
    _retire_reused_ids(doc)
    creates = [e for e in events if e.get("op") == "create"]
    held = {}
    for e in creates:
        if e.get("parent") is not None:
            held.setdefault(e["parent"], []).append(e["target"])
        held.setdefault(e["target"], []).extend(e.get("children") or [])
    gone = [e["target"] for e in events if e.get("op") == "remove"]
    removed = set()
    while gone:
        target = gone.pop()
        if target not in removed:
            removed.add(target)
            gone.extend(held.get(target, ()))
    raw = {e["target"]: e.pop("H_ext", None) for e in creates}
    given = {
        target: value
        for target, value in raw.items()
        if value and any(value) and target not in removed
    }
    if not given:
        return []
    beside = any(
        e.get("type") == "UniformField" and e["target"] not in removed for e in creates
    )
    values = {tuple(value) for value in given.values()}
    if len(values) == 1 and not beside:
        last = max(i for i, e in enumerate(events) if e.get("op") == "create")
        events.insert(
            last + 1,
            {
                "id": _next_event_id(events),
                "op": "create",
                "target": free_name("applied_field", {e["target"] for e in creates}),
                "type": "UniformField",
                "params": {"B": list(next(iter(values)))},
            },
        )
        untouched = _unapplied_responders(creates, raw, removed)
        if not untouched:
            return []
        return [
            "the applied field H_ext is now a UniformField, which acts on every "
            "part: before, it did not act on "
            + ", ".join(untouched)
            + ", which set none and respond to it, so their solve changes"
        ]
    why = (
        "a UniformField beside it would count twice"
        if beside
        else "one UniformField cannot say values that differ by part"
    )
    each = ", ".join(f"{target} {tuple(value)} T" for target, value in given.items())
    return [
        f"the applied field H_ext is left out, since magpylib-material-response "
        f"0.15 has none and {why} ({each}): add a UniformField for it"
    ]


def _and_parents(obj):
    """`obj`, then each group holding it, out."""
    while obj is not None:
        yield obj
        obj = getattr(obj, "parent", None)


def _solved_part(sources):
    """Whether `sources` hold a solved part, which a saved page cannot move
    anything beside (#178): a face-charge sheet, a body a solve by cells
    set, or a source that takes a susceptibility, whose solution follows
    from where everything stands."""
    from magpylib_studio import fieldlines

    return any(
        fieldlines._sheet(s) or threejs.solved_by_cells(s) or threejs._responds(s)
        for s in sources
    )


def _unapplied_responders(creates, raw, removed):
    """The live parts among `creates` that respond to an applied field -- a
    susceptibility not zero on them or a parent, or a solved sheet -- and
    that `H_ext` did not reach: none set, or zero, on them and on what holds
    them, as magpylib-material-response 0.14 read it (`get_H_ext`)."""
    parent = {}
    for e in creates:
        for child in e.get("children") or []:
            parent.setdefault(child, e["target"])
        if e.get("parent") is not None:
            parent[e["target"]] = e["parent"]
    params = {e["target"]: e.get("params") or {} for e in creates}

    def up(target):
        while target is not None:
            yield target
            target = parent.get(target)

    def responds(e):
        if e.get("type") == "face_charge.ChargeSheet":
            return True
        for owner in up(e["target"]):
            value = params.get(owner, {}).get("susceptibility")
            if value is not None:
                try:
                    return bool(np.any(np.asarray(value, dtype=float)))
                except (TypeError, ValueError):
                    return True
        return False

    def reached(target):
        for owner in up(target):
            if raw.get(owner) is not None:
                return any(raw[owner])
        return False

    return [
        e["target"]
        for e in creates
        if e["target"] not in removed
        and e.get("type") != "Collection"
        and responds(e)
        and not reached(e["target"])
    ]


def free_name(word, taken):
    """`word`, or `word_2` and on, whichever `taken` does not hold."""
    name, count = word, 1
    while name in taken:
        count += 1
        name = f"{word}_{count}"
    return name


def class_imports(types, parts=False):
    """The lines a script imports the classes among `types` that are not
    magpylib's with, for `class_call`, and with `parts` what reads a sheet's
    part (`part_source`)."""
    return [
        f"from {_EXTERNAL_TYPES[name][0]} import {name.rpartition('.')[2]}"
        for name in sorted(set(types) & set(_EXTERNAL_TYPES))
    ] + (["from magpylib_material_response import from_json"] if parts else [])


def _types_in(specs):
    """Every type among `specs`, their children and a sealed one's parts."""
    for spec in specs:
        yield spec.get("type")
        yield from _types_in(spec.get("children") or ())
        yield from _types_in(spec.get("parts") or ())


def _built_parts(spec):
    """A sealed collection's parts, made from the data its create step
    carries (`importer._parts_of`): plain values with the pose among them,
    never a variable. They are what the collection is made of, not objects
    the scene names, so nothing else ever reaches them."""
    made = []
    for part in spec.get("parts") or ():
        if part["type"] == "Collection":
            obj = magpy.Collection(*_built_parts(part))
        else:
            params = dict(part.get("params") or {})
            if "orientation" in params:
                params["orientation"] = R.from_rotvec(
                    params["orientation"], degrees=True
                )
            obj = _resolve_type(part["type"])(**params)
        for path, value in (part.get("style") or {}).items():
            obj.style.set(path, _style_arg(path, value))
        made.append(obj)
    return made


def _frame_field(
    held, around, every, fixed, varying, seeds, kind, box=None, lines=True, mapped=False
):
    """A run's frame's grid, field and inside for a sensor at `seeds`
    (`_frame_lines`): its grid round `around` -- at `every` step, for a grid
    the run shares -- or over `box`, a region set on it, kept in `held` with
    the field of what is `fixed` on it, read once, and the field of what is
    `varying` added. In the sensor's plane where the field keeps to it, as at
    rest, else a box.

    ``(grid, values, within, plane)``: `plane` the field on the plane a map
    is drawn on, where it is `mapped` and the grid is a box (`_map_plane`),
    else None. With the `lines` off, the plane is the grid."""
    from magpylib_studio import fieldlines

    budget = fieldlines.DRAG_POINTS  # a frame is drawn once and passed

    def lay(wanted, flat):
        if box is None:
            return fieldlines.grid_around(
                around, seeds, wanted, flat=flat, every_step=every
            )
        if flat is None:
            flat = fieldlines.in_plane_of(box, seeds)
        return fieldlines.grid_in(box, wanted, flat=bool(flat))

    def grid_of(name, wanted, flat=None):
        got = held.get(name)
        if got is None:
            grid = lay(wanted, flat)
            got = held[name] = {"grid": grid, "points": fieldlines.points_of(grid)}
        return got

    def field_on(got):
        if "field" not in got:  # what stands still, once
            got["field"] = fieldlines.field(fixed, got["points"], kind)
            got["inside"] = fieldlines.inside(fixed, got["points"])
        points = got["points"]
        return (
            got["grid"],
            got["field"] + fieldlines.field(varying, points, kind),
            got["inside"] | fieldlines.inside(varying, points),
        )

    def plane():
        if box is None and not fieldlines.frame_of(seeds)[1]:
            return None  # pixels in no plane: no map
        return field_on(grid_of("map", budget, flat=True))

    if mapped and not lines:
        # the map alone: its plane is all there is to compute
        drawn = plane()
        if drawn is not None:
            return (*drawn, None)
    got = grid_of("flat", budget)
    if fieldlines.is_flat(got["grid"]) and not fieldlines.keeps_to(
        *field_on(grid_of("probe", fieldlines.PROBE_POINTS))
    ):
        got = grid_of("box", budget, flat=False)
    grid, values, within = field_on(got)
    if fieldlines.is_flat(grid) and not fieldlines.keeps_to(grid, values, within):
        grid, values, within = field_on(grid_of("box", budget, flat=False))
    if mapped and not fieldlines.is_flat(grid):
        return grid, values, within, plane()
    return grid, values, within, None


def _moving_alone(collection):
    """What in `collection` a solve sums that moves on its own: each source,
    and a sealed collection holding any as one (`stale_solves`)."""
    yield from collection.sources
    for inner in collection.collections:
        if not threejs.is_sealed(inner):
            yield from _moving_alone(inner)
        elif inner.sources_all:
            yield inner


def _at_step(obj, step=None):
    """`obj` at `step` of its path, the last where None: a copy, every path
    property of it and of what it holds one entry long -- a shorter path at
    its own last -- or itself where nothing in it has a path. A solve takes
    one configuration, not a path (`_solved_at`)."""
    held = (obj, *getattr(obj, "children_all", ()))
    if all(each._get_path_len() == 1 for each in held):
        return obj
    copied = obj.copy()
    for each in (copied, *getattr(copied, "children_all", ())):
        for prop in each._path_properties:
            value = getattr(each, f"_{prop}", None)
            if value is not None:
                last = len(value) - 1
                at = last if step is None else min(max(step, 0), last)
                setattr(each, f"_{prop}", value[at : at + 1])
    return copied


def _as_fixed(obj):
    """A copy of `obj` as a solve here takes a source: fixed, so a body a
    solve by cells set is no model already solved to material-response,
    which would warn every step (`threejs.solved_by_cells`)."""
    copied = obj.copy()
    for each in (copied, *getattr(copied, "children_all", ())):
        vars(each).pop("solved_by", None)
    return copied


#: How many answers of one solve `stale_solves` keeps what they were solved
#: for: enough to undo back through, few enough for a follower's drag.
_ANSWERS_KEPT = 32


def _made_of(source, answered):
    """What `source` is made of, as a solve reads it: its type and its
    parameters, all but what a solve made of it -- a sheet's charge, or the
    polarization of a body solved by cells, `answered`."""
    out = [type(source).__name__.encode()]
    if threejs.is_charge_sheet(source):
        return out
    for name in (*_PARAM_ATTRS, "B"):
        if answered and name in ("polarization", "magnetization"):
            continue
        value = getattr(source, name, None)
        if value is not None:
            out.append(np.asarray(value).tobytes())
    return out


def _nest(flat):
    """Dotted-key dict -> nested dict, e.g. {'a.b': 1} -> {'a': {'b': 1}}."""
    root = {}
    for path, value in flat.items():
        node = root
        parts = path.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = value
    return root


def _script_failure(error, path):
    """A script that raised, as a refusal that says where: the line in the
    script, not in the builder or magpylib below it, because the script is
    what the person reading this can change."""
    if isinstance(error, SyntaxError) and error.filename == str(path):
        line, message = error.lineno, f"SyntaxError: {error.msg}"
    else:
        frames = traceback.extract_tb(error.__traceback__)
        mine = [frame.lineno for frame in frames if frame.filename == str(path)]
        line, message = (mine[-1] if mine else None), f"{type(error).__name__}: {error}"
    if line is None:
        return {"ok": False, "error": message}
    return {"ok": False, "error": f"line {line}: {message}", "line": line}


def _said(doc):
    """A document built by a builder script, as the script can say it: the
    log without its own numbering, the variables with their limits, and the
    units it is shown in."""
    steps = [
        {key: value for key, value in event.items() if key != "id"}
        for event in doc.get("events") or []
    ]
    return (
        steps,
        doc.get("variables"),
        doc.get("variable_bounds"),
        doc.get("variants"),
        doc.get("model_unit"),
        doc.get("field_unit"),
        doc.get("solve_level"),
    )


def _drift(written, back, width=100):
    """Where a builder script does not build its scene back: the first line of
    code at which `written` and `back` -- the script of what it built --
    differ, or None. Comments are notes about the scene, not part of it."""

    def code(text):
        return [
            line
            for line in text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]

    ours, theirs = code(written), code(back)
    matcher = difflib.SequenceMatcher(a=ours, b=theirs, autojunk=False)
    for tag, i1, i2, j1, _ in matcher.get_opcodes():
        if tag != "equal":
            line = ours[i1] if i1 < i2 else theirs[j1]
            return line if len(line) <= width else line[: width - 1] + "…"
    return None


def _ids_in_log(events):
    """Every object id the log names, live or removed: a target, a parent, a
    child."""
    ids = set()
    for event in events:
        ids.add(event.get("target"))
        ids.add(event.get("parent"))
        ids.update(event.get("children") or [])
    ids.discard(None)
    return ids


def _retire_id(events, object_id, taken):
    """Rename every event naming `object_id` -- a removed object's whole life
    -- to an id nothing else names (`magnet~1`), and add it to `taken`: so the
    id can name a new object, and one id names one object in the whole log.
    Every lookup by id -- an object's create, its steps, its family -- reads
    one life, where two lives under one id had a copy replay the removed
    object, and an edit land on its create instead of the live one's."""
    n = 1
    while f"{object_id}~{n}" in taken:
        n += 1
    retired = f"{object_id}~{n}"
    for event in events:
        if event.get("target") == object_id:
            event["target"] = retired
        if event.get("parent") == object_id:
            event["parent"] = retired
        if object_id in (event.get("children") or []):
            event["children"] = [
                retired if child == object_id else child for child in event["children"]
            ]
    taken.add(retired)
    return retired


def _retire_reused_ids(doc):
    """A document whose log gives an id to a second object after the first
    was removed -- written before ids were kept apart -- gets each earlier
    life renamed (`_retire_id`), so it reads as one written since."""
    events = doc.get("events") or []
    taken = _ids_in_log(events)
    created = set()
    for i, event in enumerate(events):
        if event.get("op") != "create":
            continue
        object_id = event.get("target")
        if object_id in created:
            _retire_id(events[:i], object_id, taken)
        created.add(object_id)


def _rebase_doc(doc, previous, current):
    """Rewrite `doc`'s relative mesh paths, written from `previous`, to name
    the same files from `current`; the count rewritten."""
    moved = 0
    for event in doc.get("events") or []:
        source = (event.get("params") or {}).get("mesh_source")
        if not isinstance(source, dict) or source.get("from") != "file":
            continue
        written = source.get("path")
        if not written or os.path.isabs(written):
            continue
        was = os.path.join(previous or os.getcwd(), written)
        try:
            source["path"] = os.path.relpath(was, current or os.getcwd())
        except ValueError:
            # No relative path exists between them — a different drive on
            # Windows. Absolute is then the only spelling that is true.
            source["path"] = os.path.abspath(was)
        moved += 1
    return moved


def _last_turn(obj):
    """An object's orientation at the end of its path, or its only one."""
    turn = obj.orientation
    return turn if turn.single else turn[-1]


def _dependency_order(variables):
    """The names of `variables` with each after the ones its formula names."""
    order, seen = [], set()

    def visit(name, path=()):
        if name in seen or name not in variables or name in path:
            return
        for used in expressions.referenced_names(variables[name]):
            visit(used, (*path, name))
        seen.add(name)
        order.append(name)

    for name in variables:
        visit(name)
    return order


def _same_pose(obj, position, orientation):
    """Whether magpylib object `obj` stands at `position` turned by
    `orientation`, path and all."""
    here = np.array(obj.position, dtype=float)
    if here.shape != np.shape(position):
        return False
    if not np.allclose(here, position, rtol=0, atol=1e-12):
        return False
    try:
        turned = obj.orientation.inv() * orientation
    except ValueError:  # paths of different lengths
        return False
    return bool(np.all(turned.magnitude() < 1e-9))


def _out_of_limits(name, value, limits):
    """Why `name` may not hold `value` under its `limits`, or None: one of its
    options, inside its hard bounds, a whole number for a count."""
    if isinstance(value, float) and not math.isfinite(value):
        return f"{name} = {value} is no number a scene can hold"
    choices = limits.get("options")
    if choices is not None and value not in choices:
        return (
            f"{name} = {value!r} is not one of its options "
            f"({', '.join(str(c) for c in choices)})"
        )
    if isinstance(value, str):
        # A named value — an axis, a plane. The limits below are all
        # numeric, and comparing a name against one used to surface as
        # a raw TypeError from deep inside the build.
        if choices is None:
            return (
                f"{name} = {value!r} is a name, but {name} is limited "
                f"as a number; give it options rather than a range"
            )
        return None
    if limits.get("min") is not None and value < limits["min"]:
        return f"{name} = {value:g} is below its minimum {limits['min']:g}"
    if limits.get("max") is not None and value > limits["max"]:
        return f"{name} = {value:g} is above its maximum {limits['max']:g}"
    if limits.get("integer") and float(value) != int(value):
        return f"{name} = {value:g} counts things, so it has to be a whole number"
    return None


def _variable_problem(name, value):
    """Why `name` cannot be a variable holding `value`, or None."""
    if not isinstance(name, str) or not name.isidentifier():
        return f"{name!r} is not a valid variable name"
    if name in expressions._CONSTANTS or name in expressions._FUNCTIONS:
        return f"{name!r} is a built-in expression name"
    if not isinstance(value, int | float | str) or isinstance(value, bool):
        return f"{name} is a number or an expression, not {value!r}"
    return None


def _variant_values(values):
    """A variant's values as the document holds them: a numeral given as text
    is the number it spells, as for every value on its way in."""
    return {name: expressions.as_number(value) for name, value in values.items()}


def _variant_value_problem(value):
    """Why `value` is no value a variant can hold, or None: a finite number,
    or a name for a choice -- never a formula, which is what a variable is
    rather than a value it was left at."""
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        return "is not a number or a name"
    if isinstance(value, float) and not math.isfinite(value):
        return f"is {value}, which no variable can be"
    if expressions.is_expression(value):
        return "is a formula, and a variant holds values"
    if isinstance(value, str) and not value.isidentifier():
        return f"is {value!r}, neither a number nor a name"
    return None


def _variants_problem(variants):
    """What is wrong with a document's `variants`, or None: each variant by
    a name, and in each a variable's value by the variable's name, as
    `_variant_value_problem` has a value."""
    if not isinstance(variants, dict):
        return "variants: expected each variant by its name"
    for name, values in variants.items():
        if not isinstance(name, str) or not name.strip():
            return f"a variant needs a name, not {name!r}"
        if not isinstance(values, dict):
            return f"variant {name!r}: expected its values by variable"
        for variable, value in _variant_values(values).items():
            problem = _variant_value_problem(value)
            if problem:
                return f"variant {name!r}: {variable} {problem}"
    return None


def _variant_problem(values, doc):
    """Why a variant cannot be used in `doc` as it stands, or None.

    It sets none of the variables that hold a value; or gives one a number
    where it holds a name, or the other way round; or puts a variable outside
    its limits -- one it sets, or a formula following them, so a combination
    is checked as the combination it is. An entry naming no variable that
    holds a value is no problem: using the variant leaves it out."""
    variables = doc.get("variables") or {}
    setting = {}
    for name, value in values.items():
        held = variables.get(name)
        if held is None or expressions.is_expression(held):
            continue
        if isinstance(held, str) != isinstance(value, str):
            kind = "a name" if isinstance(held, str) else "a number"
            return f"{name} holds {kind}, not {value!r}"
        setting[name] = value
    if not setting:
        return "it sets none of the scene's variables"
    try:
        resolved = expressions.resolve_variables({**variables, **setting})
    except Exception as e:  # noqa: BLE001 - a formula these values break
        return str(e)
    for name, limits in (doc.get("variable_bounds") or {}).items():
        if name in resolved:
            problem = _out_of_limits(name, resolved[name], limits)
            if problem:
                return problem
    return None


def _unusable_variants(doc):
    """Each variant `doc` cannot use as it stands, with why."""
    found = {}
    for name, values in (doc.get("variants") or {}).items():
        problem = _variant_problem(values, doc)
        if problem:
            found[name] = problem
    return found


def _drop_from_variants(doc, name):
    """Take the variable `name` out of every variant, and a variant it leaves
    with nothing to set along with it."""
    variants = doc.get("variants")
    if not variants:
        return
    for variant in list(variants):
        variants[variant].pop(name, None)
        if not variants[variant]:
            del variants[variant]


#: A host's edit into a switch: in the branch it shows (`add_object`).
_SHOWN = object()


class _Objects(dict):
    """The session's objects by id. Walked -- keys, values, `in` -- they are
    the scene's; asked for by id, a branch's that no switch chooses is found
    too (`_set_aside`), so that a step can still be written on it while
    nothing that reads the scene's objects sees it."""

    def __init__(self, absent):
        super().__init__()
        self.absent = absent

    def __missing__(self, key):
        return self.absent[key]

    def get(self, key, default=None):
        return super().get(key, self.absent.get(key, default))


class MagpylibStudioSession:
    """A live magpylib scene plus the document it was built from."""

    def __init__(self, scene: dict | None = None, mesh_cache: dict | None = None):
        # start empty; older documents carry their ops per object, not as a log
        self.doc = _migrate_events(scene if scene is not None else {"objects": []})
        for text in _applied_field_as_source(self.doc):
            warn(f"magpylib-studio: {text}", stacklevel=2)
        self.doc = _canonical(self.doc)
        #: The objects of the branches no switch chooses (`_set_aside`): built,
        #: and out of the scene and of what walking `_objs` finds.
        self._absent: dict[str, object] = {}
        self._objs: dict[str, object] = _Objects(self._absent)
        #: switch id -> (what it chooses by, as written; the branch it chooses)
        self._switches: dict[str, tuple] = {}
        self._branches: dict[str, str] = {}  # id -> the branch it is in
        self._vars: dict[str, float] = {}  # resolved at each build
        self._derived: dict[str, list[str]] = {}  # source id -> generated copies
        # Copying a Collection copies everything under it, and those copied
        # descendants are magpylib objects with no id of their own — nothing
        # in the document names them. This is how they are found again:
        # source id -> the live copies of that object sitting inside some
        # generated group. Without it, removing an object patterned through
        # its parent leaves its copies standing, invisible and still in the
        # field, which is the same failure _remove already guards against one
        # level up.
        self._inherited: dict[str, list] = {}
        self._broken: list[dict] = []  # events the last fold could not apply
        self._rollback: int | None = None  # view only: fold up to here
        #: Steps go where they are written, not in front of a pattern: set
        #: while a builder script's call runs (see `_pattern_step_at`).
        self._in_order = False
        self._objects_view: list = []  # the tree that is actually built
        # In-session undo/redo (durable history stays in git via to_script):
        # each entry is {"label", "doc"} — the doc state BEFORE the change.
        self._undo: list[dict] = []
        self._redo: list[dict] = []
        self._history_paused = False
        #: None outside a gesture; inside one, whether it has already recorded
        #: the state to undo back to. See `begin_interaction`.
        self._interaction: bool | None = None
        #: What redo held when the current gesture began, to put back if the
        #: gesture turns out to have changed nothing.
        self._interaction_redo: list[dict] = []
        #: Inside a gesture: the ids it moves -- a set, or None for anything
        #: -- those of them the view carries under its handles, and per
        #: sensor, the grid and the field of what stays, computed once for
        #: the gesture. See `_field_lines`.
        self._moving: set | None = set()
        self._carried: set = set()
        #: the whole scene `_changed` has noted the gesture's moves against
        self._noted: dict | None = None
        self._field_cache: dict = {}
        #: The scene last drawn whole, with its colours and the ids it drew,
        #: and what has changed since: a set of ids, or None where that is
        #: not known -- any edit but a gesture's. A view showing it has a
        #: gesture drawn against it from its first step, and a scene asked
        #: for whole again draws only what changed. See `_whole_since`.
        self._whole: dict | None = None
        #: Per sensor, the field its lines were last drawn from at rest, and
        #: what the sources were (`_sources_written`): drawn again from it
        #: while they are the same and its pixels are on its grid. See
        #: `_field_lines`.
        self._rest_lines: dict = {}
        #: Per sensor whose lines run in a box, the field on the plane its
        #: map is drawn on (`_map_plane`), kept while nothing moves.
        self._map_planes: dict = {}
        #: While `_build` folds the log: the objects created and not yet
        #: added, per parent id -- see `_add_waiting`. None otherwise.
        self._adding: dict | None = None
        #: Inside a gesture: the ``ranges`` and ``labels`` of its first frame,
        #: drawn whole -- which a later frame, drawing only what the gesture
        #: moves, extends rather than recomputes. See `get_scene`.
        self._drawn_whole: dict | None = None
        #: Inside a gesture: each sensor's pixels as the document wrote them
        #: when it began, for every step to stretch. See `_kept_formula`.
        self._pixels_at_start: dict = {}
        #: Per object, the motion the steps after its edit replay over it —
        #: measured once per gesture. See `_replay_frame`.
        self._replay_frames: dict = {}
        self._captured_scenes: list[dict] = []  # from the last load_script
        #: The animated capture playback reads frames from, or None when it
        #: has to be taken again. Every rebuild drops it: a scene that has
        #: changed no longer moves the way the captured run says it does.
        self._animated = None
        #: What a mesh source resolved to last time, keyed by the identity of
        #: what it read (see meshes._cache_key). This is not an optimisation
        #: to be dropped when it gets awkward: reorienting a 20k-face mesh
        #: takes 16 s and a rebuild happens on every slider drag, so without
        #: it a scene with one CAD part in it cannot be edited at all. An
        #: engine serving several scenes hands each the same one.
        if mesh_cache is None:
            mesh_cache = {} if SHARED_MESH_CACHE is None else SHARED_MESH_CACHE
        self._mesh_cache: dict = mesh_cache
        #: object id -> what the checks found, filled while building. Kept
        #: beside the objects rather than on them because the built object
        #: has its checks skipped: it is the cache that knows.
        self._mesh_status: dict[str, dict] = {}
        #: What each mesh file this build read held, by object: a field kept
        #: for a scene (`_sources_written`) is not the field of a file since
        #: exported again, or of the same name in another folder.
        self._mesh_read: dict[str, str | None] = {}
        #: Where a relative mesh path is relative *to* — the directory of the
        #: document, which only the host knows, so it says (see load_scene).
        self._base_dir: str | None = None
        #: (origin, variable) -> the variable an import from that origin made
        #: here, for the next import of the same to share (`import_fragment`).
        self._twins: dict = {}
        #: Answers what a host's edit does to what follows it, or None for a
        #: solve of the sheets that keep their parts: `followed`.
        self.follower = None
        #: Variant -> (the document it was drawn from, a copy of this session
        #: with the variant used): `variant_scene`.
        self._variant_copies: dict = {}
        #: The last solve, whose factorization the next may reuse.
        self._kept_solve = None
        self._solves: list = []
        self._solve_waiting = False
        self._forget_gesture()  # what a gesture keeps, before any: `set_params`
        self._build()

    def _record_state(self, label, doc_before):
        """Push a pre-change doc state onto the undo stack (capped)."""
        if self._history_paused:
            return
        if self._interaction is not None:
            # One gesture is one thing to undo, however many times it fires.
            # A drag in the 3D view sets a pose per frame; the state to come
            # back to is the one before the first of them, and the rest are
            # places the pointer passed through rather than places anyone
            # wants to return to.
            if self._interaction:
                return
            self._interaction = True
        self._undo.append({"label": label, "doc": doc_before})
        del self._undo[:-100]
        self._redo.clear()

    def _build(self):
        """Resolve the variables, construct every object, then fold the event
        log over them in order.

        Objects first is safe because a Collection's constructor does not move
        the children handed to it — only its position/orientation *setters*
        do, and those are events like any other, so they keep their place in
        the log relative to the children they carry.
        """
        self._animated = None  # the captured run is of a scene that no longer is
        self._lines_of_frames = None  # and the lines of its frames
        self._stale = None  # `stale_solves`, of the scene that was
        # Refilled as the objects are built. The cache behind it is not
        # cleared: it is keyed by what was read, not by which scene read it.
        self._mesh_status = {}
        self._mesh_read = {}
        self._vars = expressions.resolve_variables(self.doc.get("variables") or {})
        # Hard bounds are checked here rather than where a value is typed, so
        # they hold however the variable arrived at its value — including
        # through another variable's expression.
        for name, limits in (self.doc.get("variable_bounds") or {}).items():
            value = self._vars.get(name)
            if value is None:
                continue
            problem = _out_of_limits(name, value, limits)
            if problem:
                raise ValueError(problem)
        self._uniforms = None  # `_uniform_fields`: of these objects, once asked
        self._parts = None  # `_parted`: likewise
        self._units = None  # `_solve_units`: likewise
        self._absent = {}
        self._objs = _Objects(self._absent)
        self._derived = {}
        self._inherited = {}
        self._specs = {}  # id -> the spec its create event describes
        self._parents = {}  # id -> parent id or None
        self._switches = {}
        self._branches = {}
        self._broken = []  # events the fold could not apply, in order
        breaks = []  # (where in the log, what broke): `_add_waiting` reports late
        self.scene = magpy.Collection()
        self._adding = {}
        for at, event in enumerate(self._folded_events()):
            try:
                self._apply(event, at, breaks)
            except Exception as e:  # noqa: BLE001 - one bad event is not a
                # broken document: the rest of the log still describes a
                # scene, and refusing to build it would leave nothing to
                # look at while fixing the event that went wrong.
                breaks.append((at, _broke(event, e)))
        self._add_waiting(breaks)
        self._adding = None
        self._set_aside()
        self._broken = [entry for _, entry in sorted(breaks, key=lambda b: b[0])]
        # The object tree is a projection of the log, rebuilt here rather than
        # stored: two representations of the same structure would drift.
        self._objects_view = self._project()
        if self._rollback is None:
            self.doc["objects"] = self._objects_view
        # ...but a rolled-back build is a preview, so the document keeps the
        # tree of the whole log. Otherwise saving while stepping through the
        # history would write out a scene missing everything after the step.
        self._changed()

    def _folded_events(self):
        """The events this build takes in, which is all of them unless the
        history is rolled back to an earlier step."""
        events = self.doc.get("events") or []
        if self._rollback is None:
            return events
        # undo can restore a shorter log than the step we were looking at
        self._rollback = min(self._rollback, len(events))
        return events[: self._rollback]

    def set_rollback(self, index=None):
        """Show the scene as it stood after the first `index` events, or the
        whole of it again with no argument.

        Borrowed from the rollback bar of a CAD feature tree: a history you
        can only read is far less use than one you can step through and watch
        build. It costs a rebuild, which is milliseconds, and it is a view of
        the document rather than a change to it — so nothing is saved and the
        next edit returns to the end.
        """
        total = len(self.doc.get("events") or [])
        if index is not None and not 0 <= index <= total:
            return {"ok": False, "error": f"index must be 0..{total}"}
        previous = self._rollback
        self._rollback = index
        try:
            self._build()
        except Exception as e:  # noqa: BLE001 - restore the view that worked
            self._rollback = previous
            self._build()
            return {"ok": False, "error": str(e)}
        return {"ok": True, "rollback": index, "events": total}

    def _apply(self, event, at=None, breaks=None):
        """Fold one event into the scene being built: the `at`-th of the log,
        a failure of a create's late add going into `breaks` (`_build`)."""
        op = event.get("op", "rotate_from_angax")
        if op != "create" or event.get("children"):
            # anything else reads the tree, and a collection given its
            # children takes them from where they stand: both see it whole
            self._add_waiting(breaks)
        if op == "create":
            self._create(event, at)
            return
        if op == "remove":
            self._remove(event["target"])
            return
        target = self._objs.get(event["target"])
        if target is None:
            raise ValueError(f"targets unknown object {event['target']!r}")
        if op == "reparent":
            self._reparent(event["target"], event.get("parent"), event.get("branch"))
            return
        resolved = self._resolve(event)
        if op == "duplicate_around":
            self._duplicate_around(event["target"], resolved)
        elif op == "duplicate_along":
            self._duplicate_along(event["target"], resolved)
        elif op == "mirror":
            self._mirror(event["target"], resolved)
        else:
            _replay(target, [resolved])

    def _create(self, event, at=None):
        """A create event -> a live magpylib object in its place in the tree."""
        object_id = event["target"]
        if object_id in self._objs:
            raise ValueError(f"duplicate object id {object_id!r}")
        # A switch chooses at its own step: one whose choice cannot be read
        # is not built, so neither are its branches, and each says so.
        chosen = self._resolve(event["switch"]) if "switch" in event else None
        spec = {
            "id": object_id,
            "type": event["type"],
            **({"params": event["params"]} if event.get("params") else {}),
            **({"style": event["style"]} if event.get("style") else {}),
            **({"visible": False} if event.get("visible") is False else {}),
        }
        params = self._resolve_params(event.get("params") or {}, object_id)
        if event["type"] == "Collection":
            # Positional children, the form a script uses: they exist already.
            # A sealed collection's parts are made here, from its own data.
            adopted = [self._objs[c] for c in event.get("children") or []]
            parts = _built_parts(event)
            obj = magpy.Collection(*adopted, *parts, **params)
            if event.get("sealed"):
                obj.sealed = True
            if event.get("parts_style"):
                _apply_parts_style(obj, event["parts_style"])
            own = event.get("style") or {}
            if parts and (
                event.get("visible") is False
                or all(own.get(path) == value for path, value in _HIDE_STYLE.items())
            ):
                # hidden, alone or with a group, as `set_visible` hides a
                # leaf: on its own style, which its parts take from it, since
                # they have no create steps of their own to write it on
                for part in obj.children_all:
                    for path, value in _HIDE_STYLE.items():
                        part.style.set(path, value)
            for child in event.get("children") or []:
                self._parents[child] = object_id
        else:
            obj = _resolve_type(event["type"])(**params)
        if event.get("solved_by") is not None:
            obj.solved_by = event["solved_by"]
        self._stamp_mesh(obj, object_id)
        for path, value in (event.get("style") or {}).items():
            obj.style.set(path, _style_arg(path, value))  # same call the GUI/LLM makes
        self._objs[object_id] = obj
        self._specs[object_id] = spec
        parent = event.get("parent")
        self._parents[object_id] = parent
        if event.get("switch") is not None:
            self._switches[object_id] = (event["switch"], chosen)
        if event.get("branch") is not None:
            self._branches[object_id] = event["branch"]
        # A parent the build has not got, or that is no collection, is this
        # step's failure, added now so that it is reported as this step's.
        waits = parent is None or isinstance(self._objs.get(parent), magpy.Collection)
        if self._adding is not None and waits:
            self._adding.setdefault(parent, []).append((obj, event, at))
        else:
            (self._objs[parent] if parent else self.scene).add(obj)

    def _set_aside(self):
        """The branches a switch does not choose (`choose`), out of the scene
        and out of `_objs`, into `_absent`: built with every step the log has
        for them, so that they come back as they were when their branch is
        chosen, and seen by nothing that reads the scene or its objects --
        the view, the listing, the field, the solves. Their specs and parents
        stay, so the document's tree keeps every branch. A pattern's copies
        go with what they were copied from."""
        self._absent.clear()
        out = [
            object_id
            for object_id, branch in self._branches.items()
            if object_id in self._objs
            and self._parents.get(object_id) in self._switches
            and str(branch) != str(self._switches[self._parents[object_id]][1])
        ]
        if not out:
            return
        # what each live object is, once: a branch's subtree is what its
        # top object holds, which `_descendants` would find by scanning every
        # parent for every node of it
        ids_of = {id(obj): oid for oid, obj in self._objs.items()}
        for object_id in out:
            top = self._objs[object_id]
            self._objs[self._parents[object_id]].remove(top, recursive=False)
            held = [top, *getattr(top, "children_all", ())]
            pending = [ids_of[id(obj)] for obj in held if id(obj) in ids_of]
            while pending:
                gone = pending.pop()
                obj = self._objs.pop(gone, None)
                if obj is None:
                    continue
                self._absent[gone] = obj
                for copy_id in self._derived.pop(gone, []):
                    copy = self._objs.get(copy_id)
                    if copy is not None:
                        self.scene.remove(copy, recursive=True, errors="ignore")
                    pending.append(copy_id)

    def _branches_out(self, specs):
        """The ids in `specs`, a document's tree, under a branch its switch
        does not choose, as the variables stand."""
        out = set()
        for spec in _walk_specs(specs):
            if spec.get("switch") is None:
                continue
            try:
                chosen = self._resolve(spec["switch"])
            except Exception:  # noqa: BLE001 - a choice it cannot read chooses none
                chosen = None
            for child in spec.get("children") or []:
                if "branch" in child and str(child["branch"]) != str(chosen):
                    out |= {each["id"] for each in _walk_specs([child])}
        return out

    def _shows(self, switch):
        """What a switch shows, for a view to say: ``{"choice", "branch",
        "out"}``, `out` the ids of what its other branches hold -- set aside,
        with steps of their own, and no history gone wrong."""
        written, chosen = self._switches[switch]
        # None for a switch on a value written out, no variable to name
        choice = ", ".join(expressions.referenced_names([written])) or None
        out = [oid for oid in self._absent if switch in self._ancestors(oid)]
        return {"choice": choice, "branch": chosen, "out": out}

    def _shown_branch(self, object_id):
        """The branch `object_id` shows, if it is a switch (`choose`), else
        None."""
        if object_id not in self._switches:
            return None
        return self._switches[object_id][1]

    def _holds_switch(self, object_id):
        """Whether `object_id` is a switch or holds one: a pattern of it would
        copy every branch, with none of them chosen."""
        return any(
            each == object_id or object_id in self._ancestors(each)
            for each in self._switches
        )

    def _ancestors(self, object_id):
        found = []
        parent = self._parents.get(object_id)
        while parent is not None:
            found.append(parent)
            parent = self._parents.get(parent)
        return found

    def _add_waiting(self, breaks=None):
        """Add the objects a run of creates left waiting, each parent's in
        one call: magpylib's `add` goes through every child a collection
        holds each time, so one at a time costs the square of the count: a
        body meshed into thousands of cells.

        One `add` takes them all or, on the first it refuses, none -- while
        having already set the parent of those before it. So what it would
        refuse is asked first, its own two refusals: a child with a parent,
        and a collection added into itself. Those are added one at a time,
        to fail with magpylib's own words, and go into `breaks` under the
        create that made them, where the log has it."""
        if not self._adding:
            return
        waiting, self._adding = self._adding, {}
        for parent, entries in waiting.items():
            holder = self._objs[parent] if parent else self.scene
            fits = [entry for entry in entries if _addable(holder, entry[0])]
            if fits:
                holder.add(*(obj for obj, _, _ in fits))
            taken = {id(obj) for obj, _, _ in fits}
            for obj, event, at in entries:
                if id(obj) in taken:
                    continue
                try:
                    holder.add(obj)
                except Exception as e:
                    if breaks is None:
                        raise
                    breaks.append((at, _broke(event, e)))

    def _remove(self, object_id):
        """A remove event: the object and everything under it stop existing
        from here on. Events recorded before it still happened."""
        if object_id not in self._objs:
            raise ValueError(f"cannot remove unknown object {object_id!r}")
        parent = self._parents.get(object_id)
        (self._objs[parent] if parent else self.scene).remove(
            self._objs[object_id], recursive=False
        )
        # Everything that only existed because this object did — which is not
        # a list but a closure, because a copy can have copies of its own. In
        # a grid (pattern the magnet, then pattern the row) the magnet's three
        # copies are each copied again into every other row, so following one
        # step finds six of the twelve and stops.
        pending = [object_id, *self._descendants(object_id)]
        seen = set()
        while pending:
            dead = pending.pop()
            if dead in seen:
                continue
            seen.add(dead)
            # A pattern's copies are part of the object they came from, so
            # they go with it. Left behind they would be invisible — nothing
            # lists them once their source is gone — while still standing in
            # the scene, contributing to every field it computes.
            for copy_id in self._derived.pop(dead, []):
                copy = self._objs.pop(copy_id, None)
                if copy is not None:
                    # wherever it ended up: the copies of a group are groups
                    self.scene.remove(copy, recursive=True, errors="ignore")
                pending.append(copy_id)  # and whatever was copied from it
            # The same argument one level up. Patterning a *group* copies
            # everything inside it, so an object can have copies it never made
            # itself, sitting in groups it was never added to. Those are the
            # worst kind to leave behind: no id, no entry in the tree, no line
            # in the exported script, and still summed into every field.
            for copy in self._inherited.pop(dead, []):
                self.scene.remove(copy, recursive=True, errors="ignore")
            self._objs.pop(dead, None)
            self._specs.pop(dead, None)
            self._parents.pop(dead, None)
            self._switches.pop(dead, None)
            self._branches.pop(dead, None)

    def _reparent(self, object_id, parent, branch=None):
        """A reparent event: from here on the object belongs to another group,
        so later group transforms carry it and earlier ones do not -- and, in
        a switch, to `branch` of it; out of one, to no branch."""
        if parent is not None and parent not in self._objs:
            raise ValueError(f"cannot reparent into unknown object {parent!r}")
        if parent in [object_id, *self._descendants(object_id)]:
            raise ValueError(f"cannot move {object_id!r} into its own subtree")
        old = self._parents.get(object_id)
        (self._objs[old] if old else self.scene).remove(
            self._objs[object_id], recursive=False
        )
        (self._objs[parent] if parent else self.scene).add(self._objs[object_id])
        self._parents[object_id] = parent
        if branch is not None:
            self._branches[object_id] = branch
        else:
            self._branches.pop(object_id, None)

    def _descendants(self, object_id):
        below = [c for c, p in self._parents.items() if p == object_id]
        return [*below, *[d for c in below for d in self._descendants(c)]]

    def _project(self):
        """The object tree the log describes, in creation order.

        Read straight from the create events rather than from anything cached
        at build time, so an edit to one shows up without a rebuild — which is
        what makes `_spec()` and everything reading it still true.
        """
        creates = {
            e["target"]: e
            for e in self.doc.get("events") or []
            if e.get("op") == "create"
        }

        def spec_of(object_id):
            event = creates[object_id]
            spec = {"id": object_id, "type": event["type"]}
            for key in ("params", "style", "hidden_style", "overridden"):
                if event.get(key):
                    spec[key] = event[key]
            if event.get("visible") is False:
                spec["visible"] = False
            # Whatever the create event carries that we do not recognise shows
            # up on the projection too, so a reader of `objects` alone sees
            # everything the document holds about the object (see _SPEC_KEYS).
            spec.update({k: v for k, v in event.items() if k not in _CREATE_KEYS})
            # the branch it is in now: a move in or out of a switch says it
            if object_id in self._branches:
                spec["branch"] = self._branches[object_id]
            else:
                spec.pop("branch", None)
            if event["type"] == "Collection":
                spec["children"] = [
                    spec_of(child)
                    for child, parent in self._parents.items()
                    if parent == object_id
                ]
            return spec

        # _parents holds exactly the objects still alive, in creation order
        return [spec_of(oid) for oid, parent in self._parents.items() if parent is None]

    def _track_inherited(self, source, copy):
        """Remember which document object each copied descendant came from.

        Copying a Collection copies its whole subtree in one go, so the
        objects inside the copy are not created by any event and carry no id.
        magpylib copies children in order, so walking the two trees together
        pairs each new object with the one it was copied from — which is the
        only handle anything has on them afterwards.
        """
        if not isinstance(source, magpy.Collection):
            return
        by_object = {id(obj): oid for oid, obj in self._objs.items()}
        # strict: the copy is a deepcopy of the source, so the two trees are
        # the same shape by construction. If that ever stops being true, a
        # silent truncation here would lose exactly the copies this exists to
        # find.
        for original, made in zip(source.children_all, copy.children_all, strict=True):
            source_id = by_object.get(id(original))
            if source_id is not None:
                self._inherited.setdefault(source_id, []).append(made)

    def _duplicate_around(self, object_id, event):
        """Replay a duplicate event: `count` copies evenly spaced about an
        axis, optionally spun in place as they go (which is all a Halbach ring
        is). The copies are generated, not declared — they exist only as long
        as the event does, which is what makes the count a single number to
        edit instead of twenty objects to keep in step."""
        count = _whole(event.get("count", 1), "duplicate count")
        axis = event.get("axis", "z")
        anchor = event.get("anchor", 0)
        spin = float(event.get("spin", 0))
        source = self._objs[object_id]
        container = self._container_for_copies(object_id)
        made, copies = [], []
        for i in range(1, count):
            copy = source.copy()
            copy.rotate_from_angax(i * 360 / count, axis, anchor=anchor)
            if spin:
                copy.rotate_from_angax(i * spin, axis, anchor=None)
            self._name_copy(copy, source, i)
            self._track_inherited(source, copy)
            copy_id = f"{object_id}#{i}"
            self._objs[copy_id] = copy
            copies.append(copy)
            made.append(copy_id)
        # One add for the whole batch, not one per copy. Collection.add
        # rebuilds its source and sensor lists on every call, so adding n
        # children one at a time is quadratic: at n = 2000 that is 400 ms
        # against 1 ms. A pattern's count is a slider, and this runs on every
        # drag.
        if copies:
            container.add(*copies)
        self._derived[object_id] = made

    def _duplicate_along(self, object_id, event):
        """The linear pattern to `duplicate_around`'s circular one: `count`
        copies, each one `step` further along than the last.

        A rectangular grid is this applied twice — pattern the object, then
        pattern the Collection holding it — which is why there is no separate
        grid op: composing the log already expresses it.
        """
        count = _whole(event.get("count", 1), "duplicate count")
        step = event.get("step", [1, 0, 0])
        source = self._objs[object_id]
        container = self._container_for_copies(object_id)
        made, copies = [], []
        for i in range(1, count):
            copy = source.copy()
            copy.move([i * float(component) for component in step])
            self._name_copy(copy, source, i)
            self._track_inherited(source, copy)
            copy_id = f"{object_id}#{i}"
            self._objs[copy_id] = copy
            copies.append(copy)
            made.append(copy_id)
        # One add for the whole batch, not one per copy. Collection.add
        # rebuilds its source and sensor lists on every call, so adding n
        # children one at a time is quadratic: at n = 2000 that is 400 ms
        # against 1 ms. A pattern's count is a slider, and this runs on every
        # drag.
        if copies:
            container.add(*copies)
        self._derived[object_id] = made

    def _mirror(self, object_id, event):
        """One reflected copy.

        Two things stop this being a matter of flipping a sign. A reflection
        has determinant -1, and an orientation is a *proper* rotation, so the
        mirrored frame cannot be stored as one. And polarization is an axial
        vector: under a mirror its normal component survives and its
        tangential components reverse — the opposite of what position does,
        which is why "the polarization is in the local frame, so nothing
        changes" gives the wrong magnet.

        Both are solved at once by borrowing the body's own improper symmetry
        T (a z-flip; every shape here is symmetric under it). Then

            orientation' = S · R · T     — proper again, det(-1)(+1)(-1)
            polarization' = -T · J       — the axial rule, in local terms

        which reproduces the field a mirror image would have: B is axial too,
        and B'(S·p) comes out as 2(B·n)n - B. There is a test.
        """
        source = self._objs[object_id]
        container = self._container_for_copies(object_id)
        copy = reflected(
            source,
            event.get("plane", "xy"),
            self._resolve(event["normal"]) if event.get("normal") else None,
            self._resolve(event.get("anchor", 0)),
        )
        self._name_copy(copy, source, 1)
        self._track_inherited(source, copy)
        copy_id = f"{object_id}#1"
        self._objs[copy_id] = copy
        container.add(copy)
        self._derived[object_id] = [copy_id]

    @staticmethod
    def _name_copy(copy, source, index):
        """Name a generated copy after the object it came from, numbered like
        its id (`r1#3` -> "Magnet 1 #3").

        magpylib's own `copy()` renames as it goes: it increments a trailing
        number, so a copy of "Magnet 1" comes back as "Magnet 2". Every copy
        in a pattern is made from the same source, so a ring of ten read as
        one "Magnet 1" and nine identical "Magnet 2"s — nine rows claiming to
        be an object that already exists elsewhere in the scene. That is
        sensible behaviour for copying one object by hand and the wrong
        answer for a pattern, where the copies are instances of a source, not
        new objects in their own right.
        """
        name_copy(copy, source, index)

    def _container_for_copies(self, object_id):
        """Where a pattern's copies go: the group the source is in.

        Checked here, at the fold, and not only when the step was recorded —
        the object can be moved out of its group afterwards, and copies with
        nowhere to belong would be invisible to the exported script, which
        names the top level explicitly.
        """
        if self._holds_switch(object_id):
            raise ValueError(
                f"{object_id!r} is or holds a switch, and its copies would copy "
                f"every branch: pattern what a branch holds instead"
            )
        parent = self._parents.get(object_id)
        if parent is None:
            raise ValueError(
                f"{object_id!r} is not inside a Collection, so its copies "
                f"have no group to join"
            )
        return self._objs[parent]

    def _parent_at(self, event_id, object_id):
        """Which group an object was in when a given event ran.

        A pattern's copies joined the group the source was in *then*, and the
        source may have been moved since — so the exported loop has to name
        that group, not whichever one the object ended up in.
        """
        parent = None
        for event in self.doc.get("events") or []:
            if event.get("id") == event_id:
                break
            if event.get("op") == "create":
                if event["target"] == object_id:
                    parent = event.get("parent")
                elif object_id in (event.get("children") or []):
                    parent = event["target"]
            elif event.get("op") == "reparent" and event["target"] == object_id:
                parent = event.get("parent")
        return parent

    def _parent_id(self, object_id):
        for spec, parent in self._iter_specs():
            if spec["id"] == object_id:
                return parent["id"] if parent else None
        return None

    def _resolve(self, value):
        """Document value -> plain numbers, substituting the variables."""

        def lookup(name):
            if name not in self._vars:
                raise ValueError(f"unknown variable {name!r}")
            return self._vars[name]

        return expressions.resolve(value, lookup)

    def _resolve_params(self, params, object_id=None):
        """Create-event params -> constructor keyword arguments.

        Two steps, and the second is why this exists rather than a bare
        `_resolve`: variables are substituted, and then a `mesh` source is
        *performed* — the file read, the hull computed, the faces welded and
        checked — because what the document stores for a TriangularMesh is
        the call that makes the mesh rather than the mesh itself. What the
        checks found is kept for `object_id` so the scene can be asked later
        without redoing them; see `meshes`.
        """
        resolved = self._resolve(dict(params))
        if "part" in resolved:
            resolved["part"] = _part_from(json.dumps([resolved["part"]]))
        source = resolved.pop("mesh_source", None)
        if source is None:
            return resolved
        mesh = meshes.resolve(source, base_dir=self._base_dir, cache=self._mesh_cache)
        if object_id is not None:
            self._mesh_read[object_id] = mesh.get("sha256")
            recorded = source.get("sha256")
            self._mesh_status[object_id] = {
                **mesh["status"],
                "source": meshes.describe(source, mesh),
                "faces": len(mesh["faces"]),
                "vertices": len(mesh["vertices"]),
                # The file is not what it was when this scene was saved. Not
                # an error — a newer CAD export is usually the point — but a
                # scene that quietly means something else than it did is
                # worth one line in the UI.
                **(
                    {"changed": True}
                    if recorded and recorded != mesh.get("sha256")
                    else {}
                ),
            }
        return {**resolved, **meshes.constructor_kwargs(mesh)}

    def _origin_of(self, object_id):
        """The spec an object's parameters live on: itself, or — for a copy a
        pattern generated — the object it was copied from."""
        if object_id in self._specs:
            return object_id
        for source, copies in self._derived.items():
            if object_id in copies:
                return source
        return object_id

    def _stamped_mesh_source(self, params):
        """Record what the mesh file held at the moment it was reached for.

        Written on the way in rather than checked on the way out: the point
        of the hash is to notice, on some later open, that the STL is not
        the one this scene was built from — which needs the old one written
        down while it is still the current one. A caller that supplied its
        own is left alone, and a file that cannot be hashed is not an error
        here: the build is about to say so, in better words.
        """
        source = (params or {}).get("mesh_source")
        if not isinstance(source, dict) or source.get("from") != "file":
            return params
        if source.get("sha256"):
            return params
        try:
            sha = meshes.digest(meshes.source_path(source, self._base_dir))
        except (meshes.MeshError, OSError):
            return params
        return {**params, "mesh_source": {**source, "sha256": sha}}

    def _stamp_mesh(self, obj, object_id):
        """Give a built mesh back the check results its construction skipped."""
        status = self._mesh_status.get(object_id)
        if status is not None:
            meshes.stamp_status(obj, status)

    def _build_spec(self, spec):
        """Build one spec (recursing into Collection children) into a live object."""
        params = self._resolve_params(spec.get("params", {}), spec["id"])
        if spec["type"] == "Collection":
            children = [self._build_spec(c) for c in spec.get("children", [])]
            obj = magpy.Collection(*children, **params)
        else:
            cls = _resolve_type(spec["type"])
            obj = cls(**params)
        self._stamp_mesh(obj, spec["id"])
        for path, value in spec.get("style", {}).items():
            obj.style.set(path, _style_arg(path, value))  # same call the GUI/LLM makes
        if spec["id"] in self._objs:
            raise ValueError(f"duplicate object id {spec['id']!r}")
        self._objs[spec["id"]] = obj
        return obj

    def _mutate_doc(self, mutate, label="edit", tolerant=False):
        """Apply `mutate(doc)` and rebuild; on any failure restore the old doc.

        The doc stays the single source of truth: structural edits go through
        the same build path as startup, so a doc that builds once always
        rebuilds — bad mutations are rolled back and reported, never applied.
        Successful mutations push the prior state onto the undo stack.

        `tolerant` is for edits to the log itself. Changing something that
        happened early can leave a later event with nothing to act on, and
        refusing the edit for that reason would make history uneditable — so
        those calls apply, and report what they broke instead.
        """
        snapshot = json.loads(json.dumps(self.doc))
        broken_before = {b["id"] for b in self._broken}
        rollback_before = self._rollback
        before = list(self.doc.get("events") or [])
        try:
            mutate(self.doc)
            inserted = self._reposition_for_rollback(before)
            _canonical(self.doc)
            self._build()
            new_breakage = [b for b in self._broken if b["id"] not in broken_before]
            if new_breakage and not tolerant:
                raise ValueError(new_breakage[0]["error"])
        except Exception as e:  # noqa: BLE001 - report every failure to the caller
            self.doc = snapshot
            self._rollback = rollback_before
            self._build()
            return {"ok": False, "error": str(e)}
        self._record_state(label, snapshot)
        result = {"ok": True}
        if new_breakage:
            result["broken"] = new_breakage
        if inserted:
            result["inserted_at"] = inserted
        return result

    def _reposition_for_rollback(self, before):
        """While the history is rolled back, new events go in *at* that step
        rather than at the end — the other half of the CAD rollback gesture.

        This is well defined precisely because a rolled-back scene only holds
        the objects that existed then: whatever you can act on is already
        there, so an inserted event cannot refer to something created later.
        The step advances past what was inserted, so several edits in a row
        stack up in the order they were made.

        Anything that did not simply append — loading a document, editing the
        log itself — returns to the end instead.
        """
        if self._rollback is None:
            return None
        events = self.doc.get("events") or []
        appended = len(events) > len(before) and events[: len(before)] == before
        if not appended:
            if events != before:
                self._rollback = None  # not an append: the preview is stale
            return None
        added = events[len(before) :]
        del events[len(before) :]
        events[self._rollback : self._rollback] = added
        at = self._rollback
        self._rollback += len(added)
        return at

    def _iter_specs(self, specs=None, parent=None):
        """Depth-first (spec, parent_spec) pairs over the whole document."""
        for spec in self.doc["objects"] if specs is None else specs:
            yield spec, parent
            yield from self._iter_specs(spec.get("children") or [], spec)

    def _spec(self, object_id):
        for spec, _ in self._iter_specs():
            if spec["id"] == object_id:
                return spec
        raise KeyError(f"unknown object id {object_id!r}")

    def _container_of(self, object_id):
        """The list (doc root or a Collection's children) holding this spec."""

        def search(lst):
            for s in lst:
                if s["id"] == object_id:
                    return lst
                found = search(s.get("children") or [])
                if found is not None:
                    return found
            return None

        found = search(self.doc["objects"])
        if found is None:
            raise KeyError(f"unknown object id {object_id!r}")
        return found

    # --- introspection -----------------------------------------------------
    def list_objects(self, copies="all"):
        """The scene's objects, depth-first.

        `copies` decides what a pattern's generated copies cost to read:

        - "all" — one entry each. What a tree view wants: they are real
          objects in the 3D scene and a ring of twelve should read as twelve.
        - "count" — omitted, and the object they came from carries
          `"copies": n` instead. What a reader with a budget wants: at n=60
          the halbach example is 124 entries of which 118 are copies that
          carry no information a caller can act on — they cannot be edited,
          which the entry itself says, 118 times. Counting them says the
          same thing in one field and costs a tenth of the tokens.
        """
        if copies not in ("all", "count"):
            raise ValueError(f"copies must be 'all' or 'count', got {copies!r}")
        objects = []
        creates = {
            e["target"]: e
            for e in self.doc.get("events") or []
            if e.get("op") == "create"
        }
        # What each object overlaps: its field is wrong, as a broken mesh's
        # is, and the row says so as it says that. A check that fails costs
        # the listing nothing.
        try:
            partners = self._overlap_partners(counted=copies == "count")
        except Exception:  # noqa: BLE001 - an optional check must not cost the listing
            partners = {}
        # what is out of date, by what solved it: the advice differs
        stale = {
            key: "sheet" if threejs.is_charge_sheet(self._objs[key]) else "cells"
            for key in self.stale_solves()
        }

        def stale_of(key):
            if key in stale:
                return stale[key]
            if copies == "count":  # a copy's, the copies counted on this row
                made = self._derived.get(key, ())
                return next((stale[c] for c in made if c in stale), None)
            return None

        # what is built, which is the whole document unless it is rolled back
        for spec, parent in self._iter_specs(self._objects_view):
            if spec["id"] in self._absent:
                continue  # a branch no switch chooses
            objects.append(
                {
                    "id": spec["id"],
                    "type": spec["type"],
                    "label": self._objs[spec["id"]].style.label or spec["type"],
                    "parent": parent["id"] if parent else None,
                    "visible": spec.get("visible", True),
                    # How the object is *written*, expressions and all — not the
                    # resolved numbers. A caller that only gets ids and labels
                    # cannot see the scene's scale or that it is parametric at
                    # all, and fills that gap with whatever it assumes: an LLM
                    # asked to extend this Halbach stack added a 15 mm magnet at
                    # r = 55 mm to a scene whose magnets are 1 and whose radius
                    # is "=radius". One line per object is what stops that.
                    **(
                        {"source": _event_source(creates[spec["id"]])}
                        if spec["id"] in creates
                        else {}
                    ),
                    # a sensor carrying a measuring grid is a field source a UI
                    # can offer to read off, so say so where it is listed
                    **self._pixel_shape(self._objs[spec["id"]]),
                    # A mesh that is open, disconnected or self-intersecting
                    # still computes a field, and the number it returns is
                    # wrong — badly enough to change its sign. That is not
                    # something to make a caller ask a second question about,
                    # so it rides along with the object it is true of.
                    **(
                        {"mesh": self._mesh_status[spec["id"]]}
                        if spec["id"] in self._mesh_status
                        else {}
                    ),
                    # what a sealed collection is made of: parts with no
                    # entries of their own, which nothing can name
                    **(
                        {"parts": _parts_count(spec["parts"])}
                        if spec.get("parts")
                        else {}
                    ),
                    # the copies this object's pattern made, when they are
                    # being counted rather than listed
                    **(
                        {"copies": len(self._derived[spec["id"]])}
                        if copies == "count" and self._derived.get(spec["id"])
                        else {}
                    ),
                    **(
                        {"overlaps": partners[spec["id"]]}
                        if spec["id"] in partners
                        else {}
                    ),
                    # a switch: the branch in the scene, and what chooses it
                    **(
                        {"shows": self._shows(spec["id"])}
                        if spec["id"] in self._switches
                        else {}
                    ),
                    # a solve for another arrangement that nothing here does
                    # again -- or a pattern's copy of one, its copies counted
                    # here -- as "sheet" or "cells", which solved it
                    **({"stale": kind} if (kind := stale_of(spec["id"])) else {}),
                }
            )
            # copies made by a duplicate event: real objects in the field and
            # the 3D view, but generated, so they have no spec to edit
            if copies == "all":
                for copy_id in self._derived.get(spec["id"], []):
                    objects.append(
                        {
                            "id": copy_id,
                            "type": spec["type"],
                            "label": self._objs[copy_id].style.label or spec["type"],
                            "parent": parent["id"] if parent else None,
                            "visible": spec.get("visible", True),
                            "derived": spec["id"],
                            **(
                                {"overlaps": partners[copy_id]}
                                if copy_id in partners
                                else {}
                            ),
                            **({"stale": stale[copy_id]} if copy_id in stale else {}),
                        }
                    )
        return objects

    def _overlap_partners(self, counted=False):
        """For each object that overlaps others -- marked pairs left out --
        the ids it overlaps. `counted`, as copies are counted rather than
        listed: a copy is named by its source, once, so a ring of sixty
        crowded magnets costs the listing what a ring of six does."""
        source_of = {
            copy: source for source, made in self._derived.items() for copy in made
        }
        named = (lambda key: source_of.get(key, key)) if counted else (lambda key: key)
        partners = {}
        for a, b in self.get_overlaps():
            a, b = named(a), named(b)
            for one, other in ((a, b), (b, a)):
                found = partners.setdefault(one, [])
                if other not in found:
                    found.append(other)
        return partners

    @staticmethod
    def _pixel_shape(obj):
        """{"pixels": [rows, cols]} for a Sensor with a grid, else nothing."""
        if not isinstance(obj, magpy.Sensor) or obj.pixel is None:
            return {}
        pixel = np.array(obj.pixel, dtype=float)
        return {"pixels": list(pixel.shape[:2])} if pixel.ndim == 3 else {}

    def get_schema(self, object_id):
        obj = self._objs[object_id]
        if threejs.is_sealed(obj):
            return self._sealed_schema(obj)
        schema = type(obj.style).schema()
        if threejs.is_uniform_field(obj):
            # nothing of it is drawn but the corner's arrow, which is the
            # scene's: its name is all of its style that does anything
            schema["properties"] = {"label": schema["properties"]["label"]}
            return schema
        # magpylib's schema does not say what a pixel field source may be —
        # only that it is one. We know: it is the set the engine evaluates.
        # Without this the inspector has nothing to build a widget from and
        # the property silently does not appear.
        try:
            source = schema["properties"]["pixel"]["properties"]["field"]["properties"][
                "source"
            ]
        except (KeyError, TypeError):
            return schema
        source.setdefault("type", ["string", "null"])
        source.setdefault("enum", [None, *_field_sources()])
        return schema

    def get_params(self, object_id):
        """The object's physics parameters (polarization, dimension, current,
        …) with their current values and shape, for inspector widgets.
        Position/orientation are excluded: those are transform-managed."""
        obj = self._objs[object_id]
        # A pattern's copy has no spec of its own, but it is a copy *of* one,
        # and what it is made of is written there. Reading its origin is what
        # keeps a copied mesh from arriving as the table its source exists to
        # avoid: measured at 48 × 24 facets, 947 bytes against 111 kB, and a
        # hundredfold worse at the top of the `facets` slider.
        origin = self._origin_of(object_id)
        try:
            written = self._spec(origin).get("params", {})
        except KeyError:
            written = {}  # a generated copy has no spec to have written it
        out = []
        own = type_name(type(obj))
        if own == "face_charge.ChargeSheet":
            # A solve's result, its arrays as solved: moved and turned as a
            # whole, never edited a vertex or a charge at a time (#100).
            return out
        source = written.get("mesh_source")
        if source is not None:
            # First, because it is what the object *is* — the same order the
            # script writes it in, where it is the classmethod rather than an
            # argument.
            out.append(
                {
                    "name": "mesh_source",
                    "value": source,
                    "kind": "mesh",
                    "doc": _PARAM_DOCS["mesh_source"],
                    "unit": "",
                    **(
                        {"status": self._mesh_status[origin]}
                        if origin in self._mesh_status
                        else {}
                    ),
                }
            )
        for name in _EXTERNAL_TYPES[own][2] if own in _EXTERNAL_TYPES else _PARAM_ATTRS:
            if source is not None and name in ("vertices", "faces"):
                # What the source came out as, not what it is — the same
                # reason a sampled path is not offered as its points. Nobody
                # edits fifty thousand welded vertices; what is editable is
                # which file they came from, which is the entry above.
                continue
            value = getattr(obj, name, None)
            if value is None:
                continue
            plain = _plain(value)
            if expressions.is_sampled(written.get(name)):
                # The points are what it comes to, not what it is. Saying
                # "matrix" here would offer them for editing, and editing them
                # would replace the curve with the sixty points it drew.
                kind = "sampled"
            elif isinstance(plain, list):
                kind = "matrix" if plain and isinstance(plain[0], list) else "vector"
            else:
                kind = "scalar"
            entry = {
                "name": name,
                "value": plain,
                "kind": kind,
                "doc": _PARAM_DOCS.get(name, ""),
                "unit": _PARAM_UNITS.get(name, ""),
                **(
                    {"components": list(_PARAM_COMPONENTS[name])}
                    if name in _PARAM_COMPONENTS
                    else {}
                ),
                **self._param_shown(name, obj),
            }
            # `value` is what magpylib holds; when the document says it in
            # terms of a variable, the editor needs the expression as well —
            # otherwise editing the field would silently replace it.
            if expressions.contains_expression(
                written.get(name)
            ) or expressions.is_sampled(written.get(name)):
                entry["written"] = written[name]
            out.append(entry)
        return out

    def _param_shown(self, name, obj):
        """How a parameter is shown and typed, where it measures something the
        scene has a unit for: {"shown": {"unit", "symbol", "scale"}}, or one
        per component where they differ -- a CylinderSegment's dimension is
        three lengths and two angles."""
        segment = isinstance(obj, magpy.magnet.CylinderSegment)
        shown = self._shown_param(name, "magnet.CylinderSegment" if segment else None)
        return {"shown": shown} if shown else {}

    def _shown_param(self, name, type_):
        """How the parameter `name` of an object of `type_` is shown, as
        `_param_shown` says it."""
        if name == "dimension" and type_ == "magnet.CylinderSegment":
            kinds = ("length", "length", "length", "angle", "angle")
            return [self._shown(kind) for kind in kinds]
        kind = _PARAM_KINDS.get(name)
        return self._shown(kind) if kind else None

    def inspect_mesh(self, source):
        """Read a mesh source without putting it in the scene.

        What an import dialog needs before it commits: how many faces are in
        there, how big the thing is — an STL carries no units, and a CAD
        export is almost always in millimetres, so seeing `24.5 x 12 x 8`
        is what makes `scale` an informed choice rather than a guess — and
        whether it is a closed body at all. `extent` is in whatever units
        the source is in *after* the spec's own scale, so calling this
        without one reports the file's own numbers.

        Resolving here also warms the cache the build will use, so the
        object appears without the file being read a second time.
        """
        try:
            mesh = meshes.resolve(
                source, base_dir=self._base_dir, cache=self._mesh_cache
            )
        except Exception as e:  # noqa: BLE001 - a bad file is a result, not a crash
            return {"ok": False, "error": f"{type(e).__name__}: {e}"}
        vertices = mesh["vertices"]
        low, high = vertices.min(axis=0), vertices.max(axis=0)
        return {
            "ok": True,
            "vertices": len(vertices),
            "faces": len(mesh["faces"]),
            "extent": _wire(high - low),
            "center": _wire((high + low) / 2),
            "status": mesh["status"],
            **({"sha256": mesh["sha256"]} if "sha256" in mesh else {}),
        }

    def set_base_dir(self, path=None, rebase=False):
        """Say which directory a relative mesh path is relative to.

        The document's own, which only the host knows: this process is
        started wherever the editor happened to start it, and a scene that
        resolved its STL against *that* would find it or not depending on
        how the editor was launched.

        `rebase` is the difference between the two ways a document comes to
        be somewhere, and it is not a detail: *opened* from a directory, its
        relative paths already mean what they say and rewriting them would
        break them; *moved* there — Save As — they still mean the old place,
        and leaving them alone breaks them instead. Rebasing rewrites each
        relative mesh path so it names the same file from the new directory.
        A path that has no way back (a different drive) becomes absolute,
        which is worth more than a relative path that is wrong.

        Only relative ones. An absolute path means the same file wherever
        the document goes, which is the reason to have written one.
        """
        if path == self._base_dir:
            # Said on every save, and a rebuild drops the captured animation
            # among other things. Nothing to re-resolve if nothing moved.
            return {"ok": True}
        previous = self._base_dir
        self._base_dir = path
        moved = self._rebase_meshes(previous, path) if rebase else 0
        try:
            self._build()
        except Exception as e:  # noqa: BLE001 - a bad rebuild is a result
            # all of it put back: the paths rewritten for the new folder too,
            # or they would name files from neither
            self._base_dir = previous
            if moved:
                self._rebase_meshes(path, previous)
            return {"ok": False, "error": f"{type(e).__name__}: {e}"}
        return {"ok": True, **({"rebased": moved} if moved else {})}

    def _rebase_meshes(self, previous, current):
        """Rewrite relative mesh paths so they still name the files they did.

        Edits the create events in place rather than going through
        `_mutate_doc`: the paths describe the same meshes as before, so this
        is not a change to the scene and has no business on the undo stack.
        What it changes is how the same scene is spelled from where it now
        lives -- and so it changes every snapshot the undo and redo history
        keeps, too: a step taken back after a Save As is the scene as it was,
        and left as written its relative paths would name files from the old
        folder, from the new one.
        """
        moved = _rebase_doc(self.doc, previous, current)
        seen = {id(self.doc)}
        for entry in [*self._undo, *self._redo, *self._interaction_redo]:
            if id(entry["doc"]) not in seen:  # the redo a gesture keeps is shared
                seen.add(id(entry["doc"]))
                _rebase_doc(entry["doc"], previous, current)
        return moved

    def object_tree(self):
        """The scene's objects as a legend draws them: nodes of ``{id, label,
        kind, visible, children}``, nested as their collections are.

        A pattern's copies are left out -- they are drawn on their source's
        node, and a click on one is a click on it. An object with no label of
        its own is listed by its id, which is its name in the scene -- the
        variable it came from -- rather than by its type: two sensors are not
        both "Sensor", and the readout and the tree call it by that name.
        A sensor holds the parts of its drawing that hide apart: its axes and
        pixels, where the view draws them apart, and its field lines, where it
        can draw them (`threejs.part_nodes`); and its axes' tip colours
        (``colors``), for its icon.
        """
        entries = self.list_objects(copies="count")
        nodes = {
            entry["id"]: {
                "id": entry["id"],
                "label": (
                    entry["id"] if entry["label"] == entry["type"] else entry["label"]
                ),
                "kind": entry["type"].rsplit(".", 1)[-1],
                "visible": entry["visible"],
                "children": [],
                # the copies its pattern makes, which are drawn on it and
                # not listed: the legend counts them
                **({"copies": entry["copies"]} if entry.get("copies") else {}),
                # and the parts a sealed collection is made of, likewise
                **({"parts": entry["parts"]} if entry.get("parts") else {}),
                # the branch a switch shows
                **({"shows": entry["shows"]} if entry.get("shows") else {}),
                # a solve it cannot keep up with
                **({"stale": entry["stale"]} if entry.get("stale") else {}),
            }
            for entry in entries
        }
        roots = []
        for entry in entries:
            parent = nodes.get(entry["parent"])
            (parent["children"] if parent else roots).append(nodes[entry["id"]])
        for key, node in nodes.items():
            obj = self._objs.get(key)
            if isinstance(obj, magpy.Sensor):
                node["colors"] = threejs.tip_colors(obj)  # for its icon
                for part in threejs.part_nodes(obj, key, apart=True):
                    node["children"].append({**part, "visible": True})
        return roots

    def get_transform(self, object_id):
        """World pose of an object, for the inspector's transform widgets."""
        obj = self._objs[object_id]
        position = np.atleast_2d(np.array(obj.position, dtype=float))
        rotvec = np.atleast_2d(obj.orientation.as_rotvec(degrees=True))
        euler = np.atleast_2d(obj.orientation.as_euler("xyz", degrees=True))
        out = {
            "position": position[-1].round(9).tolist(),
            "orientation": rotvec[-1].round(9).tolist(),
            "euler": euler[-1].round(9).tolist(),
            "path_length": len(position),
            "path": position.round(9).tolist() if len(position) > 1 else None,
            # a uniform field is the same everywhere: only its turn counts
            "placed": not threejs.is_uniform_field(obj),
            # as the inspector shows and reads them: a position in mm
            "shown": {
                "position": self._shown("length"),
                "orientation": self._shown("angle"),
            },
        }
        # If the pose was written in terms of a variable, say so: an editor
        # showing only the resolved number would replace the expression the
        # moment the user touched a neighbouring axis.
        for op, key in (("position", "value"), ("orientation", "rotvec")):
            written = self._last_written(object_id, op, key)
            if written is not None:
                out[f"written_{op}"] = written
        return out

    def _last_written(self, object_id, op, key, last=None, spec=None):
        """The last pose event of this kind on this object, if it holds an
        expression — the form to edit, as opposed to what it came out to.

        `last` (`_last_events`) and the object's `spec`, from a caller asking
        this of every object: looked up, rather than the log and the document
        searched again for each."""
        last = self._last_events() if last is None else last
        event = last.get((object_id, op))
        if event is not None:
            value = event.get(key)
            return value if expressions.contains_expression(value) else None
        if op == "position":
            # no event pinned it, so the constructor param is what wrote it
            try:
                spec = spec or self._spec(object_id)
            except KeyError:
                return None
            value = spec.get("params", {}).get("position")
            return value if expressions.contains_expression(value) else None
        return None

    def _last_events(self):
        """The last event of each kind on each object, ``{(target, op):
        event}``: the log read once, for a caller asking of every object."""
        return {(e.get("target"), e.get("op")): e for e in self.doc.get("events") or []}

    def _events_of(self):
        """Each object's events in the log's order, ``{target: [event,
        ...]}``: the log read once, for a caller asking of every object."""
        out = {}
        for event in self.doc.get("events") or []:
            out.setdefault(event.get("target"), []).append(event)
        return out

    def _sealed_schema(self, obj):
        """A sealed collection's style, as one magnet's would be: its own --
        label, description, legend -- and every property any of its parts
        has, set for all of them at once (`apply_edit`)."""
        schema = copy.deepcopy(type(obj.style).schema())
        merged = schema["properties"]
        for kind in {type(part.style) for part in _parts_of_sealed(obj)}:
            _merge_properties(merged, copy.deepcopy(kind.schema()["properties"]))
        return schema

    def _sealed_values(self, obj, create):
        """A sealed collection's style values, as one magnet's would be:
        what is set on it or on all its parts, each property's value where
        every part that has it agrees, and the properties where they do not
        (``mixed``). Parts alike are read once: a meshed body's thousands of
        cells are mostly one style."""
        own = get_style(obj, magpy.defaults).as_dict(flatten=True)
        groups = {}
        for part in _parts_of_sealed(obj):
            # what is its own -- a label each, say -- no part's style shows
            style = {
                p: v
                for p, v in _style_values(part).items()
                if not threejs.sealed_own(p)
            }
            key = (type(part.style), json.dumps(style, sort_keys=True, default=str))
            groups.setdefault(key, part)
        looks = [
            get_style(part, magpy.defaults).as_dict(flatten=True)
            for part in groups.values()
        ]
        resolved, mixed = {}, []
        for path in sorted({path for look in looks for path in look}):
            if threejs.sealed_own(path):
                continue
            seen = [look[path] for look in looks if path in look]
            if all(value == seen[0] for value in seen):
                resolved[path] = seen[0]
            else:
                mixed.append(path)
        resolved.update({p: v for p, v in own.items() if threejs.sealed_own(p)})
        set_ = {
            p: v for p, v in obj.style.set_values().items() if threejs.sealed_own(p)
        }
        set_.update(create.get("parts_style") or {})
        return {"set": set_, "resolved": resolved, "mixed": mixed}

    def get_values(self, object_id):
        obj = self._objs[object_id]
        if threejs.is_sealed(obj):
            # a pattern's copy has no create of its own: its source's
            create = self._create_event(self._origin_of(object_id))
            return self._sealed_values(obj, create)
        return {
            "set": obj.style.set_values(),  # explicitly set (dotted keys)
            # effective values: the set ones merged over the defaults
            "resolved": get_style(obj, magpy.defaults).as_dict(flatten=True),
        }

    def get_figure(self, animation=False, template=None):
        """Figure JSON; animation=True animates paths (plotly frames + play
        button). magpylib falls back to a static plot if nothing has a path.
        template is a plotly template name ('plotly_dark', 'plotly_white', …) —
        resolved here because plotly.js has no named-template registry.
        The whole scene is always drawn: objects hidden via set_visible carry
        magpylib's own hide switches, keeping every colour assignment stable."""
        # In metres, as the 3D view is drawn. Its sensors and dipoles are
        # magpylib's own, a tenth of the scene: a chart is not zoomed.
        with threejs.pinned_scene_units():
            fig = magpy.show(
                *self._drawn(), backend="plotly", animation=animation, return_fig=True
            )
        if template:
            fig.layout.template = template
        return json.loads(fig.to_json())  # to_json handles numpy/bdata

    def path_steps(self):
        """How many steps the scene's longest path has: 1 where nothing has
        one. What a run of the scene plays through (`get_scene(frame=...)`)."""
        return max(
            (len(np.atleast_2d(np.asarray(o.position))) for o in self._objs.values()),
            default=1,
        )

    def _drawn(self):
        """What a drawing of the scene is handed: the objects at its top, not
        the collection that holds them. Magpylib colours what no style
        colours one colour per object it is handed, a collection's children
        in the collection's: handed the root, everything was one colour, where
        `magpy.show(*objects)` gives each its own. An empty scene is the root
        still, which draws as nothing does."""
        return list(self.scene.children) or [self.scene]

    def get_scene(self, frame=None, partial=False):
        """The scene as buffers for a scene-graph view, keyed by studio ids.

        With `frame`, one step of the scene's paths instead: the same shape,
        holding only what is drawn, and computed rather than posed. Captured
        once and served a step at a time -- a run of the quiver example is
        14 MB and half a second, and one frame of it is what anyone is
        looking at.

        `get_figure` returns a Plotly figure, which the webview replaces
        wholesale on every edit because nothing in a chart is addressable. This
        returns one entry per object instead, so a view can build the scene
        once and afterwards mutate only what changed.

        The ids are studio's own, not magpylib's: magpylib stamps `id(obj)`,
        which does not survive `_build`, whereas these are what the editing
        methods already take. Selecting a mesh therefore names an object the
        protocol understands.

        With `partial`, as a view asks for each step of a drag: past the
        drag's first step, only what it moves is drawn -- its objects, a
        moved pattern source's copies, and the sensors whose arrows read the
        field -- and ``partial`` names them. The rest stands as the view drew
        it at that first step: nothing else moves while a hand is on the
        handles. On the demo's 96 magnets a step was 38 ms of python and
        127 KB, all but 19 KB of it the magnets that stood still. A variable
        moves what its steps write, and only that is drawn: on the U-core of
        material-response's docs, 768 cells, a step of the probe's density was
        940 KB, all but 18 KB of it the cells. A view that says it shows the
        scene last drawn whole (`shows`) has the first step drawn so too.

        Asked for whole after a gesture, the scene draws again only what the
        gesture moved, and takes the rest from the scene last drawn whole
        (`_whole_since`).
        """
        with threejs.pinned_scene_units():
            return self._scene_as_drawn(frame, partial)

    def _scene_as_drawn(self, frame=None, partial=False):
        """`get_scene`, with the units pinned by the caller."""
        if frame is not None:
            # One step of the paths, whole: what a pose cannot express is a
            # sensor's arrows, which are read off the field and so turn as
            # the magnet that makes them turns. Only magpylib can say what
            # they are, and only per frame.
            if self._animated is None:
                # what the pixels read with the sheets solved at each step,
                # solved first, with no run yet to keep them for
                self._sheets_of_frames = None
                fields = self._run_readings()
                self._animated = threejs.capture_frames(
                    self._drawn(), self.path_steps(), fields=fields
                )
                held = self._sheets_of_frames
                if held is not None and held[0] is None:
                    self._sheets_of_frames = (self._animated, *held[1:])
            payload = threejs.frame_payload(
                self._animated, frame, live=self._objs, derived=self._derived
            )
            # A frame is drawn afresh, and its lines are its own step's -- where
            # its steps are the path's, one a frame: a run past what is captured
            # whole (`threejs.MAX_DRAGGABLE_PATH`) is magpylib's own subsample.
            # Its sheets are solved at that step too, and drawn so.
            if payload.get("frames") == self.path_steps():
                at = payload.get("frame", frame)
                stepped = self._frame_sheets(at)
                if stepped:
                    payload = threejs.redrawn(payload, stepped, self._derived)
                if self.draws_field:
                    payload["fieldlines"] = self._switched(
                        self._frame_lines(at, stepped)
                    )
            return payload
        # The field the pixels read, once a scene: the arrows are drawn from
        # it, and the lines take their colours from it.
        readings = None
        if self.draws_field:
            from magpylib_studio import fieldlines

            readings = fieldlines.readings(self.scene)
        # the nodes ids are drawn on: a copy is drawn on its source's
        source_of = {c: s for s, made in self._derived.items() for c in made}
        stepping = partial and self._interaction is not None
        known = self._whole  # the scene last drawn whole, and what changed since
        only = None
        against = None  # the scene drawn whole that what `only` draws extends
        base = None  # the one this scene, asked for whole, is drawn from
        if stepping and self._drawn_whole:
            names = self._moving_names()
            if names is not None:
                only = {source_of.get(name, name) for name in names}
                # A sealed body moved by the drag is carried by the view on
                # its own node, its cells and all; drawn again, its thousands
                # of cells would be sent to be thrown away (`drag.mjs`). One
                # with copies is the exception: only a rebuild places those.
                # A variable carries nothing: what it moves is drawn again.
                carried = self._expanded(self._carried)
                only = {
                    name
                    for name in only
                    if name not in carried
                    or not threejs.is_sealed(self._objs.get(name))
                    or self._derived.get(name)
                }
                against = self._drawn_whole
        elif not stepping:
            # Asked for whole -- a gesture let go, most often: what it did not
            # move is drawn as the scene last drawn whole drew it. On the
            # U-core of material-response's docs, 5,888 cells, a slider let
            # go took 1.9 s to draw the cells again.
            base = self._whole_since()
            if base is not None:
                only = {source_of.get(name, name) for name in base["changed"]}
                against = base
        scene = threejs.scene_payload(
            self._drawn(),
            live=self._objs,
            derived=self._derived,
            fields=readings,
            only=only,
            whole=against,
        )
        colors = scene.pop("colors", None)
        if base is not None:
            scene = threejs.drawn_over(base["scene"], scene)
            colors = base["colors"]
        # Every step: a slider's or a parent's turn changes them, and in most
        # scenes there are none to read.
        scene["fields"] = threejs.fields_of(self._uniform_fields(source_of))
        if stepping and only is None:
            # the gesture's first frame, drawn whole, and the colours it drew
            # in, which what a later frame draws alone would not get
            self._drawn_whole = {
                "ranges": scene["ranges"],
                "labels": scene["labels"],
                "colors": colors,
            }
        if "partial" not in scene:
            self._whole = {
                "scene": scene,
                "ranges": scene["ranges"],
                "labels": scene["labels"],
                "colors": colors,
                "ids": frozenset(self._objs),
                "changed": set(),
                # how deep overlaps go is said at rest only (`get_overlaps`)
                "in_gesture": self._interaction is not None,
            }
        # Added here rather than in the converter: which fields a variable is
        # deciding is a fact about the document, not about the drawing.
        scene["parametric"] = self._parametric_fields()
        # Points written as a formula -- a grid over its `density` -- are not
        # moved one at a time: one moved would end the formula, and with it
        # the variable's say. A resize of them all stretches it instead.
        for key, shape in scene["shapes"].items():
            if shape.get("pointwise") and self._written_as_formula(key, shape["attr"]):
                del shape["pointwise"]
        # How a view shows and reads a number, and what was written where a
        # number is -- `gap` rather than 0.015 -- both facts about the
        # document, as `parametric` is.
        scene["units"] = {
            kind: self._shown(kind) for kind in ("length", "angle", "field")
        }
        scene["expressions"] = self._written_fields()
        # The step of the paths this draws: the last, where magpylib draws an
        # object that has a path. A view's transport starts there, and draws
        # that step from this rather than asking for its frame.
        scene["step"] = self.path_steps() - 1
        # Carried with every scene, a drag's preview frames included, so an
        # overlap shows while the magnet is still under the pointer. A check
        # that fails costs the scene nothing but its outlines, and says why.
        # Only sensors moved since the scene last drawn whole: no shape to
        # overlap with moved, and its overlaps stand -- a fifth of a second
        # on the U-core's 5,888 cells, every step of a slider.
        moved = known["changed"] if known is not None else None
        if (
            moved is not None
            and "overlaps" in known["scene"]
            and known["in_gesture"] == (self._interaction is not None)
            and all(isinstance(self._objs.get(name), magpy.Sensor) for name in moved)
        ):
            scene.update(
                {k: v for k, v in known["scene"].items() if k.startswith("overlap")}
            )
            scene["intended_overlaps"] = known["scene"]["intended_overlaps"]
        else:
            try:
                scene.update(self._overlap_payload())
            except Exception as e:  # noqa: BLE001 - an optional check must not cost the scene
                scene["overlaps"] = []
                scene["overlaps_error"] = f"{type(e).__name__}: {e}"
        if self.draws_field:
            scene["fieldlines"] = self._switched(self._field_lines(readings))
            # for a view that keeps no switch of its own: the studio's panel
            if self.field_lines:
                scene["field_lines"] = True
            if self.field_map:
                scene["field_map"] = True
        return scene

    def _uniform_fields(self, source_of):
        """The uniform fields among the objects, as ``(id they are drawn
        under, field)``, found once a build: thousands of cells are not asked
        again at every step of a drag."""
        if self._uniforms is None:
            self._uniforms = [
                (source_of.get(key, key), obj)
                for key, obj in self._objs.items()
                if threejs.is_uniform_field(obj)
            ]
        return self._uniforms

    def _overlap_payload(self):
        """What a view draws of the overlaps: the pairs to warn about and how
        deep each goes, the pairs marked intended, and -- where something
        moves along a path -- the pairs to warn about at each step."""
        found = self.get_overlaps(details=True)
        out = {
            "overlaps": [[o["a"], o["b"]] for o in found if not o["intended"]],
            "overlap_depths": [o["depth"] for o in found if not o["intended"]],
            "intended_overlaps": [[o["a"], o["b"]] for o in found if o["intended"]],
        }
        leaves = self._overlap_leaves()
        if collisions.path_length([obj for _, obj in leaves]) > 1:
            marked = self._intended_pairs()
            out["overlaps_by_step"] = [
                [
                    pair
                    for pair in self._named_pairs(leaves, step_pairs)
                    if frozenset(pair) not in marked
                ]
                for step_pairs in collisions.overlaps_along(
                    [obj for _, obj in leaves], groups=[owner for owner, _ in leaves]
                )
            ]
        return out

    def get_overlaps(self, intended=False, details=False):
        """The objects that overlap, as pairs of ids: ``[["r1", "r2"]]``.

        Magpylib adds the magnetizations of two magnets wherever they overlap,
        so the field of an overlapping pair looks plausible and is wrong.
        Touching is not overlapping -- a Halbach ring touches on purpose -- so
        a pair is listed only when it interpenetrates by more than a
        nanometre (`collisions.TOL`). Sensors and dipoles never overlap, and
        neither do two wires. Each object is taken where its path ends.

        Every magnet is checked, copies a pattern made included. One inside a
        copied group has no id of its own, and is named by the copy that holds
        it: the id the view draws it under.

        A pair marked as overlapping on purpose (`set_overlap_intended`) is
        left out; with `intended`, only those are listed. With `details`,
        every pair comes as ``{"a", "b", "depth", "intended"}``: how deep it
        goes, in metres -- None where it is not known, through a mesh's
        surface, or mid-drag -- and whether it was marked.
        """
        leaves = self._overlap_leaves()
        marked = self._intended_pairs()
        objects = [obj for _, obj in leaves]
        # what overlaps inside one object -- a sealed collection's cells,
        # touching by construction -- is not asked at all
        owners = [owner for owner, _ in leaves]
        # Not mid-drag: a depth is a search, 1.6 ms a pair on every frame of a
        # drag into a neighbour, against 0.3 ms for finding the pairs at all.
        # The scene sent at the release says it.
        if details and self._interaction is None:
            found = collisions.find_overlaps(objects, depths=True, groups=owners)
        else:
            found = [
                (i, j, None)
                for i, j in collisions.find_overlaps(objects, groups=owners)
            ]
        pairs, seen = [], {}
        for i, j, depth in found:
            pair = [leaves[i][0], leaves[j][0]]
            # two parts of one sealed collection are one object's own
            # business: its cells touch, by construction
            if pair[0] == pair[1]:
                continue
            key = tuple(pair)
            if key in seen:
                # a sealed collection's parts each meet the other: the
                # deepest says how deep it goes
                entry = seen[key]
                if entry is not None and depth is not None:
                    entry["depth"] = max(entry["depth"] or 0.0, float(depth))
                continue
            meant = frozenset(pair) in marked
            if details:
                seen[key] = {
                    "a": pair[0],
                    "b": pair[1],
                    "depth": None if depth is None else float(depth),
                    "intended": meant,
                }
                pairs.append(seen[key])
            else:
                seen[key] = None
                if meant == bool(intended):
                    pairs.append(pair)
        return pairs

    def _overlap_leaves(self):
        """Every magnet, wire and sensor, with the id it is drawn under: its
        own, or that of the innermost copied group holding it."""
        named = {id(obj): key for key, obj in self._objs.items()}
        # the innermost group with an id, as `threejs._key_map` finds it
        holder = {}
        for key, obj in sorted(
            self._objs.items(), key=lambda kv: -len(getattr(kv[1], "children_all", ()))
        ):
            for child in getattr(obj, "children_all", ()):
                holder[id(child)] = key
        leaves, seen = [], set()
        for obj in self._objs.values():
            for each in (obj, *getattr(obj, "children_all", ())):
                if isinstance(each, magpy.Collection) or id(each) in seen:
                    continue
                seen.add(id(each))
                leaves.append((named.get(id(each)) or holder[id(each)], each))
        return leaves

    @staticmethod
    def _named_pairs(leaves, index_pairs):
        out = []
        for i, j in index_pairs:
            pair = [leaves[i][0], leaves[j][0]]
            if pair[0] != pair[1] and pair not in out:
                out.append(pair)
        return out

    def _intended_pairs(self):
        return {frozenset(pair) for pair in self.doc.get("intended_overlaps") or []}

    def set_overlap_intended(self, a, b, intended=True):
        """Say that objects `a` and `b` overlap on purpose -- a magnet of
        opposite polarization inside another, to cut a hole, as magpylib's
        superposition example does -- so that their overlap is no longer
        warned about; with `intended=False`, warn about it again. Kept in the
        document, as one step to undo, and carried through the script tab."""
        for key in (a, b):
            if key not in self._objs:
                return {"ok": False, "error": f"no object {key!r} in the scene"}
        if a == b:
            return {"ok": False, "error": "an overlap is between two objects"}
        pair = sorted([a, b])
        pairs = [sorted(p) for p in self.doc.get("intended_overlaps") or []]
        if (pair in pairs) == bool(intended):
            return {"ok": True, "unchanged": True}

        def mutate(doc):
            kept = sorted(
                [p for p in pairs if p != pair] + ([pair] if intended else [])
            )
            if kept:
                doc["intended_overlaps"] = kept
            else:
                doc.pop("intended_overlaps", None)

        verb = "overlap on purpose" if intended else "warn about the overlap of"
        return self._edit_unbuilt(mutate, f"{verb} {a} and {b}")

    @property
    def field_lines(self):
        """Prototype (#45): whether `get_scene` carries field lines through
        the pixels of the sensors that read the field. The document's, so the
        scene's file keeps it -- see `set_field_lines`."""
        return bool(self.doc.get("field_lines"))

    @property
    def field_map(self):
        """Whether `get_scene` carries a map of |field| on the plane of each
        sensor that reads the field, from the grid its lines are drawn from
        -- the document's switch, as the lines' is (`set_field_map`)."""
        return bool(self.doc.get("field_map"))

    @property
    def draws_field(self):
        """Whether the field is computed round the sensors: for their lines,
        their map, or both."""
        return self.field_lines or self.field_map

    def set_field_map(self, on=True):
        """Draw a map of |field| on each sensor's plane, or put it away: one
        step to undo, kept in the document and carried through the script
        tab, as `set_field_lines` keeps the lines'."""
        if self.field_map == bool(on):
            return {"ok": True, "unchanged": True}

        def mutate(doc):
            if on:
                doc["field_map"] = True
            else:
                doc.pop("field_map", None)

        return self._edit_unbuilt(mutate, "field map " + ("on" if on else "off"))

    def _switched(self, items):
        """`items`, each saying what of it to draw: its lines, its map -- and
        with the map, the |field| it shows (`fieldlines.map_levels`), which
        the colour bar spans for it."""
        from magpylib_studio import fieldlines

        lines, drawn = self.field_lines, self.field_map
        out = []
        for item in items:
            item = {**item, "lines": lines, "map": drawn}
            shows = fieldlines.map_levels(item) if drawn else None
            if shows is not None:
                item["map_levels"] = shows
            out.append(item)
        return out

    def set_field_lines(self, on=True):
        """Draw field lines through the pixels of each sensor that reads the
        field, or put them away. Kept in the document as one step to undo, as
        a view's choice the scene's file should remember, and carried through
        the script tab; the scene is not rebuilt."""
        if self.field_lines == bool(on):
            return {"ok": True, "unchanged": True}

        def mutate(doc):
            if on:
                doc["field_lines"] = True
            else:
                doc.pop("field_lines", None)

        return self._edit_unbuilt(mutate, "field lines " + ("on" if on else "off"))

    def get_gap(self, a, b):
        """How objects `a` and `b` stand to each other, each where its path
        ends: ``{"state": "gap", "distance": m}``, ``{"state": "touch"}`` or
        ``{"state": "overlap", "depth": m}`` -- depth None where it is not
        known -- with how a length is `shown` in this scene. A group is
        measured by the magnets in it: its nearest, or its deepest."""
        for key in (a, b):
            if key not in self._objs:
                return {"ok": False, "error": f"no object {key!r} in the scene"}
        leaves = self._overlap_leaves()
        mine = {}
        for key in (a, b):
            # once per group, not once per leaf: a sealed one is thousands
            held = {id(child) for child in getattr(self._objs[key], "children_all", ())}
            mine[key] = [
                obj for owner, obj in leaves if owner == key or id(obj) in held
            ]
        # the nearest pair, found without measuring every one (`nearest`)
        best = collisions.nearest(mine[a], mine[b])
        if best is None:
            return {"ok": False, "error": "nothing there to measure"}
        state, value = best
        out = {"ok": True, "state": state, "shown": self._shown("length")}
        if state == "gap":
            out["distance"] = float(value)
        elif state == "overlap":
            out["depth"] = None if value is None else float(value)
        return out

    def _moved(self, ids, carried=False):
        """What the gesture in progress moves: `ids`, or anything (None).
        `carried`: by the view's handles, which move their nodes themselves
        -- a drag's, not a variable's."""
        if self._interaction is None:
            return
        self._noted = None
        if ids is None or self._moving is None:
            self._moving = None
        else:
            self._moving.update(ids)
            if carried:
                self._carried.update(ids)

    def _changed(self, known=True):
        """Note, against the scene last drawn whole, that the scene changed:
        by what the gesture in progress moves, where that is `known` and
        named -- by anything otherwise. Noted once for what it moves: a group
        drag comes here once per object, and working the names out each time
        was a third of a step for 1,000 magnets."""
        whole = self._whole
        if whole is None or whole["changed"] is None:
            return
        gesture = known and self._interaction is not None
        if gesture and self._noted is whole:
            return
        names = self._moving_names() if gesture else None
        # a gesture that named nothing, as a pose or a parameter set in one
        whole["changed"] = whole["changed"] | names if names else None
        self._noted = whole if gesture else None

    def shows(self, scene):
        """Say that the view starting a gesture shows `scene`: if it is the
        scene this session last drew whole, and nothing has changed since,
        the gesture's steps are drawn against it from the first, each only
        what it moves. Otherwise, and for a view that says nothing, the
        first step is drawn whole."""
        whole = self._whole
        if (
            self._interaction is not None
            and whole is not None
            and scene is whole["scene"]
            and whole["changed"] == set()
        ):
            self._drawn_whole = {k: whole[k] for k in ("ranges", "labels", "colors")}

    def _whole_since(self):
        """The scene last drawn whole, when one asked for whole now can be
        drawn from it, again only where it changed: by a gesture's moves,
        with no object made or removed -- a pattern's count -- and no path
        to replay. None otherwise."""
        whole = self._whole
        if (
            whole is None
            or whole["changed"] is None
            or whole["ids"] != frozenset(self._objs)
            or self.path_steps() > 1
        ):
            return None
        return whole

    def _written_with(self, names):
        """The ids of the objects whose steps are written in the variables
        `names`, or in a variable written in one of them: what setting them
        moves. None where a step written in them is no object's."""
        variables = self.doc.get("variables") or {}
        names = set(names)
        while more := {
            other
            for other, value in variables.items()
            if other not in names and names & set(expressions.referenced_names(value))
        }:
            names |= more
        moved = set()
        for event in self.doc.get("events") or []:
            if names & set(expressions.referenced_names(event)):
                if event.get("target") is None:
                    return None
                moved.add(event["target"])
        return moved

    def _forget_gesture(self):
        self._recharged = set()
        self._slow_solves = 0
        self._noted = None
        self._moving = set()
        self._carried = set()
        self._field_cache = {}
        self._drawn_whole = None
        self._pixels_at_start = {}

    def _field_lines(self, readings=None):
        """Prototype (#45): a ``fieldlines`` item per sensor that reads the
        field -- the field on a grid round it, for the view to draw lines of
        through its pixels; see `fieldlines`.

        In a gesture the grid is coarser and kept for its length, and the
        field is the field of what stays, computed at the first frame, plus
        the field of what moves, computed every frame: the same field to float
        precision, at the cost of the moving sources alone -- a twentieth of
        it for one magnet of the Halbach demo's 24, and nothing for a sensor
        dragged past magnets that stand still. A sensor dragged keeps its
        grid too, fixed in the world: its lines are traced from where its
        pixels are now, until they leave the grid or its plane
        (`fieldlines.holds`). A variable moves the objects its steps write --
        none, for a sensor's density, whose lines are drawn from the field at
        rest. One written where no object's step is moves anything: then the
        whole field is computed every frame, on the coarser grid.

        At rest the field is kept, and a sensor's lines are drawn from it
        again while the sources are as they were and its pixels on its grid:
        a sensor dragged past a magnet meshed into thousands of cells is let
        go without the field computed again, and a drag that moves sensors
        alone starts from it, at its finer grid, rather than a coarser one
        computed for the gesture.

        `readings` are the sensors' pixel fields, where the scene has them.
        """
        from magpylib_studio import fieldlines

        gesture = self._interaction is not None
        if not gesture:
            self._forget_gesture()
        sources = fieldlines.sources_of(self.scene)
        names = self._moving_names() if gesture else None
        key_of = self._names_of_objects()
        sensors = fieldlines.sensors_of(self.scene)
        if not sensors:
            return []
        if readings is None:
            readings = fieldlines.readings(self.scene)
        digest = []  # `_sources_written`, once, where asked for

        def written():
            if not digest:
                digest.append(self._sources_written())
            return digest[0]

        regions = self.doc.get("field_regions") or {}
        items = []
        for sensor in sensors:
            key = key_of.get(id(sensor))
            if key is None:
                continue
            if not self.field_lines:
                # the map alone: its plane is all there is to compute
                plane = self._map_plane(sensor, key, sources, names, written)
                if plane is not None:
                    box = regions.get(key) and fieldlines.region_in_world(
                        sensor, regions[key]
                    )
                    items.append(
                        fieldlines.item(
                            sensor,
                            key,
                            plane["grid"],
                            plane["values"],
                            plane["within"],
                            fieldlines.seeds_of(sensor),
                            readings.get(sensor),
                            plane["encoded"],
                            region=box,
                        )
                    )
                    continue
            kind = fieldlines.kind_of(sensor)
            seeds = fieldlines.seeds_of(sensor)
            if regions.get(key) is not None:
                items.append(
                    self._region_lines(
                        sensor, key, regions[key], sources, names, readings, written
                    )
                )
                continue
            cache = self._field_cache.get(key)
            if cache is not None and "mark" in cache:
                cache = self._field_cache[key] = None  # a set region's, gone
                del self._field_cache[key]
            # kept from rest: drawn from at rest, and the start of a gesture
            # that moves no source -- for no other frame is it asked after,
            # nor is the log read for it
            kept = not gesture or (
                cache is None
                and names is not None
                and not self._sources_named(sources, names, key_of)
            )
            rest = self._rest_lines.get(key) if kept else None
            if rest is not None and not (
                rest["kind"] == kind
                and rest["sources"] == written()
                and "mark" not in rest  # a set region's grid, not the rule's
            ):
                rest = None
            margin = fieldlines.HELD_MARGIN if gesture else fieldlines.REST_MARGIN
            fits = rest is not None and fieldlines.holds(rest["grid"], seeds, margin)
            # The same field, and the sensor let go short of its room: the
            # grid moved with it, the field computed where it was not
            slid = None
            if rest is not None and not fits and not gesture:
                slid = fieldlines.slide(rest["grid"], rest["seeds"], seeds)
            if not fits:
                rest = None
            if rest is not None and not gesture:
                items.append(
                    fieldlines.item(
                        sensor,
                        key,
                        rest["grid"],
                        rest["values"],
                        rest["within"],
                        seeds,
                        readings.get(sensor),
                        rest["encoded"],
                    )
                )
                continue
            if gesture and rest is not None:
                # a gesture moving no source: the field at rest is its field
                cache = self._field_cache[key] = {
                    "grid": rest["grid"],
                    "names": names,
                    "field": rest["values"],
                    "inside": rest["within"],
                    "encoded": rest["encoded"],
                    "anchor": rest["seeds"],
                }
            follows = names is None or key in names
            if not gesture:
                budget = fieldlines.REST_POINTS
            else:
                budget = fieldlines.DRAG_POINTS if names else fieldlines.DRAG_POINTS_ALL
            # A gesture that names what it moves keeps each sensor's grid --
            # one it drags while its pixels are on it -- and the field of what
            # stays on it, adding only the moving sources' every frame.
            stays = names is not None
            if slid is not None:
                grid, was = slid
                values, within = self._slid_field(
                    self._rest_lines[key], grid, was, sources, kind
                )
            else:
                # Lines are traced from the pixels wherever the grid is: it
                # stays, and costs nothing. A map drawn from it is the grid,
                # so a sensor dragged takes it along by whole steps, the field
                # computed only where it is new (`_slid_on`).
                along = (
                    self._slid_on(key, seeds)
                    if stays
                    and cache is not None
                    and follows
                    and self.field_map
                    and fieldlines.is_flat(cache["grid"])
                    else None
                )
                was = None
                if along is not None and fieldlines.holds(along[0], seeds):
                    grid, was, anchor = along
                elif (
                    stays
                    and cache is not None
                    and (not follows or fieldlines.holds(cache["grid"], seeds))
                ):
                    grid, anchor = cache["grid"], cache.get("anchor")
                else:
                    grid, anchor = fieldlines.grid_around(sources, seeds, budget), seeds
                    if fieldlines.is_flat(grid) and not self._keeps_to_plane(
                        sources, seeds, kind
                    ):
                        grid = fieldlines.grid_around(
                            sources, seeds, budget, flat=False
                        )
                values, within = self._field_on(
                    key, grid, sources, names, stays, kind, was, anchor
                )
            if fieldlines.is_flat(grid) and not fieldlines.keeps_to(
                grid, values, within
            ):
                # a drag took the field off the sensor's plane: its lines, in 3D
                grid = fieldlines.grid_around(sources, seeds, budget, flat=False)
                values, within = self._field_on(
                    key, grid, sources, names, stays, kind, anchor=seeds
                )
            # the field as sent, once while it stands still
            held = self._field_cache.get(key) if stays else None
            if held is not None and values is held["field"]:
                encoded = held.setdefault(
                    "encoded", fieldlines.encoded_field(grid, values, within)
                )
            elif not gesture:
                encoded = fieldlines.encoded_field(grid, values, within)
                # only sensors still in the scene: a removed one's lines go
                self._rest_lines = {
                    k: v for k, v in self._rest_lines.items() if k in self._objs
                }
                self._rest_lines[key] = {
                    "sources": written(),
                    "kind": kind,
                    "seeds": seeds,
                    "grid": grid,
                    "values": values,
                    "within": within,
                    "encoded": encoded,
                }
            else:
                encoded = None
            items.append(
                fieldlines.item(
                    sensor,
                    key,
                    grid,
                    values,
                    within,
                    seeds,
                    readings.get(sensor),
                    encoded,
                )
            )
        if self.field_map:
            by_key = {key_of.get(id(s)): s for s in sensors}
            for each in items:
                if each["shape"][2] > 1:  # a box: the map wants its plane
                    key = each["object_id"]
                    plane = self._map_plane(by_key[key], key, sources, names, written)
                    if plane is not None:
                        each["map_field"] = plane["encoded"]
        return items

    def _region_lines(self, sensor, key, region, sources, names, readings, written):
        """`_field_lines`' item for a sensor with a region set on it
        (`set_field_region`): the grid laid over the region, where the sensor
        is now, rather than round its pixels by the rule.

        The region turns and moves with the sensor; its field is kept as the
        rule's is. At rest, while the sources are as they were: drawn again
        from where the region stood (`mark`), or let go a little way off, the
        grid slid with it by whole steps and the field computed only where
        it is new (`fieldlines.slide`) -- the grid at rest has a step's room
        round the region for it (`fieldlines.rimmed`). In a gesture, on a
        grid `fieldlines.HELD_ROOM` times the region, fixed in the world while
        it covers the region (`fieldlines.serves`): the field of what stays
        computed once, what moves added every frame. The lines stop at the
        region's box wherever the grid runs."""
        from magpylib_studio import fieldlines

        gesture = self._interaction is not None
        kind = fieldlines.kind_of(sensor)
        seeds = fieldlines.seeds_of(sensor)
        box = fieldlines.region_in_world(sensor, region)
        # the region's form, wherever it stands -- whether the pixels lie in
        # its plane picks its grid's kind -- and where it stands
        form = json.dumps(
            [
                kind,
                bool(fieldlines.in_plane_of(box, seeds)),
                *(np.round(box[k], 12).tolist() for k in ("axes", "size")),
            ]
        )
        mark = json.dumps([form, np.round(box["centre"], 12).tolist()])
        rest = self._rest_lines.get(key)
        if rest is not None and not (
            rest.get("form") == form and rest["sources"] == written()
        ):
            rest = None
        key_of = self._names_of_objects()
        moving = gesture and (
            names is None or bool(self._sources_named(sources, names, key_of))
        )

        def item(grid, values, within, encoded):
            return fieldlines.item(
                sensor,
                key,
                grid,
                values,
                within,
                seeds,
                readings.get(sensor),
                encoded,
                region=box,
            )

        if rest is not None and not moving and rest["mark"] == mark:
            # the field at rest is this frame's: the sources stand as they did
            return item(rest["grid"], rest["values"], rest["within"], rest["encoded"])
        if not gesture:
            budget = fieldlines.REST_POINTS
        else:
            budget = fieldlines.DRAG_POINTS if names else fieldlines.DRAG_POINTS_ALL
        stays = gesture and names is not None
        room = fieldlines.padded(box, fieldlines.HELD_ROOM) if stays else box
        slid = None
        if rest is not None and not gesture:
            centre = np.asarray([box["centre"]])
            slid = fieldlines.slide(rest["grid"], rest["centre"], centre)
            if slid is not None and not fieldlines.serves(slid[0], box):
                slid = None
        if slid is not None:
            grid, was = slid
            values, within = self._slid_field(rest, grid, was, sources, kind)
        else:
            cache = self._field_cache.get(key) if stays else None
            if cache is not None and "mark" not in cache:
                cache = None  # the rule's, from before the region was set
            if (
                cache is None
                and stays
                and not moving
                and rest is not None
                and fieldlines.serves(rest["grid"], box)
            ):
                # a gesture moving no source starts from the field at rest
                cache = self._field_cache[key] = {
                    "grid": rest["grid"],
                    "names": names,
                    "field": rest["values"],
                    "inside": rest["within"],
                    "encoded": rest["encoded"],
                    "mark": mark,
                }
            if cache is not None and fieldlines.serves(cache["grid"], box):
                grid = cache["grid"]
            else:
                grid = self._region_grid(
                    room, seeds, sources, kind, budget, rim=not gesture
                )
            values, within = self._field_on(key, grid, sources, names, stays, kind)
        if fieldlines.is_flat(grid) and not fieldlines.keeps_to(grid, values, within):
            lay = fieldlines.grid_in if gesture else fieldlines.rimmed
            grid = lay(room, budget, flat=False)
            values, within = self._field_on(key, grid, sources, names, stays, kind)
        held = self._field_cache.get(key) if stays else None
        if held is not None:
            held["mark"] = mark
        if held is not None and values is held["field"]:
            encoded = held.setdefault(
                "encoded", fieldlines.encoded_field(grid, values, within)
            )
        elif not gesture:
            encoded = fieldlines.encoded_field(grid, values, within)
            self._rest_lines = {
                k: v for k, v in self._rest_lines.items() if k in self._objs
            }
            self._rest_lines[key] = {
                "sources": written(),
                "kind": kind,
                "seeds": seeds,
                "grid": grid,
                "values": values,
                "within": within,
                "encoded": encoded,
                "form": form,
                "mark": mark,
                "centre": np.asarray([box["centre"]]),
            }
        else:
            encoded = None
        return item(grid, values, within, encoded)

    def _map_plane(self, sensor, key, sources, names, written):
        """The field on the plane a sensor's map is drawn on where its lines
        do not lie in one, or are not drawn (`_field_lines`): a set region's
        own plane, or the flat grid the rule would lay round pixels that lie
        in a plane. ``{"grid", "values", "within", "encoded"}``, the field
        encoded as an item's is (`fieldlines.encoded_field`); None for pixels
        in no plane.

        Kept as the lines' field is: at rest while the sources are as they
        were, drawn again from where it stood, or slid with a sensor let go
        a little way off (`fieldlines.slide`); in a gesture, on a grid fixed
        in the world while it serves -- the field of what stays computed
        once, what moves added every frame (`_field_on`)."""
        from magpylib_studio import fieldlines

        gesture = self._interaction is not None
        kind = fieldlines.kind_of(sensor)
        seeds = fieldlines.seeds_of(sensor)
        region = self.field_regions.get(key)
        box = None if region is None else fieldlines.region_in_world(sensor, region)
        if box is None and not fieldlines.frame_of(seeds)[1]:
            return None
        # what the plane moves with: the region's centre, on it, else the pixels
        anchor = seeds if box is None else np.asarray([box["centre"]])
        # at rest, a region's grid is its own: laid for its size and turn
        form = None if box is None else np.round([*box["axes"], box["size"]], 12)

        def serves(grid):
            if not fieldlines.is_flat(grid):
                return False
            if box is not None:
                return fieldlines.serves(grid, box)
            margin = fieldlines.HELD_MARGIN if gesture else fieldlines.REST_MARGIN
            return fieldlines.holds(grid, seeds, margin)

        def lay(points, room=1.0):
            if box is None:
                return fieldlines.grid_around(sources, seeds, points)
            if gesture:
                return fieldlines.grid_in(
                    fieldlines.padded(box, room), points, flat=True
                )
            return fieldlines.rimmed(box, points, flat=True)

        def plane(grid, values, within, encoded=None):
            if encoded is None:
                encoded = fieldlines.encoded_field(grid, values, within)
            return {
                "grid": grid,
                "values": values,
                "within": within,
                "encoded": encoded,
            }

        held_key = f"{key}/map"
        rest = self._map_planes.get(key)
        if rest is not None and not (
            rest["kind"] == kind
            and rest["sources"] == written()
            and (gesture or np.array_equal(rest["form"], form))
        ):
            rest = None
        key_of = self._names_of_objects()
        moving = gesture and (
            names is None or bool(self._sources_named(sources, names, key_of))
        )
        if not gesture:
            if rest is not None and serves(rest["grid"]):
                return rest
            slid = None
            if rest is not None and len(rest["anchor"]) == len(anchor):
                slid = fieldlines.slide(rest["grid"], rest["anchor"], anchor)
                if slid is not None and not serves(slid[0]):
                    slid = None
            if slid is not None:
                grid, was = slid
                values, within = self._slid_field(rest, grid, was, sources, kind)
            else:
                grid = lay(fieldlines.REST_POINTS)
                at = fieldlines.points_of(grid)
                values = fieldlines.field(sources, at, kind)
                within = fieldlines.inside(sources, at)
            out = plane(grid, values, within)
            self._map_planes = {
                k: v for k, v in self._map_planes.items() if k in self._objs
            }
            self._map_planes[key] = {
                **out,
                "kind": kind,
                "form": form,
                "anchor": anchor,
                "sources": written(),
            }
            return out
        if names is None:
            # anything moves: the whole field, every frame
            grid = lay(fieldlines.DRAG_POINTS_ALL)
            at = fieldlines.points_of(grid)
            return plane(
                grid,
                fieldlines.field(sources, at, kind),
                fieldlines.inside(sources, at),
            )
        cache = self._field_cache.get(held_key)
        if cache is None and not moving and rest is not None and serves(rest["grid"]):
            # a gesture moving no source starts from the field at rest
            cache = self._field_cache[held_key] = {
                "grid": rest["grid"],
                "names": names,
                "field": rest["values"],
                "inside": rest["within"],
                "encoded": rest["encoded"],
                "anchor": rest["anchor"],
            }
        # The rule's plane is the map: it goes with the pixels by whole steps
        # (`_slid_on`). A region's is clipped to the region, which goes with
        # its sensor in the view: its grid stays while it covers it.
        along = self._slid_on(held_key, anchor) if box is None else None
        was = None
        if along is not None and serves(along[0]):
            grid, was, anchor = along
        elif cache is not None and serves(cache["grid"]):
            grid = cache["grid"]
        else:
            grid = lay(fieldlines.DRAG_POINTS, fieldlines.HELD_ROOM)
        values, within = self._field_on(
            held_key, grid, sources, names, True, kind, was, anchor
        )
        held = self._field_cache[held_key]
        if values is held["field"]:
            encoded = held.setdefault(
                "encoded", fieldlines.encoded_field(grid, values, within)
            )
            return plane(grid, values, within, encoded)
        return plane(grid, values, within)

    @staticmethod
    def _region_grid(box, seeds, sources, kind, points, rim=False):
        """The grid over a set region `box`: in its plane where the pixels
        lie in it and the field keeps to it, from a coarse look first, as
        `_keeps_to_plane` decides for the rule's; else through the box. With
        a step's room round it, if `rim` (`fieldlines.rimmed`)."""
        from magpylib_studio import fieldlines

        lay = fieldlines.rimmed if rim else fieldlines.grid_in
        if fieldlines.in_plane_of(box, seeds):
            probe = fieldlines.grid_in(box, fieldlines.PROBE_POINTS, flat=True)
            at = fieldlines.points_of(probe)
            if fieldlines.keeps_to(
                probe,
                fieldlines.field(sources, at, kind),
                fieldlines.inside(sources, at),
            ):
                return lay(box, points, flat=True)
        return lay(box, points, flat=False)

    @property
    def field_regions(self):
        """The regions set on sensors (`set_field_region`), by id: each
        ``{"centre", "axes", "size"}`` in the sensor's own frame."""
        return dict(self.doc.get("field_regions") or {})

    def get_field_region(self, object_id):
        """Whether `object_id` has a region set on it (`set_field_region`),
        for the object panel's ↺."""
        return {"set": object_id in self.field_regions}

    def set_field_region(self, object_id, region=None):
        """Set the region `object_id`'s field lines run in -- a box in the
        world, ``{"centre", "axes", "size"}``, axes as rows, kept in the
        sensor's own frame so it turns and moves with the sensor -- or, with
        None, give it back to the rule that lays one round its pixels. One
        step to undo; the scene is not rebuilt. A view's grips send it as
        an edit (`apply_edits`)."""
        return self._set_field_regions(
            [{"objectId": object_id, "field_region": region}]
        )

    def _set_field_regions(self, edits):
        """`set_field_region` for each of `edits`, a view's
        ``{"objectId", "field_region"}``, as one step."""
        from magpylib_studio import fieldlines

        regions = self.field_regions
        for edit in edits:
            object_id = edit["objectId"]
            obj = self._objs.get(object_id)
            if not isinstance(obj, magpy.Sensor):
                return {"ok": False, "error": f"{object_id!r} is not a sensor"}
            box = edit.get("field_region")
            if box is None:
                regions.pop(object_id, None)
                continue
            try:
                regions[object_id] = fieldlines.region_of(obj, box)
            except (KeyError, TypeError, ValueError) as e:
                return {"ok": False, "error": f"not a region: {e}"}
        if regions == self.field_regions:
            return {"ok": True, "unchanged": True}
        ids = sorted({edit["objectId"] for edit in edits})
        self._moved(ids)
        snapshot = json.loads(json.dumps(self.doc))
        if regions:
            self.doc["field_regions"] = regions
        else:
            self.doc.pop("field_regions", None)
        _canonical(self.doc)
        self._record_state(f"field region of {', '.join(ids)}", snapshot)
        self._changed()
        return {"ok": True}

    def page_field(self):
        """`page_field_why`'s field alone."""
        return self.page_field_why()[0]

    def page_field_why(self, computes=None):
        """What a saved page needs to draw the field lines again for a
        sensor dragged in it (#176), the scene as it stands, and why it has
        nothing: see `fieldlines.page_field_why`, with the kernels
        `computes` names, all of them for None.
        ``(None, None)`` where the
        view draws no lines, which leaves nothing to say."""
        from magpylib_studio import fieldlines

        if not self.draws_field:
            return None, None
        key_of = self._names_of_objects()
        sensors = {
            key_of[id(s)]: s
            for s in fieldlines.sensors_of(self.scene)
            if id(s) in key_of
        }
        if not sensors:
            return None, None
        sources = fieldlines.sources_of(self.scene)
        # the ids each source is drawn under, its own first, then out: a
        # sealed body's parts share the body's
        keys = {
            id(source): list(
                dict.fromkeys(
                    key_of[id(at)] for at in _and_parents(source) if id(at) in key_of
                )
            )
            for source in sources
        }
        solved = _solved_part(sources)
        field, why = fieldlines.page_field_why(
            sources,
            sensors,
            fieldlines.PAGE_KERNELS if computes is None else computes,
            regions=self.field_regions,
            keys=keys,
            movable=[] if solved else self._page_movable(sources, key_of),
        )
        if field is None:
            return field, why
        if solved:
            # said after the export (`_export_more`), the sensors still moving
            field["fixed"] = "a part of it is solved, which a move would change"
        elif field["movable"] and any(
            threejs._reads_the_field(obj) and key not in field["sensors"]
            for key, obj in self._objs.items()
        ):
            # a sensor whose pixels show the field the page does not draw
            # again would read as saved beside a magnet moved
            field["movable"] = []
            field["fixed"] = "a sensor's pixels read the field where the page cannot"
        return field, why

    def _page_movable(self, sources, key_of):
        """The ids a saved page may move with no python behind it (#178),
        in a scene with no solved part (`_solved_part`): magnets, coils and
        groups of them, each with no path and none inside it on one, and no
        sensor inside it -- nor part of a pattern alone, a source, a copy or
        anything inside one: a group holding a pattern's source and all its
        copies moves it. `key_of` is `_names_of_objects`."""
        drawn = {id(s) for s in sources}
        source_of = {c: s for s, made in self._derived.items() for c in made}

        def whole(inside):
            # a pattern moves as one piece where all of it moves: its source
            # and every copy, as the view carries a group (`_collections`)
            held = {key_of.get(id(o)) for o in inside}
            return all(
                set(self._derived.get(k, ())) <= held
                and (k not in source_of or source_of[k] in held)
                for k in held
            )

        movable = []
        for key, obj in self._objs.items():
            if isinstance(obj, magpy.Sensor) or any(
                key_of.get(id(at)) in source_of or key_of.get(id(at)) in self._derived
                for at in _and_parents(obj)
            ):
                # a pattern's part moved alone: only a rebuild places the rest
                continue
            inside = list(getattr(obj, "children_all", ()))
            leaves = [o for o in (obj, *inside) if not isinstance(o, magpy.Collection)]
            if (
                leaves
                and all(id(o) in drawn for o in leaves)
                and all(o._get_path_len() == 1 for o in (obj, *inside))
                and whole(inside)
            ):
                movable.append(key)
        return movable

    def _run_readings(self):
        """What the sensors whose pixels are drawn read along a run whose
        sheets are solved at each step (`_frame_sheets`), as
        `fieldlines.readings` gives it -- for the run's capture to draw them
        from, the arrows agreeing with the sheets and the lines of their
        frame. None where no sensor's pixels are drawn, or the frames keep the
        scene's sheets: the capture reads them itself."""
        from magpylib_studio import fieldlines

        steps = self.path_steps()
        sensors = [
            s for s in fieldlines.sensors_of(self.scene) if s.style.pixel.size != 0
        ]
        if not sensors or steps <= 1 or steps > threejs.MAX_DRAGGABLE_PATH:
            return None
        stepped = [self._frame_sheets(step) for step in range(steps - 1)]
        if not all(stepped):
            return None
        readings = fieldlines.readings(self.scene)
        sources = fieldlines.sources_of(self.scene)
        for step, sheets in enumerate(stepped):
            swapped = {id(self._objs[key]) for key in sheets}
            at = [fieldlines.at_step(s, step) for s in sources if id(s) not in swapped]
            for sensor in sensors:
                if sensor not in readings:
                    continue
                here = fieldlines.at_step(sensor, step)
                read = fieldlines.readings([*at, *sheets.values(), here])
                field = np.array(readings[sensor], dtype=float)
                field[step] = read[here][0]
                readings[sensor] = field
        return {s: readings[s] for s in sensors if s in readings}

    def _frame_lines(self, frame, stepped=None):
        """The field lines at `frame`, a step of the scene's paths: each
        sensor's, from the scene at that step, with none of a gesture's
        caches. Kept for the frame for as long as the run captured with them
        is the scene's (`_animated`), which a change to the scene lets go
        (#129).

        A sensor that stands still keeps one grid for the run, round its
        sources at every step, and the field of what stands still on it,
        computed once: each frame adds the field of what moves, at its step,
        as a gesture's frames do (`_field_on`). A core meshed into thousands
        of cells beside a magnet on a path is computed once a run, not once a
        frame. A sensor on a path is drawn on a grid round it at that step.
        `stepped` are the sheets solved at that step (`_frame_sheets`), in
        place of the scene's: what moves, as far as the field goes."""
        from magpylib_studio import fieldlines

        kept = getattr(self, "_lines_of_frames", None)
        # the switches and the regions are the document's, set without a
        # rebuild: the map alone is drawn from a plane of its own
        drawn = (self.field_lines, self.field_map, self.field_regions)
        if kept is None or kept[0] is not self._animated or kept[3] != drawn:
            kept = self._lines_of_frames = (self._animated, {}, {}, drawn)
        if frame in kept[1]:
            return kept[1][frame]
        run = kept[2]
        # The colours span the whole run, as the lines at rest and the pixels'
        # arrows do, read once a run; and the last step is the scene's lines.
        if "readings" not in run:
            run["readings"] = fieldlines.readings(self.scene)
        readings = run["readings"]
        if frame >= self.path_steps() - 1:
            kept[1][frame] = self._field_lines(readings)
            return kept[1][frame]
        step = max(0, frame)
        sources = fieldlines.sources_of(self.scene)
        swapped = {id(self._objs[key]) for key in stepped or ()}
        still = [s for s in sources if s._get_path_len() == 1 and id(s) not in swapped]
        moved = [
            fieldlines.at_step(s, step)
            for s in sources
            if s._get_path_len() > 1 and id(s) not in swapped
        ]
        moved += list((stepped or {}).values())
        key_of = self._names_of_objects()
        regions = self.field_regions
        items = []
        for sensor in fieldlines.sensors_of(self.scene):
            key = key_of.get(id(sensor))
            if key is None:
                continue
            kind = fieldlines.kind_of(sensor)
            at = fieldlines.at_step(sensor, step)
            # a region set on it, where the sensor stands at this step
            box = (
                fieldlines.region_in_world(at, regions[key]) if key in regions else None
            )
            if sensor._get_path_len() > 1:  # its grid moves with it
                held, fixed, varying = {}, [], [*still, *moved]
                around, every = varying, False
            else:
                # the field of what stands still: the scene's sheets in it or not
                held = run.setdefault((key, kind, bool(stepped)), {})
                fixed, varying = still, moved
                around, every = sources, True
            seeds = fieldlines.seeds_of(at)
            grid, values, within, plane = _frame_field(
                held,
                around,
                every,
                fixed,
                varying,
                seeds,
                kind,
                box=box,
                lines=self.field_lines,
                mapped=self.field_map,
            )
            each = fieldlines.item(
                sensor,
                key,
                grid,
                values,
                within,
                seeds,
                readings.get(sensor),
                region=box,
            )
            if plane is not None:
                each["map_field"] = fieldlines.encoded_field(*plane)
            items.append(each)
        kept[1][frame] = items
        return items

    @staticmethod
    def _slid_field(rest, grid, was, sources, kind):
        """The field and the inside on `grid`, slid from `rest`'s
        (`fieldlines.slide`): kept where it was computed, computed where it
        was not."""
        from magpylib_studio import fieldlines

        points = fieldlines.points_of(grid)
        values = np.empty((len(points), 3))
        within = np.empty(len(points), dtype=bool)
        had = was >= 0
        values[had] = rest["values"][was[had]]
        within[had] = rest["within"][was[had]]
        if not had.all():
            new = points[~had]
            values[~had] = fieldlines.field(sources, new, kind)
            within[~had] = fieldlines.inside(sources, new)
        return values, within

    def _sources_written(self):
        """What the field of the sources follows from: the log less the
        sensors' own steps, the variables those steps are written in -- and
        those are, to the end -- how far the log is folded, and what the mesh
        files it reads held, from the folder they are read in -- as a digest,
        since a body meshed into thousands of cells writes megabytes. The
        same digest is the same field (`_field_lines`): a variable only a
        sensor follows, its pixels' density, changes none of it."""
        sensors = {k for k, o in self._objs.items() if isinstance(o, magpy.Sensor)}
        events = [
            e for e in self.doc.get("events") or [] if e.get("target") not in sensors
        ]
        variables = self.doc.get("variables") or {}
        named = set(expressions.referenced_names(events))
        while more := (
            set(
                expressions.referenced_names(
                    [variables[name] for name in named if name in variables]
                )
            )
            - named
        ):
            named |= more
        text = json.dumps(
            [
                events,
                {name: variables[name] for name in sorted(named) if name in variables},
                self._rollback,
                self._base_dir,
                sorted(self._mesh_read.items()),
            ],
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(text.encode()).hexdigest()

    @staticmethod
    def _keeps_to_plane(sources, seeds, kind):
        """Whether the field keeps to the plane of `seeds`, from a coarse look
        at it -- before the grid it would be drawn from is computed."""
        from magpylib_studio import fieldlines

        probe = fieldlines.grid_around(sources, seeds, fieldlines.PROBE_POINTS)
        points = fieldlines.points_of(probe)
        return fieldlines.keeps_to(
            probe,
            fieldlines.field(sources, points, kind),
            fieldlines.inside(sources, points),
        )

    def _field_on(self, key, grid, sources, names, stays, kind, was=None, anchor=None):
        """The field -- B or H, as `kind` -- on `grid`, and which of its points are inside a magnet. Where
        the grid `stays` for the gesture, the field of what does not move is
        kept, under `key`, and only the moving sources' added. `was`: where
        `grid` is the kept one slid (`_slid_on`), the kept point each of its
        points was, -1 for a new one -- the field of what stays computed only
        there; `anchor`, what the grid moves with, kept for the next slide."""
        from magpylib_studio import fieldlines

        points = fieldlines.points_of(grid)
        if not stays:
            return (
                fieldlines.field(sources, points, kind),
                fieldlines.inside(sources, points),
            )
        key_of = self._names_of_objects()
        moving = self._sources_named(sources, names, key_of)
        # solved again on the mesh they had, and not dragged: their field
        # changes, and which points they enclose does not
        kept = self._recharged - self._carried
        recharged = [s for s in moving if key_of.get(id(s)) in kept]
        cache = self._field_cache.get(key)
        if cache is None or cache["names"] != names or cache["grid"] is not grid:
            ids = {id(s) for s in moving}
            still = [s for s in sources if id(s) not in ids]
            shaped = [*still, *recharged]
            if was is None or cache is None or cache["names"] != names:
                field = fieldlines.field(still, points, kind)
                inside = fieldlines.inside(shaped, points)
            else:
                had = was >= 0
                field = np.empty((len(points), 3))
                inside = np.empty(len(points), dtype=bool)
                field[had] = cache["field"][was[had]]
                inside[had] = cache["inside"][was[had]]
                if not had.all():
                    field[~had] = fieldlines.field(still, points[~had], kind)
                    inside[~had] = fieldlines.inside(shaped, points[~had])
            cache = {
                "grid": grid,
                "names": names,
                "field": field,
                "inside": inside,
                "anchor": anchor,
            }
            self._field_cache[key] = cache
        if not moving:
            return cache["field"], cache["inside"]  # the same, frame after frame
        values = cache["field"] + fieldlines.field(moving, points, kind)
        ids = {id(s) for s in recharged}
        shaped = [s for s in moving if id(s) not in ids]
        return values, cache["inside"] | fieldlines.inside(shaped, points)

    def _slid_on(self, key, now):
        """The grid kept under `key` slid by whole steps with what it moves
        with, now at `now` (`fieldlines.slide`): ``(grid, was, anchor)`` for
        `_field_on` -- the kept grid itself, `was` None, where it has not
        moved a step -- or None where nothing is kept to slide, or `now` has
        left a flat grid's plane."""
        from magpylib_studio import fieldlines

        cache = self._field_cache.get(key)
        if cache is None or cache.get("anchor") is None:
            return None
        if len(cache["anchor"]) != len(now):
            return None
        slid = fieldlines.slide(cache["grid"], cache["anchor"], now)
        if slid is None:
            return None
        grid, was = slid
        moved = np.asarray(grid["origin"]) - np.asarray(cache["grid"]["origin"])
        if not moved.any():
            return cache["grid"], None, cache["anchor"]
        return grid, was, cache["anchor"] + moved

    def _moving_names(self):
        """The ids the gesture in progress moves -- the objects it named, the
        copies made from them, what a collection among them holds -- or None
        where that is anything."""
        if self._moving is None:
            return None
        return self._expanded(self._moving)

    def _expanded(self, ids):
        """`ids`, the copies made from them, and what a collection among
        them holds."""
        name_of = self._names_of_objects()
        names = set()
        for name in ids:
            names.add(name)
            names.update(self._derived.get(name, ()))
            for child in getattr(self._objs.get(name), "children_all", ()):
                names.add(name_of.get(id(child)))
        return frozenset(names - {None})

    def _names_of_objects(self):
        """``id(obj)`` -> its id, for every object the session names -- and
        for a sealed collection's parts, the collection's: what a part does,
        its collection does, and it moves and stays with it."""
        names = {}
        for key, obj in self._objs.items():
            names[id(obj)] = key
            if threejs.is_sealed(obj):
                for part in obj.children_all:
                    names.setdefault(id(part), key)
        return names

    @staticmethod
    def _sources_named(sources, names, key_of):
        """The `sources` among `names`, and those the session has no name
        for, which cannot be known to stay."""
        return [s for s in sources if key_of.get(id(s)) in names or id(s) not in key_of]

    def _written_fields(self):
        """The expression each element of a drag-editable field was written
        as, where it was, per object: ``{"m": {"position": ["gap", None,
        None]}}``. What a view's readout shows in place of the number, so
        that touching a neighbouring box does not write the number over the
        expression. A pose on a path is left out: one expression per element
        has no meaning across its steps."""
        out = {}

        def texts(written):
            values = np.atleast_1d(np.asarray(written, dtype=object))
            if values.ndim != 1:
                return None
            texts = [
                expressions.source_of(v) if expressions.is_expression(v) else None
                for v in values
            ]
            return texts if any(t is not None for t in texts) else None

        last = self._last_events()
        for spec, _ in self._iter_specs():
            object_id = spec["id"]
            fields = {}
            for op, key in (("position", "value"), ("orientation", "rotvec")):
                written = self._last_written(object_id, op, key, last, spec)
                found = None if written is None else texts(written)
                if found is not None:
                    fields[op] = found
            params = spec.get("params") or {}
            for attr in ("dimension", "diameter", "polarization"):
                if attr in params and expressions.contains_expression(params[attr]):
                    found = texts(params[attr])
                    if found is not None:
                        fields[attr] = found
            if fields:
                out[object_id] = fields
        return out

    def _parametric_fields(self):
        """Which drag-editable fields a variable is deciding, per object.

        A drag writes an absolute value, and that supersedes whatever
        expression was deciding it — whether the expression is replaced (a
        dimension, which is edited in place) or merely overruled (a position,
        whose absolute op is recorded after it and wins on replay). Either way
        the object stops following the variable. Naming the variables lets a
        view say what is about to be lost before the drag rather than after.
        """
        out = {}
        events_of = self._events_of()
        for spec, _ in self._iter_specs():
            params = spec.get("params") or {}
            mine = events_of.get(spec["id"], [])
            fields = {}
            for field, (keys, ops) in _DRAG_WRITES.items():
                sources = [params.get(key) for key in keys] + [
                    e for e in mine if e.get("op") in ops
                ]
                # Everything up to the last outright write in numbers is
                # answered by it: the variable still appears in the document,
                # and no longer decides anything the object does. Saying it
                # did would be a warning that never goes away -- the drag it
                # warns about having already happened.
                spent = [
                    index
                    for index, source in enumerate(sources)
                    if isinstance(source, dict)
                    and source.get("op") in _ABSOLUTE_OPS
                    and not expressions.contains_expression(source)
                ]
                names = expressions.referenced_names(
                    sources[spent[-1] + 1 :] if spent else sources
                )
                if names:
                    fields[field] = sorted(names)
            if fields:
                out[spec["id"]] = fields
        return out

    # --- field evaluation --------------------------------------------------
    def _leaf_sources(self):
        """All field sources (excludes Sensors; Collections are just groups —
        using leaves avoids counting an object twice).

        Read off the scene graph rather than the id table: patterning a
        Collection copies its children too, and those copies are real magnets
        that nothing registered an id for. Asking magpylib what the scene
        contains is the only answer that stays true as the log grows ways to
        generate objects.

        Sources that cannot compute a field are not among them — see
        `_computes_no_field` — and `_inert_sources` is how a caller names what
        it therefore left out.
        """
        return [o for o in self.scene.sources_all if not _computes_no_field(o)]

    def _inert_sources(self):
        """The sources `_leaf_sources` leaves out, by label, for reporting."""
        return [
            o.style.label or type(o).__name__
            for o in self.scene.sources_all
            if _computes_no_field(o)
        ]

    def _sources_for_field(self):
        """(sources to compute with, labels of any left out).

        Raises when there is nothing left to compute with, telling the two
        cases apart: "scene has no field sources" is a confusing thing to be
        told about a scene you can see a source sitting in.
        """
        sources = self._leaf_sources()
        skipped = self._inert_sources()
        if not sources:
            if skipped:
                raise ValueError(
                    "the only sources in the scene cannot compute a field ("
                    + ", ".join(skipped)
                    + "): a CustomSource is its field function, and importing "
                    "one cannot carry a Python function into the document"
                )
            raise ValueError("scene has no field sources")
        return sources, skipped

    def get_field(self, sensor_id=None, points=None, field="B"):
        """Total field of all sources, summed, at the given observers.

        Observers: explicit `points` [[x,y,z], ...] (m), else the sensor with
        `sensor_id`, else the first sensor in the scene (its whole path).
        Returns {"field", "unit", "points", "values", "magnitude"} in SI. A
        reading magpylib gives no number for -- at a Dipole's own position,
        say -- is None.
        """
        if field not in _FIELDS:
            raise ValueError(f"field must be one of {sorted(_FIELDS)}, got {field!r}")
        sources, skipped = self._sources_for_field()
        if points is not None:
            observer = pts = np.atleast_2d(np.array(points, dtype=float))
        else:
            sensor = None
            if sensor_id is not None:
                sensor = self._objs[sensor_id]
                if not isinstance(sensor, magpy.Sensor):
                    raise ValueError(f"{sensor_id!r} is not a Sensor")
            else:
                sensor = next(
                    (o for o in self._objs.values() if isinstance(o, magpy.Sensor)),
                    None,
                )
                if sensor is None:
                    raise ValueError("scene has no sensor; pass points instead")
            observer = sensor
            pts = np.atleast_2d(sensor.position)
        func = getattr(magpy, _FIELDS[field][0])
        values = np.atleast_2d(func(sources, observer, sumup=True))
        return {
            "field": field,
            "unit": _FIELDS[field][1],
            # Echoed only when the caller did not supply them: reading a
            # sensor's path, they are the answer to "where was this measured";
            # given as `points`, they are the caller's own input handed back,
            # and on a 400-point map that is a third of the response.
            **({} if points is not None else {"points": _wire(pts)}),
            "values": _wire(values),
            "magnitude": _wire(np.linalg.norm(values, axis=-1)),
            # Named, not merely omitted: a reading that silently leaves out a
            # source the caller can see in the scene is the wrong kind of quiet.
            **({"skipped": skipped} if skipped else {}),
            # Same principle, one step further in: these sources were *not*
            # left out, and one of them is a mesh whose geometry does not
            # close. magpylib computes a field for it anyway — the number
            # above is that field — so the caller is told which source makes
            # it untrustworthy rather than left to compare it against nothing.
            **(
                {"warnings": complaints}
                if (complaints := self._mesh_complaints(sources))
                else {}
            ),
        }

    def _mesh_complaints(self, sources):
        """One sentence for each mesh among `sources` that cannot be believed.

        Generated copies are not looked up: they share their original's
        source and would each repeat its complaint, which is the same
        sentence a dozen times for one broken STL.
        """
        named = {id(obj): object_id for object_id, obj in self._objs.items()}
        out = []
        for source in sources:
            object_id = named.get(id(source))
            status = self._mesh_status.get(object_id)
            if status and meshes.is_unreliable(status):
                label = getattr(source.style, "label", None) or object_id
                out.append(meshes.complaint(label, status))
        return out

    def _objects_and_parts(self):
        """Every object the session names, and a sealed collection's parts,
        which are where it stands and how big it is."""
        for obj in self._objs.values():
            yield obj
            if threejs.is_sealed(obj):
                yield from obj.children_all

    def _object_size(self):
        """How big the objects themselves are — what stands in for a span
        when there is none, as for the single magnet at the origin that half
        the field examples are."""
        sizes = []
        for obj in self._objects_and_parts():
            for attr in ("dimension", "diameter"):
                value = getattr(obj, attr, None)
                if value is not None:
                    sizes.append(float(np.max(np.abs(np.asarray(value, float)))))
            # A wire has no dimension: what it measures is where it goes, and
            # a helix sitting at the origin has no span between positions
            # either -- the whole coil is one object at one point.
            vertices = getattr(obj, "vertices", None)
            if vertices is not None:
                corners = np.asarray(vertices, float).reshape(-1, 3)
                sizes.append(float(np.max(corners.max(axis=0) - corners.min(axis=0))))
        return max(sizes) if sizes else 1.0

    def _scene_extent(self):
        """A square in-plane extent covering the sources, with margin.

        Taken from the scene rather than from a constant: magpylib works in
        SI units and a real assembly is centimetres across, so the one-metre
        floor this used to have mapped a 23 mm halbach over a 2.4 m square --
        one bright pixel, and nothing else to read.
        """
        points = [
            np.atleast_2d(np.array(obj.position, dtype=float))
            for obj in self._objects_and_parts()
        ]
        if not points:
            return 1.0, np.zeros(3)
        stacked = np.vstack(points)
        centre = (stacked.max(axis=0) + stacked.min(axis=0)) / 2
        span = float(np.max(stacked.max(axis=0) - stacked.min(axis=0)))
        return max(span, self._object_size()) * 1.2, centre

    def set_pixel_grid(
        self, object_id, plane="xy", size=None, resolution=20, offset=0.0
    ):
        """Give a Sensor a regular grid of pixels — magpylib's own way to map a
        field. The grid is in the sensor's LOCAL frame, so moving or rotating
        the sensor carries the measurement plane with it (any orientation, not
        just the axis planes), and it is drawn in the 3D view.

        `size` is the full width of the plane; left out it follows the scene,
        because a default fixed in metres is a blank map for the centimetre
        assembly a magpylib scene usually is."""
        obj = self._objs[object_id]
        if not isinstance(obj, magpy.Sensor):
            return {"ok": False, "error": f"{object_id!r} is not a Sensor"}
        if size is None:
            size = 2 * self._scene_extent()[0]
        axes = {"xy": (0, 1, 2), "xz": (0, 2, 1), "yz": (1, 2, 0)}
        if plane not in axes:
            return {"ok": False, "error": f"plane must be one of {sorted(axes)}"}
        iu, iv, inormal = axes[plane]
        n = max(2, int(resolution))
        span = np.linspace(-size / 2, size / 2, n)
        grid_u, grid_v = np.meshgrid(span, span)
        pixel = np.zeros((n, n, 3))
        pixel[:, :, iu] = grid_u
        pixel[:, :, iv] = grid_v
        pixel[:, :, inormal] = offset
        return self.set_param(object_id, "pixel", pixel.round(9).tolist())

    def get_field_map(
        self,
        plane="xy",
        offset=0.0,
        extent=None,
        resolution=80,
        field="B",
        component="magnitude",
        log=False,
        sensor_id=None,
        template=None,
    ):
        """Field on a plane as a plotly heatmap — the 2D map complementing the
        sensor-path plot. `plane` is 'xy' | 'xz' | 'yz' (offset is along the
        remaining axis), `component` is 'magnitude' | 'x' | 'y' | 'z'.
        `extent` is [umin, umax, vmin, vmax]; omitted it covers the scene.
        `log` plots log10 of the magnitude — near a magnet the field spans
        orders of magnitude and a linear scale flattens everything else.
        With `sensor_id`, the map is read off that Sensor's pixel grid instead
        (see set_pixel_grid) — the plane then follows the sensor's own pose."""
        if sensor_id is not None:
            return self._sensor_field_map(
                sensor_id,
                field=field,
                component=component,
                log=log,
                template=template,
            )
        axes = {"xy": (0, 1, 2), "xz": (0, 2, 1), "yz": (1, 2, 0)}
        if plane not in axes:
            raise ValueError(f"plane must be one of {sorted(axes)}, got {plane!r}")
        if component not in ("magnitude", "x", "y", "z"):
            raise ValueError(f"unknown component {component!r}")
        iu, iv, inormal = axes[plane]

        if extent is None:
            size, centre = self._scene_extent()
            extent = [
                centre[iu] - size,
                centre[iu] + size,
                centre[iv] - size,
                centre[iv] + size,
            ]
        u = np.linspace(extent[0], extent[1], int(resolution))
        v = np.linspace(extent[2], extent[3], int(resolution))
        grid_u, grid_v = np.meshgrid(u, v)
        points = np.zeros((grid_u.size, 3))
        points[:, iu] = grid_u.ravel()
        points[:, iv] = grid_v.ravel()
        points[:, inormal] = offset

        data = self.get_field(points=points.tolist(), field=field)
        values = np.array(data["values"], dtype=float)
        path_note = ""
        if values.ndim == 3:  # something moves along a path: map its last step
            path_note = f", path step {len(values) - 1}"
            values = values[-1]
        values = values.reshape(len(v), len(u), 3)
        length = self._shown("length")
        model, scale = length["symbol"], length["scale"]
        return self._heatmap(
            u * scale,
            v * scale,
            values,
            data["unit"],
            field,
            component,
            log,
            template,
            labels=(f"{plane[0]} ({model})", f"{plane[1]} ({model})"),
            subtitle=f"on {plane} at {'xyz'[inormal]} = {offset * scale:g} {model}"
            + path_note
            + _skipped_note(data.get("skipped")),
            smooth=True,
        )

    def _sensor_field_map(
        self, sensor_id, field="B", component="magnitude", log=False, template=None
    ):
        """Field over a Sensor's pixel grid — magpylib computes it directly on
        the sensor, so the plane follows the sensor's position/orientation."""
        sensor = self._objs[sensor_id]
        if not isinstance(sensor, magpy.Sensor):
            # ValueError like the rest of the surface: RPC reports the type name
            raise ValueError(f"{sensor_id!r} is not a Sensor")
        pixel = (
            np.array(sensor.pixel, dtype=float) if sensor.pixel is not None else None
        )
        if pixel is None or pixel.ndim != 3:
            raise ValueError(
                f"sensor {sensor_id!r} has no pixel grid — use set_pixel_grid first"
            )
        sources, skipped = self._sources_for_field()
        func = getattr(magpy, _FIELDS[field][0])
        values = np.array(func(sources, sensor, sumup=True), dtype=float)
        path_note = ""
        if values.ndim == 4:  # the sensor also has a path: map its last step
            path_note = f", path step {len(values) - 1}"
            values = values[-1]
        # local grid coordinates: the two axes the pixels actually vary along
        spread = np.ptp(pixel.reshape(-1, 3), axis=0)
        iu, iv = np.argsort(spread)[::-1][:2]
        iu, iv = sorted((int(iu), int(iv)))
        length = self._shown("length")
        model, scale = length["symbol"], length["scale"]
        u = pixel[0, :, iu] * scale
        v = pixel[:, 0, iv] * scale
        return self._heatmap(
            u,
            v,
            values,
            _FIELDS[field][1],
            field,
            component,
            log,
            template,
            labels=(f"sensor {'xyz'[iu]} ({model})", f"sensor {'xyz'[iv]} ({model})"),
            subtitle=f"over {sensor.style.label or sensor_id} "
            f"({pixel.shape[0]}×{pixel.shape[1]} pixels{path_note})"
            + _skipped_note(skipped),
        )

    def _heatmap(
        self,
        u,
        v,
        values,
        unit,
        field,
        component,
        log,
        template,
        labels,
        subtitle,
        smooth=False,
    ):
        """Shared heatmap builder for both field-map sources. `values` and
        `unit` are SI; the map is in the scene's field unit. With `smooth`,
        plotly interpolates between the samples: a field sampled on a plane is
        continuous, and drawn as blocks a ring 20 samples across was a jagged
        mosaic. A sensor's map is not smoothed: each cell is a pixel's reading."""
        scale, unit = self._field_shown(field, unit)
        values = np.asarray(values) * scale
        if component == "magnitude":
            z = np.linalg.norm(values, axis=-1)
            # sequential: one hue light -> dark, lightest reads as "near zero"
            colorscale = [
                [0.0, "#cde2fb"],
                [0.25, "#86b6ef"],
                [0.5, "#3987e5"],
                [0.75, "#1c5cab"],
                [1.0, "#0d366b"],
            ]
            zmid = None
            title = f"|{field}| ({unit})"
            if log:
                z = np.log10(np.maximum(z, np.finfo(float).tiny))
                title = f"log₁₀ |{field}| ({unit})"
        else:
            z = values[:, :, "xyz".index(component)]
            # diverging: two poles with a neutral midpoint anchored at zero
            colorscale = [
                [0.0, "#0d366b"],
                [0.25, "#3987e5"],
                [0.5, "#f0efec"],
                [0.75, "#d03b3b"],
                [1.0, "#6b1111"],
            ]
            zmid = 0.0
            title = f"{field}{component} ({unit})"

        heatmap = {
            "type": "heatmap",
            "x": np.asarray(u).tolist(),
            "y": np.asarray(v).tolist(),
            "z": z.tolist(),
            "colorscale": colorscale,
            "colorbar": {"title": {"text": title}},
            "hovertemplate": (
                f"{labels[0].split(' ')[-2] if ' ' in labels[0] else 'x'}"
                "=%{x:.3g}<br>y=%{y:.3g}<br>"
                f"{title.split(' ')[0]}=%{{z:.4g}} {unit}<extra></extra>"
            ),
        }
        if zmid is not None:
            heatmap["zmid"] = zmid
        if smooth:
            heatmap["zsmooth"] = "best"
        fig = go.Figure(data=[heatmap])
        fig.update_layout(
            xaxis_title=labels[0],
            yaxis_title=labels[1],
            yaxis={"scaleanchor": "x", "scaleratio": 1},  # undistorted geometry
            title={"text": f"{title} {subtitle}"},
        )
        if template:
            fig.layout.template = template
        return json.loads(fig.to_json())

    def get_field_figure(self, output="B", animation=False, template=None):
        """2D field plot rendered by magpylib itself (`show(output=...)`):
        field at the scene's sensors along their paths. `output` is e.g.
        "B", "Bx", "Bxy", "H", or a list of those (magpylib semantics);
        animation animates the path like the 3D view."""
        # magpylib computes this one itself, from whatever it is handed, so
        # the scene cannot go in whole while it holds a source that cannot
        # compute — that raises for the entire plot. Hand it the sources that
        # can, plus the sensors this plot is *of*.
        # Passed as loose arguments, not wrapped in a Collection: these
        # objects already have a parent, and magpylib refuses to re-home them.
        skipped = self._inert_sources()
        subject = self._drawn()
        if skipped:
            sources, _ = self._sources_for_field()
            subject = [*sources, *self.scene.sensors_all]
        fig = magpy.show(
            *subject,
            backend="plotly",
            output=output,
            animation=animation,
            return_fig=True,
        )
        if isinstance(output, str):  # magpylib leaves the axes untitled
            scale, unit = self._field_shown(
                output[0], _FIELDS.get(output[0], ("", "A/m"))[1]
            )
            if scale != 1:  # in the scene's field unit: mT, say
                for trace in fig.data:
                    if getattr(trace, "y", None) is not None:
                        trace.y = np.asarray(trace.y, dtype=float) * scale
            fig.update_layout(
                xaxis_title="path index", yaxis_title=f"{output} ({unit})"
            )
        if skipped:
            fig.update_layout(title=_skipped_note(skipped).lstrip(" —").strip())
        if template:
            fig.layout.template = template
        return json.loads(fig.to_json())

    # --- editing -----------------------------------------------------------
    def apply_edit(self, object_id, path, value):
        """Set one style path on `object_id`, and rebuild. A pattern's copies
        are made from their source at the step that copies it, so a style set
        on the source reaches them only through the replay, as a drag's pose
        does; set on the live object alone, it changed the source and left the
        copies as they were until the next rebuild. Tried on the live object
        first, for magpylib's own words when a value is refused."""
        obj = self._objs[object_id]
        if threejs.is_sealed(obj) and not threejs.sealed_own(path):
            return self._edit_parts_style(object_id, obj, path, value)
        try:
            obj.style.set(path, _style_arg(path, value))
        except Exception as e:  # noqa: BLE001 - report validation errors, don't crash
            return {"ok": False, "error": str(e)}
        style = _style_values(obj)

        def mutate(doc):
            self._create_event(object_id)["style"] = style
            doc["objects"] = self._project()  # keep the projection in step

        return self._mutate_doc(mutate, f"edit {object_id} {path}")

    def _edit_parts_style(self, object_id, obj, path, value):
        """Set style `path` for every part of a sealed collection that has
        it, as one step: in the layer over the parts' own styles
        (``parts_style``), so that a reset gives each its own back. Tried on
        a part first, for magpylib's own words when a value is refused."""
        holders = [p for p in _parts_of_sealed(obj) if threejs.has_style(p, path)]
        if not holders:
            return {
                "ok": False,
                "error": f"no part of {object_id!r} has a style {path!r}",
            }
        try:
            holders[0].style.set(path, _style_arg(path, value))
        except Exception as e:  # noqa: BLE001 - report validation errors, don't crash
            return {"ok": False, "error": str(e)}
        written = _style_values(holders[0]).get(path, _plain(value))

        def mutate(doc):
            self._create_event(object_id).setdefault("parts_style", {})[path] = written
            doc["objects"] = self._project()

        return self._mutate_doc(mutate, f"edit {object_id} {path}")

    # --- scene structure ---------------------------------------------------
    def add_object(
        self,
        object_id,
        type,  # noqa: A002 - the magpylib class path; renaming it is a protocol change
        params=None,
        style=None,
        rotations=None,
        parent=None,
        switch=None,
        branch=_SHOWN,
    ):
        # Into a switch, from a host: in the branch it shows, so what is added
        # is in the view. A script names its branch, or none for every one.
        if branch is _SHOWN:
            branch = self._shown_branch(parent)
        elif branch is not None and parent not in self._switches:
            return {"ok": False, "error": f"{parent!r} is no switch to have branches"}
        if any(s["id"] == object_id for s, _ in self._iter_specs()):
            return {"ok": False, "error": f"object id {object_id!r} already exists"}
        if parent is not None and (refused := self._no_room(parent)):
            return {"ok": False, "error": refused}
        params = self._stamped_mesh_source(params)

        def mutate(doc):
            events = doc.setdefault("events", [])
            taken = _ids_in_log(events)
            if object_id in taken:
                # A removed object had this id: its life keeps another, and
                # the id names this object alone.
                _retire_id(events, object_id, taken)
            self._append(
                {
                    "op": "create",
                    "target": object_id,
                    "type": type,
                    **({"params": params} if params else {}),
                    **({"style": style} if style else {}),
                    **({"parent": parent} if parent else {}),
                    **({"switch": switch} if switch is not None else {}),
                    **({"branch": branch} if branch is not None else {}),
                }
            )
            if rotations:
                # Recorded after the create, i.e. after whatever has already
                # happened to the parent — the same thing the equivalent
                # script would do.
                self._log(object_id, _spec_ops({"rotations": rotations}))

        return self._mutate_doc(mutate, f"add {object_id}")

    def remove_object(self, object_id):
        """Remove an object; removing a Collection removes its whole subtree.

        Recorded rather than erased: the events that ran while the object
        existed still happened, and rewriting them would make the log a
        different story from the one the scene actually went through.
        """
        self._spec(object_id)  # raise early on unknown id
        name_of = self._names_of_objects()
        gone = {object_id} | {
            name_of.get(id(c))
            for c in getattr(self._objs.get(object_id), "children_all", ())
        }

        def mutate(doc):
            self._append({"op": "remove", "target": object_id})
            # a sensor's region goes with it: an id taken again is another's
            regions = doc.get("field_regions") or {}
            kept = {k: v for k, v in regions.items() if k not in gone}
            if kept != regions:
                if kept:
                    doc["field_regions"] = kept
                else:
                    doc.pop("field_regions", None)

        return self._mutate_doc(mutate, f"remove {object_id}")

    def _replay_frame(self, object_id, at):
        """The rigid motion the steps after `at` will apply to `object_id`.

        A pose recorded in the middle of a log is not the pose the object ends
        up at: what follows replays over it. Tilting the whole assembly is one
        of those, and a pose written in front of it lands somewhere else by
        exactly that tilt — which is why an absolute pose used to be recorded
        at the end, where nothing followed it. Now that it goes in front of
        the step that copies the object, the motion it will be carried through
        has to be measured and taken back out first.

        This is the "probe scene" `_set_world_pose` says it used to build,
        needed again for the same reason it was needed then: the log no longer
        ends where the pose is written.

        Returns `(turn, shift)`, where a pose `p` recorded at `at` replays to
        `turn.apply(p) + shift` — or None where that cannot be measured: a
        path on either side has no single pose to solve for, and an object
        that does not exist yet at `at` has nothing to read.
        """
        obj = self._objs.get(object_id)
        if obj is None:
            return None
        after_pos = np.asarray(obj.position, dtype=float)
        after_rot = obj.orientation
        if after_pos.ndim > 1:
            return None
        saved = self._rollback
        try:
            self._rollback = at
            self._build()
            staged = self._objs.get(object_id)
            if staged is None:
                return None
            before_pos = np.asarray(staged.position, dtype=float)
            before_rot = staged.orientation
        finally:
            # Put the view back but do not rebuild: the caller is inside a
            # mutation, and `_mutate_doc` builds the real scene on its way out.
            self._rollback = saved
        if before_pos.ndim > 1:
            return None
        turn = after_rot * before_rot.inv()
        return turn, after_pos - turn.apply(before_pos)

    def _replay_frame_for(self, object_id, at):
        """`_replay_frame`, measured once per gesture.

        A drag writes a pose per frame, and the steps that replay over it do
        not change while the pointer is down — only the pose does. Measuring
        costs a build, which is the one thing a drag cannot spend per frame.
        """
        if self._interaction is None:
            return self._replay_frame(object_id, at)
        if object_id not in self._replay_frames:
            self._replay_frames[object_id] = self._replay_frame(object_id, at)
        return self._replay_frames[object_id]

    def _set_world_pose(self, object_id, world_pos=None, world_rot=None, insert=True):
        """Pin an object (and, for a Collection, its subtree) to a WORLD pose.

        magpylib positions are world coordinates, and the log ends here, so
        the assignment needs no parent-frame correction: nothing runs after it
        to move the object again. Before the log existed this had to measure
        the frame its ancestors would re-apply, by building a probe scene.

        Only what it is given. A drag that moved something and turned nothing
        has no business recording an orientation — and one recorded anyway
        outlives its own gesture: it goes on pinning the object against every
        later step that would have turned it, long after the position it came
        with has been changed, restored or dropped. Filling in "the
        orientation it happens to have" is not a no-op; it is a decision that
        this object no longer takes part in what turns the rest.
        """
        at = self._pattern_step_at(object_id) if insert else None
        if at is not None:
            frame = self._replay_frame_for(object_id, at)
            if frame is None:
                at = None  # nothing to solve for: back to the end of the log
            else:
                turn, shift = frame
                if world_pos is not None:
                    world_pos = turn.inv().apply(
                        np.asarray(world_pos, dtype=float) - shift
                    )
                if world_rot is not None:
                    world_rot = turn.inv() * world_rot
        ops = []
        if world_pos is not None:
            ops.append({"op": "position", "value": np.round(world_pos, 9).tolist()})
        if world_rot is not None:
            ops.append(
                {
                    "op": "orientation",
                    "rotvec": np.round(world_rot.as_rotvec(degrees=True), 9).tolist(),
                }
            )
        if ops:
            self._pin(object_id, ops, at=at)

    def _pin(self, object_id, ops, at=None):
        """Record a pose stated outright: `position`/`orientation` ops, at the
        end of the log or at `at`.

        A pin supersedes the pin it directly follows. Nudging a position
        field is one act of placing an object, not a dozen — and a log that
        grew by two entries per nudge would be unreadable, which is the
        thing it most needs not to be. Only where this pin belongs: once
        anything else has happened after that point, order matters and a
        fresh pair goes in rather than one being written over.

        A path is a pose stated outright too. It used to be appended always,
        so a reparent (which pins where the object is) followed by its own
        path, written back as builder code, added both again on every run.
        """
        events = self.doc.setdefault("events", [])
        kinds = [op["op"] for op in ops]
        # in a gesture, this object's pin wherever among the pins ending the
        # log it is, as a drag of several objects leaves them
        start = self._gesture_pin(object_id, kinds) if at is None else None
        if start is None:
            start = self._tail_pin(object_id, kinds, at)
        if start is not None:
            for offset, op in enumerate(expressions.normalized(_plain(ops))):
                events[start + offset] = {**events[start + offset], **op}
        else:
            self._log(object_id, ops, at=at)

    # --- editing the log ---------------------------------------------------
    def _append(self, event):
        """Add one event to the end of the log, under a fresh id."""
        events = self.doc.setdefault("events", [])
        events.append(
            {
                "id": _next_event_id(events),
                **{k: v for k, v in event.items() if k != "id"},
            }
        )
        return events[-1]

    def _create_event(self, object_id):
        """The event that brought an object into being.

        What an object *is* — its type, parameters and style — is not a
        sequence of things that happened to it, so editing those edits this
        event in place rather than appending another. Same reason a CAD
        history lets you change the box you made instead of recording that you
        changed it. Only what happened *to* it afterwards is appended.
        """
        for event in self.doc.get("events") or []:
            if event.get("op") == "create" and event["target"] == object_id:
                return event
        raise KeyError(f"unknown object id {object_id!r}")

    # --- transforms --------------------------------------------------------
    def _pattern_step_at(self, object_id):
        """Where an edit to `object_id` goes in, or None for the end of the log.

        A step that copies an object reads it as it stands when the step runs,
        so an edit recorded *after* it moves the source out of its own pattern
        and leaves the copies where they were. There is no reading of that
        anyone wants: the copies are drawn on the source's own node and under
        its own id, so what a drag holds is the whole pattern. Going in before
        the step is what makes the gesture mean what it looks like.

        A Collection holding the object counts. Patterning a magnet into a row
        and the row into a grid is two steps, and an edit to the magnet
        belongs before the first of them or only part of the grid follows.

        Three cases go to the end instead, and each is an edit that would
        otherwise be silently undone or turned into another:

        * A rolled-back history. The bar is an explicit answer to this very
          question, and an explicit answer beats an inferred one.
        * Code (`_in_order`). A builder script says where each of its steps
          goes by writing it there: `m.duplicate_around(…)` then `m.move(…)`
          moves `m` alone, as magpylib reads those lines, and a script written
          back from a log has to build that log again, step for step.
        * A log that already *pins* this object after the step. An absolute
          pose recorded later replaces whatever this one says rather than
          carrying it, so there is nothing to solve for: better the old
          behaviour, visibly, than an edit with no effect at all.

        A step that merely carries the object — a rotation of a Collection it
        sits in, a move of an ancestor — is not in the way. It replays over
        whatever is recorded here, and `_replay_frame` measures exactly that,
        so the pose can be written in the frame it will be replayed from.
        """
        if self._rollback is not None or self._in_order:
            return None
        family = set()
        walk = object_id
        while walk is not None and walk not in family:
            family.add(walk)
            walk = self._parent_id(walk)
        events = self.doc.get("events") or []
        at = next(
            (
                index
                for index, event in enumerate(events)
                if event.get("op") in _PATTERN_OPS and event.get("target") in family
            ),
            None,
        )
        if at is None:
            return None
        pinned = any(
            event.get("target") == object_id and event.get("op") in _ABSOLUTE_OPS
            for event in events[at:]
        )
        return None if pinned else at

    def _log(self, object_id, ops, at=None):
        """Add transform ops to the event log: at the end, or inserted at `at`
        when a later step copies the object — see `_pattern_step_at`."""
        events = self.doc.setdefault("events", [])
        for offset, op in enumerate(expressions.normalized(_plain(ops))):
            event = {"id": _next_event_id(events), "target": object_id, **op}
            if at is None:
                events.append(event)
            else:
                events.insert(at + offset, event)

    def _append_ops(self, object_id, ops, label):
        """Record magpylib transform calls in the event log and rebuild."""
        self._spec(object_id)  # raise early on unknown id
        # A pattern step is not an edit the existing copies should have been
        # made from — it is another way of making copies — so it goes at the
        # end even when the object is already patterned. Everything else is
        # an edit to the object the copies come from, and belongs where they
        # can see it.
        at = (
            None
            if any(op.get("op") in _PATTERN_OPS for op in ops)
            else self._pattern_step_at(object_id)
        )

        def mutate(doc):
            self._log(object_id, ops, at=at)

        return self._mutate_doc(mutate, label)

    def move(self, object_id, displacement, start="auto", spacing=None):
        """Move by `displacement` (relative), magpylib semantics: a list of
        displacements creates/extends a path, and a Collection carries its
        children along. `spacing="arange"` records that the path was built
        from a per-step increment, so the script writes it as the
        `np.arange` call it came from."""
        op = {"op": "move", "displacement": displacement}
        error = _spacing_error(spacing)
        if error:
            return error
        if spacing:
            op["spacing"] = spacing
        if start != "auto":
            op["start"] = start
        return self._append_ops(object_id, [op], f"move {object_id}")

    def rotate(
        self, object_id, angle, axis="z", anchor=None, start="auto", spacing=None
    ):
        """Rotate by `angle` degrees about `axis` (relative). `anchor` orbits
        that point (0 = origin); a list of angles creates/extends a path; on a
        Collection the whole group rotates. `spacing` is as in `move`."""
        op = {"op": "rotate_from_angax", "angle": angle, "axis": axis}
        error = _spacing_error(spacing)
        if error:
            return error
        if spacing:
            op["spacing"] = spacing
        if anchor is not None:
            op["anchor"] = anchor
        if start != "auto":
            op["start"] = start
        return self._append_ops(object_id, [op], f"rotate {object_id}")

    def set_transform(self, object_id, position=None, orientation=None, define=False):
        """Set the absolute pose in WORLD coordinates: `position` [x,y,z] and/
        or `orientation` as a rotation vector in degrees. Recorded at the end
        of the event log, so the pose is world-absolute even inside a rotated
        Collection — nothing replays after it. With `define`, a bare name the
        document lacks is made at the value it replaces -- see `apply_edits`."""
        if position is None and orientation is None:
            return {"ok": False, "error": "nothing to set"}
        if define:
            made = self._definitions_for(
                [
                    {
                        "objectId": object_id,
                        "position": position,
                        "orientation": orientation,
                    }
                ]
            )
            if made:
                params = {"object_id": object_id}
                if position is not None:
                    params["position"] = position
                if orientation is not None:
                    params["orientation"] = orientation
                return self._with_definitions(
                    made,
                    {"method": "set_transform", "params": params},
                    f"set transform {object_id}",
                )
        obj = self._objs[object_id]
        if expressions.contains_expression([position, orientation]):
            # Recorded as written, not as the pose it currently comes to:
            # resolving here would freeze the variable out of the scene.
            def mutate_symbolic(doc):
                ops = []
                if position is not None:
                    ops.append({"op": "position", "value": position})
                if orientation is not None:
                    ops.append({"op": "orientation", "rotvec": orientation})
                self._log(object_id, ops)

            return self._mutate_doc(mutate_symbolic, f"set transform {object_id}")
        target_pos = np.array(
            obj.position if position is None else position, dtype=float
        )
        target_rot = (
            obj.orientation
            if orientation is None
            else R.from_rotvec(orientation, degrees=True)
        )
        is_path = target_pos.ndim > 1 or len(np.atleast_2d(target_rot.as_rotvec())) > 1

        def mutate(doc):
            if is_path:
                ops = []
                if position is not None:
                    ops.append({"op": "position", "value": position})
                if orientation is not None:
                    ops.append({"op": "orientation", "rotvec": orientation})
                self._pin(object_id, ops)
            else:
                # What was asked for, and nothing else: see `_set_world_pose`.
                self._set_world_pose(
                    object_id,
                    None if position is None else target_pos,
                    None if orientation is None else target_rot,
                )

        label = f"set transform {object_id}"
        kinds = [
            kind
            for kind, given in (("position", position), ("orientation", orientation))
            if given is not None
        ]
        start = None if is_path else self._live_pin(object_id, kinds)
        if start is not None:
            return self._mutate_live(mutate, start, len(kinds), label)
        return self._mutate_doc(mutate, label)

    def _gesture_pin(self, object_id, kinds):
        """Where, in a gesture, `object_id`'s pin of `kinds` -- ``"position"``,
        ``"orientation"`` -- is among the pins that end the log, to be written
        over in place (`_pin`): a drag of several objects pins each at every
        step, and only the last one's pin ends the log. Only where nothing
        pinned after it moves the object or is moved by it -- its collections,
        or anything in it -- so that writing over it is the same as pinning
        it again at the end. None outside a gesture, or in a history rolled
        back."""
        if self._interaction is None or self._rollback is not None or not kinds:
            return None
        events = self.doc.get("events") or []
        first = len(events)
        while first and events[first - 1].get("op") in ("position", "orientation"):
            first -= 1
        count = len(kinds)
        for i in range(len(events) - count, first - 1, -1):
            block = events[i : i + count]
            if (
                all(e.get("target") == object_id for e in block)
                and [e.get("op") for e in block] == kinds
            ):
                kin = {object_id, *self._descendants(object_id)}
                parent = self._parents.get(object_id)
                while parent is not None:
                    kin.add(parent)
                    parent = self._parents.get(parent)
                after = events[i + count :]
                return None if any(e.get("target") in kin for e in after) else i
        return None

    def _tail_pin(self, object_id, kinds, end=None):
        """Where the pin of `object_id`, of `kinds`, is that ends the log --
        or the part of it before `end` -- which a pin of the same object and
        kinds writes over (`_pin`); None where something else ends it."""
        events = self.doc.get("events") or []
        end = len(events) if end is None else end
        start = end - len(kinds)
        block = events[max(0, start) : end]
        if (
            kinds
            and start >= 0
            and all(e.get("target") == object_id for e in block)
            and [e.get("op") for e in block] == kinds
        ):
            return start
        return None

    def _live_pin(self, object_id, kinds):
        """Where the gesture's pin of `object_id` is (`_gesture_pin`), when a
        pose written over it can be set on the live objects rather than the
        document built again, for the scene that build would give: where it
        pins no pattern's source, whose copies follow it (`_pattern_step_at`),
        and its last build applied it."""
        start = self._gesture_pin(object_id, kinds)
        if start is None or self._pattern_step_at(object_id) is not None:
            return None
        broken = {b["id"] for b in self._broken}
        block = self.doc["events"][start : start + len(kinds)]
        return None if any(e.get("id") in broken for e in block) else start

    def _mutate_live(self, mutate, start, count, label):
        """`_mutate_doc` for a pose that writes over the `count` events from
        `start` (`_live_pin`): applied to the live object instead of building
        the document again -- the scene that build would give, at a fraction
        of its cost. Every step of a drag past its first is this: 6 of a
        sensor's 10 ms a step in the Halbach demo, its patterns replayed. On
        any failure the events are put back and the document built."""
        events = self.doc["events"]
        kept = events[start : start + count]  # written over, not changed
        # the state to undo to, where the gesture has none yet
        snapshot = None if self._interaction else json.loads(json.dumps(self.doc))
        try:
            mutate(self.doc)
            for event in events[start : start + count]:
                self._apply(event)
            self._animated = None  # the captured run is of a scene that no longer is
            self._stale = None  # a pose moved: `stale_solves` again
        except Exception as e:  # noqa: BLE001 - report every failure to the caller
            events[start : start + count] = kept
            self._build()
            return {"ok": False, "error": str(e)}
        if snapshot is not None:
            self._record_state(label, snapshot)
        self._changed()  # as the build would have: `_whole_since` redraws it
        return {"ok": True}

    def duplicate_along(self, object_id, count, step):
        """Record a linear pattern: `count` copies of an object (counting the
        original), each `step` further along than the last. `count` and the
        components of `step` may be expressions.

        For a rectangular grid, pattern the object and then pattern the
        Collection holding it: two linear steps compose into one, which is
        what a CAD rectangular pattern is doing behind its two-direction
        dialog. Like `duplicate_around`, the object must sit in a Collection —
        that is where the copies go.
        """
        self._spec(object_id)  # raise early on unknown id
        if self._parent_id(object_id) is None:
            return {
                "ok": False,
                "error": f"{object_id!r} must be inside a Collection to "
                f"duplicate it — the copies need a group to join",
            }
        return self._append_ops(
            object_id,
            [{"op": "duplicate_along", "count": count, "step": step}],
            f"duplicate {object_id}",
        )

    def mirror(self, object_id, plane="xy", normal=None, anchor=0):
        """Record a mirror: one reflected copy, in `plane` ('xy', 'xz', 'yz')
        or about an explicit `normal`, through `anchor`.

        Only shapes with a mirror symmetry of their own can be reflected —
        see `_mirror`, which explains why, and why the polarization does not
        simply come along unchanged.
        """
        self._spec(object_id)  # raise early on unknown id
        if self._parent_id(object_id) is None:
            return {
                "ok": False,
                "error": f"{object_id!r} must be inside a Collection to "
                f"mirror it — the copy needs a group to join",
            }
        if normal is None and plane not in _MIRROR_NORMALS:
            return {
                "ok": False,
                "error": f"plane must be one of {sorted(_MIRROR_NORMALS)}",
            }
        op = {
            "op": "mirror",
            **({"normal": normal} if normal is not None else {"plane": plane}),
            "anchor": anchor,
        }
        return self._append_ops(object_id, [op], f"mirror {object_id}")

    def duplicate_around(self, object_id, count, axis="z", anchor=0, spin=0):
        """Record a duplicate event: `count` copies of an object spaced evenly
        about `axis` through `anchor`, each additionally spun by `spin` degrees
        times its index (a Halbach ring is spin = 360/count). `count` and
        `spin` may be expressions, so the arrangement stays parametric.

        The object must sit inside a Collection: that is where the copies go,
        and it is what lets the arrangement export as plain runnable magpylib.
        """
        self._spec(object_id)  # raise early on unknown id
        if self._parent_id(object_id) is None:
            return {
                "ok": False,
                "error": f"{object_id!r} must be inside a Collection to "
                f"duplicate it — the copies need a group to join",
            }
        return self._append_ops(
            object_id,
            [
                {
                    "op": "duplicate_around",
                    "count": count,
                    "axis": axis,
                    "anchor": anchor,
                    "spin": spin,
                }
            ],
            f"duplicate {object_id}",
        )

    def clear_path(self, object_id, index=-1):
        """Reduce a path to a single step (default: its last)."""
        obj = self._objs[object_id]
        position = np.atleast_2d(np.array(obj.position, dtype=float))[index]
        rotvec = np.atleast_2d(obj.orientation.as_rotvec(degrees=True))[index]
        return self._append_ops(
            object_id,
            [
                {"op": "position", "value": position.round(9).tolist()},
                {"op": "orientation", "rotvec": rotvec.round(9).tolist()},
            ],
            f"clear path {object_id}",
        )

    def _unique_id(self, base, taken=()):
        """An id for a copy of `base`: its stem numbered past every id the
        scene holds, and past `taken`, the ids a copy in progress has already
        given its other objects -- a copied collection's children used to be
        numbered against the scene alone, and collided."""
        used = (
            {s["id"] for s, _ in self._iter_specs()}
            | _ids_in_log(self.doc.get("events") or [])
            | set(taken)
        )
        stem = re.sub(r"_\d+$", "", base) or "obj"
        n = 1
        while f"{stem}_{n}" in used:
            n += 1
        return f"{stem}_{n}"

    def _next_label(self, label):
        """magpylib's copy convention: 'Cube' -> 'Cube_01' -> 'Cube_02'."""
        match = re.match(r"^(.*)_(\d+)$", label or "")
        stem, n = (
            (match.group(1), int(match.group(2))) if match else (label or "obj", 0)
        )
        used = {o["label"] for o in self.list_objects()}
        while True:
            n += 1
            candidate = f"{stem}_{n:02d}"
            if candidate not in used:
                return candidate

    def copy_object(self, object_id, parent=_BESIDE):
        """Duplicate an object (a Collection copies its whole subtree). The
        copy's label gets magpylib's iteration suffix, and the copy stands
        where its source stands, in the world as well as in its group.

        With no `parent` the copy lands beside its source, which is where a
        copy belongs and -- for an object inside a group -- the only place its
        own pattern step can put *its* copies: a pattern needs a group to add
        to, so copying a patterned magnet to the scene root used to fail
        outright. Its history goes in beside the source's, each step right
        after the one it copies, so it is in the same groups when they turn
        and follows whatever the source follows: a ring's magnet turned by
        the ring's stagger is turned by it too, and turns again with the
        slider. Appended at the end instead, it missed every turn its groups
        made after it joined them, and stood elsewhere.

        Passing `parent` still says where it goes, and `None` still means the
        root, so a paste can put it anywhere. Its history then goes at the
        end of the log, in its own order -- a group turned before a child
        joined it does not turn the child's copy -- and where its source's
        groups had moved the source, the copy is put where the source is, as
        a move keeps an object where it was. One step to undo either way.
        """
        src = self._spec(object_id)
        if (
            parent is not _BESIDE
            and parent is not None
            and (refused := self._no_room(parent))
        ):
            return {"ok": False, "error": refused}
        new_id = self._unique_id(object_id)
        label = self._next_label(self._objs[object_id].style.label or src["type"])

        # source id -> copy's id, decided up front so the copied events can be
        # redirected onto the new objects: what they act on, the group they
        # put it in, the children they name
        renamed = {object_id: new_id}
        for spec in _walk_specs(src.get("children") or []):
            renamed[spec["id"]] = self._unique_id(spec["id"], renamed.values())

        def copied(event):
            out = json.loads(json.dumps({k: v for k, v in event.items() if k != "id"}))
            out["target"] = renamed[out["target"]]
            if out.get("parent") in renamed:
                out["parent"] = renamed[out["parent"]]
            if out.get("children"):
                out["children"] = [renamed.get(c, c) for c in out["children"]]
            if event.get("op") == "create" and event["target"] == object_id:
                out.setdefault("style", {})["label"] = label
                if parent is None:
                    out.pop("parent", None)
                    out.pop("branch", None)
                elif parent is not _BESIDE:
                    # pasted into a group: the branch it shows, if a switch
                    out["parent"] = parent
                    out.pop("branch", None)
                    if (shown := self._shown_branch(parent)) is not None:
                        out["branch"] = shown
            return out

        def beside(doc):
            events = doc.get("events") or []
            used = {event.get("id") for event in events}
            n = len(events)
            out = []
            for event in events:
                out.append(event)
                if event.get("target") in renamed:
                    n += 1
                    while f"e{n}" in used:
                        n += 1
                    used.add(f"e{n}")
                    out.append({"id": f"e{n}", **copied(event)})
            doc["events"] = out

        def elsewhere(doc):
            for event in list(doc.get("events") or []):
                if event.get("target") not in renamed:
                    continue
                if event.get("op") == "reparent" and event.get("parent") not in renamed:
                    continue  # the paste says where the copy goes
                self._append(copied(event))

        if parent is _BESIDE:
            result = self._mutate_doc(beside, f"copy {object_id}")
            if result["ok"]:
                result["id"] = new_id
            return result

        source = self._objs[object_id]
        where = (np.array(source.position, dtype=float), source.orientation)
        before = json.loads(json.dumps(self.doc))
        paused, self._history_paused = self._history_paused, True
        try:
            result = self._mutate_doc(elsewhere, f"copy {object_id}")
            if result["ok"] and not _same_pose(self._objs[new_id], *where):
                pinned = self._mutate_doc(
                    lambda doc: self._set_world_pose(new_id, *where, insert=False),
                    f"copy {object_id}",
                )
                if not pinned["ok"]:
                    self.doc = before
                    self._build()
                    result = pinned
        finally:
            self._history_paused = paused
        if result["ok"]:
            self._record_state(f"copy {object_id}", before)
            result["id"] = new_id
        return result

    def export_object(self, object_id):
        """An object as a scene of its own, to paste into another scene.

        The live life of its subtree -- each object's create and the steps
        after it, in the log's order -- with the variables it uses through
        every formula and their limits, and what its groups did to it as one
        rigid step at the end, so the copy stands where the object stands. A
        step that would point outside it (a reparent onto a group not copied)
        is left out, and so is an expression set aside under a pinned value.
        A pattern's source comes inside a Collection named after it: a
        pattern needs a group to put its copies in.

        The answer's `scene` loads alone through `load_scene`, and `base_dir`
        is the folder its mesh paths are relative to; `import_fragment` takes
        both. A pattern's copy cannot be exported, as it cannot be copied.
        """
        try:
            src = self._spec(object_id)
        except KeyError as e:
            return {"ok": False, "error": e.args[0]}
        ids = {object_id} | {s["id"] for s in _walk_specs(src.get("children") or [])}
        events = []
        for event in self.doc.get("events") or []:
            if event.get("target") not in ids:
                continue
            if event.get("op") == "reparent" and event.get("parent") not in ids:
                continue
            out = json.loads(json.dumps({k: v for k, v in event.items() if k != "id"}))
            if out.get("op") == "create":
                if out.get("parent") not in ids:
                    out.pop("parent", None)
                    out.pop("branch", None)  # a branch is of the switch it is in
                out.pop("overridden", None)
            if "children" in out:
                out["children"] = [c for c in out["children"] if c in ids]
            events.append(out)
        top = object_id
        if any(
            e.get("op") in _PATTERN_OPS and e["target"] == object_id for e in events
        ):
            top = f"{object_id}_group"
            while top in ids:
                top += "_"
            label = self._objs[object_id].style.label or object_id
            for event in events:
                if event.get("op") == "create" and event["target"] == object_id:
                    event["parent"] = top
            events.insert(
                0,
                {
                    "op": "create",
                    "target": top,
                    "type": "Collection",
                    "style": {"label": label},
                },
            )

        # the variables it names, and those their formulas name, in order
        defined = self.doc.get("variables") or {}
        wanted, queue = set(), list(expressions.referenced_names(events))
        while queue:
            name = queue.pop()
            if name in defined and name not in wanted:
                wanted.add(name)
                queue.extend(expressions.referenced_names(defined[name]))
        bounds = self.doc.get("variable_bounds") or {}
        scene = {
            "version": DOC_VERSION,
            "variables": {n: v for n, v in defined.items() if n in wanted},
            "variable_bounds": {n: b for n, b in bounds.items() if n in wanted},
            "events": [{"id": f"e{i}", **e} for i, e in enumerate(events, 1)],
        }
        alone = MagpylibStudioSession(mesh_cache=self._mesh_cache)
        loaded = alone.load_scene(scene, self._base_dir)
        if not loaded["ok"]:
            return loaded

        # what its groups did to it, as one rigid step on the copy's top
        here, there = self._objs[object_id], alone._objs[object_id]
        turn = _last_turn(here) * _last_turn(there).inv()
        shift = np.atleast_2d(here.position)[-1] - turn.apply(
            np.atleast_2d(there.position)[-1]
        )
        steps = []
        if turn.magnitude() > 1e-12:
            steps.append(
                {
                    "op": "rotate_from_rotvec",
                    "rotvec": np.round(turn.as_rotvec(degrees=True), 9).tolist(),
                    "anchor": 0,
                }
            )
        if np.linalg.norm(shift) > 1e-12:
            steps.append({"op": "move", "displacement": np.round(shift, 12).tolist()})
        if steps:
            moved = alone._mutate_doc(
                lambda doc: [alone._append({"target": top, **step}) for step in steps],
                "place",
            )
            if not moved["ok"]:
                return moved
        return {
            "ok": True,
            "scene": json.loads(json.dumps(alone.doc)),
            "base_dir": self._base_dir,
            "id": top,
        }

    def import_fragment(self, fragment, parent=None, base_dir=None, origin=None):
        """Merge `fragment` -- a scene, as `export_object` writes one -- into
        this one under `parent` (a Collection's id, or the root), as one step
        to undo: `import_fragments` with one."""
        return self.import_fragments(
            [{"scene": fragment, "base_dir": base_dir}], parent, origin
        )

    def import_fragments(self, fragments, parent=None, origin=None):
        """Merge several copies -- `{"scene", "base_dir"}` each, as
        `export_object` writes them -- under `parent` (a Collection's id, or
        the root), as one step to undo and one rebuild: what a drop of
        several objects is.

        Their objects keep their ids where this scene's log has never used
        them and take new ones where it has. Their variables are their own,
        never this scene's: one whose name is taken here comes in renamed --
        `radius` as `radius_2` -- every formula naming it rewritten, unless an
        earlier import from the same `origin` made that very variable here
        (the same definition and limits), which it then shares rather than
        making a third; two copies in one call from one scene share theirs
        so. Mesh paths written from a copy's `base_dir` are rewritten to name
        the same files from this scene's folder. Variants stay behind.

        The answer names the objects put at `parent` (`ids`) and the
        variables renamed (`renamed`, old to new).
        """
        if parent is not None:
            try:
                if refused := self._no_room(parent):
                    return {"ok": False, "error": refused}
            except KeyError:
                return {"ok": False, "error": f"unknown object id {parent!r}"}
        plan = {"ids": set(), "variables": {}, "bounds": {}, "twins": {}}
        events, pasted, renamed = [], [], {}
        for item in fragments:
            made = self._fragment_events(
                item.get("scene"), item.get("base_dir"), parent, origin, plan
            )
            if not made["ok"]:
                return made
            events += made["events"]
            pasted += made["ids"]
            renamed.update(made["renamed"])

        def merge(doc):
            doc["variables"] = {**(doc.get("variables") or {}), **plan["variables"]}
            if plan["bounds"]:
                doc["variable_bounds"] = {
                    **(doc.get("variable_bounds") or {}),
                    **plan["bounds"],
                }
            for event in events:
                self._append(event)

        result = self._mutate_doc(merge, f"paste {', '.join(pasted)}")
        if not result["ok"]:
            return result
        self._twins.update(plan["twins"])
        return {**result, "ids": pasted, "renamed": renamed}

    def _fragment_events(self, fragment, base_dir, parent, origin, plan):
        """One copy's steps as this scene will hold them, its ids and its
        variables renamed against this scene and against what `plan` -- the
        copies before it in the same call -- has added already."""
        alone = MagpylibStudioSession(mesh_cache=self._mesh_cache)
        loaded = alone.load_scene(fragment, base_dir)
        if not loaded["ok"]:
            return loaded
        frag = alone.doc
        tops = [spec["id"] for spec in frag.get("objects") or []]

        # ids: kept where this log never used them, else new
        used = (
            {s["id"] for s, _ in self._iter_specs()}
            | _ids_in_log(self.doc.get("events") or [])
            | plan["ids"]
        )
        theirs = sorted(_ids_in_log(frag.get("events") or []))
        ids = {i: i for i in theirs if i not in used}
        for old in theirs:
            if old not in ids:
                ids[old] = self._unique_id(
                    old, taken={*ids.values(), *theirs, *plan["ids"]}
                )
        plan["ids"].update(ids.values())

        # variables: their own, renamed where the name is taken here
        mine = {**(self.doc.get("variables") or {}), **plan["variables"]}
        my_bounds = {**(self.doc.get("variable_bounds") or {}), **plan["bounds"]}
        their_vars = frag.get("variables") or {}
        their_bounds = frag.get("variable_bounds") or {}
        renames, added = {}, {}

        def renaming(value):
            for old, new in renames.items():
                value = expressions.renamed(value, old, new)
            return value

        def fresh(name):
            stem = re.sub(r"_\d+$", "", name) or name
            n = 2
            while (
                any(f"{stem}_{n}" in names for names in (mine, added, their_vars))
                or f"{stem}_{n}" in renames.values()
            ):
                n += 1
            return f"{stem}_{n}"

        for name in _dependency_order(their_vars):
            definition = renaming(their_vars[name])
            limits = their_bounds.get(name)
            twin = None
            if origin is not None:
                twin = plan["twins"].get((origin, name)) or self._twins.get(
                    (origin, name)
                )
            if (
                twin is not None
                and twin in mine
                and mine[twin] == definition
                and my_bounds.get(twin) == limits
            ):
                if twin != name:
                    renames[name] = twin
                continue
            final = name if name not in mine and name not in added else fresh(name)
            if final != name:
                renames[name] = final
            added[final] = definition
            plan["variables"][final] = definition
            if limits is not None:
                plan["bounds"][final] = limits
            if origin is not None:
                plan["twins"][(origin, name)] = final

        events = []
        for event in frag.get("events") or []:
            out = renaming(
                json.loads(json.dumps({k: v for k, v in event.items() if k != "id"}))
            )
            out["target"] = ids[out["target"]]
            if out.get("parent") is not None:
                out["parent"] = ids[out["parent"]]
            if out.get("children"):
                out["children"] = [ids[c] for c in out["children"]]
            if out.get("op") in ("create", "reparent") and out.get("parent") is None:
                # at their root, so at the paste's -- and in the branch it
                # shows, pasted into a switch, whatever branch it came from
                out.pop("parent", None)
                out.pop("branch", None)
                if parent is not None:
                    out["parent"] = parent
                    if (shown := self._shown_branch(parent)) is not None:
                        out["branch"] = shown
            events.append(out)
        _rebase_doc({"events": events}, base_dir, self._base_dir)
        return {
            "ok": True,
            "events": events,
            "ids": [ids[i] for i in tops],
            "renamed": renames,
        }

    def begin_interaction(self):
        """Group the edits that follow into one undo step, until
        `end_interaction`.

        A drag in the 3D view sets a pose every frame so that the field and
        the rest of the scene keep up with the pointer. Each one is a real
        edit — the event log coalesces them into a single step, but the undo
        stack would otherwise take one entry per frame, and a gesture the
        user made once would be a hundred things to undo.

        Beginning again closes anything left open, so a view that goes away
        mid-drag costs the grouping of that one gesture rather than the undo
        stack from then on.
        """
        self._interaction = False
        self._interaction_redo = list(self._redo)
        self._replay_frames = {}
        self._forget_gesture()
        return {"ok": True}

    def end_interaction(self):
        """Close the group opened by `begin_interaction`. Edits after this
        record their own undo steps again.

        A gesture that ends where it began leaves nothing behind. The first
        value of a drag records the state to come back to, so a slider taken
        somewhere and released at the value it started from would otherwise
        leave a step that undoes to what is already on screen — and would have
        thrown away the redo stack to put it there. Both go back.

        What a solve too slow for the steps left waiting is done here, in the
        gesture's step (`followed`).
        """
        said = None
        if self._solve_waiting:
            self._solve_waiting = False
            said = self._solve_again(at_rest=True)
        if self._interaction and self._undo and self._undo[-1]["doc"] == self.doc:
            self._undo.pop()
            self._redo = self._interaction_redo
        self._interaction = None
        self._interaction_redo = []
        self._forget_gesture()
        return {"ok": True, "not_followed": said} if said else None

    def apply_edits(self, edits, define=False):
        """Record what a 3D view's handles did.

        `edits` are the renderer's own records, one per object dragged, as its
        `objecttransform` event reports them: ``{"objectId", "position",
        "orientation", "shape": {"attr", "value"}, "polarization"}``, each but
        the id optional. A pose is one `set_transform`; a resize or an aim is
        a parameter, and where the parameter lives decides the method -- a
        ``style.`` one is a style edit.

        Here, not in each view's host, so that every view turns a drag into
        the same edits: the studio's panel does, and so will a notebook's
        widget. Several calls go as one step to undo (`apply_calls`): objects
        dragged together were one gesture -- and, if one of them is refused,
        none of them moves.
        """
        regions = [edit for edit in edits if "field_region" in edit]
        if regions:
            # a sensor's field region, its grips': the document's, not a
            # call, so not in the calls' step -- and dragged alone
            if len(regions) < len(edits):
                return {"ok": False, "error": "a field region is edited alone"}
            return self._set_field_regions(regions)
        edits = [self._kept_formula(edit) for edit in edits]
        calls = [call for edit in edits for call in _calls_for(edit)]
        made = []
        if define:
            # A bare variable's name typed where a number was -- `gap` for a
            # position's x -- that the document does not define yet is made
            # at the value it replaces, in that kind of unit, in the same
            # step. A name inside a longer expression is not: no value for
            # it follows from the number it replaces, and the edit is
            # refused by name as it always was.
            definitions = self._definitions_for(edits)
            made = [d["params"]["name"] for d in definitions]
            calls = [*definitions, *calls]
        ids = sorted({edit["objectId"] for edit in edits})
        self._moved(ids, carried=True)
        result = self.apply_calls(calls, f"edit {', '.join(ids)}")
        if made and result.get("ok"):
            result = {**result, "defined": made}
        return result

    def _written_as_formula(self, object_id, attr):
        """Whether the document writes `object_id`'s `attr` with a variable."""
        try:
            create = self._create_event(object_id)
        except KeyError:
            return False
        value = (create.get("params") or {}).get(attr)
        return bool(expressions.referenced_names([value]))

    def _kept_formula(self, edit):
        """`edit`, with a resize of pixels that a variable decides -- a grid
        over its `density` -- written as that formula stretched, not as the
        numbers the view sends: the resize changes how far apart the pixels
        are, not how many there are, and the numbers would take the density
        over with the spacing. Stretched from the formula as the gesture
        found it, since the view's `scale` and `about` are from where the
        drag began."""
        shape = edit.get("shape")
        if (
            not shape
            or shape.get("attr") != "pixel"
            or shape.get("scale") is None
            or shape.get("about") is None
        ):
            return edit
        object_id = edit["objectId"]
        start = self._pixels_at_start.get(object_id)
        if start is None:
            try:
                create = self._create_event(object_id)
            except KeyError:
                return edit  # refused by name with the rest of the edit
            start = json.loads(json.dumps(create.get("params", {}).get("pixel")))
            if self._interaction is not None:
                self._pixels_at_start[object_id] = start
        if not expressions.referenced_names([start]):
            return edit
        stretched = _stretched(start, shape["scale"], shape["about"])
        if stretched is None:
            return edit
        return {**edit, "shape": {**shape, "value": stretched}}

    def _with_definitions(self, definitions, call, label):
        """`call`, with the variables `definitions` make before it, as one
        step; the answer names what was made."""
        result = self.apply_calls([*definitions, call], label)
        if result.get("ok"):
            result = {**result, "defined": [d["params"]["name"] for d in definitions]}
        return result

    def _definitions_for(self, edits):
        """The `set_variable` calls that make the bare names `edits` use and
        the document lacks, each at the value it replaces -- see
        `apply_edits(define=True)`. The value is the field's as it is now,
        element for element, and the unit is the field's kind."""
        defined = self.doc.get("variables") or {}
        calls, seen = [], set()

        def consider(values, current, kind):
            for index, value in enumerate(
                np.atleast_1d(np.asarray(values, dtype=object))
            ):
                if not expressions.is_expression(value):
                    continue
                name = expressions.source_of(value).strip()
                if not name.isidentifier() or name in defined or name in seen:
                    continue
                now = np.atleast_1d(np.asarray(current, dtype=float))
                if index >= len(now) or not np.isfinite(now[index]):
                    continue
                seen.add(name)
                # a parameter of no known kind -- a magnetization, in A/m --
                # is made as a bare number; one of several kinds, in the
                # kind of its component
                at = (
                    (kind[index] if index < len(kind) else None)
                    if isinstance(kind, tuple)
                    else kind
                )
                params = {"name": name, "value": float(now[index])}
                if at:
                    params["unit"] = at
                calls.append({"method": "set_variable", "params": params})

        for edit in edits:
            object_id = edit["objectId"]
            obj = self._objs.get(object_id)
            if obj is None:
                continue
            pose = self.get_transform(object_id)
            if edit.get("position") is not None:
                consider(edit["position"], pose["position"], "length")
            if edit.get("orientation") is not None:
                consider(edit["orientation"], pose["orientation"], "angle")
            if edit.get("polarization") is not None:
                consider(
                    edit["polarization"], getattr(obj, "polarization", []), "field"
                )
            shape = edit.get("shape")
            if shape is not None and not shape["attr"].startswith("style."):
                attr = shape["attr"]
                kind = _PARAM_KINDS.get(attr)
                if attr == "dimension" and isinstance(
                    obj, magpy.magnet.CylinderSegment
                ):
                    # three lengths and two angles, as `_shown_param` shows them
                    kind = ("length", "length", "length", "angle", "angle")
                consider(shape["value"], getattr(obj, attr, []), kind)
        return calls

    def apply_calls(self, calls, label="edit"):
        """Several edits as one: all of them, one step to undo -- or, if any
        is refused, none of them, and what refused it in `error`.

        What a gesture needs. Several objects dragged together, or a pose and
        a size set together, were one thing the user did: half of it recorded
        is neither what they did nor what they had. `batch` is the other
        choice, for a caller that wants to keep what went through.

        `calls` are ``{"method", "params"}``, as `batch` takes them. One call
        goes as it is, and is recorded under its own name.
        """
        if not calls:
            return {"ok": True}
        if len(calls) == 1:
            (call,) = calls
            if call["method"] not in _BATCHABLE:
                return {
                    "ok": False,
                    "error": f"method {call['method']!r} not batchable",
                }
            return getattr(self, call["method"])(**call["params"])
        before = json.loads(json.dumps(self.doc))
        failed = None
        self._history_paused = True
        try:
            for call in calls:
                method = call["method"]
                if method not in _BATCHABLE:
                    failed = {"ok": False, "error": f"method {method!r} not batchable"}
                    break
                try:
                    result = getattr(self, method)(**(call.get("params") or {}))
                except Exception as e:  # noqa: BLE001 - reported, and undone
                    result = {"ok": False, "error": str(e)}
                if not result.get("ok", True):
                    failed = result
                    break
        finally:
            self._history_paused = False
        if failed is not None:
            if self.doc != before:
                self.doc = before
                self._build()
            return failed
        if self.doc != before:
            self._record_state(label, before)
        return {"ok": True}

    def set_visible(self, object_id, visible=True):
        """Show/hide an object in the 3D view. Implemented with magpylib's own
        style switches (`model3d.showdefault`, `path.show`) rather than by
        leaving the object out of the figure: the object still takes its slot
        in magpylib's colour sequence, so hiding one thing cannot recolour the
        others. Display only — hidden sources still contribute to the field.
        Hiding a Collection hides every leaf beneath it -- a sealed one
        among them, which is one object, its parts hidden with it."""
        spec = self._spec(object_id)
        leaves = [
            s
            for s, _ in self._iter_specs([spec])
            if s["type"] != "Collection" or s.get("parts")
        ]

        def mutate(doc):
            create = self._create_event(object_id)
            if visible:
                create.pop("visible", None)
            else:
                create["visible"] = False
            for leaf in leaves:
                event = self._create_event(leaf["id"])
                style = event.setdefault("style", {})
                if visible:
                    restore = event.pop("hidden_style", {})
                    for path in _HIDE_STYLE:
                        if path in restore:
                            style[path] = restore[path]
                        else:
                            style.pop(path, None)
                    if not style:  # shown as it was, not with an empty style
                        del event["style"]
                else:
                    if "hidden_style" not in event:
                        event["hidden_style"] = {
                            p: style[p] for p in _HIDE_STYLE if p in style
                        }
                    style.update(_HIDE_STYLE)

        state = "show" if visible else "hide"
        return self._mutate_doc(mutate, f"{state} {object_id}")

    def _no_room(self, parent):
        """Why `parent` cannot take an object of the scene, or None: it is no
        Collection, or a sealed one, made of parts and holding no objects."""
        spec = self._spec(parent)
        if spec["type"] != "Collection":
            return f"parent {parent!r} is not a Collection"
        if spec.get("parts"):
            return f"{parent!r} is sealed: it is made of parts and holds no objects"
        return None

    def _adopt_fresh(self, object_id, parent, branch=None):
        """`parent.add(child)` written in code (`scene.py`): a child nothing has
        happened to since it was made is created inside `parent` -- its create
        step, and its subtree's, move to the end of the log under the new
        parent, as if it had been made there -- and the answer says so
        (`fresh`). One with steps of its own is left alone and `fresh` is
        False: the caller reparents it, which keeps its pose as numbers.
        `branch` puts it in that branch of `parent`, a switch (`choose`)."""
        spec = self._spec(object_id)
        if parent is not None:
            family_ids = {s["id"] for s, _ in self._iter_specs([spec])}
            if parent in family_ids:
                return {
                    "ok": False,
                    "error": f"cannot move {object_id!r} into its own subtree",
                }
            if refused := self._no_room(parent):
                return {"ok": False, "error": refused}
        family = {s["id"] for s, _ in self._iter_specs([spec])}
        events = self.doc.get("events") or []
        creates = [
            i
            for i, e in enumerate(events)
            if e.get("op") == "create" and e.get("target") in family
        ]
        if not creates:
            return {"ok": False, "error": f"unknown object id {object_id!r}"}
        touched = any(
            e.get("op") != "create" and e.get("target") in family
            for e in events[creates[0] :]
        )
        if touched:
            return {"ok": True, "fresh": False}

        def mutate(doc):
            log = doc["events"]
            moved = [log[i] for i in creates]
            for i in reversed(creates):
                del log[i]
            first = {k: v for k, v in moved[0].items() if k not in ("parent", "branch")}
            if parent is not None:
                first["parent"] = parent
            if branch is not None:
                first["branch"] = branch
            log.extend([first, *moved[1:]])

        result = self._mutate_doc(mutate, f"adopt {object_id}")
        return {**result, "fresh": True} if result["ok"] else result

    def _adopt_into_branch(self, object_ids, switch, branch):
        """`versions.add("v3", *objects)` written in code: each object nothing
        has happened to since it was made is created in `branch` of `switch`
        (`_adopt_fresh`), all of them in one step. The answer lists those with
        steps of their own (`touched`), for the caller to move in."""
        fresh, touched = [], []
        events = self.doc.get("events") or []
        for object_id in object_ids:
            spec = self._spec(object_id)
            family = {s["id"] for s, _ in self._iter_specs([spec])}
            if switch in family:
                return {"ok": False, "error": f"cannot add {object_id!r} into itself"}
            first = next(
                (
                    i
                    for i, e in enumerate(events)
                    if e.get("op") == "create" and e.get("target") in family
                ),
                None,
            )
            if first is None:
                return {"ok": False, "error": f"unknown object id {object_id!r}"}
            moved = any(
                e.get("op") != "create" and e.get("target") in family
                for e in events[first:]
            )
            (touched if moved else fresh).append((object_id, family))
        if refused := self._no_room(switch):
            return {"ok": False, "error": refused}

        def mutate(doc):
            log = doc["events"]
            for _, family in fresh:
                at = [
                    i
                    for i, e in enumerate(log)
                    if e.get("op") == "create" and e.get("target") in family
                ]
                moved = [log[i] for i in at]
                for i in reversed(at):
                    del log[i]
                head = {
                    k: v for k, v in moved[0].items() if k not in ("parent", "branch")
                }
                log.extend([{**head, "parent": switch, "branch": branch}, *moved[1:]])

        if fresh:
            result = self._mutate_doc(mutate, f"add to {branch} of {switch}")
            if not result["ok"]:
                return result
        return {"ok": True, "touched": [object_id for object_id, _ in touched]}

    def _write_parts(self, object_id, parts, shared, dropped=(), hidden=False):
        """A sealed collection's parts, and the style they share, written as
        its data (`recording`, from what a scene function adds to it). The
        objects of the scene `dropped` into it stop being that, their steps
        going with them. `hidden`, its parts were all hidden: it is."""
        dropped = set(dropped)

        def mutate(doc):
            if dropped:
                doc["events"] = [
                    e for e in doc.get("events") or [] if e.get("target") not in dropped
                ]
            if dropped and doc.get("intended_overlaps"):
                doc["intended_overlaps"] = [
                    pair for pair in doc["intended_overlaps"] if not set(pair) & dropped
                ]
            create = self._create_event(object_id)
            create.pop("children", None)
            create["sealed"] = True
            create["parts"] = parts
            if shared:
                create["parts_style"] = shared
            else:
                create.pop("parts_style", None)
            if hidden:
                create.setdefault("style", {}).update(_HIDE_STYLE)

        return self._mutate_doc(mutate, f"seal {object_id}")

    def _write_solved(self, solved):
        """The bodies `solved` a solve by cells set the polarization of
        (`threejs.solved_by_cells`), written on their create steps in one
        (`recording`, from what a scene function was given)."""

        def mutate(doc):
            for object_id in solved:
                self._create_event(object_id)["solved_by"] = "cells"

        return self._mutate_doc(mutate, "set solved_by")

    def _rename_ids(self, renames):
        """Give objects other ids, every step that names them following: the
        names a scene function knows its objects by, once it has run
        (`recording`). Not a change to the scene, but recorded as one, before
        a build forgets its history."""

        def follow(object_id):
            return renames.get(object_id, object_id)

        def mutate(doc):
            for event in doc.get("events") or []:
                event["target"] = follow(event["target"])
                if event.get("parent") is not None:
                    event["parent"] = follow(event["parent"])
                if event.get("children"):
                    event["children"] = [follow(c) for c in event["children"]]
            if doc.get("field_regions"):
                doc["field_regions"] = {
                    follow(k): v for k, v in doc["field_regions"].items()
                }

        return self._mutate_doc(mutate, "name")

    def _rename_fresh(self, object_id, new_id):
        """Give an object another id, while nothing but its own create (and
        its children's) names it: `scene.name`. Later, an id is what every
        step refers to, and is not renamed."""
        self._spec(object_id)
        if any(s["id"] == new_id for s, _ in self._iter_specs()):
            return {"ok": False, "error": f"object id {new_id!r} already exists"}
        if not isinstance(new_id, str) or not new_id:
            return {"ok": False, "error": "an object id is a non-empty string"}
        events = self.doc.get("events") or []
        if any(
            e.get("op") != "create" and e.get("target") == object_id for e in events
        ):
            return {
                "ok": False,
                "error": f"{object_id!r} already has steps, so its id is what "
                f"they refer to: name it before anything else touches it",
            }

        def mutate(doc):
            taken = _ids_in_log(doc["events"])
            if new_id in taken:
                _retire_id(doc["events"], new_id, taken)
            for event in doc["events"]:
                if event.get("target") == object_id:
                    event["target"] = new_id
                if event.get("parent") == object_id:
                    event["parent"] = new_id
                if object_id in (event.get("children") or []):
                    event["children"] = [
                        new_id if c == object_id else c for c in event["children"]
                    ]

        return self._mutate_doc(mutate, f"name {object_id} {new_id}")

    def move_object(self, object_id, parent=None, branch=_SHOWN):
        """Reparent an object: into a Collection, or to the root
        (parent=None). Position and orientation in world coordinates are
        preserved across the move. Into a switch (`choose`) it goes into the
        branch the switch shows, unless `branch` names one, or is None for
        every one."""
        if branch is _SHOWN:
            branch = self._shown_branch(parent)
        elif branch is not None and parent not in self._switches:
            return {"ok": False, "error": f"{parent!r} is no switch to have branches"}
        spec = self._spec(object_id)
        if parent is not None:
            subtree_ids = {s["id"] for s, _ in self._iter_specs([spec])}
            if parent in subtree_ids:
                return {
                    "ok": False,
                    "error": f"cannot move {object_id!r} into its own subtree",
                }
            if refused := self._no_room(parent):
                return {"ok": False, "error": refused}
        obj = self._objs[object_id]
        world_pos = np.array(obj.position, dtype=float)
        world_rot = obj.orientation

        def mutate(doc):
            # Appended, not a rewrite of where the object was created: which
            # group transforms carried it depends on when it joined, and that
            # is exactly what the position in the log records.
            self._append(
                {
                    "op": "reparent",
                    "target": object_id,
                    "parent": parent,
                    **({"branch": branch} if branch is not None else {}),
                }
            )
            # At the end, with the reparent it belongs to: this is not an edit
            # to what the object is, it is what keeps it where it was while
            # its group changed underneath it.
            self._set_world_pose(object_id, world_pos, world_rot, insert=False)

        return self._mutate_doc(mutate, f"reparent {object_id}")

    def set_param(self, object_id, name, value, define=False):
        """Set a constructor parameter (position, dimension, polarization, …).
        A value may be an expression over the document's variables, on its own
        or inside a vector: `[0, 0, "=gap"]`. With `define`, a bare name the
        document lacks is made at the value it replaces, in the same step --
        see `apply_edits`."""
        self._spec(object_id)  # raise early on unknown id
        if define:
            made = self._definitions_for(
                [{"objectId": object_id, "shape": {"attr": name, "value": value}}]
            )
            if made:
                return self._with_definitions(
                    made,
                    {
                        "method": "set_param",
                        "params": {
                            "object_id": object_id,
                            "name": name,
                            "value": value,
                        },
                    },
                    f"set {object_id}.{name}",
                )

        def mutate(doc):
            # What an object *is* lives on its create event, so this edits
            # that rather than appending — see _create_event. Over an
            # expression, which it keeps: see _overwrite_param.
            create = self._create_event(object_id)
            _overwrite_param(create, name, expressions.normalized(value))

        return self._mutate_doc(mutate, f"set {object_id}.{name}")

    def followed(self, edit, from_host=True):
        """Run `edit`, a call that makes one edit, and what follows it, in its
        step: `follower`'s answer, or else, where a sheet in the scene keeps the
        part it was solved from and the edit changed what drives the solve, that
        solve again. What it could not do is in the answer, as `not_followed`.
        A host's calls come here (`rpc.handle`); what a script builds does not,
        step by step, and an undo comes back to a scene already whole. Edits from
        code reach a `follower` only `from_host`
        (docs/decisions.md#0048-the-engine-solves-a-sheet-again).
        """
        answer = self.follower if from_host else None
        if self._rollback is not None or not (answer or self._parted()):
            return edit()
        before = None if answer else self._solve_inputs()
        grouped = self._interaction is None
        if grouped:
            self.begin_interaction()
        said = None
        try:
            result = edit()
            if isinstance(result, dict) and not result.get("ok", True):
                return result
            if answer:
                said = self._answered(answer)
            elif self._solve_inputs() != before:
                said = self._solve_again(at_rest=grouped)
        finally:
            if grouped:
                self.end_interaction()
        if said and isinstance(result, dict):
            return {**result, "not_followed": said}
        return result

    def _answered(self, answer):
        """Set what `answer` returned, or say why not."""
        try:
            wanted = answer(self.objects_by_id()) or {}
            result = self.set_changed(wanted, "follow the edit")
        except Exception as error:  # noqa: BLE001 - said in the view, not lost
            return str(error)
        return None if result.get("ok", True) else result.get("error")

    def objects_by_id(self):
        """The objects listed, by id, as a view's `objects` gives them."""
        return {
            entry["id"]: self._objs[entry["id"]]
            for entry in self.list_objects(copies="count")
        }

    def set_changed(self, wanted, label="edit"):
        """`set_params` of what differs from what the objects hold."""
        changed = {}
        for key, params in wanted.items():
            obj = self._objs[key]
            differ = {
                name: _plain(value)
                for name, value in params.items()
                if not same_value(value, getattr(obj, name, None))
            }
            if differ:
                changed[key] = differ
        return self.set_params(changed, label) if changed else {"ok": True}

    def _parted(self):
        """The ids of the sheets that keep the part they were solved from, found
        once a build."""
        if self._parts is None:
            self._parts = [
                key
                for key, obj in self._objs.items()
                if threejs.is_charge_sheet(obj) and getattr(obj, "_part", None)
            ]
        return self._parts

    def _solve_units(self):
        """What a solve follows from, and the solves nothing here can do again,
        found once a build: what moves alone -- a source, a pattern's copies
        and those inside a copied group included, or a sealed collection as
        one, its parts keeping their places among themselves -- which of
        them are uniform fields, with no place, what they are made of as one
        join, and by id each sheet that keeps no part to solve again from
        (decision 0048) and each body a solve by cells set the polarization
        of (`threejs.solved_by_cells`), with what that solve made: the
        sheet's charges, the body's polarizations. An answer is not a cause:
        what a sheet or a solved body is made of leaves it out."""
        if self._units is None:
            unsolvable = {}
            answers = set()
            for key, obj in self._objs.items():
                if threejs.is_charge_sheet(obj) and not getattr(obj, "_part", None):
                    made = [obj.charge_densities]
                elif getattr(obj, "solved_by", None) in threejs._BY_CELLS and (
                    threejs.is_sealed(obj) or not isinstance(obj, magpy.Collection)
                ):
                    leaves = obj.sources_all if threejs.is_sealed(obj) else [obj]
                    answers.update(id(leaf) for leaf in leaves)
                    made = [getattr(leaf, "polarization", None) for leaf in leaves]
                else:
                    continue
                joined = hashlib.blake2b(digest_size=16)
                for value in made:
                    if value is not None:
                        joined.update(np.asarray(value, dtype=float).tobytes())
                unsolvable[key] = joined.digest()
            units, made = [], []
            for unit in _moving_alone(self.scene) if unsolvable else ():
                units.append(unit)
                leaves = unit.sources_all if threejs.is_sealed(unit) else [unit]
                made.append(type(unit).__name__.encode())
                for leaf in leaves:
                    made.extend(_made_of(leaf, id(leaf) in answers))
            fields = np.array([threejs.is_uniform_field(u) for u in units], dtype=bool)
            # what every unit is made of, and what every such solve made: each
            # answer is a cause of the others', and judged against its own
            digest = hashlib.blake2b(b"|".join(made), digest_size=16)
            for answer in unsolvable.values():
                digest.update(answer)
            # where each solve stands among them, its pose read with theirs
            index = {id(unit): i for i, unit in enumerate(units)}
            self._unit_of = {key: index.get(id(self._objs[key])) for key in unsolvable}
            self._units = (units, fields, digest.digest(), unsolvable)
        return self._units

    def _arrangement(self):
        """Where what drives a solve stands (`_solve_units`): each at the last
        step of its pose, its turn as a matrix, beside which are uniform
        fields and what they are made of."""
        units, fields, made, _ = self._solve_units()
        positions = np.empty((len(units), 3))
        turns = np.empty((len(units), 3, 3))
        for i, unit in enumerate(units):
            positions[i] = np.atleast_2d(unit.position)[-1]
            turn = unit.orientation
            turns[i] = (turn if turn.single else turn[-1]).as_matrix()
        return positions, turns, fields, made

    def _solved_from(self, key, arranged=None):
        """What a solve of `key`, a sheet or a body, follows from now: the
        arrangement (`_arrangement`), shared by every key it is read for, and
        where `key` stands in it -- the place and the turn it is seen from
        (`_seen`)."""
        positions, turns, fields, made = arranged or self._arrangement()
        i = self._unit_of.get(key)
        if i is not None:
            return made, positions, turns, fields, positions[i], turns[i]
        solved = self._objs[key]
        at = np.atleast_2d(solved.position)[-1]
        turn = (
            solved.orientation if solved.orientation.single else solved.orientation[-1]
        )
        return made, positions, turns, fields, at, turn.as_matrix()

    @staticmethod
    def _seen(solved):
        """Every source's pose in the frame of what was solved, from a
        `_solved_from`: R^T (p - at) and R^T M, a uniform field's place
        none. So moving or turning the whole assembly together changes
        nothing, and moving a magnet against it does (#89)."""
        _, positions, turns, fields, at, back = solved
        seen = (positions - at) @ back
        seen[fields] = 0.0
        return seen, np.einsum("ji,njk->nik", back, turns)

    @classmethod
    def _same_arrangement(cls, one, other, memo=None):
        """Whether two `_solved_from` say the same, to a nanometre and as
        close in a turn: a pose written in the document is rounded, and a
        turn's sign of zero is no change. Where what was solved stands where
        it stood, its frame is the world's, and the world's poses are
        compared -- once for every key that shares `memo`: a magnet dragged
        past a thousand bodies is one comparison, not a thousand."""
        if one is None or one[0] != other[0] or one[1].shape != other[1].shape:
            return False

        def close(a, b):  # np.allclose's answer, at a tenth of its cost
            return float(np.max(np.abs(a - b), initial=0.0)) <= 1e-9

        if not (close(one[4], other[4]) and close(one[5], other[5])):
            return all(
                close(a, b)
                for a, b in zip(cls._seen(one), cls._seen(other), strict=True)
            )
        pair = (id(one[1]), id(other[1]))
        if memo is not None and pair in memo:
            return memo[pair]
        placed = [np.where(each[3][:, None], 0.0, each[1]) for each in (one, other)]
        same = close(*placed) and close(one[2], other[2])
        if memo is not None:
            memo[pair] = same
        return same

    def stale_solves(self):
        """The solves nothing here can do again (`_solve_units`): sheets that
        keep no part, bodies solved by cells, whose sources stand otherwise
        than when they were solved -- solved for another arrangement.

        One is taken as solved for the scene as it began (`load_scene`,
        `forget_history`), as it was when it came in, and again whenever what
        the solve made is new -- solved again in a notebook, or typed in; an
        undo back to an earlier answer is judged by where that one was solved
        for. What another such solve made is a cause like any source. A
        pattern's copy of one is right only where its source was solved for.
        Put back as it was, one is right again."""
        if self._stale is None:
            known = getattr(self, "_solved_for", None)
            if known is None:
                known = self._solved_for = {}
            unsolvable = self._solve_units()[3]
            stale = []
            if unsolvable:
                arranged = self._arrangement()
                source_of = {c: s for s, made in self._derived.items() for c in made}
                memo = {}  # `_same_arrangement`'s, for this arrangement
                for key, answer in unsolvable.items():
                    now = self._solved_from(key, arranged)
                    base = source_of.get(key)
                    if base is not None:  # a copy: what its source was solved for
                        solved = known.get(base)
                        if solved is not None and not self._same_arrangement(
                            solved.get(answer), now, memo
                        ):
                            stale.append(key)
                        continue
                    # each answer it has held, with what it was solved for:
                    # an undo back to one is judged by its own
                    seen = known.setdefault(key, {})
                    if answer not in seen:
                        seen[answer] = now
                        if len(seen) > _ANSWERS_KEPT:  # the first one kept
                            del seen[list(seen)[1]]
                    elif not self._same_arrangement(seen[answer], now, memo):
                        stale.append(key)
            self._stale = stale
        return self._stale

    def _solve_inputs(self):
        """What a solve of the scene follows from: every source's pose and what
        it is made of, of a sheet its pose alone, since its charge is the answer.
        Equal, a solve would come to the same: a probe dragged, a colour set."""
        out = []
        for key, obj in self._objs.items():
            if isinstance(obj, magpy.Sensor) or (
                isinstance(obj, magpy.Collection) and not threejs.is_sealed(obj)
            ):
                continue
            out.append(key)
            out.append(np.asarray(obj.position).tobytes())
            out.append(obj.orientation.as_quat().tobytes())
            if not threejs.is_charge_sheet(obj):
                for name in (*_PARAM_ATTRS, "B"):
                    value = getattr(obj, name, None)
                    if value is not None:
                        out.append(np.asarray(value).tobytes())
        return out

    def _solve_again(self, at_rest):
        """Solve the scene's parts again, with every other source driving them,
        and put the answer on their sheets. A gesture's steps stop asking once
        they are slow, and for a model too large to keep a factorization of, and
        the end of the gesture does it (`end_interaction`). Returns why not."""
        ids = self._parted()
        size = sum(2 * len(self._objs[key].faces) for key in ids)
        if not at_rest and (self._slow_solves >= _SLOW_STEPS or size > _KEPT_UNKNOWNS):
            self._solve_waiting = True
            return None
        try:
            # at rest the view stands at the last step of the paths
            out, sheets = self._solved_at(
                None, (self._kept_solve or True) if size <= _KEPT_UNKNOWNS else False
            )
            info = out.face_charge_info
            self._kept_solve = out if size <= _KEPT_UNKNOWNS else None
            self._solves.append({**info, "solved_by": out.solved_by})
            if info["seconds"] > _SLOW_STEP:
                self._slow_solves += 1
            else:
                self._slow_solves = 0
            result = self.set_changed(
                {
                    key: {
                        "vertices": sheet.vertices,
                        "faces": sheet.faces,
                        "panels": sheet.panels,
                        "charge_densities": sheet.charge_densities,
                        "mean_polarization": sheet.mean_polarization,
                    }
                    for key, sheet in zip(ids, sheets, strict=True)
                },
                "solve again",
            )
        except Exception as error:  # noqa: BLE001 - said, and the edit stays
            return f"{type(error).__name__}: {error}"
        return None if result.get("ok", True) else result.get("error")

    def solve_at_start(self):
        """Solve the sheets that keep their part for the scene as it stands,
        at the last step of its paths, as the view at rest draws it: one
        solved elsewhere -- in a notebook, for another pose -- showed that
        solve until the first edit, and a run's last frame with it. Where a
        scene starts (`forget_history`), and not again for what it has been
        solved for, so a build and the view made of it solve once; not where
        a `follower` answers in place of the engine, nor where the level the
        sheets were solved at is not known (`set_solve_level`): solved again
        at another, a sheet solved right would change. Not one of the solves
        the next edit reports (`take_solves`). Returns why not, or None."""
        if (
            not self._parted()
            or self.follower is not None
            or self.doc.get("solve_level") is None
        ):
            return None
        inputs = self._solve_inputs()
        if inputs == getattr(self, "_started_for", None):
            return None
        self._started_for = inputs
        reported = len(self._solves)
        said = self._solve_again(at_rest=True)
        del self._solves[reported:]
        return said

    def _solved_at(self, step, reuse):
        """The parts solved again with every other source standing at `step`
        of its path -- the last for None: material-response solves one
        configuration, not a path. The result, to reuse, and its sheets in
        `_parted`'s order."""
        from magpylib_material_response import solve_face_charge

        ids = self._parted()
        drives = [
            _as_fixed(_at_step(obj, step))
            for key, obj in self._objs.items()
            if key not in ids
            and not isinstance(obj, magpy.Sensor)
            and (not isinstance(obj, magpy.Collection) or threejs.is_sealed(obj))
            and not _computes_no_field(obj)
        ]
        parts = [_at_step(self._objs[key].part, step) for key in ids]
        out = solve_face_charge(
            magpy.Collection(*parts, *drives),
            level=self.doc.get("solve_level"),
            reuse=reuse,
        )
        return out, out.sources_all[: len(parts)]

    def _frame_sheets(self, frame):
        """The sheets that keep their part, solved at `frame`'s step of a run
        (`_solved_at`), ``{id: sheet}``, dressed as the scene's -- none at the
        last step, which the scene's own sheets are solved at (`solve_at_start`,
        then each edit), nor where nothing moves, nor where a `follower`
        answers the edits in place of the engine. Kept for the run
        (`_animated`), each solve reusing the last one's factorization, as a
        drag's steps do, and so only up to `_KEPT_UNKNOWNS`. Past that, with
        a follower, or after a solve that fails, the run's frames keep the
        scene's sheets, and `frames_not_solved` says why."""
        ids = self._parted()
        steps = self.path_steps()
        if not ids or steps <= 1 or frame >= steps - 1:
            return {}
        kept = getattr(self, "_sheets_of_frames", None)
        if kept is None or kept[0] is not self._animated:
            # the run, its sheets by frame, and [the solve to reuse, why not, told]
            kept = self._sheets_of_frames = (self._animated, {}, [None, None, False])
            size = sum(2 * len(self._objs[key].faces) for key in ids)
            if self.follower is not None:
                kept[2][1] = (
                    "follow_edits answers the solves in place of the engine: the "
                    "run's frames show its answer at the last step"
                )
            elif size > _KEPT_UNKNOWNS:
                kept[2][1] = (
                    f"{size} unknowns, more than {_KEPT_UNKNOWNS}: the run's "
                    "frames show the solve at its last step"
                )
        if frame in kept[1] or kept[2][1] is not None:
            return kept[1].get(frame, {})
        try:
            out, sheets = self._solved_at(max(0, frame), kept[2][0] or True)
        except Exception as error:  # noqa: BLE001 - said, and the frames go on
            kept[2][1] = (
                f"{type(error).__name__}: {error}; the run's frames show the "
                "solve at its last step"
            )
            return {}
        kept[2][0] = out
        made = {}
        for key, sheet in zip(ids, sheets, strict=True):
            for path, value in _style_values(self._objs[key]).items():
                sheet.style.set(path, _style_arg(path, value))
            made[key] = sheet
        kept[1][frame] = made
        return made

    def frames_not_solved(self):
        """Why the run's frames show the scene's sheets rather than ones
        solved at their own step (`_frame_sheets`), once a run: None where
        they are solved, or it has been said."""
        kept = getattr(self, "_sheets_of_frames", None)
        if kept is None or kept[2][1] is None or kept[2][2]:
            return None
        kept[2][2] = True
        return kept[2][1]

    def take_solves(self):
        """What the solves since the last asked came to, each as
        `face_charge_info` says it, with what it was solved by."""
        solves, self._solves = self._solves, []
        return solves

    def set_solve_level(self, level=None):
        """The level a sheet is solved again at (`solve_face_charge`): the level
        its first solve took, which a result says and a sheet built by hand does
        not. None is that function's own default."""

        def mutate(doc):
            if level is None:
                doc.pop("solve_level", None)
            else:
                doc["solve_level"] = int(level)

        return self._mutate_doc(mutate, "solve level")

    def set_params(self, wanted, label="edit"):
        """Set several parameters of several objects, `wanted` being ``{id:
        {name: value}}``, as one step and one build -- a sheet's new mesh and
        its new charge, which apart would each be refused for not fitting the
        other. Where all that changes is what a solve gives on the mesh it
        had, nothing is built: on the U-core at level 3, a third of the time
        of a drag's step that solves again went on building the document."""
        for object_id in wanted:
            self._spec(object_id)  # raise early on unknown id
        self._moved(set(wanted))
        if all(
            set(params) <= _SOLVED_ARRAYS
            and type_name(type(self._objs[key])) in _EXTERNAL_TYPES
            for key, params in wanted.items()
        ):
            return self._solved_again(wanted, label)
        self._recharged -= set(wanted)

        def mutate(doc):
            for object_id, params in wanted.items():
                create = self._create_event(object_id)
                for name, value in params.items():
                    _overwrite_param(create, name, expressions.normalized(value))

        return self._mutate_doc(mutate, label)

    def _solved_again(self, wanted, label):
        """`set_params` for the arrays a solve gives on a sheet's mesh: written
        in the document and on the live sheets, which keep the colour level
        they were drawn at, so that a drag shows the charge change."""
        # the state to undo to, where the gesture has none yet
        snapshot = None if self._interaction else json.loads(json.dumps(self.doc))
        self._recharged.update(wanted)
        for object_id, params in wanted.items():
            self._create_event(object_id)["params"].update(params)
            sheet = self._objs[object_id]
            level = sheet.style.charge.level
            # set by the constructor alone, and set back by a new charge: the
            # part it was solved from is the part of this one too
            mean = params.get("mean_polarization", sheet._mean)
            part = getattr(sheet, "_part", None)
            sheet.charge_densities = params.get(
                "charge_densities", sheet.charge_densities
            )
            sheet.style.charge.level = level
            sheet._mean = None if mean is None else np.asarray(mean, float).reshape(3)
            sheet._part = part
        self._animated = None  # the captured run is of a scene that no longer is
        self._stale = None  # new charges: `stale_solves` again
        if self._units is not None and set(wanted) & set(self._units[3]):
            self._units = None  # an answer of a solve not done here
        if snapshot is not None:
            self._record_state(label, snapshot)
        self._changed()  # as a build would have: `_whole_since` redraws it
        return {"ok": True}

    def reset_style(self, object_id, path=None):
        """Reset one style path (or all styles) to defaults by dropping it
        from the doc and rebuilding — the property tree has no unset."""
        spec = self._spec(object_id)
        layer = spec.get("parts_style") or {}
        if path is not None and path not in spec.get("style", {}) and path not in layer:
            return {
                "ok": False,
                "error": f"style path {path!r} is not set on {object_id!r}",
            }

        def mutate(doc):
            create = self._create_event(object_id)
            if path is None:
                create.pop("style", None)
                create.pop("parts_style", None)
            elif path in (create.get("parts_style") or {}):
                # a sealed collection's parts take their own back
                del create["parts_style"][path]
                if not create["parts_style"]:
                    del create["parts_style"]
            else:
                del create["style"][path]

        return self._mutate_doc(mutate, f"reset {object_id} {path or 'style'}")

    def load_scene(self, scene, base_dir=None):
        """Open `scene` as the document, and start the undo history there: a
        load is where a scene begins, not an edit of what was open, so the
        first undo after it takes back the first edit, never the scene. For
        a replacement that *is* an edit -- the script tab's save, a reset --
        see `_replace`, which keeps the step.

        `scene` is a document dict or a path to a JSON file containing one.
        (Script -> document is deferred by design.) Its sheets are taken as
        solved for it as it stands, not solved again: what they were solved
        for is not saved
        (docs/decisions.md#0052-a-solve-that-cannot-be-done-again-is-said-out-of-date).
        """
        # what its solves were solved for: this scene's, or, refused, the
        # scene's that stays
        kept, self._solved_for = getattr(self, "_solved_for", None), {}
        result = self._replace(scene, base_dir, "load scene")
        if result["ok"]:
            self.forget_history(solve=False)
        else:
            self._solved_for, self._stale = kept, None
        return result

    def replace_scene(self, scene, base_dir=None, label="replace scene"):
        """Replace the document with `scene` as one step to undo, named
        `label`: a Revert to the file, or the file changed on disk, where what
        the scene held is one undo away rather than gone. `load_scene` is for
        opening, which starts the history instead."""
        return self._replace(scene, base_dir, label)

    def _replace(self, scene, base_dir, label):
        """Replace the whole document with `scene`, as one step labelled
        `label` to undo.

        A host with its own filesystem access should pass the dict: reading
        the file here only works where this process can open() it, which is
        not everywhere a document can live. It should pass `base_dir` with
        it — the directory the document was read from, which is what a
        relative mesh path is relative to. Passing the *path* fills it in;
        passing the dict cannot, which is why the parameter exists.

        Versions: older documents (including every one written before the
        field existed) are migrated; a newer one is refused, because reading
        it with this engine's vocabulary and saving it back would drop
        whatever it added. See DOC_VERSION.
        """
        if isinstance(scene, str):
            base_dir = base_dir or os.path.dirname(os.path.abspath(scene))
            try:
                with open(scene, encoding="utf-8") as f:
                    scene = json.load(f)
            except (OSError, json.JSONDecodeError) as e:
                return {"ok": False, "error": str(e)}
        # The version is read before anything else is looked at, because a
        # format we do not know may not spell the rest of it the way we expect
        # — "written by a newer version" is the useful thing to say, and
        # "not a scene document" would be a lie.
        version = scene.get("version") if isinstance(scene, dict) else None
        if isinstance(version, int) and version > DOC_VERSION:
            return {
                "ok": False,
                "error": f"this scene was written by a newer magpylib-studio "
                f"(document version {version}); this one reads up to "
                f"version {DOC_VERSION}",
            }
        # A document says what it holds: since both keys are optional and an
        # empty scene is legal, something with neither is not an empty scene,
        # it is not a scene — and loading it as one would quietly wipe this.
        if not isinstance(scene, dict) or not {"objects", "events"} & set(scene):
            return {
                "ok": False,
                "error": "not a scene document: expected 'objects' or 'events'. "
                "A scene is made in the studio, or in Python with "
                "magpylib_studio.build.Scene and saved with s.save(path)",
            }
        if "variants" in scene:
            problem = _variants_problem(scene["variants"])
            if problem:
                return {
                    "ok": False,
                    "error": f"not a scene this one can read: {problem}",
                }

        said = []

        def mutate(doc):
            self.doc = _migrate_events(json.loads(json.dumps(scene)))
            said[:] = _applied_field_as_source(self.doc)
            self.doc = _canonical(self.doc)
            _retire_reused_ids(self.doc)
            # A mesh source that arrived without a hash gets one now, while
            # the file it names is in front of us: a hand-written document,
            # or one parsed back from a script, which has no way to say what
            # was in the file. Only the missing ones — a hash already in the
            # document is the baseline the *next* open compares against, and
            # replacing it with what the file says today is exactly how a
            # changed part would go unnoticed.
            for event in self.doc.get("events") or []:
                if event.get("op") != "create":
                    continue
                stamped = self._stamped_mesh_source(event.get("params"))
                if stamped is not event.get("params"):
                    event["params"] = stamped

        # After the guards, never before them: a load that is *refused* must
        # leave nothing behind, and this used to repoint the base directory of
        # the document that stayed open — whose relative mesh paths then
        # resolved somewhere else on the next rebuild. Restored on failure for
        # the same reason, since the build can still fall over below.
        previous_base = self._base_dir
        if base_dir is not None:
            self._base_dir = base_dir
        result = self._mutate_doc(mutate, label, tolerant=True)
        if not result["ok"]:
            self._base_dir = previous_base
        elif said:
            result["warnings"] = [*result.get("warnings", []), *said]
        return result

    def load_script(self, path, scene=0, timeout=None):
        """Import an existing magpylib script by EXECUTING it (same trust as
        the user running it), in a process of its own (`runner`). Every
        show() call the script makes is captured as a scene candidate (that
        is what its author considered "the scene"), plus an "all script
        objects" fallback when it differs. Loads candidate `scene` (default:
        the first show() call); the rest stay cached for load_captured().
        Parametric structure flattens."""
        result = self._run_script("import", path, None, timeout)
        if not result["ok"]:
            return result
        self._captured_scenes = result["candidates"]
        return self.load_captured(scene)

    def _run_script(self, mode, path, base_dir, timeout=None):
        """Run a script in a process of its own (`runner`), in its folder,
        with this interpreter, and take what it hands back: a script that
        loops for ever, ends its process or changes magpylib's defaults
        takes that process with it, not the engine and every scene it
        holds. The meshes resolved here go with it and come back with what
        it resolved, so a part is checked once."""
        import pickle
        import subprocess
        import sys
        import tempfile

        folder = os.path.dirname(os.path.abspath(path))
        seconds = timeout or SCRIPT_SECONDS
        with tempfile.TemporaryDirectory() as scratch:
            carried = os.path.join(scratch, "meshes.pickle")
            # What a file was read for: the costly checks. A hull or a
            # superquadric is made again in milliseconds, and not carried.
            with open(carried, "wb") as f:
                pickle.dump(
                    {k: v for k, v in self._mesh_cache.items() if k[0] == "file"}, f
                )
            try:
                done = subprocess.run(  # noqa: S603 - this interpreter, our module
                    [
                        sys.executable,
                        "-m",
                        "magpylib_studio.runner",
                        mode,
                        str(path),
                        base_dir or "",
                        carried,
                    ],
                    cwd=base_dir or folder,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    timeout=seconds,
                    check=False,
                    text=True,
                )
            except subprocess.TimeoutExpired:
                return {
                    "ok": False,
                    "error": f"the script was still running after {seconds} s, "
                    "and was stopped",
                }
            answers = [
                line[len(RUNNER_ANSWER) :]
                for line in done.stdout.splitlines()
                if line.startswith(RUNNER_ANSWER)
            ]
            try:
                result = json.loads(answers[-1])
            except (IndexError, json.JSONDecodeError):
                return {
                    "ok": False,
                    "error": f"the script ended its process (exit code "
                    f"{done.returncode}) before it handed back a scene",
                }
            try:
                with open(carried, "rb") as f:
                    resolved = pickle.load(f)  # noqa: S301 - written by our runner
            except (OSError, pickle.UnpicklingError, EOFError):
                resolved = {}
        for key, value in resolved.items():
            if key not in self._mesh_cache:
                meshes._remember(self._mesh_cache, key, value)
        return result

    def load_captured(self, scene=0):
        """Load one of the scene candidates cached by the last load_script."""
        if not self._captured_scenes:
            return {"ok": False, "error": "no imported scenes; run load_script first"}
        if not 0 <= scene < len(self._captured_scenes):
            return {
                "ok": False,
                "error": f"scene must be 0..{len(self._captured_scenes) - 1}",
            }
        entry = self._captured_scenes[scene]
        result = self.load_scene(
            json.loads(json.dumps(entry["doc"])), base_dir=entry.get("base_dir")
        )
        if result["ok"]:
            result["scene"] = scene
            result["scenes"] = [c["label"] for c in self._captured_scenes]
            if entry["warnings"]:
                result["warnings"] = entry["warnings"]
        return result

    def apply_builder_script(self, path, timeout=None):
        """Replace the scene with the one a builder script builds: what saving
        the script tab does (`docs/roadmap.md` R1).

        The script is run, as `load_script` runs one, and the `Scene` it left
        is the new document, in one undo step. Nothing is read back: builder
        code is executed through the operations the panel uses, so a number
        edited in the tab and saved changes that number and keeps every
        variable, formula and pattern.

        What it is compared with is the open scene built again from its own
        tab (`build.rebuilt`), not the open scene itself:

        - the same scene: nothing changes and no undo step is added
          (`unchanged`), so a reflexive save costs nothing, whatever the tab
          could or could not say;
        - a different one, while the tab does not build the open scene back
          exactly: refused, naming the first line that differs. The edit
          would carry each such difference with it, and nobody made those --
          a save changes what it was asked to and nothing else.

        Refused as well, with the scene left as it was: a script that raises
        (with the line it raised at, `line`); one that builds no `Scene`, or
        more than one; and plain magpylib, which would come back flattened.
        Importing that is `load_script`, asked for by name, never something a
        save does.

        What no builder call writes -- an expression a resize set aside, a
        step that no longer applies -- is named at the top of the tab, does
        not survive a save that changes something, and `warnings` names it.
        A relative mesh path means what it does in the document: relative to
        the scene's directory, not the script's or the engine's.
        """
        from magpylib_studio import build

        edited = self._builder_scene(path, timeout)
        if not edited["ok"]:
            return edited
        edited = edited["session"]
        unchecked = None
        try:
            rendered = build.rebuilt(self)
        except Exception as e:  # noqa: BLE001 - nothing to compare with, not a refusal
            rendered, unchecked = None, f"{type(e).__name__}: {e}"
        if rendered is not None:
            if _said(edited.to_dict()) == _said(rendered.to_dict()):
                return {"ok": True, "unchanged": True}
            drift = _drift(build.script_of(self), build.script_of(rendered))
            if drift:
                return {
                    "ok": False,
                    "error": "the script tab does not build this scene back "
                    f"exactly -- it differs at `{drift.strip()}` -- so saving it would "
                    "change more than you edited. Make this change in the panel",
                }
        lost = build.not_written(self)
        # Keys this engine does not know were carried rather than dropped when
        # the document was opened; no script can say them, so none takes them.
        written = json.loads(json.dumps(edited.to_dict()))
        for key, value in self.doc.items():
            if key not in _DOC_KEYS:
                written[key] = json.loads(json.dumps(value))
        # The script says where each step goes. A rolled-back history would
        # put them at its bar instead (`_reposition_for_rollback`): ahead of
        # the objects they move, as often as not.
        rollback, self._rollback = self._rollback, None
        result = self._replace(written, None, "apply builder script")
        if not result["ok"]:
            if rollback is not None:
                self._rollback = rollback
                self._build()
            return result
        warnings = [f"not kept, as no builder call writes it: {what}" for what in lost]
        if unchecked:
            warnings.append(
                "the open scene could not be built from its own script "
                f"({unchecked}), so what the save kept was not checked"
            )
        if warnings:
            result["warnings"] = warnings
        return result

    def _builder_scene(self, path, timeout=None):
        """Run a builder script for the one scene it builds, as
        {"ok": True, "session": ...}, or the refusal to report. It runs in a
        process of its own (`runner`); the document it hands back is opened
        here."""
        result = self._run_script("builder", path, self._base_dir, timeout)
        if not result["ok"]:
            return result
        edited = MagpylibStudioSession(mesh_cache=self._mesh_cache)
        opened = edited.load_scene(result["doc"], self._base_dir)
        if not opened["ok"]:
            return opened
        return {"ok": True, "session": edited}

    def list_examples(self):
        """The built-in scenes. Each leans on a different feature, which is
        the point of having more than one: an example is the shortest
        documentation there is."""
        from magpylib_studio.examples import GALLERY

        return {
            "examples": [
                {"name": key, "label": e.title, "description": e.summary}
                for key, e in GALLERY.items()
            ]
        }

    def load_example(self, name="halbach", base_dir=None):
        """Load one of the built-in scenes; see list_examples(). `base_dir` is
        the folder a mesh added later is looked for in, as for load_scene."""
        # a scene function is built on this module: imported here
        from magpylib_studio.examples import EXAMPLES, GALLERY

        if name not in EXAMPLES:
            return {
                "ok": False,
                "error": f"unknown example {name!r}; try one of {sorted(GALLERY)}",
            }
        return self.load_scene(EXAMPLES[name].document(), base_dir)

    def clear_scene(self):
        """Empty the document: every object, every step and every variable.

        The variables go with the objects rather than outliving them, because
        what they parameterise is gone — and a variable nothing refers to
        cannot be removed by name while anything still does, so leaving them
        would leave a scene that reads as empty and a sidebar that does not.
        Undo brings the whole document back: an edit, not a load.
        """
        return self._replace({"objects": []}, None, "clear scene")

    def batch(self, operations):
        """Apply several mutating operations in one call, e.g.
        [{"method": "add_object", "params": {...}}, ...]. Continues past
        failures; per-operation results let the caller fix and retry.
        One undo step for the whole batch."""
        before = json.loads(json.dumps(self.doc))
        self._history_paused = True
        try:
            results = []
            for op in operations:
                method = op.get("method")
                params = op.get("params") or {}
                if method not in _BATCHABLE:
                    results.append(
                        {"ok": False, "error": f"method {method!r} not batchable"}
                    )
                    continue
                try:
                    results.append(getattr(self, method)(**params))
                except Exception as e:  # noqa: BLE001 - keep going, report per op
                    results.append({"ok": False, "error": str(e)})
        finally:
            self._history_paused = False
        if any(r["ok"] for r in results):  # something changed -> one undo step
            self._record_state(f"batch ({len(operations)} ops)", before)
        return {"ok": all(r["ok"] for r in results), "results": results}

    # --- undo / redo -------------------------------------------------------
    def undo(self, steps=1):
        """Step back through the in-session history (git stays the durable
        history; this is for quick reverts of slider drags / LLM edits)."""
        for _ in range(steps):
            if not self._undo:
                return {"ok": False, "error": "nothing to undo"}
            entry = self._undo.pop()
            self._redo.append(
                {"label": entry["label"], "doc": json.loads(json.dumps(self.doc))}
            )
            self.doc = entry["doc"]
            self._build()  # snapshots built before, so this cannot fail
        return {"ok": True}

    def forget_history(self, solve=True):
        """Start the undo history here: what is in the document now is where
        undo stops. `load_scene` does this itself; this is for a host that
        arrives at its starting point another way -- a scene function's
        build, a notebook view taking a session it did not make. It is also
        where a solve that cannot be done again is taken as right
        (`stale_solves`), and where the sheets that keep their part are solved
        for it (`solve_at_start`), unless `solve` is False: a scene loaded,
        taken as solved as it stands. Returns why they could not be, or
        None."""
        said = self.solve_at_start() if solve else None
        self._undo = []
        self._redo = []
        # the sheets not known yet, as solved for the scene now: one known --
        # a second view on the same scene -- keeps what it was solved for
        self._stale = None
        self.stale_solves()
        return said

    def restore(self, doc):
        """Put the document back to `doc`, a snapshot of this session's own,
        as one step to undo: a view's reset to where its editing started.
        Where the document lives stays known, so a mesh path still resolves."""
        return self._replace(json.loads(json.dumps(doc)), self._base_dir, "reset")

    def redo(self, steps=1):
        for _ in range(steps):
            if not self._redo:
                return {"ok": False, "error": "nothing to redo"}
            entry = self._redo.pop()
            self._undo.append(
                {"label": entry["label"], "doc": json.loads(json.dumps(self.doc))}
            )
            self.doc = entry["doc"]
            self._build()
        return {"ok": True}

    def get_history(self):
        """The session timeline: entry 0 is the initial state, entry i the
        state after the i-th change; `current` is where the scene sits now
        (entries after it are redoable)."""
        labels = [e["label"] for e in self._undo]
        labels += [e["label"] for e in reversed(self._redo)]
        return {
            "entries": [{"index": 0, "label": "Initial state"}]
            + [{"index": i + 1, "label": label} for i, label in enumerate(labels)],
            "current": len(self._undo),
            "undo": [e["label"] for e in self._undo],
            "redo": [e["label"] for e in self._redo],
        }

    # --- variables ---------------------------------------------------------
    def _spent_sources(self, sources):
        """`sources` from the first one nothing later overrules.

        Everything up to the last outright write in numbers is answered by it:
        it replays, and is then overwritten. Shared by everything that has to
        tell what a variable still decides from what it merely still says.
        """
        spent = [
            index
            for index, source in enumerate(sources)
            if isinstance(source, dict)
            and source.get("op") in _ABSOLUTE_OPS
            and not expressions.contains_expression(source)
        ]
        return sources[spent[-1] + 1 :] if spent else sources

    def _object_sources(self, spec, events_of=None):
        """One object's values, grouped by the field they decide, with what a
        later step overrules already dropped. `events_of` (`_events_of`) from
        a caller asking this of every object."""
        events_of = self._events_of() if events_of is None else events_of
        mine = events_of.get(spec["id"], [])
        params = dict(spec.get("params") or {})
        out = {}
        for field, (keys, ops) in _DRAG_WRITES.items():
            out[field] = self._spent_sources(
                [params.pop(key, None) for key in keys]
                + [e for e in mine if e.get("op") in ops]
            )
        # Everything else an object is made of is never overruled by a step:
        # it *is* the object, and editing it edits the create.
        out[None] = list(params.values())
        return out

    def _waiting_variables(self):
        """What reads each variable in the branches out of the scene
        (`_set_aside`): `{name: [{choice: value, ...}, ...]}`, each the values
        of the choices that, all holding, bring a reader in -- a switch in a
        branch of another waits for both."""
        events_of = self._events_of()
        found = {}
        for spec, _ in self._iter_specs():
            if spec["id"] not in self._absent:
                continue
            names = set()
            for sources in self._object_sources(spec, events_of).values():
                names |= set(expressions.referenced_names(sources))
            names |= set(
                expressions.referenced_names(
                    [
                        e
                        for e in events_of.get(spec["id"], [])
                        if e.get("op") != "create"
                    ]
                )
            )
            # every branch it is held in, out to the root
            needs = {}
            for each in [spec["id"], *self._ancestors(spec["id"])]:
                switch = self._parents.get(each)
                if each in self._branches and switch in self._switches:
                    written = self._switches[switch][0]
                    choice = ", ".join(expressions.referenced_names([written]))
                    needs.setdefault(choice, str(self._branches[each]))
            if not needs:
                continue
            for name in names:
                alternatives = found.setdefault(name, [])
                if needs not in alternatives:
                    alternatives.append(needs)
        return found

    def _live_variable_names(self):
        """Every variable that still reaches something the scene is built from.

        A name can be written all over a document and decide nothing. The
        create step holding `=gap / 2` is still there after a drag pins the
        position outright — replayed, then overwritten — so counting the text
        would call that variable live for ever, which is the one thing a view
        must not say about a slider that no longer moves anything.
        """
        live = set()
        events_of = self._events_of()
        for spec, _ in self._iter_specs():
            if spec["id"] in self._absent:
                continue  # a branch no switch chooses: moving it shows nothing
            for sources in self._object_sources(spec, events_of).values():
                live |= set(expressions.referenced_names(sources))
        # The steps themselves: counts, pitches, angles. A create's parameters
        # are the object's own and were read above; the ops that write a pose
        # were read with the field they write, overruling and all.
        # What a switch chooses by decides which branch is in the scene.
        live |= set(
            expressions.referenced_names(
                [written for written, _ in self._switches.values()]
            )
        )
        written = {op for _, ops in _DRAG_WRITES.values() for op in ops}
        live |= set(
            expressions.referenced_names(
                [
                    event
                    for event in (self.doc.get("events") or [])
                    if event.get("op") not in written
                    and event.get("op") != "create"
                    and event.get("target") not in self._absent
                ]
            )
        )
        # A variable written in terms of another keeps that one alive — but
        # only while it is alive itself, so this runs to a fixed point rather
        # than in one pass.
        variables = self.doc.get("variables") or {}
        while True:
            grown = live | {
                referenced
                for name in live
                for referenced in expressions.referenced_names([variables.get(name)])
            }
            if grown == live:
                return live
            live = grown

    def _shadowed_variable_sources(self):
        """Per variable, where its expression is being overruled and by what.

        This is the answer to "why does my slider do nothing": not that the
        variable is gone — it is still written in the create step — but that a
        later step states the same field outright and wins on replay. Those
        entries name the `events` in the way.

        Or that a value was written over it in the create step itself, and
        the expression set aside (see _overwrite_param). Those entries carry
        it as `overridden`, and name the parameter as their field.
        """
        events_of = self._events_of()
        out = {}
        for spec, _ in self._iter_specs():
            params = spec.get("params") or {}
            for param, was in (spec.get("overridden") or {}).items():
                # only what the value now there no longer names: a vector
                # written over in one place still follows the rest of it
                now = set(expressions.referenced_names([params.get(param)]))
                for name in expressions.referenced_names([was]):
                    if name not in now:
                        out.setdefault(name, []).append(
                            {"object_id": spec["id"], "field": param, "overridden": was}
                        )
            mine = events_of.get(spec["id"], [])
            for field, (keys, ops) in _DRAG_WRITES.items():
                names = expressions.referenced_names([params.get(key) for key in keys])
                shadows = [
                    e
                    for e in mine
                    if e.get("op") in ops
                    and e.get("op") in _ABSOLUTE_OPS
                    and not expressions.contains_expression(e)
                ]
                if not names or not shadows:
                    continue
                for name in names:
                    out.setdefault(name, []).append(
                        {
                            "object_id": spec["id"],
                            "field": field,
                            "events": [e["id"] for e in shadows],
                        }
                    )
        return out

    def get_variables(self):
        """The document's variables, as written, as resolved, and as heeded.

        `inert` marks one nothing in the scene follows any more, and
        `shadowed` says where it is being overruled, by which steps or by
        which value written over it — enough for a view to explain a slider
        that moves nothing, and to offer the way back. See `restore_variable`.
        `waits` says what a branch out of the scene that reads it waits for,
        `[{"choice": "version", "values": ["v1"]}]` (`choose`): set now, it
        is what that branch has when it is chosen.

        A scene with variants lists them too, `variants`, each a variable's
        value by its name, and says which one the variables are in now,
        `variant`: of those whose values all hold, the one naming the most,
        or None once a slider has moved off them -- and `unusable`, each variant that cannot be
        used as the scene stands, with why. See `use_variant`.
        """
        variables = self.doc.get("variables") or {}
        bounds = self.doc.get("variable_bounds") or {}
        live = self._live_variable_names()
        shadowed = self._shadowed_variable_sources()
        waits = self._waiting_variables()
        model = units.model_unit(self.doc)
        field = units.field_unit(self.doc)

        def shown(name):
            view = units.shown((bounds.get(name) or {}).get("unit"), model, field)
            return {"shown": view} if view else {}

        listing = {
            "model_unit": model,
            "field_unit": field,
            "variables": [
                {
                    "name": name,
                    "expression": value,
                    "value": self._vars.get(name),
                    **({"bounds": bounds[name]} if name in bounds else {}),
                    **shown(name),
                    **({"inert": True} if name not in live else {}),
                    **({"shadowed": shadowed[name]} if name in shadowed else {}),
                    **(
                        {"waits": waits[name]}
                        if name not in live and name in waits
                        else {}
                    ),
                }
                for name, value in variables.items()
            ],
        }
        if self.doc.get("variants"):
            listing["variants"] = json.loads(json.dumps(self.doc["variants"]))
            listing["variant"] = self._variant_in_force()
            unusable = _unusable_variants(self.doc)
            if unusable:
                listing["unusable"] = unusable
        return listing

    def restore_variable(self, name):
        """Drop the steps standing in front of a variable, so it decides again.

        A drag states a pose outright, and the expression that used to decide
        it stays in the create step, replayed and then overwritten. Nothing
        was lost and nothing is wrong — but a slider that moves and changes
        nothing is a poor way to find that out, and hunting the step down in
        the history is a poor way to undo it.

        A resize or an aim writes over the expression instead, which was set
        aside for this: it is put back, and the value it replaces set aside in
        turn if that named a variable of its own.
        """
        self._moved(None)
        shadowed = self._shadowed_variable_sources().get(name)
        if not shadowed:
            return {
                "ok": False,
                "error": f"nothing is standing in front of {name!r}",
            }
        dropped = {i for entry in shadowed for i in entry.get("events", ())}
        restored = [entry for entry in shadowed if "overridden" in entry]

        def mutate(doc):
            doc["events"] = [e for e in doc["events"] if e["id"] not in dropped]
            for entry in restored:
                create = self._create_event(entry["object_id"])
                _overwrite_param(create, entry["field"], entry["overridden"])

        result = self._edit_log(mutate, f"restore {name}")
        if result.get("ok"):
            result["removed"] = sorted(dropped)
            if restored:
                result["restored"] = [
                    {"object_id": e["object_id"], "field": e["field"]} for e in restored
                ]
        return result

    def expression_help(self):
        """What an expression may contain — for a UI to show while one is
        being typed, rather than after it is rejected."""
        return expressions.reference()

    def check_expression(self, text):
        """Is this a usable expression? Names are not checked: one that does
        not exist yet is well formed, and gets offered for creation."""
        source = (
            expressions.source_of(text)
            if expressions.is_expression(text)
            else str(text)
        )
        problem = expressions.validate(source)
        return {"ok": problem is None, **({"error": problem} if problem else {})}

    def unknown_variables(self, values):
        """Names the given values refer to that this document does not define.

        A UI asks this before storing what someone typed: writing `a*2` into a
        field is a perfectly clear way to say "and let me set `a`", but the
        document cannot build until `a` exists, so it has to be asked for
        first rather than reported as an error afterwards.
        """
        defined = self.doc.get("variables") or {}
        return {
            "unknown": [
                name
                for name in expressions.referenced_names(values)
                if name not in defined
            ]
        }

    def set_variable_bounds(
        self,
        name,
        min=None,  # noqa: A002 - reads as the bound it is; the builtins are unused here
        max=None,  # noqa: A002
        soft_min=None,
        soft_max=None,
        integer=None,
        options=None,
    ):
        """Limit a variable, so a UI can offer a slider and a typo cannot put
        the scene somewhere meaningless.

        Hard bounds (`min`/`max`) are enforced: a value outside them is
        rejected, including one a variable arrives at through an expression.
        Soft bounds (`soft_min`/`soft_max`) are only the range worth sweeping
        or dragging through — values outside stay legal, which is the point of
        the distinction.

        `integer` says the variable counts things. That is a fact about the
        domain, not a hint for the slider: a count of 7.3 is not a coarse
        7.3, it is meaningless, and the patterns that consume one would
        quietly truncate it. Enforced like the hard bounds, wherever the
        value came from.

        `options` is the same idea for a value that is not on a scale at all:
        a list the variable has to be one of. A rotation axis is the reason it
        exists — `"z"` is a name, not a small number, so a range says nothing
        useful about it and a slider cannot offer it. Options give a UI a
        dropdown for the same reason bounds give it a slider.

        Passing nothing clears the limits. A unit is not a limit, and stays:
        see `set_variable_unit`.
        """
        if name not in (self.doc.get("variables") or {}):
            return {"ok": False, "error": f"unknown variable {name!r}"}
        limits = {"min": min, "max": max, "soft_min": soft_min, "soft_max": soft_max}
        for key, value in limits.items():
            if value is not None and (
                not isinstance(value, int | float) or isinstance(value, bool)
            ):
                return {"ok": False, "error": f"{key} must be a number"}
        limits = {k: v for k, v in limits.items() if v is not None}
        if integer:
            limits["integer"] = True
        if options is not None:
            if not isinstance(options, list) or not options:
                return {
                    "ok": False,
                    "error": "options must be a non-empty list of choices",
                }
            if any(
                not isinstance(o, str | int | float) or isinstance(o, bool)
                for o in options
            ):
                return {"ok": False, "error": "an option is a name or a number"}
            if len(set(map(str, options))) != len(options):
                return {"ok": False, "error": "options must be distinct"}
            limits["options"] = options
        for lo, hi in (("min", "max"), ("soft_min", "soft_max")):
            if lo in limits and hi in limits and limits[lo] > limits[hi]:
                return {"ok": False, "error": f"{lo} must not exceed {hi}"}
        if (
            "min" in limits
            and "soft_min" in limits
            and limits["soft_min"] < limits["min"]
        ):
            return {"ok": False, "error": "soft_min is outside min"}
        if (
            "max" in limits
            and "soft_max" in limits
            and limits["soft_max"] > limits["max"]
        ):
            return {"ok": False, "error": "soft_max is outside max"}

        unusable = _unusable_variants(self.doc)

        def mutate(doc):
            bounds = doc.setdefault("variable_bounds", {})
            unit = (bounds.get(name) or {}).get("unit")
            # a choice is a name, which no unit measures
            kept = (
                {**limits, "unit": unit} if unit and "options" not in limits else limits
            )
            if kept:
                bounds[name] = kept
            else:
                bounds.pop(name, None)
            # As a value the scene holds now is refused when the limits leave
            # it outside, so is one a variant holds: refused then, it is not
            # a variant found broken later, when it is used.
            for variant, problem in _unusable_variants(doc).items():
                if variant not in unusable:
                    raise ValueError(
                        f"the variant {variant!r} could not be used within "
                        f"these limits ({problem}): change or remove it first"
                    )

        return self._mutate_doc(mutate, f"bound {name}")

    def set_variable_unit(self, name, unit=None):
        """Say what a variable measures: `length`, `angle`, `field`, `current`
        or `dimensionless` -- or None, to stop saying. Stored beside its limits
        and changing nothing about its value, which stays in SI (degrees for an
        angle): a view uses it to show `gap: 0.015 m` (15 in a scene shown in
        mm) and to read `15 mm` back as 0.015. See `units`."""
        if name not in (self.doc.get("variables") or {}):
            return {"ok": False, "error": f"unknown variable {name!r}"}
        if unit is not None and unit not in units.KINDS:
            return {
                "ok": False,
                "error": f"{unit!r} is not a kind of unit; one of "
                + ", ".join(units.KINDS),
            }
        limits = (self.doc.get("variable_bounds") or {}).get(name) or {}
        if unit is not None and "options" in limits:
            return {
                "ok": False,
                "error": f"{name} is one of a few names ({', '.join(map(str, limits['options']))}), "
                "which no unit measures",
            }

        def mutate(doc):
            bounds = doc.setdefault("variable_bounds", {})
            entry = {k: v for k, v in (bounds.get(name) or {}).items() if k != "unit"}
            if unit is not None:
                entry["unit"] = unit
            if entry:
                bounds[name] = entry
            else:
                bounds.pop(name, None)

        return self._mutate_doc(mutate, f"unit {name}")

    def set_model_unit(self, unit=None):
        """The length unit the scene is drawn in -- what a view shows a length
        in, and what an export to a CAD or FEM tool writes. None goes back to
        the default, metres. The document's numbers stay metres either way."""
        if unit is not None and unit not in units.MODEL_UNITS:
            return {
                "ok": False,
                "error": f"{unit!r} is not a length unit; one of "
                + ", ".join(units.MODEL_UNITS),
            }

        def mutate(doc):
            if unit is None:
                doc.pop("model_unit", None)
            else:
                doc["model_unit"] = unit

        return self._mutate_doc(mutate, f"draw in {unit or units.DEFAULT_MODEL_UNIT}")

    def set_field_unit(self, unit=None):
        """The unit a field is shown in -- a polarization, a field variable,
        the field plots: T, mT or µT. None goes back to the default, tesla.
        The document's numbers stay tesla either way."""
        if unit is not None and unit not in units.FIELD_UNITS:
            return {
                "ok": False,
                "error": f"{unit!r} is not a field unit; one of "
                + ", ".join(units.FIELD_UNITS),
            }

        def mutate(doc):
            if unit is None:
                doc.pop("field_unit", None)
            else:
                doc["field_unit"] = unit

        return self._mutate_doc(
            mutate, f"show fields in {unit or units.DEFAULT_FIELD_UNIT}"
        )

    def _shown(self, kind):
        """How a value of `kind` is shown and typed in this scene, as a view
        needs it: {"unit": kind, "symbol", "scale"} -- 0.015 m is 15 for
        "mm" at scale 1000. None for a kind the studio does not know."""
        view = units.shown(kind, units.model_unit(self.doc), units.field_unit(self.doc))
        return {"unit": kind, **view} if view else None

    def _field_shown(self, field, si):
        """How a field read in `si` is plotted: B and J, in tesla, in the
        scene's field unit; H and M, in A/m, as they are. (scale, symbol)."""
        if si != "T":
            return 1.0, si
        shown = self._shown("field")
        return shown["scale"], shown["symbol"]

    def get_units(self, type=None):  # noqa: A002 - as add_object names it
        """The units this scene is shown in, and how each kind of value is
        shown: {"model_unit", "field_unit", "shown": {kind: {"unit",
        "symbol", "scale"}}}. For a view asking for a length before it has
        anything else to ask. With an object `type` ("magnet.Cuboid"), also
        how each of its parameters is: {"params": {name: shown}}, a list
        for one whose components differ."""
        out = {
            "model_unit": units.model_unit(self.doc),
            "field_unit": units.field_unit(self.doc),
            "shown": {kind: self._shown(kind) for kind in units.KINDS},
        }
        if type is not None:
            out["params"] = {
                name: self._shown_param(name, type)
                for name in _PARAM_KINDS
                if self._shown_param(name, type)
            }
        return out

    def read_values(self, terms, unit=None):
        """What the terms typed into one box mean, as document values: each a
        number, perhaps with a unit -- `5`, `5 mm` -- read as a value of
        `unit` (a kind: a bare number in the unit the scene shows it in), or
        anything else, an expression, as `=` and what was typed. One call
        for a whole box, `0, 0, 5 mm` say. `unit` may be a list, one kind a
        term, for a box whose terms differ -- a segment's dimension.
        {"ok", "values"} or {"ok": False, "error"} naming the term."""
        model = units.model_unit(self.doc)
        field = units.field_unit(self.doc)
        kinds = unit if isinstance(unit, list) else [unit] * len(terms)
        if len(kinds) != len(terms):
            return {
                "ok": False,
                "error": f"{len(terms)} values where {len(kinds)} were asked for",
            }
        values = []
        for term, unit in zip(terms, kinds, strict=True):
            text = str(term).strip()
            if not units.QUANTITY.match(text.replace("\u03bc", "µ")):
                values.append(f"={text}")
                continue
            try:
                values.append(units.parse(text, unit, model, field))
            except ValueError as e:
                return {"ok": False, "error": f"{text}: {e}"}
        return {"ok": True, "values": values}

    def quantity(self, name, text, unit=None):
        """What typed text means as a value of `name`, in the document's unit:
        `15` in the unit the variable is shown in, `15 mm` or `1.5 cm` in the
        one it names. For a view to call before `set_variable`, so the units
        are known in one place. Not a quantity -- an expression, say -- is
        {"ok": False}, and the view goes on as before.

        `unit` reads it as that kind instead: for a variable being created,
        which has no unit of its own yet (see `field_units`). A name not
        defined yet, with no `unit`, reads a plain number -- what New
        Variable asks for before the variable exists."""
        if unit is not None:
            kind = unit
        else:
            kind = ((self.doc.get("variable_bounds") or {}).get(name) or {}).get("unit")
        try:
            value = units.parse(
                text, kind, units.model_unit(self.doc), units.field_unit(self.doc)
            )
        except ValueError as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True, "value": value}

    def unit_kinds(self):
        """The kinds a variable may measure, the units each is typed in, and
        the length units a scene may be drawn in."""
        return units.describe()

    def field_units(self, method, params):
        """What each variable named outright in an operation's values would
        measure, from the box it was typed into -- for a view creating one on
        the way: `gap` typed as a position is a length from the start, shown
        and read in the scene's length unit. {"units": {name: {"unit",
        "symbol"}}}.

        Only a box holding the variable itself counts. `360 / n` in an angle
        says nothing about what `n` is, and guessing would be worse than
        asking: a unit is set in Variable Properties as easily as it is
        cleared there."""
        found = {}

        def visit(value, kind):
            if not kind:
                return
            if isinstance(value, list):
                per_component = isinstance(kind, tuple)
                if per_component and value and not isinstance(value[0], list):
                    for item, each in zip(value, kind, strict=False):
                        visit(item, each)
                else:
                    for item in value:
                        visit(item, kind)
                return
            if isinstance(kind, tuple) or not expressions.is_expression(value):
                return
            name = expressions.source_of(value).strip()
            if name.isidentifier():
                found.setdefault(name, kind)

        def parameter(name, value, type_):
            kind = _PARAM_KINDS.get(name)
            if name == "dimension" and type_ == "magnet.CylinderSegment":
                kind = ("length", "length", "length", "angle", "angle")
            visit(value, kind)

        params = params or {}
        if method == "set_param":
            spec = next(
                (
                    s
                    for s, _ in self._iter_specs()
                    if s["id"] == params.get("object_id")
                ),
                None,
            )
            parameter(params.get("name"), params.get("value"), spec and spec["type"])
        elif method == "add_object":
            for name, value in (params.get("params") or {}).items():
                parameter(name, value, params.get("type"))
        else:
            given = params.get("changes") if method == "edit_event" else params
            for key, value in (given or {}).items():
                visit(value, _ARGUMENT_KINDS.get(key))
        return {
            "units": {
                name: {"unit": kind, "symbol": self._shown(kind)["symbol"]}
                for name, kind in found.items()
            }
        }

    def set_variable(self, name, value, unit=None):
        """Define or redefine a variable. `value` is a number, or an
        expression over the other variables ("=gap*2"). Everything that
        references it is rebuilt; a definition that cannot resolve (a typo, a
        cycle, a value some object rejects) is reported and rolled back.

        `unit` says what it measures in the same step (see
        `set_variable_unit`), so a variable is created a length rather than
        created and then made one; None leaves what it says as it was."""
        self._moved(self._written_with([name]))
        problem = _variable_problem(name, value)
        if problem:
            return {"ok": False, "error": problem}
        if unit is not None and unit not in units.KINDS:
            return {
                "ok": False,
                "error": f"{unit!r} is not a kind of unit; one of "
                + ", ".join(units.KINDS),
            }
        if unit is not None and "options" in (
            (self.doc.get("variable_bounds") or {}).get(name) or {}
        ):
            return {"ok": False, "error": f"{name} is a choice, which no unit measures"}

        def mutate(doc):
            doc.setdefault("variables", {})[name] = expressions.normalized(value)
            if expressions.is_expression(doc["variables"][name]):
                # what the variable is now, which no variant sets it back from
                _drop_from_variants(doc, name)
            if unit is not None:
                bounds = doc.setdefault("variable_bounds", {})
                bounds[name] = {**(bounds.get(name) or {}), "unit": unit}

        return self._mutate_doc(mutate, f"set {name}")

    def set_variables(self, values):
        """Set several variables at once, each as `set_variable` sets one:
        one rebuild and one step to undo, however many there are, and refused
        whole when any value is. So a combination that holds only together --
        two lengths a wall is the difference of -- is taken as the
        combination it is, never checked half-set."""
        self._moved(self._written_with(values) if isinstance(values, dict) else None)
        if not isinstance(values, dict) or not values:
            return {"ok": False, "error": "give the variables' values by name"}
        for name, value in values.items():
            problem = _variable_problem(name, value)
            if problem:
                return {"ok": False, "error": problem}

        def mutate(doc):
            variables = doc.setdefault("variables", {})
            for name, value in values.items():
                variables[name] = expressions.normalized(value)
                if expressions.is_expression(variables[name]):
                    _drop_from_variants(doc, name)

        return self._mutate_doc(mutate, "set " + ", ".join(values))

    def rename_variable(self, old, new):
        """Rename a variable, rewriting every expression that names it.

        A name is part of what a scene says — `n` turns out to mean `magnets`,
        `gap` to mean `clearance` — and until this existed the only route was
        to define the new one, repoint by hand every value written in terms of
        the old one, and only then be allowed to remove it. Nothing else
        changes: the variables keep their order, the limits follow the name
        they belong to, and every expression means what it meant.
        """
        variables = self.doc.get("variables") or {}
        if old not in variables:
            return {"ok": False, "error": f"unknown variable {old!r}"}
        if new == old:
            return {"ok": True}  # nothing to do, and nothing to record
        if not isinstance(new, str) or not new.isidentifier():
            return {"ok": False, "error": f"{new!r} is not a valid variable name"}
        if new in expressions._CONSTANTS or new in expressions._FUNCTIONS:
            return {"ok": False, "error": f"{new!r} is a built-in expression name"}
        if new in variables:
            return {"ok": False, "error": f"{new!r} is already a variable"}

        def mutate(doc):
            # The whole document in one pass, so the log, the variables' own
            # expressions and their limits cannot end up disagreeing about
            # what the variable is called.
            doc["variables"] = {
                (new if name == old else name): expressions.renamed(value, old, new)
                for name, value in doc["variables"].items()
            }
            bounds = doc.get("variable_bounds")
            if bounds and old in bounds:
                doc["variable_bounds"] = {
                    (new if name == old else name): limits
                    for name, limits in bounds.items()
                }
            if doc.get("events"):
                doc["events"] = expressions.renamed(doc["events"], old, new)
            if doc.get("variants"):
                # The renamed entry takes the new name in its place. One under
                # that name already was for no variable of this scene -- the
                # new name is none -- and goes, rather than collide with it.
                doc["variants"] = {
                    variant: {
                        (new if name == old else name): value
                        for name, value in values.items()
                        if name != new
                    }
                    for variant, values in doc["variants"].items()
                }

        return self._mutate_doc(mutate, f"rename {old} to {new}")

    def remove_variable(self, name):
        """Drop a variable. Fails if anything still refers to it."""
        if name not in (self.doc.get("variables") or {}):
            return {"ok": False, "error": f"unknown variable {name!r}"}

        def mutate(doc):
            del doc["variables"][name]
            _drop_from_variants(doc, name)
            # An expression set aside over it names a variable that no longer
            # exists, so there is nothing left to give back.
            for event in doc.get("events") or []:
                aside = event.get("overridden")
                if event.get("op") != "create" or not aside:
                    continue
                for param, was in list(aside.items()):
                    if name in expressions.referenced_names([was]):
                        del aside[param]
                if not aside:
                    del event["overridden"]

        result = self._mutate_doc(mutate, f"remove {name}")
        if not result["ok"] and f"unknown variable {name!r}" in result["error"]:
            # the rollback's own message, which reads like the variable never
            # existed — say what actually stopped it
            result["error"] = (
                f"{name!r} is still used by the scene; change what refers to it first"
            )
        return result

    # --- variants -------------------------------------------------------------

    def _knobs(self):
        """The variables a variant may set, by name, with their values: those
        holding a number or a choice. A formula is what a variable is, not a
        value it was left at, so no variant holds one."""
        return {
            name: value
            for name, value in (self.doc.get("variables") or {}).items()
            if not expressions.is_expression(value)
        }

    def _variant_in_force(self):
        """The variant whose values all hold, or None: of several, the one
        naming the most of them, so that after using a variant that holds
        another's values and more, it is the one in force.

        Read off the variables, never stored: a variant is a set of values,
        not a mode, so there is nothing to keep in step with the sliders and
        nothing for undo to get wrong. Move one and the scene is in no
        variant; move it back and it is in that one again. Exactly the same
        values, as everywhere here: a real edit can be a nanometre."""
        knobs = self._knobs()
        found, most = None, 0
        for name, values in (self.doc.get("variants") or {}).items():
            named = {k: v for k, v in values.items() if k in knobs}
            if len(named) > most and all(knobs[k] == v for k, v in named.items()):
                found, most = name, len(named)
        return found

    def _edit_variants(self, mutate, label):
        """Apply `mutate(doc)` to the variants alone, as one step to undo.

        No rebuild: nothing in the scene follows a variant until it is used,
        and a rebuild would throw away a run captured for the view's frames
        for nothing."""
        return self._edit_unbuilt(mutate, label)

    def _edit_unbuilt(self, mutate, label):
        """Apply `mutate(doc)` to what the document says about the scene
        rather than what builds it -- its variants, the overlaps it means --
        as one step to undo, with no rebuild."""
        snapshot = json.loads(json.dumps(self.doc))
        mutate(self.doc)
        _canonical(self.doc)
        self._record_state(label, snapshot)
        self._changed(known=False)
        return {"ok": True}

    def use_variant(self, name):
        """Set the variables a variant names to its values, as one step to
        undo -- as a slider sets one, so values the variables' limits refuse
        are refused, and the scene is left as it was.

        A variant may name fewer variables than the scene has: one written in
        code may leave some out on purpose, and one saved before a variable
        was added does not know it. Those it does not name keep their values,
        and the answer lists them as `untouched`. An entry naming no variable
        that holds a value -- renamed by an older studio, or a formula now --
        is left out, and listed as `ignored`."""
        self._moved(None)
        variants = self.doc.get("variants") or {}
        if name not in variants:
            return {"ok": False, "error": f"no variant {name!r}"}
        values = variants[name]
        problem = _variant_problem(values, self.doc)
        if problem:
            return {"ok": False, "error": f"{name}: {problem}"}
        knobs = self._knobs()
        setting = {k: v for k, v in values.items() if k in knobs}
        report = {}
        untouched = [k for k in knobs if k not in values]
        ignored = [k for k in values if k not in knobs]
        if untouched:
            report["untouched"] = untouched
        if ignored:
            report["ignored"] = ignored
        if all(knobs[k] == v for k, v in setting.items()):
            return {"ok": True, "unchanged": True, **report}

        def mutate(doc):
            doc["variables"].update(setting)

        result = self._mutate_doc(mutate, f"use {name}")
        if not result["ok"]:
            return {"ok": False, "error": f"{name}: {result['error']}"}
        return {**result, **report}

    def variant_scene(self, name, frame=None):
        """The scene as variant `name` draws it, for a view showing every
        variant at once (#127): drawn on a copy of this session with the
        variant used -- solved again as an edit would solve it -- so that
        this one is left as it is. A step of its run, with `frame`.

        The copy is kept while the scene stays as it is, so the steps of a
        run cost a draw each, not a copy and a solve again; an edit makes a
        new one at the next call. The answer carries `scene`, the variant's
        `tree` and its run's `frames`, or `ok` False and why the variant
        cannot be used. A variant its solve refused is drawn as it stands,
        unsolved, and the answer says why in `not_followed`.

        While the history is rolled back (`set_rollback`) the scene is not
        the document the variants are of, and none is drawn."""
        copied, unsolved = self._variant_copy(name)
        if not isinstance(copied, MagpylibStudioSession):
            return {"ok": False, "error": copied}
        answer = {
            "ok": True,
            "scene": copied.get_scene(frame=frame),
            "tree": copied.object_tree(),
            "frames": copied.path_steps(),
        }
        if unsolved:
            answer["not_followed"] = unsolved
        return answer

    def variant_session(self, name):
        """The scene at variant `name`, as a session of its own: a copy of
        this one with the variant used, the one a view's pane of the
        variant is drawn from -- its field, `get_field`, is the field that
        pane shows. Kept while the scene stays as it is, so asked again it
        costs nothing; an edit of the scene makes a new one, and so does a
        view that closes a pane of a variant it has not selected. To read,
        not to edit: it is that pane's own, so an edit of it shows there,
        and in what the next caller is handed, though never in the scene.

        Raises ValueError for a variant the scene cannot use as it stands,
        and while the history is rolled back (`set_rollback`)."""
        copied, _ = self._variant_copy(name)
        if not isinstance(copied, MagpylibStudioSession):
            raise ValueError(f"variant {name!r}: {copied}")
        return copied

    def _variant_copy(self, name):
        """The copy of this session at variant `name`, kept while the scene
        stays as it is, and why its solve refused it, if it did -- or, for a
        variant that cannot be used, why, in place of the copy."""
        if self._rollback is not None:
            return "the history is stepped back: variants are drawn at its end", None
        doc = json.dumps(self.to_dict())
        kept = self._variant_copies.get(name)
        if kept is None or kept[0] != doc:
            copied = self._copied(doc)
            result = copied.followed(lambda: copied.use_variant(name))
            # a refusal is kept too: asked again, it is not copied again
            kept = (
                doc,
                copied if result.get("ok") else result.get("error", ""),
                result.get("not_followed"),
            )
            # what was drawn from another scene than this is of no more use
            self._variant_copies = {
                other: was
                for other, was in self._variant_copies.items()
                if was[0] == doc
            }
            self._variant_copies[name] = kept
        return kept[1], kept[2]

    def drop_variant_copies(self, keep=()):
        """Let go of the copies `variant_scene` keeps, but for the variants
        `keep` names: a view that closed their panes will not ask again."""
        keep = set(keep)
        self._variant_copies = {
            name: was for name, was in self._variant_copies.items() if name in keep
        }
        return {"ok": True}

    def _copied(self, doc, strict=False):
        """A session of `doc`, this one's document as JSON, drawn and solved
        as this one is: the same follower, sheets solved for the same. With
        `strict`, a document that does not load raises ValueError, where
        otherwise the copy is left as empty as it came."""
        made = MagpylibStudioSession(mesh_cache=self._mesh_cache)
        loaded = made.load_scene(json.loads(doc), self._base_dir)
        if strict and not loaded.get("ok"):
            raise ValueError(f"the scene does not copy: {loaded.get('error')}")
        made.follower = self.follower
        made._solved_for = {
            key: dict(seen) for key, seen in getattr(self, "_solved_for", {}).items()
        }
        made._stale = None
        return made

    def save_variant(self, name, values=None):
        """Keep values for the scene's variables under a name: a variant, set
        back in one step by `use_variant`.

        With no `values`, every variable that holds a number or a choice, as
        it is now -- what saving a variant from a panel means, so that using
        it puts the scene back exactly. With `values`, those named, which may
        be fewer; a numeral given as text is the number it spells. A formula
        is what a variable is, so no variant holds one. Values the variables'
        limits refuse -- the ones it sets, or a formula following them -- are
        refused now, not when the variant is used. Saved over a variant of
        the same name, it replaces it, in its place. The answer carries the
        `values` kept."""
        if not isinstance(name, str) or not name.strip():
            return {"ok": False, "error": "a variant needs a name"}
        knobs = self._knobs()
        values = _plain(knobs if values is None else values)
        if not isinstance(values, dict) or not values:
            return {"ok": False, "error": "a variant sets at least one variable"}
        values = _variant_values(values)
        for variable, value in values.items():
            problem = _variant_value_problem(value)
            if problem:
                return {"ok": False, "error": f"{variable} {problem}"}
        defined = self.doc.get("variables") or {}
        for variable in values:
            if variable not in defined:
                return {"ok": False, "error": f"no variable {variable!r} in the scene"}
            if variable not in knobs:
                return {
                    "ok": False,
                    "error": f"{variable} is a formula ({defined[variable]}), "
                    "which no variant sets: a variant holds values",
                }
        problem = _variant_problem(values, self.doc)
        if problem:
            return {"ok": False, "error": problem}
        # In the scene's order however it was given, as the document keeps
        # every variant's.
        kept = {k: values[k] for k in knobs if k in values}
        if (self.doc.get("variants") or {}).get(name) == kept:
            return {"ok": True, "unchanged": True, "values": kept}

        def mutate(doc):
            doc.setdefault("variants", {})[name] = kept

        result = self._edit_variants(mutate, f"save variant {name}")
        result["values"] = dict(kept)
        return result

    def rename_variant(self, old, new):
        """Rename a variant, in its place among the others."""
        variants = self.doc.get("variants") or {}
        if old not in variants:
            return {"ok": False, "error": f"no variant {old!r}"}
        if new == old:
            return {"ok": True}  # nothing to do, and nothing to record
        if not isinstance(new, str) or not new.strip():
            return {"ok": False, "error": "a variant needs a name"}
        if new in variants:
            return {"ok": False, "error": f"there is already a variant {new!r}"}

        def mutate(doc):
            doc["variants"] = {
                (new if variant == old else variant): values
                for variant, values in doc["variants"].items()
            }

        return self._edit_variants(mutate, f"rename variant {old} to {new}")

    def remove_variant(self, name):
        """Drop a variant. The variables keep the values they have."""
        if name not in (self.doc.get("variants") or {}):
            return {"ok": False, "error": f"no variant {name!r}"}

        def mutate(doc):
            del doc["variants"][name]

        return self._edit_variants(mutate, f"remove variant {name}")

    def _trial(self):
        """A copy of this session to try values of its variables on, drawn and
        solved as this one is (`_copied`): what `sweep` and `goal_seek` read,
        so that the scene itself is never touched by a search. Stepped back
        (`set_rollback`), it is the scene the steps shown build. It keeps no
        history, nothing on it being undone, and takes the solves that were
        out of date before it as its own (`_set_as_slider`). Raises
        ValueError when the scene does not copy."""
        trial = self._copied(json.dumps(self.to_dict()), strict=True)
        if self._rollback is not None:  # a variable's value keeps it
            trial.set_rollback(self._rollback)
        trial._history_paused = True
        trial._stale_before = set(trial.stale_solves())
        return trial

    def _set_as_slider(self, variable, value):
        """Set `variable` to `value` as a drag of its slider in a view does:
        `followed`, its follower answered and its solved parts solved again.
        Raises ValueError when the scene refuses the value -- a magnet that
        cannot be that size -- or what it shows there cannot be trusted: a
        solve not done, or one solved for another arrangement
        (docs/decisions.md#0052-a-solve-that-cannot-be-done-again-is-said-out-of-date).
        A plain rebuild would read a smaller scene for the first, and
        charges solved for the old value for the second."""
        if isinstance(value, np.generic):  # a value from a numpy array
            value = value.item()
        done = self.followed(lambda: self.set_variable(variable, value))
        if not done.get("ok"):
            raise ValueError(done.get("error"))
        if done.get("not_followed"):
            raise ValueError(f"not solved for: {done['not_followed']}")
        # out of date already before the trial is the scene's, said there
        before = getattr(self, "_stale_before", set())
        stale = [key for key in self.stale_solves() if key not in before]
        if stale:
            raise ValueError(f"solved for another arrangement: {', '.join(stale)}")

    def sweep(self, variable, values, sensor_id=None, points=None, field="B"):
        """Read the field at each of `values` of a variable.

        This is what variables are *for*: a parameter study. Each value is set
        on a copy of the scene as a drag of its slider sets it
        (`_set_as_slider`), its solved parts solved again, milliseconds a
        value without them. Nothing is recorded in the history, and the scene
        stays as it is. A value the scene refuses, or cannot be read at, is
        left out of `steps` and listed in `skipped`, with why; with none read,
        the sweep is refused.
        """
        variables = self.doc.get("variables") or {}
        if variable not in variables:
            return {"ok": False, "error": f"unknown variable {variable!r}"}
        if not isinstance(values, list | tuple) or not values:
            return {"ok": False, "error": "values must be a non-empty list"}
        steps, skipped = [], []
        try:
            trial = self._trial()
        except ValueError as e:
            return {"ok": False, "error": str(e), "variable": variable, "steps": steps}
        for value in values:
            try:
                trial._set_as_slider(variable, value)
                data = trial.get_field(sensor_id=sensor_id, points=points, field=field)
            except Exception as e:  # noqa: BLE001 - a bad value is a result, not a crash
                skipped.append({"value": value, "error": f"{type(e).__name__}: {e}"})
                continue
            steps.append(
                {
                    "value": value,
                    "values": data["values"],
                    "magnitude": data["magnitude"],
                }
            )
        said = {"variable": variable, "steps": steps}
        if skipped:
            said["skipped"] = skipped
        if not steps:
            return {"ok": False, "error": skipped[0]["error"], **said}
        return {"ok": True, "field": field, "unit": _FIELDS[field][1], **said}

    def get_sweep_figure(
        self,
        variable,
        values,
        sensor_id=None,
        points=None,
        field="B",
        component="magnitude",
        template=None,
    ):
        """A sweep as a plotly line plot: the field against the variable, one
        trace per observation point (a sensor path gives one per step). Values
        the scene refuses are left out, and the title says how many."""
        result = self.sweep(variable, values, sensor_id, points, field)
        if not result["ok"]:
            raise ValueError(result["error"])
        # along the variable's own unit, as the panel shows it: gap in m, or mm
        kind = ((self.doc.get("variable_bounds") or {}).get(variable) or {}).get("unit")
        shown = self._shown(kind)
        scale = shown["scale"] if shown else 1
        field_scale, field_symbol = self._field_shown(field, result["unit"])
        xs = [step["value"] * scale for step in result["steps"]]
        axis = (
            f"{variable} ({shown['symbol']})" if shown and shown["symbol"] else variable
        )
        per_step = [
            np.atleast_2d(np.array(step["values"], dtype=float).reshape(-1, 3))
            for step in result["steps"]
        ]
        n_points = min(len(a) for a in per_step)
        # one hue, light -> dark over the observation points: they are the same
        # quantity at different places, not unrelated series
        shades = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
        traces = []
        for i in range(n_points):
            column = np.array([a[i] for a in per_step])
            y = (
                np.linalg.norm(column, axis=-1)
                if component == "magnitude"
                else column[:, "xyz".index(component)]
            ) * field_scale
            shade = shades[i * len(shades) // n_points] if n_points > 1 else shades[3]
            traces.append(
                go.Scatter(
                    x=xs,
                    y=y,
                    mode="lines+markers",
                    line={"color": shade},
                    marker={"size": 5},
                    name=f"point {i}" if n_points > 1 else f"|{field}|",
                    showlegend=n_points > 1,
                )
            )
        label = f"|{field}|" if component == "magnitude" else f"{field}{component}"
        fig = go.Figure(traces)
        fig.update_layout(
            title={
                "text": f"{label} against {variable}"
                + (
                    f" ({len(result['skipped'])} values refused)"
                    if result.get("skipped")
                    else ""
                )
            },
            xaxis={"title": {"text": axis}},
            yaxis={"title": {"text": f"{label} ({field_symbol})"}},
            margin={"l": 60, "r": 20, "t": 50, "b": 50},
        )
        if template:
            fig.layout.template = template
        return json.loads(fig.to_json())

    def goal_seek(
        self,
        variable,
        target,
        sensor_id=None,
        points=None,
        field="B",
        component="magnitude",
        at=None,
        within=None,
        samples=32,
        apply=True,
    ):
        """The values of `variable` at which the field reads `target`, in SI
        (tesla for B and J, A/m for H and M).

        The reading is one number: `component` ('magnitude', 'x', 'y' or
        'z') of `field` at one observer, the sensor `sensor_id` or the first
        sensor, or `points`. A sensor with pixels or a path, several points,
        or a source on a path read several: `at` picks one, an index into the
        readings' leading axes, `(step, pixel)` for instance.

        The search runs over `within`, `(low, high)` in the values
        `set_variable` takes, else the variable's limits, a hard bound before
        a soft one on each side, and refuses a variable with neither. It
        reads the field at `samples` values, then refines each crossing of
        the target to the float; a count, to the closer of the two whole
        numbers around it. Each value is tried on a copy of the scene as a
        drag of its slider sets it -- its follower answered, its solved
        parts solved again -- so the scene is not touched while it searches.
        A value the scene refuses, or cannot solve for, is left out and
        listed in `skipped`; where the reading jumps across the target rather
        than passing through it -- a sensor crossing a magnet's face -- the
        place is in `jumps`, not in `solutions`. Two crossings closer
        together than the samples are can both be missed: raise `samples`.
        Each value read is a rebuild, `evaluations` of them, milliseconds
        each, and longer with a solve.

        Returns `solutions`, each `{"value", "reading"}`. With `apply`, the
        one nearest the variable's current value is set as a slider sets it,
        one step to undo, and named in `applied`. With no solution the
        result is refused, with the closest value read.
        """
        from scipy.optimize import brentq

        def refused(error):
            return {"ok": False, "error": error}

        if field not in _FIELDS:
            return refused(f"field must be one of {sorted(_FIELDS)}")
        if component not in ("magnitude", "x", "y", "z"):
            return refused("component must be 'magnitude', 'x', 'y' or 'z'")
        variables = self.doc.get("variables") or {}
        if variable not in variables:
            return refused(f"unknown variable {variable!r}")
        if expressions.is_expression(variables[variable]):
            return refused(
                f"{variable} is a formula, {variables[variable]}: "
                "seek a variable it reads instead"
            )
        limits = (self.doc.get("variable_bounds") or {}).get(variable) or {}
        if "options" in limits:
            return refused(f"{variable} is a choice: compare its options with sweep")
        # numpy's numbers too, a target worked out with it; not a bool
        if (
            isinstance(target, bool)
            or not isinstance(target, numbers.Real)
            or not math.isfinite(target)
        ):
            return refused(f"target must be a number, not {target!r}")
        target = float(target)
        # one reading, or two, says nothing of where the field goes
        if (
            isinstance(samples, bool)
            or not isinstance(samples, numbers.Integral)
            or samples < 3
        ):
            return refused(f"samples is a whole number, 3 or more, not {samples!r}")
        samples = int(samples)

        hard = (limits.get("min"), limits.get("max"))
        if within is not None:
            try:
                low, high = (float(v) for v in within)
            except (TypeError, ValueError):
                return refused("within is (low, high), two numbers")
            if not (math.isfinite(low) and math.isfinite(high)):
                return refused("within is (low, high), two finite numbers")
        else:
            low = hard[0] if hard[0] is not None else limits.get("soft_min")
            high = hard[1] if hard[1] is not None else limits.get("soft_max")
            if low is None or high is None:
                return refused(
                    f"{variable} has no range to search: give it limits, "
                    "or within=(low, high)"
                )
        # never outside what the variable may hold, whoever named the range
        if hard[0] is not None:
            low = max(low, hard[0])
        if hard[1] is not None:
            high = min(high, hard[1])
        integer = bool(limits.get("integer"))
        if integer:
            low, high = math.ceil(low), math.floor(high)
        if not low < high:
            return refused(f"{variable} has nothing to search in")

        if points is not None:
            try:
                observer = np.atleast_2d(np.array(points, dtype=float))
            except (TypeError, ValueError):
                return refused("points are [[x, y, z], ...], in metres")
        elif sensor_id is None:
            sensor_id = next(
                (i for i, o in self._objs.items() if isinstance(o, magpy.Sensor)),
                None,
            )
            if sensor_id is None:
                return refused("the scene has no sensor; pass points instead")
        elif not isinstance(self._objs.get(sensor_id), magpy.Sensor):
            return refused(f"{sensor_id!r} is not a Sensor")
        func = getattr(magpy, _FIELDS[field][0])
        unit = _FIELDS[field][1]
        # over JSON a tuple comes as a list, which numpy would read as a
        # choice of several rows
        index = tuple(at) if isinstance(at, list) else at

        try:
            trial = self._trial()
        except ValueError as e:
            return refused(str(e))

        def field_there():
            sources, _ = trial._sources_for_field()
            seen = observer if points is not None else trial._objs[sensor_id]
            return np.asarray(func(sources, seen, sumup=True), dtype=float)

        # what the observer reads, checked once, where the scene stands
        try:
            shape = field_there().shape
        except Exception as e:  # noqa: BLE001 - said, as a refusal
            return refused(f"the field cannot be read there: {e}")
        many = shape[:-1]
        said = " × ".join(str(n) for n in many) + " readings" if many else "1 reading"
        if index is None and many:
            return refused(
                f"the field there is {said}, from a path, pixels or several "
                "points: pick one with at="
            )
        if index is not None:
            try:
                picked = np.empty(shape)[index].shape
            except (IndexError, TypeError, ValueError):
                picked = None
            if picked != (3,):
                return refused(f"at={at!r} picks no single one of the {said} there")

        count = 0
        skipped = []

        def read(value):
            nonlocal count
            count += 1
            trial._set_as_slider(variable, value)
            values = field_there()
            if index is not None:
                values = values[index]
            if component == "magnitude":
                return float(np.linalg.norm(values))
            return float(values["xyz".index(component)])

        def tried(value):
            """The reading at `value`, or None with why in `skipped`."""
            try:
                return read(value)
            except Exception as e:  # noqa: BLE001 - a value refused is a result
                skipped.append({"value": value, "error": str(e)})
                return None

        if integer:
            scanned = (
                range(low, high + 1)
                if high - low < samples
                else sorted({round(v) for v in np.linspace(low, high, samples)})
            )
        else:
            scanned = np.linspace(low, high, samples).tolist()
        read_at = [(v, r) for v in scanned if (r := tried(v)) is not None]
        readings = [r for _, r in read_at]
        # how close is the target: the reading's own size, or the target's
        spread = max([abs(target)] + [abs(r) for r in readings])
        tolerance = 1e-6 * spread
        # a reading the variable does not move has no crossing to refine:
        # equal to the last bits, as opposed coils' 1e-18 T at their centre
        flat = not readings or np.ptp(readings) <= 1e-9 * spread

        solutions, jumps = [], []
        for (a, ra), (b, rb) in [] if flat else itertools.pairwise(read_at):
            da, db = ra - target, rb - target
            if da == 0:
                solutions.append((a, ra))
            elif db == 0 or (da < 0) == (db < 0):
                continue
            elif integer:
                # halve the whole numbers between, to the two around it
                while b - a > 1:
                    middle = (a + b) // 2
                    rm = tried(middle)
                    if rm is None:
                        break
                    if (rm - target < 0) == (da < 0):
                        a, ra = middle, rm
                    else:
                        b, rb = middle, rm
                if b - a == 1:
                    solutions.append(
                        (a, ra) if abs(ra - target) <= abs(rb - target) else (b, rb)
                    )
            else:
                try:
                    root = brentq(
                        lambda v: read(v) - target, a, b, xtol=(high - low) * 1e-12
                    )
                    found = read(root)
                except Exception as e:  # noqa: BLE001 - said in `skipped`
                    skipped.append({"value": (a + b) / 2, "error": str(e)})
                    continue
                if abs(found - target) <= tolerance:
                    solutions.append((root, found))
                else:
                    jumps.append(root)
        if read_at and not flat and read_at[-1][1] == target:
            solutions.append(read_at[-1])

        # a crossing exactly on a sample can be found from both sides
        unique = []
        for value, found in solutions:
            if not any(abs(value - v) <= (high - low) * 1e-9 for v, _ in unique):
                unique.append((value, found))
        result = {
            "variable": variable,
            "target": target,
            "field": field,
            "component": component,
            "unit": unit,
            "within": [low, high],
            "evaluations": count,
            "solutions": [
                {"value": int(v) if integer else v, "reading": _wire(r)}
                for v, r in unique
            ],
            **({"jumps": jumps} if jumps else {}),
            **({"skipped": skipped} if skipped else {}),
        }
        if not unique:
            if not read_at:
                error = f"no value of {variable} could be read"
            elif flat:
                level = float(np.mean(readings))
                level = 0.0 if abs(level) <= 1e-9 * spread else level
                error = (
                    f"{variable} changes nothing here: the field reads "
                    f"{level:g} {unit} at every value"
                )
            else:
                error = (
                    f"no value of {variable} from {low:g} to {high:g} reads "
                    f"{target:g} {unit}: it reads {min(readings):g} to "
                    f"{max(readings):g}"
                )
                if jumps:
                    error += ", and jumps across it at " + ", ".join(
                        f"{variable} = {v:g}" for v in jumps
                    )
            if read_at:
                value, found = min(read_at, key=lambda p: abs(p[1] - target))
                result["closest"] = {"value": value, "reading": _wire(found)}
            return {"ok": False, "error": error, **result}
        if apply:
            current = self._vars.get(variable)
            chosen = min(
                (s["value"] for s in result["solutions"]),
                key=lambda v: abs(v - current) if current is not None else 0,
            )
            # as the trial was: followed, so the scene is solved for it too
            done = self.followed(lambda: self.set_variable(variable, chosen))
            if not done.get("ok"):
                return {**done, **result}
            result["applied"] = chosen
            if done.get("not_followed"):
                result["not_followed"] = done["not_followed"]
        return {"ok": True, **result}

    # --- the event log -----------------------------------------------------
    def get_events(self):
        """The scene's construction history, in order: what each event did,
        and for any the last fold could not apply, why not."""
        broken = {b["id"]: b["error"] for b in self._broken}
        events = self.doc.get("events") or []
        applied = len(events) if self._rollback is None else self._rollback
        model = units.model_unit(self.doc)

        def shown(event):
            """How each of a step's own values is shown and typed: its step in
            mm, its angle in degrees -- for an editor of the step."""
            found = {
                key: self._shown(_ARGUMENT_KINDS[key])
                for key in event
                if key in _ARGUMENT_KINDS
            }
            if event.get("op") == "position":  # its value is where it goes
                found["value"] = self._shown("length")
            return {"shown": found} if found else {}

        return {
            "rollback": self._rollback,
            "events": [
                {
                    "index": i,
                    "id": e["id"],
                    "target": e["target"],
                    "op": e.get("op", "rotate_from_angax"),
                    "label": _event_label(e, model),
                    "source": _event_source(e),
                    **shown(e),
                    # past the rollback point: part of the scene, not of what is
                    # currently being shown
                    **({"pending": True} if i >= applied else {}),
                    **({"error": broken[e["id"]]} if e["id"] in broken else {}),
                }
                for i, e in enumerate(events)
            ],
        }

    def _event_index(self, event_id):
        for i, event in enumerate(self.doc.get("events") or []):
            if event["id"] == event_id:
                return i
        raise KeyError(f"unknown event id {event_id!r}")

    def edit_event(self, event_id, changes):
        """Change a past event in place; everything recorded after it is
        re-applied on top, because the scene is rebuilt by folding the whole
        log.

        An edit that cannot itself replay is rolled back. One that applies but
        leaves *later* events with nothing to act on goes through and returns
        them under "broken" — refusing it would mean history could only be
        edited when nothing depended on it, which is most of the time not the
        interesting case.
        """
        index = self._event_index(event_id)
        if not isinstance(changes, dict) or not changes:
            return {"ok": False, "error": "changes must be a non-empty object"}
        if "id" in changes:
            return {"ok": False, "error": "an event's id is not editable"}

        def mutate(doc):
            edited = {**doc["events"][index], **_plain(changes)}
            doc["events"][index] = edited
            self._must_apply = edited["id"]

        return self._edit_log(mutate, f"edit event {event_id}")

    def _edit_log(self, mutate, label):
        """A deliberate edit to the log: applied even when it breaks what came
        after, as long as the edited event itself still works."""
        self._must_apply = None
        result = self._mutate_doc(mutate, label, tolerant=True)
        if result["ok"] and self._must_apply:
            failed = next(
                (b for b in self._broken if b["id"] == self._must_apply), None
            )
            if failed:  # the edit itself is the thing that cannot replay
                self.undo()
                self._redo.clear()
                return {"ok": False, "error": failed["error"]}
        return result

    def remove_event(self, event_id):
        """Drop one event and re-fold the log without it. Whatever depended on
        it comes back under "broken" rather than blocking the removal."""
        index = self._event_index(event_id)

        def mutate(doc):
            del doc["events"][index]

        return self._edit_log(mutate, f"remove event {event_id}")

    def move_event(self, event_id, index):
        """Reorder the log. Transforms do not commute, so this is a real edit:
        rotating then moving lands somewhere else than moving then rotating."""
        current = self._event_index(event_id)
        events = self.doc["events"]
        if not 0 <= index < len(events):
            return {"ok": False, "error": f"index must be 0..{len(events) - 1}"}
        reordered = list(events)
        reordered.insert(index, reordered.pop(current))
        stranded = _uncreated(reordered)
        if stranded:
            return {
                "ok": False,
                "error": (
                    f"that would put steps on {stranded} before it is created. "
                    f"An object has to exist before anything can happen to it."
                ),
            }

        def mutate(doc):
            moved = doc["events"].pop(current)
            doc["events"].insert(index, moved)
            self._must_apply = moved["id"]

        return self._edit_log(mutate, f"move event {event_id}")

    def goto_history(self, index):
        """Jump to any point on the timeline (undoing or redoing as needed)."""
        total = len(self._undo) + len(self._redo)
        if not 0 <= index <= total:
            return {"ok": False, "error": f"index must be 0..{total}"}
        current = len(self._undo)
        if index < current:
            return self.undo(current - index)
        if index > current:
            return self.redo(index - current)
        return {"ok": True}

    # --- serialization / round-trip ---------------------------------------
    def to_dict(self):
        return self.doc

    def _duplicate_source(self, event):
        """A pattern event as plain runnable magpylib: there is no library
        primitive for "N of these about an axis" or "N of these in a row", so
        each exports as the loop it means, and the arrangement stays
        parametric: change the count and the script follows."""
        target = event["target"]
        count = _lit(event.get("count", 1))
        # Collected and added once at the end, not one at a time inside the
        # loop: Collection.add rebuilds its source and sensor lists on every
        # call, so adding n children individually is quadratic. A 6000-magnet
        # halbach script takes 2.5 s that way and 0.6 s this way.
        body = [
            "_copies = []",
            f"for i in range(1, {count}):",
            f"    _copy = {target}.copy()",
        ]
        # Name the copies the way the studio does, because magpylib's copy()
        # would otherwise increment the label and give every one of them the
        # same wrong name (see _name_copy). Written as a concatenation rather
        # than an f-string so a label containing a brace or a quote cannot
        # break the line.
        label = self._objs[target].style.label if target in self._objs else None
        if label:
            body.append(f"    _copy.style.label = {label + ' #'!r} + str(i)")
        if event.get("op") == "duplicate_along":
            step = event.get("step") or [0, 0, 0]
            offsets = ", ".join(f"i * ({_lit(component)})" for component in step)
            body.append(f"    _copy.move(({offsets}))")
        else:
            spin = _lit(event.get("spin", 0))
            axis = _lit(event.get("axis", "z"))
            anchor = _lit(event.get("anchor", 0))
            body.append(
                f"    _copy.rotate_from_angax(i * 360 / ({count}), {axis}, "
                f"anchor={anchor})"
            )
            if event.get("spin"):
                body.append(
                    f"    _copy.rotate_from_angax(i * ({spin}), {axis}, anchor=None)"
                )
        # the copies go in the group the source was in when this step ran,
        # which is why a pattern needs one: a bare list would have to be
        # threaded into show()
        body.append("    _copies.append(_copy)")
        body.append(f"{self._parent_at(event.get('id'), target)}.add(*_copies)")
        return body

    def to_builder_script(self):
        """The scene as a `magpylib_studio.build` script which, run, builds
        this document again -- variables, formulas and patterns included.
        `to_script` is for anyone with magpylib; this is for whoever keeps
        the scene as code. See decision 0017 in `docs/decisions.md`."""
        from magpylib_studio import build

        return build.script_of(self)

    def to_script(self):
        """The document as runnable magpylib, folded in log order.

        Order is the whole point. Definitions used to be hoisted above every
        step, which reads more like handwritten code and is wrong the moment a
        pattern is involved: an object added to a group that was already
        patterned would be defined *before* the loop that copies the group,
        so the script built it into every copy too. Twelve magnets in the
        scene, fifteen in its own script, and a different field. Emitting each
        event where it happened is the only shape that cannot say that.

        The cost is that a Collection can no longer take its children as
        constructor arguments — it is written before they exist — so they join
        with `.add()`.
        """
        from magpylib_studio import importer

        # Only what happened to objects the log still holds. An object that
        # was removed leaves no definition behind, so a step naming it would
        # be a NameError in the exported file — the removal is expressed by
        # its absence, and so is everything that was done to it.
        # A branch no switch chooses is not in the scene, and plain magpylib
        # has no switch to keep it in: it is left out, as a removed object is.
        # Read off the document's own tree, which is the whole log's even
        # while a build stops short of it.
        alive = {
            spec["id"] for spec in _walk_specs(self.doc.get("objects") or [])
        } - self._branches_out(self.doc.get("objects") or [])
        # The tree as it ends up, which is what the definitions have to build:
        # a reparent is not written out, so an object belongs where it finally
        # is, not where it was created.
        spec_of, parent_of = {}, {}

        def index(specs, parent):
            for spec in specs:
                spec_of[spec["id"]] = spec
                parent_of[spec["id"]] = parent
                index(spec.get("children") or [], spec["id"])

        index(self.doc.get("objects") or [], None)

        log = [
            e
            for e in self.doc.get("events") or []
            if e.get("op") not in ("remove", "reparent") and e.get("target") in alive
        ]
        events = [e for e in log if e.get("op") != "create"]
        mirrors = [e for e in events if e.get("op") == "mirror"]
        needs_scipy = (
            mirrors
            or any(e.get("op") == "orientation" for e in events)
            or any(_parts_turned(spec.get("parts") or []) for spec in spec_of.values())
        )
        # A mesh read from a file is written as `pv.read(...)`, which is the
        # one import the studio does not itself need — see _mesh_source_lit.
        # A superquadric is written as the helper that computes it, magpylib
        # having no class for one, and that helper is numpy.
        mesh_sources = [
            (spec.get("params") or {}).get("mesh_source", {})
            for spec in spec_of.values()
        ]
        needs_pyvista = any(m.get("from") == "file" for m in mesh_sources)
        needs_superquadric = any(m.get("from") == "superquadric" for m in mesh_sources)
        # np.linspace and np.arange are how an evenly spaced run of values is
        # written, whether it reached the script as a path or as a parameter;
        # the mirror helper needs numpy too, and any of them is enough.
        needs_numpy = (
            mirrors
            or needs_superquadric
            or any(
                _path_call(e) or expressions.is_sampled(_op_path_value(e))
                for e in events
            )
            or any(
                expressions.is_sampled(value) or _param_lit(value).startswith("np.")
                for spec in spec_of.values()
                for value in (spec.get("params") or {}).values()
            )
        )
        lines = ["import magpylib as magpy"]
        if needs_numpy:
            lines.append("import numpy as np")
        if needs_pyvista:
            lines.append("import pyvista as pv")
        if needs_scipy:
            lines.append("from scipy.spatial.transform import Rotation as R")
        lines += class_imports(
            list(_types_in(spec_of.values())),
            any("part" in (spec.get("params") or {}) for spec in spec_of.values()),
        )
        # An expression goes into the script verbatim, which is what keeps the
        # script parametric — but `sqrt(2) * radius` needs `sqrt` in scope to
        # be worth anything. Filled in at the end, off the finished script
        # rather than off the document: a sampled template is emitted as
        # `np.cos` over the whole run, so what the document calls and what the
        # script calls are no longer the same list.
        maths_slot = len(lines)
        lines.append("")
        if needs_superquadric:
            lines += [*_SUPERQUADRIC_HELPER, ""]
        if mirrors:
            # A helper rather than a frozen pose per copy: magpylib has no
            # mirror, but a script that computes one stays parametric — the
            # copy still follows whatever the source does.
            lines += [*_MIRROR_HELPER, ""]
        variables = self.doc.get("variables") or {}
        if variables:
            # Real Python variables: the script stays parametric. Their limits
            # ride along in a comment — a slider is part of what a variable is,
            # and a script that dropped it said less than the panel beside it.
            var_bounds = self.doc.get("variable_bounds") or {}
            lines += [
                f"{name} = {_lit(value)}"
                + importer.bounds_comment(var_bounds.get(name))
                for name, value in variables.items()
            ]
            lines.append("")

        # What the script already binds. The sample is assigned in it, so a
        # scene with a variable or an object called `t` would lose whichever
        # of the two was written second.
        taken = set(variables) | set(spec_of)

        def define(target):
            """One object, plus the line that puts it in its group."""
            spec = spec_of[target]
            parts, factory = [], ""
            for key, value in spec.get("params", {}).items():
                if key == "mesh_source":
                    # Not a parameter but the call that makes the object:
                    # `TriangularMesh.from_pyvista(polydata=...)`. First in
                    # the argument list because it is what the object is.
                    factory, argument = _mesh_source_lit(value)
                    factory = f".{factory}"
                    parts.insert(0, argument)
                elif expressions.is_sampled(value):
                    # The sample is named just above the object that uses it,
                    # which is where a person writing this would put it.
                    sample, source = _sampled_source(value, taken)
                    lines.append(sample)
                    parts.append(f"{key}={source}")
                elif key == "part":
                    parts.append(f"part={part_source(value)}")
                else:
                    parts.append(f"{key}={_param_lit(value)}")
            if spec.get("style"):
                given = {p: _style_arg(p, v) for p, v in spec["style"].items()}
                parts.append(f"style={_nest(given)!r}")
            ctor = class_call(spec["type"])
            lines.append(f"{target} = {ctor}{factory}({', '.join(parts)})")
            if spec.get("solved_by") is not None:
                lines.append(
                    f"{target}.solved_by = {spec['solved_by']!r}{_SOLVED_KEPT}"
                )
            if spec.get("parts"):
                # sealed, then what it is made of, one part a line
                if spec.get("sealed"):
                    lines.append(f"{target}.sealed = True")
                layer = spec.get("parts_style") or {}
                lines.append(f"{target}.add(")
                lines.extend(_parts_source(spec["parts"], "    ", over=layer))
                lines.append(")")
                own = spec.get("style") or {}
                if spec.get("visible") is False or all(
                    own.get(path) == value for path, value in _HIDE_STYLE.items()
                ):
                    # hidden: magpylib draws what a collection holds whatever
                    # the collection's own style says, so its parts say it too
                    layer = {**layer, **_HIDE_STYLE}
                if layer:
                    given = {p: _style_arg(p, v) for p, v in layer.items()}
                    lines.append(f"{target}.set_children_styles({_nest(given)!r})")
            if parent_of.get(target) is not None:
                lines.append(f"{parent_of[target]}.add({target})")

        # The log, in order, in its own notation, so the script reads as the
        # steps that built the scene. Every object has a create event to be
        # emitted from: _migrate_events synthesises one for any spec that
        # arrived without it, so there is no such thing as an object the log
        # does not describe.
        for event in log:
            op = event.get("op")
            if op == "create":
                define(event["target"])
            elif op == "mirror":
                normal = (
                    event.get("normal") or _MIRROR_NORMALS[event.get("plane", "xy")]
                )
                lines.append(
                    f"{self._parent_at(event.get('id'), event['target'])}"
                    f".add(_mirror("
                    f"{event['target']}, {_lit(normal)}, "
                    f"{_lit(event.get('anchor', 0))}))"
                )
            elif op in ("duplicate_around", "duplicate_along"):
                lines += self._duplicate_source(event)
            else:
                # A path stated as a formula names its sample on a line of
                # its own, just above the call that draws with it — the same
                # shape as a parameter that is one.
                path = _op_path_value(event)
                sampled = None
                if expressions.is_sampled(path):
                    sample, sampled = _sampled_source(path, taken)
                    lines.append(sample)
                lines.append(f"{event['target']}.{_op_source(event, sampled)}")
        names = [spec["id"] for spec in self.doc.get("objects") or []]
        # Shown as loose objects, not wrapped in a Collection: the script must
        # bind exactly the objects this document holds, so importing it back
        # reproduces the same scene. A wrapper would come back as one nested
        # group and take every id inside it with it.
        lines += [
            "",
            f"magpy.show({', '.join(names)}, backend='plotly')"
            if names
            else "# empty scene",
        ]
        maths = expressions.math_names_in_source("\n".join(lines[maths_slot:]))
        if maths:
            lines.insert(maths_slot, f"from math import {', '.join(maths)}")
        return "\n".join(lines)
