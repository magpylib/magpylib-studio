"""The scenes `check-widget-browser.mjs` draws.

    python harness/widget_scenes.py OUT

Writes into OUT:

* ``state.json`` -- a nested scene as a widget's model holds it, for the
  pages that play the notebook themselves;
* ``still.html`` -- that scene saved, looking from `CAMERA`;
* ``run.html`` -- a sensor on a path past a turning magnet: a run that only
  moves, which the page plays from poses, over and over;
* ``morph.html`` -- a magnet that grows along its path: a run no motion can
  play, which carries its changes and plays them;
* ``mix.html`` -- magnets turning past a probe coloured by the field: posed
  magnets, and only the probe carried as it changes;
* ``ramp.html`` -- a coil whose current ramps: a run in which nothing drawn
  moves, which plays all the same;
* ``served.html`` -- the growing magnet again, with nothing carried: served a
  frame at a time, as a run past the carry limit is;
* ``morph-measured.html``, ``served-measured.html`` -- a magnet growing from
  10 to 20 mm beside a 10 mm cube, a corner of each measured, carried and
  served: 30 mm apart at the first step, 25.98 at the last;
* ``run.json``, ``served.json`` -- a run that moves and a served one as a
  model holds them, for pages that play the notebook themselves;
* ``panel.json`` -- what the ``studio`` backend leaves for the panel: a stack
  of turning rings and a probe, as the widget's state, with its legend;
* ``readings.json`` -- the studio's quiver example as its panel draws it, then
  again with the sensor moved: a sensor whose arrows are its own reading, for
  the panel's renderer to redraw while it is dragged; then, with a magnet
  standing by, whole and as a drag's later step draws it, only what moves;
* ``edit.json`` -- an editable view's model, a ring and a probe to edit, and
  the scene its session answers `get_scene` with;
* ``pencil.json`` -- a cell's magnet viewed read only, in the millimetres
  magpylib draws it in, and the scene and tree the pencil's session answers
  with, in metres;
* ``studio.json`` -- what the studio panel's engine answers for that scene:
  ``get_scene`` and ``object_tree``;
* ``collection.json`` -- an editable view of two magnets held as one
  collection, and the scene its session answers `get_scene` with;
* ``variables.json`` -- an editable view of a scene written in code, with a
  variable of each kind, the scene its session draws, and what it answers
  `get_variables` with: for the view's own variables panel;
* ``inspector.json`` -- the same view, with what its session answers
  `list_objects`, `get_params`, `get_transform`, `get_schema` and `get_values`
  with, per object: for the view's own object panel;
* ``lines.html`` -- a cube and a sensor in its plane of symmetry, saved with
  its field lines, which the page integrates from the grid it carries;
* ``many.html`` -- a hundred cubes, enough to be drawn as one batch, each
  still picked, hidden, faded, selected and dragged on its own;
* ``many-run.html`` -- those cubes and one more on a path above them, a run
  that plays as motion: the batch draws the moving one where it is;
* ``collection-trace.html`` -- a collection drawing a trace of its own, editable;
* ``variants.html`` -- a ring whose variants change how many magnets it has,
  saved with them: a row of them along the foot, and a click draws that one;
* ``run-variants.html`` -- a magnet on a path whose variants start it 30 mm
  apart, saved with every variant's run: a click and a scrub draw that
  variant's own step;
* ``sealed.html`` -- as many cubes sealed into one body, as a meshed magnet's
  cells are: picked, outlined and hidden whole;
* ``glyphs.html`` -- a cube, and a magenta dipole beside it: an arrow the
  view keeps the same size on screen, zoomed in or out;
* ``overlap.html`` -- two cubes, one pushed a quarter of its side into the
  other, a third clear of both, and a small cube in the corner of a
  tetrahedron, and a cylinder through the wall of a bored segment: overlaps
  shaded where they are, and a cube the pointer can mark on its own;
* ``applied.html`` -- a cube in a uniform field, a `UniformField`: an arrow
  through the corner and past it, and a tag saying how strong;
* ``shared.html`` -- that cube with two sensors on one colormap, one near
  and one far, each coloured over what it reads: one colour scale for both
  is a switch under their colour bar;
* ``colour-run.html`` -- that cube turning past such a sensor, a session's
  run: its scene draws the last step, which the view opens on, and the colour
  bar steps aside from the others;
* ``array.json`` -- the array example as the studio panel's engine answers
  it: a tile patterned into a row, the row into a layer, the layer again, the
  copies drawn on the nodes of what was patterned;
* ``pathed.json`` -- a magnet on a path, as the studio panel's engine
  answers it: what a drag of its handles must leave the path where the edit
  leaves it;
* ``standin.json`` -- a sensor with pixels, a wire and a cuboid, a cylinder
  segment, a cylinder, a sphere, a loop, a box and a tetrahedron, as the
  studio panel's engine answers them: the drags whose handles are on a
  stand-in -- a sensor or a wire resized, a polarization aimed -- the
  shapes' own grips, and a point picked up and moved;
* ``small.html`` -- a ring of centimetre magnets, edited (so drawn in metres,
  as a session draws), saved never drawn: the page frames it itself, as a
  notebook's first look does;
* ``expected.json`` -- what the check compares against: the camera, the
  legend's rows in tree order, and the small ring's span.
"""

import json
import pathlib
import sys
import warnings

import magpylib as magpy
import numpy as np

from magpylib_studio import threejs
from magpylib_studio.session import MagpylibStudioSession
from magpylib_studio.widget import SceneWidget

#: A parallel view from the front and a little above -- nothing the page
#: would arrive at by framing the scene itself.
CAMERA = {
    "projection": "parallel",
    "position": [0.0, -12.0, 4.0],
    "target": [0.0, 0.0, 0.5],
    "up": [0.0, 0.0, 1.0],
    "zoom": 1.5,
    "height": 10.0,
    "near": -80.0,
    "far": 400.0,
}


def ring(label, z):
    """Four magnets round the z axis, as a collection."""
    return magpy.Collection(
        *[
            magpy.magnet.Cuboid(
                polarization=(0, 0, 1),
                dimension=(1, 1, 1),
                position=(3, 0, z),
                style_label=f"{label} {i}",
            ).rotate_from_angax(90 * i, "z", anchor=0)
            for i in range(4)
        ],
        style_label=label,
    )


def small_ring():
    """Six 1 cm magnets on a 2.3 cm ring: an assembly's real size, in metres,
    which is a long way below the unit cube a three.js helper starts as."""
    return magpy.Collection(
        *[
            magpy.magnet.Cuboid(
                polarization=(1, 0, 0),
                dimension=(0.01, 0.01, 0.01),
                position=(0.023, 0, 0),
            ).rotate_from_angax(60 * i, "z", anchor=0)
            for i in range(6)
        ],
        style_label="small",
    )


def scene_to_edit():
    """A magnet and a probe, editable -- named, as the view names them, after
    the variables that hold them here."""
    magnet = magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(0.01, 0.01, 0.01))
    # y off the readout's four decimals: a value typed beside it shows
    # whether y is sent as it is, or as the box rounds it
    probe = magpy.Sensor(position=(0, 0.00012345, 0.02))
    return SceneWidget(magnet, probe, editable=True)


def ring_with_variants():
    """A ring of `n` magnets, and variants of 3 and 8 of them: a view of it,
    with the values in neither."""

    from typing import Annotated

    from magpylib_studio import Count, duplicate_around, scene

    @scene(variants={"three": {"n": 3}, "eight": {"n": 8}})
    def ring(n: Annotated[int, Count(2, 12)] = 5):
        magnet = magpy.magnet.Cuboid(
            polarization=(1, 0, 0), dimension=(0.004,) * 3, position=(0.02, 0, 0)
        )
        held = magpy.Collection(magnet, style_label="ring")
        duplicate_around(magnet, count=n, axis="z")
        return (held,)

    return SceneWidget(ring.build(), editable=True)


def run_with_variants():
    """A magnet on a five-step path, and variants that start it 30 mm apart:
    a run beside variants, each with its own."""

    from typing import Annotated

    from magpylib_studio import Length, scene

    @scene(variants={"left": {"start": -0.03}, "right": {"start": 0.0}})
    def slide(start: Annotated[float, Length(-0.05, 0.05)] = -0.03):
        magnet = magpy.magnet.Cuboid(
            polarization=(0, 0, 1), dimension=(0.006,) * 3, position=(start, 0, 0)
        )
        magnet.move(np.linspace((0, 0, 0), (0.03, 0, 0), 5), start=0)
        return (magnet,)

    return SceneWidget(slide.build(), editable=True)


def collection_with_a_trace():
    """A hidden collection with a trace of its own, holding a current and a
    magnet, its pattern's copies on its node: an editable view of it."""

    from magpylib_studio import duplicate_along, scene

    @scene
    def design():
        held = magpy.Collection(style_label="edges")
        held.style.model3d.add_trace(
            backend="generic",
            constructor="scatter3d",
            kwargs={
                "x": [0, 0.003, 0.003, 0, 0],
                "y": [0, 0, 0.003, 0.003, 0],
                "z": [0, 0, 0, 0, 0],
                "mode": "lines",
            },
        )
        loop = magpy.current.Circle(current=1, diameter=0.002)
        held.add(loop)
        outer = magpy.Collection(held)
        duplicate_along(held, 2, (0.01, 0, 0))
        apart = magpy.magnet.Cuboid(
            polarization=(0, 0, 1),
            dimension=(0.001, 0.001, 0.001),
            position=(0, 0.01, 0),
        )
        return outer, apart

    view = SceneWidget(design.build(), editable=True)
    view.hidden = ["held"]
    return view


def scene_with_a_collection():
    """Two magnets held as one collection, editable, named after the
    variables that hold them here."""
    left = magpy.magnet.Cuboid(
        polarization=(0, 0, 1), dimension=(0.01, 0.01, 0.01), position=(-0.01, 0, 0)
    )
    right = magpy.magnet.Cuboid(
        polarization=(0, 0, 1), dimension=(0.01, 0.01, 0.01), position=(0.01, 0, 0)
    )
    pair = magpy.Collection(left, right)
    return SceneWidget(pair, editable=True)


def scene_with_variables():
    """A scene written in code with a variable of each kind: a count with a
    slider range, a length with hard limits, a choice, a number with no range,
    and one that follows the others."""
    from typing import Annotated, Literal

    from magpylib_studio import Bounds, Count, derived, duplicate_around, scene

    @scene
    def design(
        n: Annotated[int, Count(2, 60, slider=(4, 20))] = 10,
        r: Annotated[float, Bounds(0.005, 0.08)] = 0.02,
        axis: Literal["x", "y", "z"] = "z",
        free: float = 3.0,
    ):
        derived("half", r / 2)
        m = magpy.magnet.Cuboid(
            dimension=(0.01, 0.01, 0.01),
            polarization=(0, 0, 1),
            position=(r, 0, 0),
            style_label="m",
        )
        magpy.Collection(m, style_label="ring")
        duplicate_around(m, count=n, axis=axis)

    return SceneWidget(design, editable=True)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    stack = magpy.Collection(ring("upper", 1), ring("lower", -1), style_label="stack")
    probe = magpy.Sensor(position=(0, 0, 0), style_label="probe")

    still = SceneWidget(stack, probe)
    (out / "state.json").write_text(json.dumps(still._saved()["state"]))
    still._camera = CAMERA
    still.write_html(out / "still.html")

    rotor = magpy.magnet.Cylinder(
        polarization=(1, 0, 0), dimension=(4, 1), style_label="rotor"
    )
    rotor.rotate_from_angax(np.linspace(0, 180, 30), "z", start=0)
    sweep = magpy.Sensor(
        position=np.linspace((-6, 0, 1.5), (6, 0, 1.5), 30), style_label="sweep"
    )
    run = SceneWidget(rotor, sweep, animation=True, repeat=True)
    if not run.payload.get("tracks"):
        raise SystemExit("run.html: the sweep should play as motion")
    run.write_html(out / "run.html")
    (out / "run.json").write_text(json.dumps(run._saved()))

    grow = magpy.magnet.Cuboid(
        polarization=(0, 0, 1),
        dimension=np.linspace((1, 1, 1), (2, 2, 2), 30),
        style_label="grow",
    )
    morph = SceneWidget(grow, animation=True)
    if not morph.payload.get("changes"):
        raise SystemExit("morph.html: a growing magnet carries its changes")
    morph.write_html(out / "morph.html")

    # the same run with nothing carried, as one past the limit is served
    limit, threejs._CARRY_LIMIT = threejs._CARRY_LIMIT, 0
    try:
        served = SceneWidget(grow, animation=True)
    finally:
        threejs._CARRY_LIMIT = limit
    if served._scene is None:
        raise SystemExit("served.html: nothing carried, so frames are served")
    served.write_html(out / "served.html")
    (out / "served.json").write_text(json.dumps(served._saved()))

    # a measurement on a part the run builds again at each step
    growing = magpy.magnet.Cuboid(
        polarization=(0, 0, 1),
        dimension=np.linspace((0.01,) * 3, (0.02,) * 3, 30),
        style_label="growing",
    )
    beside = magpy.magnet.Cuboid(
        polarization=(0, 0, 1), dimension=(0.01,) * 3, position=(0.04, 0, 0)
    )
    kept = threejs._CARRY_LIMIT
    for name, limit in (("morph-measured", kept), ("served-measured", 0)):
        threejs._CARRY_LIMIT = limit
        try:
            measured_run = SceneWidget(growing, beside, animation=True)
        finally:
            threejs._CARRY_LIMIT = kept
        measured_run.measure(
            (growing, (0.005, 0.005, 0.005)), (beside, (0.035, 0.005, 0.005))
        )
        measured_run.write_html(out / f"{name}.html")

    turning = magpy.Collection(
        *[
            magpy.magnet.Cuboid(
                polarization=(0, 0, 1), dimension=(1, 1, 1), position=(3, 0, 0)
            ).rotate_from_angax(angle, "z", anchor=0)
            for angle in range(0, 360, 30)
        ],
        style_label="ring",
    )
    turning.rotate_from_angax(np.linspace(0, 180, 30), "z", anchor=0, start=0)
    passing = magpy.Sensor(
        pixel=np.linspace((-1, 0, 0), (1, 0, 0), 5),
        position=np.linspace((-3, 0, 1), (3, 0, 1), 30),
        style_label="probe",
    )
    passing.style.pixel.field.source = "B"
    mix = SceneWidget(turning, passing, animation=True)
    if not (mix.payload.get("tracks") and mix.payload.get("changes")):
        raise SystemExit("mix.html: posed magnets and a carried probe")
    mix.write_html(out / "mix.html")

    coil = magpy.current.Circle(
        current=np.linspace(1, 100, 30), diameter=3, style_label="coil"
    )
    ramp = SceneWidget(coil, animation=True)
    if ramp.payload.get("tracks") != []:
        raise SystemExit("ramp.html: nothing drawn moves, so no tracks")
    ramp.write_html(out / "ramp.html")

    # what the `studio` backend writes for the panel, the stack turning
    spinning = magpy.Collection(
        ring("upper", 1), ring("lower", -1), style_label="stack"
    )
    spinning.rotate_from_angax(np.linspace(0, 90, 20), "z", anchor=0, start=0)
    panel = threejs.widget_state(
        threejs._capture((spinning, probe), animation=True, on_behalf_of="studio")
    )
    if not panel["state"]["tree"] or not panel["state"]["payload"].get("tracks"):
        raise SystemExit("panel.json: the legend and the motion should be there")
    (out / "panel.json").write_text(json.dumps(panel))

    # the quiver's sensor where it starts, and part-way through a drag
    session = MagpylibStudioSession()
    session.load_example("quiver")
    before = session.get_scene()
    session.set_transform("field", position=[0.004, 0.003, 0.012])
    after = session.get_scene()
    if before["readings"] != ["field"]:
        raise SystemExit("readings.json: the quiver's sensor should be a reading")
    # A drag's later step draws only what it moves (`partial`): the magnet,
    # and the sensor whose arrows read its field -- not a magnet standing by.
    session.set_transform("field", position=[0, 0, 0.012])
    session.add_object(
        "still",
        "magnet.Cuboid",
        params={
            "dimension": [0.005, 0.005, 0.005],
            "polarization": [0, 0, 1],
            "position": [0.03, 0, 0],
        },
    )
    whole = session.get_scene()
    session.begin_interaction()
    for x in (0.001, 0.002):
        session.apply_edits([{"objectId": "magnet", "position": [x, 0, 0]}])
        later = session.get_scene(partial=True)
    session.end_interaction()
    if later.get("partial") != ["field", "magnet"]:
        raise SystemExit(f"readings.json: a drag's step drew {later.get('partial')}")
    (out / "readings.json").write_text(json.dumps([before, after, whole, later]))

    # a scene to edit: the model a studio holds, and its session's answer
    studio = scene_to_edit()
    if not studio.editable or "probe" not in studio.payload["anchors"]:
        raise SystemExit("edit.json: the studio should hold a probe to edit")
    (out / "edit.json").write_text(
        json.dumps({"state": studio.get_state(), "scene": studio.payload})
    )
    # a cell's magnet, read only, drawn in the millimetres magpylib picks for
    # it, and the pencil's answer: the session's scene, drawn in metres
    looked = SceneWidget(
        magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(0.01, 0.01, 0.01))
    )
    shown = looked.get_state()
    looked.editable = True
    if (shown["payload"]["labels"]["x"], looked.payload["labels"]["x"]) != (
        "x (mm)",
        "x (m)",
    ):
        raise SystemExit("pencil.json: the pencil should change the unit")
    (out / "pencil.json").write_text(
        json.dumps({"state": shown, "scene": looked.payload, "tree": looked.tree})
    )
    # what the studio panel's engine answers: the scene, and its tree
    (out / "studio.json").write_text(
        json.dumps({"scene": studio.payload, "tree": studio.tree})
    )

    array = MagpylibStudioSession()
    array.load_example("array")
    (out / "array.json").write_text(
        json.dumps({"scene": array.get_scene(), "tree": array.object_tree()})
    )

    pathed = MagpylibStudioSession()
    # A tetrahedron centred on its position: its resize still scales the
    # drawing with the handles, as a cuboid's no longer does, and a turn
    # about its middle is a turn where it stands.
    corner = 0.005
    pathed.add_object(
        "mover",
        "magnet.Tetrahedron",
        {
            "polarization": [0, 0, 1],
            "vertices": [
                [corner, corner, corner],
                [corner, -corner, -corner],
                [-corner, corner, -corner],
                [-corner, -corner, corner],
            ],
        },
    )
    pathed.move("mover", [[0.01 * i, 0, 0] for i in range(1, 6)], start=0)
    (out / "pathed.json").write_text(
        json.dumps({"scene": pathed.get_scene(), "tree": pathed.object_tree()})
    )

    standin = MagpylibStudioSession()
    standin.add_object(
        "probe",
        "Sensor",
        {
            "position": [0.05, 0, 0],
            "pixel": [[[0, 0, 0], [0.02, 0, 0]], [[0, 0.01, 0], [0.02, 0.01, 0]]],
        },
    )
    standin.add_object(
        "aimed",
        "magnet.Cuboid",
        {
            "polarization": [0, 0, 1],
            "dimension": [0.01, 0.01, 0.01],
            "position": [-0.05, 0, 0],
        },
    )
    standin.add_object(
        "arc",
        "magnet.CylinderSegment",
        {"polarization": [0, 0, 1], "dimension": [0.01, 0.02, 0.01, 0, 90]},
    )
    for name, kind, params in (
        ("can", "magnet.Cylinder", {"dimension": [0.01, 0.01]}),
        ("ball", "magnet.Sphere", {"diameter": 0.01}),
        ("loop", "current.Circle", {"current": 1, "diameter": 0.01}),
        ("wire", "current.Polyline", {"current": 1}),
        ("box", "magnet.Cuboid", {"dimension": [0.01, 0.01, 0.01]}),
        (
            "tet",
            "magnet.Tetrahedron",
            {"vertices": [[0, 0, 0], [0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.01]]},
        ),
    ):
        if "current" not in params:
            params["polarization"] = [0, 0, 1]
        standin.add_object(name, kind, params)
    standin.move("can", [-0.05, -0.05, 0])
    standin.move("ball", [0, -0.05, 0])
    standin.move("loop", [0.05, -0.05, 0])
    standin.set_param("wire", "vertices", [[0, 0, 0], [0.02, 0, 0], [0.02, 0.01, 0]])
    standin.move("wire", [-0.05, 0.05, 0])
    standin.move("box", [0, 0.05, 0])
    standin.move("tet", [0.05, 0.05, 0])
    (out / "standin.json").write_text(
        json.dumps({"scene": standin.get_scene(), "tree": standin.object_tree()})
    )

    parametric = scene_with_variables()
    listed = parametric._session.get_variables()
    if [v["name"] for v in listed["variables"]] != ["n", "r", "axis", "free", "half"]:
        raise SystemExit("variables.json: a variable of each kind, in order")
    (out / "variables.json").write_text(
        json.dumps(
            {
                "state": parametric.get_state(),
                "scene": parametric.payload,
                "variables": listed,
            }
        )
    )
    objects = parametric._session.list_objects()
    (out / "inspector.json").write_text(
        json.dumps(
            {
                "state": parametric.get_state(),
                "scene": parametric.payload,
                "variables": listed,
                "objects": objects,
                "params": {
                    o["id"]: parametric._session.get_params(o["id"]) for o in objects
                },
                "transforms": {
                    o["id"]: parametric._session.get_transform(o["id"]) for o in objects
                },
                "schemas": {
                    o["id"]: parametric._session.get_schema(o["id"]) for o in objects
                },
                "values": {
                    o["id"]: parametric._session.get_values(o["id"]) for o in objects
                },
            }
        )
    )

    held = scene_with_a_collection()
    if held.payload["collections"] != {"pair": ["left", "right"]}:
        raise SystemExit("collection.json: the pair should hold left and right")
    (out / "collection.json").write_text(
        json.dumps({"state": held.get_state(), "scene": held.payload})
    )

    # Edited, so its session draws it in metres -- magpylib's own display would
    # pick millimetres, where 56 of them are nothing like small. Never drawn,
    # so no camera: the page frames it, with the box on -- the box is what
    # the first fit once framed wrong.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the ring's magnets have no names
        small = SceneWidget(small_ring(), editable=True, axes="box")
    if small._camera is not None or small.axes != "box":
        raise SystemExit("small.html: a view never drawn, with the box on")
    small.write_html(out / "small.html")
    span = max(high - low for low, high in small.payload["ranges"])

    # A sensor in a plane of the cube's symmetry, with its field lines (#45):
    # integrated by the page itself, from the field on a grid it carries.
    cube = magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(0.01, 0.01, 0.01))
    across = np.linspace(-0.02, 0.02, 5)
    plane = magpy.Sensor(pixel=[(x, 0, z) for x in across for z in across])
    plane.style.pixel.field.source = "B"
    SceneWidget(cube, plane, field_lines=True).write_html(out / "lines.html")
    # A hundred cubes, past the count a batch is drawn from (`BATCH_FROM` in
    # scene3d.mjs): one draw for them all, each its own when looked at
    rows = np.arange(-2, 3) * 0.008
    many = [
        magpy.magnet.Cuboid(
            polarization=(0, 0, 1), dimension=(0.005,) * 3, position=(x, y, z)
        )
        for x in rows
        for y in rows
        for z in np.arange(4) * 0.008
    ]
    SceneWidget(*many).write_html(out / "many.html")
    traveller = magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(0.005,) * 3)
    traveller.position = np.linspace((-0.016, 0, 0.04), (0.016, 0, 0.04), 10)
    run = SceneWidget(*many, traveller, animation=True)
    if not run.payload.get("tracks"):
        raise SystemExit("many-run.html: the traveller should play as motion")
    run.write_html(out / "many-run.html")
    body = magpy.Collection(
        *(
            magpy.magnet.Cuboid(
                polarization=(0, 0, 1), dimension=(0.005,) * 3, position=cube.position
            )
            for cube in many
        ),
        style_label="body",
    )
    body.sealed = True
    SceneWidget(body).write_html(out / "sealed.html")
    collection_with_a_trace().write_html(out / "collection-trace.html")
    ring_with_variants().write_html(out / "variants.html")
    run_with_variants().write_html(out / "run-variants.html")
    dipole = magpy.misc.Dipole(
        moment=(0, 0, 1), position=(0.014, 0, 0), style_color="#ff00ff"
    )
    SceneWidget(cube, dipole).write_html(out / "glyphs.html")
    pushed = [
        magpy.magnet.Cuboid(
            polarization=(0, 0, 1), dimension=(0.01,) * 3, position=at, style_label=name
        )
        for name, at in (
            ("a", (0, 0, 0)),
            ("b", (0.0075, 0, 0)),
            ("clear", (0, 0.03, 0)),
        )
    ]
    # a tetrahedron whose box's middle lies outside it, a cube in its corner
    corner = [(0.04, 0, 0), (0.05, 0, 0), (0.04, 0.01, 0), (0.04, 0, 0.01)]
    pushed += [
        magpy.magnet.Tetrahedron(
            polarization=(0, 0, 1), vertices=corner, style_label="t"
        ),
        magpy.magnet.Cuboid(
            polarization=(0, 0, 1),
            dimension=(0.004,) * 3,
            position=(0.041, 0.001, 0.001),
            style_label="u",
        ),
        # not convex, and its bore is no part of what the two share
        magpy.magnet.CylinderSegment(
            polarization=(0, 0, 1),
            dimension=(0.004, 0.008, 0.01, 0, 300),
            position=(0.07, 0, 0),
            style_label="s",
        ),
        magpy.magnet.Cylinder(
            polarization=(0, 0, 1),
            dimension=(0.012, 0.01),
            position=(0.078, 0, 0),
            style_label="c",
        ),
    ]
    SceneWidget(*pushed).write_html(out / "overlap.html")
    # one of each kind of corner, for the ruler (#125): a round surface and a
    # loop have none, a bent wire its ends and its bend, a loop a curve
    shapes = [
        magpy.magnet.Sphere(
            polarization=(0, 0, 1), diameter=0.01, position=(-0.03, 0, 0)
        ),
        magpy.magnet.Cylinder(
            polarization=(0, 0, 1), dimension=(0.01, 0.01), position=(-0.015, 0, 0)
        ),
        magpy.current.Circle(current=1, diameter=0.01, position=(0, 0, 0)),
        magpy.current.Polyline(
            current=1,
            vertices=[(0, 0, 0), (0.01, 0, 0), (0.01, 0.01, 0)],
            position=(0.015, 0, 0),
        ),
        magpy.magnet.Cuboid(
            polarization=(0, 0, 1), dimension=(0.01,) * 3, position=(0, 0.02, 0)
        ),
        # the same, 3 mm higher: two faces parallel and in sight, to measure
        magpy.magnet.Cuboid(
            polarization=(0, 0, 1), dimension=(0.01,) * 3, position=(0, 0.04, 0.003)
        ),
        magpy.magnet.CylinderSegment(
            polarization=(0, 0, 1),
            dimension=(0.005, 0.01, 0.01, 0, 90),
            position=(0.02, 0.02, 0),
        ),
        magpy.magnet.Tetrahedron(
            polarization=(0, 0, 1),
            vertices=[(0, 0, 0), (0.01, 0, 0), (0, 0.01, 0), (0, 0, 0.01)],
            position=(-0.03, 0.02, 0),
        ),
    ]
    # a quarter of a circle, finely drawn: a curve, its two ends corners
    shapes.append(
        magpy.current.Polyline(
            current=1,
            vertices=[
                (0.005 * np.cos(t), -0.03 + 0.005 * np.sin(t), 0)
                for t in np.linspace(0, np.pi / 2, 21)
            ],
        )
    )
    # what has no size, a point each: a dipole, one drawn at a size of its
    # own too, and a sensor of 2 x 2 pixels
    shapes += [
        magpy.misc.Dipole(moment=(0, 0, 1), position=(0.03, -0.02, 0)),
        magpy.misc.Dipole(
            moment=(0, 0, 1),
            position=(0.03, -0.04, 0),
            style_sizemode="absolute",
            style_size=0.01,
        ),
        magpy.Sensor(
            pixel=[[[x, y, 0] for x in (-0.002, 0.002)] for y in (-0.002, 0.002)],
            position=(0.03, 0.04, 0),
        ),
    ]
    SceneWidget(*shapes).write_html(out / "shapes.html")
    # a sphere across a ring's axis, 1 mm off it: 2 mm from the bore at its
    # nearest, 6 mm at its back, where a nearest point looked for from the
    # axis would stop (#125)
    bore = [
        magpy.magnet.CylinderSegment(
            polarization=(0, 0, 1), dimension=(0.005, 0.01, 0.01, 0, 360)
        ),
        magpy.magnet.Sphere(
            polarization=(0, 0, 1), diameter=0.004, position=(0.001, 0, 0)
        ),
    ]
    SceneWidget(*bore).write_html(out / "bore.html")
    # two cubes 20 mm apart, a corner of one measured to the same corner of
    # the other, set from python: the model a page plays a notebook with,
    # and a page saved with it (#125)
    pair = [
        magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(0.01,) * 3),
        magpy.magnet.Cuboid(
            polarization=(0, 0, 1), dimension=(0.01,) * 3, position=(0.02, 0, 0)
        ),
    ]
    # a corner of each, named by a point at it, as a script names an end
    measured = SceneWidget(*pair)
    measured.measure(
        (pair[0], (-0.005, -0.005, 0.005)), (pair[1], (0.015, -0.005, 0.005))
    )
    (out / "measured.json").write_text(json.dumps(measured._saved()["state"]))
    measured.write_html(out / "measured.html")
    from magpylib_material_response import UniformField

    soft = magpy.magnet.Cuboid(polarization=(0, 0, 1), dimension=(0.02, 0.02, 0.02))
    upright = UniformField(B=(0, 0, 0.1))  # its head just past the square's top
    SceneWidget(soft, upright).write_html(out / "applied.html")
    near = magpy.Sensor(pixel=[(x, 0, 0.012) for x in across], style_label="near")
    far = magpy.Sensor(pixel=[(x, 0, 0.03) for x in across], style_label="far")
    for sensor in (near, far):
        sensor.style.pixel.field.source = "B"
    SceneWidget(cube, near, far, field_lines=True).write_html(out / "shared.html")
    # and a cube turning past one: a session's run, whose scene draws its
    # last step and the frames the others, in magpylib's colours for each
    turning = magpy.magnet.Cuboid(
        polarization=(0, 0, 1), dimension=(0.01, 0.01, 0.01), position=(0.02, 0, 0)
    )
    turning.rotate_from_angax(np.linspace(0, 180, 10), "z", anchor=0, start=0)
    watched = magpy.Sensor(pixel=[(x, 0, 0.012) for x in across])
    watched.style.pixel.field.source = "B"
    stepped = SceneWidget(turning, watched, field_lines=True, animation=True)
    if not any(item.get("scale") for item in stepped.payload.get("pixels", [])):
        raise SystemExit("colour-run.html: a run with a colour bar at its start")
    stepped.write_html(out / "colour-run.html")

    rows = [obj.style.label for obj in [stack, *stack.children_all, probe]]
    expected = {"camera": CAMERA, "rows": rows, "small_span": span}
    expected["page_drag"] = page_drag(out)
    (out / "expected.json").write_text(json.dumps(expected))


#: How `page-drag.html`'s probe is dragged, from (0, 0, 4) mm: along its
#: plane, past the room its grid at rest leaves it, so the release slides
#: the grid -- then turned about z, off any plane the field keeps to.
PAGE_DRAGS = [
    {"position": [0.009, 0.0, 0.007]},
    {"orientation": [0.0, 0.0, 30.0]},  # degrees, as the view writes it
]


def page_drag(out):
    """``page-drag.html`` -- the solved plate example with its run, whose
    probe the page drags and draws the lines of itself (#176) -- and, after
    each of `PAGE_DRAGS` in turn, the lines a live view draws, for the
    page's to match. None, and no page, where material-response or its
    compiled kernels are not to be had."""
    from magpylib_studio import fieldlines

    if fieldlines.page_kernels() is None:
        return None
    try:
        from magpylib_studio.examples.solved_plate_run import solved_plate_run
    except ImportError:
        return None
    view = SceneWidget(solved_plate_run.build(), field_lines=True)
    view.write_html(out / "page-drag.html", variants=False)
    session = view._session
    drags = []
    for edit in PAGE_DRAGS:
        session.begin_interaction()
        session.apply_edits([{"objectId": "probe", **edit}])
        session.end_interaction()
        (lines,) = [
            item
            for item in session.get_scene()["fieldlines"]
            if item["object_id"] == "probe"
        ]
        drags.append({"edit": edit, "lines": lines})
    return {
        "frames": view.frames,
        "drags": drags,
        "arrows": page_arrows(out),
        "sources": page_sources(out),
    }


#: How `page-sources.html`'s magnet is dragged, from the origin: off the
#: probe's plane, which takes its lines through a box, then turned about x.
PAGE_SOURCE_DRAGS = [
    {"position": [0.004, 0.003, 0.0]},
    {"orientation": [30.0, 0.0, 0.0]},  # degrees, as the view writes it
]


def page_sources(out):
    """``page-sources.html`` -- a magnet beside a probe, nothing solved,
    which the page moves and turns and draws the probe's lines again for
    (#178) -- and the probe's lines a live view draws after each of
    `PAGE_SOURCE_DRAGS` in turn."""
    from magpylib_studio import grid

    magnet = magpy.magnet.Cuboid(
        polarization=(0, 0, 1),
        dimension=(0.01, 0.01, 0.005),
        style={"label": "magnet"},
    )
    probe = magpy.Sensor(
        position=(0, 0, 0.012),
        pixel=grid(0.02, 5, plane="xz"),
        style={"label": "probe", "pixel": {"field": {"source": "B"}}},
    )
    view = SceneWidget(magnet, probe, field_lines=True)
    view.write_html(out / "page-sources.html")
    session = view._session
    drags = []
    for edit in PAGE_SOURCE_DRAGS:
        session.begin_interaction()
        session.apply_edits([{"objectId": "magnet", **edit}])
        session.end_interaction()
        (lines,) = [
            item
            for item in session.get_scene()["fieldlines"]
            if item["object_id"] == "probe"
        ]
        drags.append({"edit": edit, "lines": lines})
    return {"drags": drags}


def page_arrows(out):
    """``page-drag-arrows.html`` -- a probe drawn as cones beside the plate
    solved once, which the page turns and colours again where it is dragged
    -- and the pixels a live view draws with it moved by `PAGE_DRAGS`' first."""
    from magpylib_studio import grid
    from magpylib_studio.examples.solved_plate_run import _solved

    probe = magpy.Sensor(
        position=(0, 0, 0.004),
        pixel=grid(0.02, 5, plane="xz"),
        style={"label": "probe", "pixel": {"field": {"source": "B"}}},
    )
    view = SceneWidget(_solved(), probe, field_lines=True)
    view.write_html(out / "page-drag-arrows.html")
    session = view._session
    session.begin_interaction()
    session.apply_edits([{"objectId": "probe", **PAGE_DRAGS[0]}])
    session.end_interaction()
    (pixels,) = [
        item for item in session.get_scene()["pixels"] if item["object_id"] == "probe"
    ]
    return {"edit": PAGE_DRAGS[0], "pixels": pixels}


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
