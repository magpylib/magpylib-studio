"""A sensor dragged on a saved page (#176): the page lays its grid, tests
what is inside and computes the field as python does, by
`magpylib_studio/static/pagefield.mjs` and material-response's compiled
kernels -- held here to `fieldlines.py`, through node (`page_field.mjs`).

Skipped where node or the kernels are not to be had (see
`fieldlines.page_kernels`), except where `MAGPYLIB_STUDIO_REQUIRE_KERNELS`
is 1, as CI sets it: there they fail."""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import warnings
from pathlib import Path

import magpylib as magpy
import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from magpylib_studio import fieldlines

REQUIRED = os.environ.get("MAGPYLIB_STUDIO_REQUIRE_KERNELS") == "1"
if not REQUIRED:
    pytest.importorskip("magpylib_material_response")
KERNELS = fieldlines.page_kernels()
if REQUIRED and (KERNELS is None or shutil.which("node") is None):
    pytest.fail(
        "MAGPYLIB_STUDIO_REQUIRE_KERNELS is 1, and node or "
        "magpylib-material-response's compiled kernels (0.15.0 on) are missing",
        pytrace=False,
    )
pytestmark = pytest.mark.skipif(
    KERNELS is None or shutil.which("node") is None,
    reason="needs node and material-response's compiled kernels",
)
DRIVER = Path(__file__).with_name("page_field.mjs")

#: Poses of the solved plate example's probe, from where it was saved: as
#: saved, slid in its plane, lifted off it (a box), and turned.
POSES = {
    "saved": ((0, 0, 0), None, None),
    "slid in its plane": ((0.005, 0, 0.003), None, None),
    "off its plane": ((0, 0.004, 0), None, False),
    "turned": ((0.002, 0, 0), (0, 0, 0.5), None),
}


def _in_node(folder, asked):
    """What `page_field.mjs` answers to `asked`, run by node on the kernels
    written to `folder`."""
    glue, wasm = KERNELS
    (folder / "mmr_kernels.js").write_text(glue, encoding="utf-8")
    (folder / "mmr_kernels_bg.wasm").write_bytes(wasm)
    (folder / "cases.json").write_text(json.dumps(asked))
    node = shutil.which("node")
    subprocess.run(  # noqa: S603 - node on our own driver and files
        [
            node,
            str(DRIVER),
            str(folder),
            str(folder / "cases.json"),
            str(folder / "answers.json"),
        ],
        check=True,
        timeout=120,
    )
    return json.loads((folder / "answers.json").read_text())


def _plate():
    from magpylib_studio.examples.solved_plate_run import solved_plate_run
    from magpylib_studio.widget import SceneWidget

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        view = SceneWidget(solved_plate_run.build(), field_lines=True)
    return view._session


def test_the_page_lays_grids_and_computes_the_field_as_python(tmp_path, monkeypatch):
    monkeypatch.setattr(fieldlines, "MATRIX_MEMORY", 0)  # every bit, no float32
    session = _plate()
    field = session.page_field()
    assert field is not None
    (key,) = field["sensors"]
    sensor = session._objs[key]
    sources = fieldlines.sources_of(session.scene)
    saved = sensor.position.copy()

    cases, expected = [], []
    for name, (shift, rotvec, flat) in POSES.items():
        posed = sensor.copy(position=saved + shift)
        if rotvec is not None:
            posed.orientation = Rotation.from_rotvec(rotvec)
        pose = {
            "position": posed.position.tolist(),
            "orientation": posed.orientation.as_quat().tolist(),
        }
        seeds = fieldlines.seeds_of(posed)
        grid = fieldlines.grid_around(sources, seeds, fieldlines.DRAG_POINTS, flat=flat)
        points = fieldlines.points_of(grid)
        start = fieldlines.seeds_of(sensor)
        cases.append(
            {
                "pose": pose,
                "points": fieldlines.DRAG_POINTS,
                "flat": flat,
                "from": {
                    "position": sensor.position.tolist(),
                    "orientation": sensor.orientation.as_quat().tolist(),
                },
            }
        )
        expected.append(
            {
                "name": name,
                "seeds": seeds,
                "grid": grid,
                "points": points,
                "inside": fieldlines.inside(sources, points),
                "field": fieldlines.field(sources, points, "B"),
                "holds": fieldlines.holds(grid, start, fieldlines.HELD_MARGIN),
                "slid": fieldlines.slide(grid, seeds, start),
            }
        )

    answers = _in_node(tmp_path, {"field": field, "key": key, "cases": cases})

    for want, got in zip(expected, answers, strict=True):
        name = want["name"]
        np.testing.assert_allclose(
            got["seeds"], want["seeds"], atol=1e-15, err_msg=name
        )
        grid = want["grid"]
        assert got["grid"]["shape"] == grid["shape"], name
        np.testing.assert_allclose(got["grid"]["axes"], grid["axes"], atol=1e-15)
        np.testing.assert_allclose(got["grid"]["origin"], grid["origin"], atol=1e-15)
        np.testing.assert_allclose(got["grid"]["step"], grid["step"], rtol=1e-14)
        points = np.reshape(got["points"], (-1, 3))
        np.testing.assert_allclose(points, want["points"], atol=1e-15, err_msg=name)
        # in or out alike, but where rounding puts a point on a face either way
        differ = np.flatnonzero(np.asarray(got["inside"], bool) != want["inside"])
        assert len(differ) == 0, (name, points[differ])
        # the field to the kernels' agreement, against the largest on the grid
        B, page = want["field"], np.reshape(got["field"], (-1, 3))
        size = np.linalg.norm(B, axis=1)
        error = np.linalg.norm(page - B, axis=1)
        assert np.all(error <= 1e-10 * size + 1e-12 * size.max()), (
            name,
            float((error / np.maximum(size, 1e-300)).max()),
        )
        assert got["holds"] == want["holds"], name
        if want["slid"] is None:
            assert got["slid"] is None, name
        else:
            slid, was = want["slid"]
            np.testing.assert_allclose(
                got["slid"]["grid"]["origin"], slid["origin"], atol=1e-15
            )
            np.testing.assert_array_equal(got["slid"]["was"], was, err_msg=name)


def _solved_apart():
    """The plate example's magnet and solved sheets, apart: fresh copies."""
    from magpylib_material_response.face_charge import ChargeSheet

    from magpylib_studio.examples.solved_plate_run import _solved

    solved = _solved()
    (sheet,) = [s for s in solved.sources_all if isinstance(s, ChargeSheet)]
    (magnet,) = [s for s in solved.sources_all if not isinstance(s, ChargeSheet)]
    return magnet, sheet


def _turned_about_three_axes():
    # a sheet moved and turned after its solve, the magnet turned too
    magnet, sheet = _solved_apart()
    magnet.rotate_from_rotvec((0.3, -0.5, 0.7), anchor=None)
    sheet.move((0.003, -0.002, 0.001)).rotate_from_rotvec((-0.2, 0.4, 0.1))
    return [magnet, sheet]


def _a_turned_collection_with_a_turned_child():
    magnet, sheet = _solved_apart()
    magnet.rotate_from_rotvec((0.1, 0.2, -0.4), anchor=None)
    together = magpy.Collection(magnet, sheet, override_parent=True)
    together.rotate_from_rotvec((0.5, -0.1, 0.3), anchor=(0.01, 0, 0)).move(
        (0, 0.004, -0.002)
    )
    return [together]


def _a_magnet_on_a_path():
    # a page draws a source at its last step
    magnet, sheet = _solved_apart()
    magnet.move(np.linspace((0, 0, 0), (0.02, 0.005, 0.003), 5), start=0)
    return [magnet, sheet]


def _a_cylinder_beside_them():
    # a cylinder magnet turned and moved, where the kernels have cylinders
    if "function cylinder_field(" not in KERNELS[0]:
        pytest.skip("the kernels have no cylinders")
    magnet, sheet = _solved_apart()
    cylinder = magpy.magnet.Cylinder(
        polarization=(0.3, -0.5, 0.9),
        dimension=(0.008, 0.005),
        position=(-0.012, -0.006, 0.01),
    )
    cylinder.rotate_from_rotvec((0.5, -0.2, 0.7))
    return [magnet, sheet, cylinder]


def _balls_and_a_dipole_beside_them():
    # a sphere and a dipole, each turned and moved
    magnet, sheet = _solved_apart()
    ball = magpy.magnet.Sphere(
        polarization=(0.3, -0.2, 1.0), diameter=0.008, position=(-0.02, 0.01, 0.01)
    )
    ball.rotate_from_rotvec((0.2, 0.5, -0.3))
    dipole = magpy.misc.Dipole(moment=(0.1, 0.4, -0.2), position=(0.015, -0.012, 0.02))
    dipole.rotate_from_rotvec((-0.4, 0.1, 0.6))
    return [magnet, sheet, ball, dipole]


def _triangle_magnets_beside_them():
    # a closed mesh, a tetrahedron and an open triangle, each turned and moved
    magnet, sheet = _solved_apart()
    corners = 0.004 * np.array(
        [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1.5)]
    )
    mesh = magpy.magnet.TriangularMesh.from_ConvexHull(
        polarization=(0.2, 0.7, -0.4), points=corners, position=(-0.022, 0.012, 0.01)
    )
    mesh.rotate_from_rotvec((0.3, 0.2, -0.5))
    tetra = magpy.magnet.Tetrahedron(
        polarization=(-0.5, 0.1, 0.8),
        vertices=0.004 * np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]),
        position=(0.02, -0.015, 0.012),
    )
    tetra.rotate_from_rotvec((-0.2, 0.6, 0.1))
    triangle = magpy.misc.Triangle(
        polarization=(0.3, 0.3, 1.0),
        vertices=[(0, 0, 0), (0.008, 0, 0), (0, 0.006, 0.002)],
        position=(0.0, 0.015, 0.02),
    )
    triangle.rotate_from_rotvec((0.5, -0.4, 0.2))
    return [magnet, sheet, mesh, tetra, triangle]


def _a_coil_beside_them():
    # a wire's straight segments, the loop turned and moved
    magnet, sheet = _solved_apart()
    loop = magpy.current.Polyline(
        current=5,
        vertices=[
            (-0.01, -0.01, 0),
            (0.01, -0.01, 0),
            (0.01, 0.01, 0),
            (-0.01, 0.01, 0),
            (-0.01, -0.01, 0),
        ],
        position=(0.005, -0.004, 0.012),
    )
    loop.rotate_from_rotvec((0.4, -0.3, 0.2))
    return [magnet, sheet, loop]


def _a_ring_beside_them():
    # a ring turned and moved, where the kernels have rings (MR #217)
    if "function circle_field(" not in KERNELS[0]:
        pytest.skip("the kernels have no rings")
    magnet, sheet = _solved_apart()
    ring = magpy.current.Circle(
        current=-3, diameter=0.012, position=(-0.01, 0.008, -0.006)
    )
    ring.rotate_from_rotvec((-0.3, 0.6, 0.1))
    return [magnet, sheet, ring]


@pytest.mark.parametrize(
    "scene",
    [
        _a_coil_beside_them,
        _a_ring_beside_them,
        _a_cylinder_beside_them,
        _balls_and_a_dipole_beside_them,
        _triangle_magnets_beside_them,
        _turned_about_three_axes,
        _a_turned_collection_with_a_turned_child,
        _a_magnet_on_a_path,
    ],
)
def test_the_page_computes_the_field_of_turned_and_moved_sources(
    scene, tmp_path, monkeypatch
):
    # #176, from MR's review: frames, collections and paths, B and H, at each
    # tolerance -- to the kernels' agreement at 0, and at 1e-6 and 1e-3 within
    # a hundredth of the tolerance of the largest field on the points (1.2e-9
    # and 3.7e-7 measured, near the large faces of the triangle magnets)
    monkeypatch.setattr(fieldlines, "MATRIX_MEMORY", 0)
    objects = scene()
    sources = fieldlines.sources_of(objects)
    probe = magpy.Sensor(pixel=[(0, 0, 0), (0.001, 0, 0), (0, 0, 0.001)])
    probe.style.pixel.field.source = "B"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        field = fieldlines.page_field(sources, {"probe": probe})
    assert field is not None
    rng = np.random.default_rng(176)
    points = rng.uniform((-0.04, -0.03, -0.02), (0.04, 0.03, 0.03), (300, 3))
    # and some within each ball and closed body, which few of those would hit
    bodies = (magpy.magnet.TriangularMesh, magpy.magnet.Tetrahedron)
    points = np.vstack(
        [points]
        + [
            x.position + rng.uniform(-0.25, 0.25, (10, 3)) * x.diameter
            for x in sources
            if isinstance(x, magpy.magnet.Sphere)
        ]
        + [
            x.position
            + x.orientation.apply(
                rng.uniform(-0.6, 0.6, (10, 3)) * x.dimension[[0, 0, 1]]
            )
            for x in sources
            if isinstance(x, magpy.magnet.Cylinder)
        ]
        + [
            x.position + rng.uniform(-0.001, 0.001, (10, 3))
            for x in sources
            if isinstance(x, bodies)
        ]
    )
    tolerances = [0, 1e-6, 1e-3]
    asked = [
        {
            "field": field,
            "points": points.ravel().tolist(),
            "kind": kind,
            "tolerances": tolerances,
        }
        for kind in ("B", "H")
    ]
    answers = _in_node(tmp_path, {"fields": asked})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        within = fieldlines.inside(sources, points)
    np.testing.assert_array_equal(np.asarray(answers[0]["inside"], bool), within)
    for kind, answer in zip(("B", "H"), answers, strict=True):
        at_each = answer["fields"]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # observers inside the solved part
            want = fieldlines.field(sources, points, kind)
        size = np.linalg.norm(want, axis=1)
        for tolerance, got in zip(tolerances, at_each, strict=True):
            error = np.linalg.norm(np.reshape(got, (-1, 3)) - want, axis=1)
            allowed = 1e-10 * size + (1e-12 + tolerance / 100) * size.max()
            assert np.all(error <= allowed), (
                kind,
                tolerance,
                float((error / size.max()).max()),
            )


def test_the_page_lays_a_set_region_and_reads_a_map_as_python(tmp_path):
    """A region set on a turned, moved sensor: the box the page puts it at,
    back in the sensor's frame, the grids it lays over it -- flat, through
    it, with a step's room -- whether the pixels lie in it, and what a map on
    it shows, as `fieldlines.py` has them."""
    from magpylib_studio.examples import EXAMPLES
    from magpylib_studio.widget import SceneWidget

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        view = SceneWidget(
            EXAMPLES["helmholtz"].scene.build(), field_lines=True, field_map=True
        )
    session = view._session
    (rule,) = session.get_scene()["fieldlines"]
    sensor = session._objs[rule["object_id"]]
    sensor.position = (0.002, -0.001, 0.003)
    sensor.orientation = Rotation.from_rotvec([0.1, -0.2, 0.3])
    turned = Rotation.from_rotvec([0.0, 0.0, 0.4]).as_matrix()
    region = {
        "centre": [0.001, 0.002, 0.0],
        "axes": turned.tolist(),
        "size": [0.02, 0.03, 0.01],
    }
    pose = {
        "position": sensor.position.tolist(),
        "orientation": sensor.orientation.as_quat().tolist(),
    }
    seeds = fieldlines.seeds_of(sensor)
    session.set_field_region(rule["object_id"], None)
    session.set_field_region(
        rule["object_id"], fieldlines.region_in_world(sensor, region)
    )
    (regioned,) = session.get_scene()["fieldlines"]
    asked = [
        {
            "region": region,
            "pose": pose,
            "seeds": seeds.tolist(),
            "points": 2500,
            "item": item,
        }
        for item in (rule, regioned)
    ]
    answers = _in_node(tmp_path, {"regions": asked})

    box = fieldlines.region_in_world(sensor, region)
    for item, got in zip((rule, regioned), answers, strict=True):
        for key in ("centre", "axes", "size"):
            np.testing.assert_allclose(got["box"][key], box[key], atol=1e-15)
        back = fieldlines.region_of(sensor, box)
        for key in ("centre", "axes", "size"):
            np.testing.assert_allclose(got["back"][key], back[key], atol=2e-12)
        for name, grid in (
            ("flat", fieldlines.grid_in(box, 2500, flat=True)),
            ("deep", fieldlines.grid_in(box, 2500, flat=False)),
            ("rimmed", fieldlines.rimmed(box, 2500, flat=True)),
        ):
            assert got[name]["shape"] == grid["shape"], name
            np.testing.assert_allclose(got[name]["step"], grid["step"], rtol=1e-14)
            np.testing.assert_allclose(got[name]["origin"], grid["origin"], atol=1e-15)
        assert got["inPlane"] == fieldlines.in_plane_of(box, seeds)
        np.testing.assert_allclose(
            got["levels"], fieldlines.map_levels(item), rtol=1e-12
        )


def test_a_page_saved_without_its_map_draws_it_as_python(tmp_path):
    """A page saved with the map off, its eye clicked: the page draws the
    map with its own kernels, reading what python's map reads; and a drag
    after it keeps the region's depth."""
    from magpylib_studio.examples import EXAMPLES
    from magpylib_studio.widget import SceneWidget, _page_field

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        view = SceneWidget(EXAMPLES["helmholtz"].scene.build(), field_lines=True)
    session = view._session
    payload = {**session.get_scene(), "page_field": _page_field(session)}
    (saved,) = payload["fieldlines"]
    assert saved["map"] is False
    got = _in_node(
        tmp_path, {"switched": {"payload": payload, "key": saved["object_id"]}}
    )

    view.field_map = True
    (python,) = view._session.get_scene()["fieldlines"]
    assert got["switched"] is True
    assert got["again"] is False
    assert got["map"] is True
    np.testing.assert_allclose(got["levels"], python["map_levels"], rtol=1e-3)
    # and a nudge after it keeps the region as deep as python laid it
    assert saved["region"]["size"][2] > 0
    np.testing.assert_allclose(got["depth"], saved["region"]["size"][2], rtol=1e-9)


def _decoded(item):
    """An item's field along its grid's axes and its inside, as numbers."""
    raw = np.frombuffer(base64.b64decode(item["values"]), dtype="<i2")
    along = raw.astype(float).reshape(-1, 3) * item["scale"]
    bits = np.frombuffer(base64.b64decode(item["inside"]), dtype=np.uint8)
    inside = np.unpackbits(bits, bitorder="little")[: len(along)].astype(bool)
    return along, inside


def _a_tetrahedron_beside_a_sensor():
    sensor = magpy.Sensor(
        pixel=np.mgrid[-2:3, -2:3, 0:1].reshape(3, -1).T * 0.002,
        position=(0, 0, 0.012),
    )
    sensor.style.pixel.field.source = "B"
    magnet = magpy.magnet.Tetrahedron(
        polarization=(0.2, -0.4, 0.9),
        vertices=((0, 0, 0), (0.01, 0, 0), (0, 0.01, 0), (0, 0, 0.01)),
    )
    return [magnet, sensor]


@pytest.mark.parametrize(
    ("scene", "key", "shift", "turn"),
    [
        ("tolerance", "magnet", (0.003, -0.002, 0.001), (0, 0, 25)),
        ("helmholtz", "upper_coil", (0.004, 0.0, -0.003), None),
        ("versions", "inlay1", (0.0, 0.002, 0.001), (15, 0, 0)),
        (_a_tetrahedron_beside_a_sensor, None, (0.002, 0.001, -0.002), (0, 20, 10)),
        # and a sensor, as #176 drags it, through the same editor
        ("tolerance", "probe", (0.002, 0.001, 0.0), (0, 0, 20)),
    ],
)
def test_a_page_moves_a_magnet_or_a_coil_and_draws_as_python(
    scene, key, shift, turn, tmp_path, monkeypatch
):
    """#178: a magnet, a coil or a group of them dragged on a page and let
    go, its frames drawn on the way: the lines of every sensor at rest on
    the grid python lays once the source has moved, the same field, inside
    and seeds -- and its pixels and its pose."""
    from magpylib_studio.examples import EXAMPLES
    from magpylib_studio.widget import SceneWidget, _page_field

    monkeypatch.setattr(fieldlines, "MATRIX_MEMORY", 0)
    objects = scene() if callable(scene) else EXAMPLES[scene].scene.build()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        view = SceneWidget(objects, field_lines=True)
    session = view._session
    if key is None:
        (key,) = [
            k for k, o in session._objs.items() if not isinstance(o, magpy.Sensor)
        ]
    payload = {**session.get_scene(), "page_field": _page_field(session)}
    field = payload["page_field"]
    assert key in field["movable"] or key in field["sensors"]
    edit = {
        "objectId": key,
        "position": (np.add(payload["anchors"][key], shift)).tolist(),
    }
    if turn is not None:
        was = Rotation.from_rotvec(payload["orientations"][key], degrees=True)
        turned = Rotation.from_rotvec(turn, degrees=True) * was
        edit["orientation"] = turned.as_rotvec(degrees=True).tolist()
    got = _in_node(tmp_path, {"moved": {"payload": payload, "edit": edit, "frames": 3}})
    assert got["movable"] is True
    assert got["committed"]["ok"] is True
    assert all(p["ok"] for p in got["previews"])
    sensors = set(field["sensors"])
    # a source's drag draws every sensor again, a sensor's itself
    redrawn = {key} if key in sensors else {key, *sensors}
    assert all(redrawn <= set(p["partial"]) for p in got["previews"])
    # mid-drag, the field split into what stands still and what moves is the
    # whole field, to the 16 bits it is sent in
    assert got["midDrag"]
    for each in got["midDrag"]:
        assert each["worst"] <= 1.01 * each["quantum"], each

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert session.apply_edits([edit])["ok"]
        python = session.get_scene()
    page = {i["object_id"]: i for i in got["fieldlines"]}
    for want in python["fieldlines"]:
        name = want["object_id"]
        if name not in sensors:
            continue
        have = page[name]
        assert have["shape"] == want["shape"], name
        np.testing.assert_allclose(have["origin"], want["origin"], atol=1e-12)
        np.testing.assert_allclose(have["axes"], want["axes"], atol=1e-12)
        np.testing.assert_allclose(have["step"], want["step"], rtol=1e-12)
        np.testing.assert_allclose(have["seeds"], want["seeds"], atol=1e-9)
        along, inside = _decoded(have)
        expected, within = _decoded(want)
        np.testing.assert_array_equal(inside, within, err_msg=name)
        # each to 16 bits of its own peak, and the sheet kernel's tolerance
        quantum = have["scale"] + want["scale"]
        np.testing.assert_allclose(along, expected, atol=2 * quantum, err_msg=name)
    for want in python.get("pixels", []):
        if want["object_id"] in sensors and want.get("vectors"):
            (have,) = [p for p in got["pixels"] if p["object_id"] == want["object_id"]]
            np.testing.assert_allclose(have["vectors"], want["vectors"], atol=1e-6)
    # the box framing the scene holds what moved
    for k, (low, high) in enumerate(got["ranges"]):
        assert low <= got["anchors"][key][k] <= high
    for name in [key, *python["collections"].get(key, [])]:
        np.testing.assert_allclose(
            got["anchors"][name], python["anchors"][name], atol=1e-12
        )
        np.testing.assert_allclose(
            got["orientations"][name], python["orientations"][name], atol=1e-9
        )


def test_a_solved_scene_moves_its_sensors_only():
    """#178: a magnet beside a solved plate stays where it is on a page --
    its move would change the solution -- and the sensor still moves."""
    from magpylib_studio.examples import EXAMPLES
    from magpylib_studio.widget import SceneWidget, _page_field

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        view = SceneWidget(EXAMPLES["slide"].scene.build(), field_lines=True)
    field = _page_field(view._session)
    assert field["movable"] == []
    assert field["fixed"]  # and the export says why
    assert field["sensors"]


def test_a_page_moves_a_pattern_whole_only():
    """#178: a pattern's part moved alone -- its source, a copy, a magnet
    inside one -- would leave the rest where it was, which only a rebuild
    places: the group holding all of it moves, they stay."""
    from magpylib_studio import duplicate_along, scene
    from magpylib_studio.widget import SceneWidget, _page_field

    @scene
    def patterned():
        everything = magpy.Collection(style_label="everything")
        group = magpy.Collection(style_label="group")
        everything.add(group)
        group.add(
            magpy.magnet.Cuboid(
                dimension=(0.005,) * 3, polarization=(0, 0, 1), style_label="a"
            ),
            magpy.magnet.Cuboid(
                dimension=(0.005,) * 3,
                polarization=(0, 0, 1),
                position=(0, 0.008, 0),
                style_label="b",
            ),
        )
        probe = magpy.Sensor(
            pixel=[(x, 0, 0) for x in (-0.01, 0, 0.01)],
            position=(0, 0, 0.015),
            style_label="probe",
        )
        probe.style.pixel.field.source = "B"
        duplicate_along(group, 3, (0.015, 0, 0))
        return everything, probe

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        view = SceneWidget(patterned.build(), field_lines=True)
    assert _page_field(view._session)["movable"] == ["everything"]
