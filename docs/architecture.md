# How it works inside

_For contributors and for anyone driving the engine from another frontend. Using
the studio needs none of this; see the [README](../README.md). This is the one
description of the system as it is: when it and the code disagree, one of them
is wrong and gets fixed. Why it is this way is in [decisions.md](decisions.md);
what is next is in [roadmap.md](roadmap.md)._

## The parts

| Part                  | Where                                             | What it is                                                                                                                                                             |
| --------------------- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| the engine            | `magpylib_studio/session.py`                      | `MagpylibStudioSession`: the document, the build, and every operation the GUI, the widget, the builder and the RPC call                                                |
| the scene function    | `magpylib_studio/recording.py`, `hook.py`         | `@scene` and studio's words: a plain magpylib function recorded into a document through magpylib's hook, or a copy of it from outside                                  |
| the document builder  | `magpylib_studio/build.py`                        | `Scene`: a document written one operation at a time, underneath the recorder; the writer that turns a document back into a function                                    |
| expressions           | `magpylib_studio/expressions.py`                  | the hermetic expression language of the document                                                                                                                       |
| units                 | `magpylib_studio/units.py`                        | unit kinds, the shown units, reading `15 mm`                                                                                                                           |
| meshes                | `magpylib_studio/meshes.py`                       | STL reader, hulls, superquadrics, validity checks, the resolved-mesh cache                                                                                             |
| import                | `magpylib_studio/importer.py`                     | `load_script` (run a script, intercept `show()`), `document_from_objects`                                                                                              |
| scripts outside       | `magpylib_studio/runner.py`                       | a script run in a process of its own -- the script tab's save, Open in Studio -- handing back documents, the meshes carried                                            |
| transport             | `magpylib_studio/rpc.py`, `__main__.py`           | one JSON object per line on stdio; `rpc.handle` is what the widget's connection calls too                                                                              |
| drawing               | `backend.py`, `viewer.py`, `plotly_view.py`       | `magpy.show(backend="studio" \| "widget")`, where a script's figure goes, the plotly figure                                                                            |
| the 3D view's data    | `magpylib_studio/threejs.py`                      | the scene payload the renderer draws (NaN sent as `null`, restored in the view)                                                                                        |
| the notebook widget   | `magpylib_studio/widget.py`, `static/`            | `SceneWidget`, an anywidget; `static/widget.js` is the committed bundle of the renderer, `legend.mjs`, `colorbar.mjs`, `drag.mjs`, `variables.mjs` and `inspector.mjs` |
| the agent skill       | `magpylib_studio/.agents/skills/magpylib-studio/` | `SKILL.md` and a reference generated from the builder's docstrings, shipped in the wheel                                                                               |
| the VS Code extension | `vscode-extension/`                               | `src/extension.ts` the host, `engineClient.ts` the RPC client, one `.ts` per sidebar view, `media/` the webview scripts, `harness/` checks                             |
| the JupyterLab tab    | `jupyterlab-extension/`                           | a `.magpy.json` as the editable widget in a tab of its own; built into `labextension/`, committed, installed by the wheel                                              |
| the renderer          | `magpylib_studio/static/scene3d.mjs`              | three.js; one node per studio id; handles; the keys table both hosts use; bundled into `static/widget.js`, the source not shipped                                      |
| tools                 | `tools/`                                          | `build-widget.sh`, `check-package-alone.py`, `write-skill-reference.py`, `replay-magpylib-docs.py`                                                                     |
| the agent evaluation  | `evals/`                                          | tasks with checkable targets, a runner for Claude Code headless, results kept in git                                                                                   |
| tests                 | `tests/`, `vscode-extension/src/test/`            | the engine suite, the extension suite in a real Extension Development Host, browser checks of the widget                                                               |

## The engine and magpylib's versions

The engine needs magpylib 6.1 (`magpylib>=6.1`), the first release with what it
is built on: the style property tree it reads and writes styles through
(`schema()`, `set`, `set_values()`), path-valued physics properties
(`current=[100, 200, 300]`), the display-backend API the 3D view draws through,
with each sensor's pixels handed over as a `pixels` trace (`draws_pixels`) and
its pixel helpers, and `Panel.objects`, which gives a bare `magpy.show()` a
legend.

## The document

A scene is one JSON object, saved verbatim as `.magpy.json`
([0013](decisions.md#0013-the-saved-file-is-the-document)):

```json
{
  "version": 3,
  "variables": { "n": 10, "radius": 0.023, "stagger": "=360/(2*n)" },
  "variable_bounds": {
    "n": {
      "integer": true,
      "min": 2,
      "max": 60,
      "soft_min": 4,
      "soft_max": 20
    },
    "radius": { "min": 0.005, "max": 0.08, "unit": "length" }
  },
  "variants": { "compact": { "n": 8, "radius": 0.018 }, "wide": { "n": 16 } },
  "model_unit": "mm",
  "field_unit": "mT",
  "events": [
    {
      "id": "e1",
      "op": "create",
      "target": "ring1",
      "type": "Collection",
      "style": { "label": "Ring 1" }
    },
    {
      "id": "e2",
      "op": "create",
      "target": "r1",
      "type": "magnet.Cuboid",
      "parent": "ring1",
      "params": {
        "dimension": [0.01, 0.01, 0.01],
        "polarization": [1, 0, 0],
        "position": ["=radius", 0, 0]
      }
    },
    {
      "id": "e3",
      "op": "duplicate_around",
      "target": "r1",
      "count": "=n",
      "axis": "z",
      "spin": "=360/n"
    },
    {
      "id": "e4",
      "op": "rotate_from_angax",
      "target": "ring1",
      "angle": "=stagger",
      "axis": "z",
      "anchor": 0
    }
  ],
  "objects": ["…a projection, never written to…"]
}
```

- **`events` is the whole scene**
  ([0001](decisions.md#0001-the-document-is-the-log)). Ops: `create`, `remove`,
  `reparent`; the transforms `move`, `rotate_from_angax`, `rotate_from_rotvec`,
  `position`, `orientation`; the patterns `duplicate_around`, `duplicate_along`,
  `mirror`. A `create` carries the object's type, constructor `params`, `style`
  (dotted paths nested), its `parent`, and for a `TriangularMesh` a
  `mesh_source` instead of vertices
  ([0002](decisions.md#0002-record-the-call-not-the-result)). What an object
  _is_ is edited on its create event; what happened _to_ it is appended.
- **A sealed collection** (`sealed: true` on its create,
  `collection.sealed = True` in a script) is one object made of `parts`: data on
  its create, a type, plain `params` with the pose among them (`position`,
  `orientation` as a rotation vector in degrees) and a `style` each, no id, step
  or variable. A part's pose is kept in the collection's frame where it was
  made, so the collection's own steps put it where it is. `parts_style` is one
  style over every part that has the property, as magpylib's
  `set_children_styles`; on import what every part sets alike goes there and
  each keeps its differences. Its own label, description, legend and traces stay
  its own. A view draws it as one node, its parts' traces keyed to it; a scene
  function's parts are taken in as data, never made objects.
- **A switch** (`switch: "=version"` on a collection's create, `choose(version)`
  in a script) holds a branch for each value of a choice: each child's create
  carries its `branch`, and the build sets aside every branch but the one the
  choice has, out of the scene and out of the objects every consumer reads, with
  its steps applied, so it comes back as it was
  ([0051](decisions.md#0051-a-choice-picks-a-structure-with-a-switch)).
- **A uniform field** (`UniformField`, of magpylib-material-response) is an
  object whose one parameter is `B`, sent as `fields` with every scene, global,
  for the corner to add up
  ([0046](decisions.md#0046-a-uniform-field-is-a-source)). An old document's
  `H_ext` opens as one `UniformField`, or is left out with a warning where one
  cannot say it
  ([0060](decisions.md#0060-an-old-h_ext-opens-as-a-uniform-field)).
- **A solved face-charge sheet** (`face_charge.ChargeSheet`, from
  magpylib-material-response, imported when a document first names it) is its
  constructor's arguments: `vertices`, `faces`, `charge_densities`, `panels` and
  `mean_polarization`
  ([0041](decisions.md#0041-a-solved-face-charge-sheet-is-data-in-a-document)).
  The engine solves it again within a host's edit
  ([0048](decisions.md#0048-the-engine-solves-a-sheet-again)), or a notebook
  does ([0045](decisions.md#0045-a-notebook-answers-an-edit-in-its-step)).
  Scripts import the class by name; the recorder reads them off the sheet, which
  magpylib's hook reports as the `CustomSource` it extends. Its colour level is
  its style, `charge.level`, kept and edited as any style is. A view draws it
  with the charge `get_trace` colours it by; it moves and turns as a whole,
  offering no parameter to edit, and field lines stop inside it. An object of a
  class the table lacks is left out, said by its label, class and package.
- **Any numeric value may be an expression**: a string starting with `=`, over
  `variables` ([0003](decisions.md#0003-expressions-are-hermetic)). A run of
  points may be a `sampled` node, a formula of `t` with a `count` and a range,
  so a pixel grid or a path can follow a variable, count included.
- **`variable_bounds`** holds hard limits (`min`, `max`, enforced in the build),
  the slider range (`soft_min`, `soft_max`), `integer`, `options` for a choice,
  and `unit`, the kind a variable measures
  ([0008](decisions.md#0008-units-are-metadata)). `model_unit` and `field_unit`
  say what the scene is _shown_ in; the numbers stay SI.
- **`variants`** names sets of values for the variables, a variant each:
  `{name: {variable: value}}`, a finite number or a choice's name, never an
  expression, stored as numbers in the variables' order. A variant may leave
  variables out. `use_variant` sets the ones it names as one step; which one the
  scene is in is read off the variables, never stored: of those whose values
  hold, the one naming the most. Saving, renaming or removing one rebuilds
  nothing. A variant is checked as the combination it makes: values the limits
  refuse, its own or a formula's following them, are refused when it is saved; a
  change of limits that would strand one is refused, naming it; one a later
  formula makes unusable is listed in `get_variables` as `unusable`, with why,
  and not used. Renames and removals of variables reach every variant; a
  variable made a formula leaves them. An older studio carries the key untouched
  ([0013](decisions.md#0013-the-saved-file-is-the-document)), so the version
  stays 3.
- **One id names one object** in the whole log. An id a removed object had,
  given to a new one, retires the removed object's steps to an id of their own
  (`magnet~1`), and a file written before is read the same way when opened;
  copies take ids no step has named.
- **Hidden objects** stay in the scene and in the field: hiding sets magpylib's
  own `model3d.showdefault` and `path.show` on the leaf specs, keeping the prior
  values in `hidden_style` for an exact restore, so nothing else is recoloured.
  A sealed collection is a leaf here: the switches go on its own style, and its
  parts take them from it when built.
- **A `model3d` trace** is held as the values set on it, numpy as lists, its
  `args` a tuple again where magpylib takes it; one made at show time
  (`updatefunc`) is code, left out by an import or a recording, which says so
  ([0034](decisions.md#0034-a-model3d-trace-is-kept-as-data)).
- **Versioning**: `DOC_VERSION` is stamped on every document that passes through
  a session; an older one is migrated, a newer one refused; unknown keys
  survive. A JSON Schema at `vscode-extension/schemas/magpy-scene.schema.json`
  is validated against every example.

## The build

`_build` folds the whole log from the start on every change: construct and
attach each `create`, detach a `remove`'s subtree, move a `reparent`'s, then
replay the transforms and patterns in order. 1.7 ms for the 24-object example,
which is what makes sliders live and `sweep` affordable. A drag's later steps
skip it: each rewrites the pose that ends the log, so it is set on the live
object instead (`_mutate_live`) -- unless it goes in before a pattern's step,
which its copies follow.

- A pattern's copies are built at fold time, registered as real sources, and
  reported by `list_objects` with `derived` naming their source: selectable, not
  editable.
- A per-event failure goes into `_broken` and the fold carries on, so a document
  with one bad step still shows a scene. Ordinary mutations roll back and report
  (`_mutate_doc`); edits to the log itself apply and report what fell over.
- `set_rollback(index)` folds only the events before a step: a view, with edits
  made meanwhile inserted at that step.
- Undo is a stack of document snapshots, capped at 100
  ([0005](decisions.md#0005-undo-is-snapshots)); a drag or a `batch` is one
  step. A Save As that rebases mesh paths rebases every snapshot too, so a step
  taken back still finds its meshes.
- A copy stands where its source stands. Beside its source (`copy_object`
  without a parent), its steps go into the log beside the source's, each after
  the one it copies, so it is in the same groups when they turn and follows the
  same variables; put elsewhere, its steps go at the end in their own order, and
  it is pinned to its source's world pose where the source's groups had moved
  it, in the same undo step.
- Across scenes a copy is a scene of its own: `export_object` writes the
  object's subtree with the variables its formulas name and what its groups did
  to it as one rigid step on its top (a pattern's source inside a Collection
  named after it); `import_fragment` merges that under a parent as one step,
  keeping ids this log never used and renaming the rest, renaming a variable
  whose name is taken (`radius` to `radius_2`, every formula following) unless
  an earlier import from the same origin made that same variable, and rebasing
  mesh paths to its own folder. Variants stay with their scene.
- Variables: hard bounds and `integer` are enforced in the fold, so they hold
  however a value arrived; renaming rewrites expressions through the AST;
  `sweep` and `goal_seek` set each value on a copy of the session as a slider
  sets it (`_set_as_slider`: followed, solved again) and record nothing.
- Units: every operation that shows a value says how it is `shown`; `quantity`
  and `read_values` read what is typed, `15 mm` or `1.5 cm`, in decimal.

## Writing a scene in code

A scene is a plain magpylib function under `@scene`
([0017](decisions.md#0017-the-scene-is-a-function-in-plain-magpylib-recorded)).
Its parameters are the variables, each with a default and, in `Annotated`, its
bounds and kind (`Length`, `Angle`, `Count`, `Bounds`; a `Literal` for a
choice). Called, it is the plain function: magpylib objects at those values.
`fn.build()` calls it with the parameters as handles inside a `record` block
(`hook.py`: magpylib's hook where it has one, the same wrapping put on
magpylib's classes from outside where it does not) and maps each event onto the
document builder underneath (`build.py`): a construction is a create step at the
root, `group.add(obj)` moves a fresh create inside the group,
`obj.parent = group` is a reparent, a transformation is its step, a property
assignment a parameter edit or a pose pin, `copy()` the document's copy, and the
style each object was given is read between calls and written as edits.
Arithmetic on a handle writes an expression; what needs the value now raises at
its line; a property read is today's number, with a warning. Studio's own words
(`derived`, the patterns, `sampled` and `grid`, `hide` and `unhide`, `remove`,
`TriangularMesh.from_file`, `.from_hull` and `.from_superquadric`, `place`,
`name`) are one step each when recording and plain magpylib when called.
`fn.build(values=path)` takes a saved scene's slider values. The mark names
variants, `@scene(variants={...})`, each value checked against its parameter's
annotation where the mark is written; `ring.variants` is that mapping, so
`ring(**ring.variants["wide"])` is plain magpylib at those values. The build
keeps them, and a saved scene's over them by name when the document is first
read (`Scene`, so a builder script keeps them too): one the built scene cannot
take whole -- a parameter gone or a formula now, values past new limits -- is
left out with a warning, and the mark's of that name stays. A plain function
handed to the notebook's view is a scene function without the mark, built the
same way; the mark is for a file, where it says which function is the scene, and
for `build()` without a view.

Three ways between code and the document, none of which parses code
([0004](decisions.md#0004-script-generation-is-one-way)):

- `to_script()` writes plain magpylib, for anyone, patterns as loops, folding
  the log in order. An export: it loses `variable_bounds` and `visible`.
- `to_builder_script()` writes the scene as such a function, one call per step,
  which run builds the same document. The script tab shows it, and a deliberate
  save applies it as one undo step
  ([0007](decisions.md#0007-the-script-tab-is-builder-code)). Variants are
  written in the mark, each value in the signature's order; an entry naming no
  parameter, and a variant the scene cannot use, are named at the top instead,
  since written they would fail the script at its mark.
- `load_script(path)` runs any script with `show()` intercepted. A script that
  defined a scene function opens as the scene it builds, whole; plain magpylib
  opens as its objects, and the import names the variables it turned into
  numbers.

## The views

**The 3D view** is `scene3d.mjs`, three.js, one node per studio id, drawn from
`threejs.py`'s payload (`get_scene`), under `threejs.pinned_scene_units()`:
lengths in metres, with magpylib's defaults put back after, so a notebook's own
`show()` is untouched. What magpylib sizes by the scene -- a scaled sensor's
axes, a dipole's arrow -- comes drawn at `GLYPH_SIZE` per unit of its size and
marked `glyph` (`threejs._mark_glyphs`), and the view keeps it at `GLYPH_SHARE`,
7 %, of its height per unit, scaled about its anchor before every frame,
whatever the zoom
([0040](decisions.md#0040-sensors-and-dipoles-keep-their-size-on-screen)). A
sensor's pixels come from magpylib as a `pixels` trace (`draws_pixels`), and go
to the view as a `pixels` item, a position, a direction, a size and a colour per
pixel, which the renderer draws as instances of one shape -- a cube, turned as
the sensor is, a cone or magpylib's arrow -- in a still scene and in each step
of a run alike; a 2D marker or arrow as the scatter magpylib draws
([0043](decisions.md#0043-sensor-pixels-come-from-magpylib-as-data)). The sensor
keeps its axes as a mesh. The field studio has read already -- for field lines,
or a drag's frame, which captures a reading sensor beside only what moves -- is
handed to magpylib, the whole scene's (`threejs._readings_kept`). It picks -- a
sensor by its field lines too, where nothing else is under the pointer -- and
marks what a click would pick, faintly, while the pointer is on it; marks the
selection with a neon line round each shape's silhouette and a short halo, never
a colour on its faces, faint where something in front hides it -- the marked
shapes drawn flat into a mask after the picture, the mask's edges and blur laid
over it, only near the marks and only while something is marked
([0038](decisions.md#0038-the-selection-is-outlined)); multi-selects, drags with
handles (move, turn, resize, aim a polarization; world or object axes; one-axis
locks; snapping), hides, fades by id (`setFades`: a share of each object's own
opacity, looked through by a click;
[0031](decisions.md#0031-the-legends-eye-fades-as-a-view-setting)), plays paths,
and has one keys table both hosts use. Currents flow: `threejs._mark_flows`
marks each Circle's and Polyline's wire with the way its current runs, and each
TriangleStrip's and TriangleSheet's surface with streams along its current
(three lines down a strip; streaks traced from face to face over a sheet, cached
per sheet), each found as a path is, by its points being the conductor in the
drawing's unit. The renderer runs pulses along them, a tapered comet each, in a
wide line whose dash test is the pulse, and puts away the current's arrows,
marked beside it, unless its style asked for them. A sensor's field lines flow
the same way, the way B points: the tracer counts each segment's distance along
B, from a phase of its own line's so that neighbours' pulses are out of step,
and the lines' shared materials run a wider, brighter head along it. That is the
one picture drawn unasked: the view draws frame after frame, at most sixty a
second, only while something flowing is shown, the view on screen and its page
visible, and leaves the pulses standing for `prefers-reduced-motion`. Beside it,
only short motions ask for frames until they end: a turn to an axis view, the
corner growing, an overlap's shading blinking twice as it appears. The widget's
`flow` trait, kept by an export, puts the pulses away and the arrows back, and
stands the field lines still.

A sensor's field lines run in a region
([0059](decisions.md#0059-a-sensors-field-region-and-map)): the automatic grid
(`fieldlines.grid_around`), or one set by grips and kept in the document's
`field_regions`, in the sensor's own frame (`fieldlines.region_of`,
`region_in_world`). Each `fieldlines` item carries its region, which the
renderer outlines dashed on the selected sensor -- hung on its node, so a drag
carries it between the engine's frames -- picks by its outline (`nearRegion`)
and puts face grips on (`GRIPS.free`, `GRIPS.rect`); a grip's drag is an
`apply_edits` edit `{objectId, field_region}`. The session keeps a set region's
field as the rule's grid is kept (`_region_lines`): in a gesture on a grid
`HELD_ROOM` times the region, fixed while it covers it (`fieldlines.serves`); at
rest with a step's room round it (`rimmed`), slid on release. The map,
`field_map`, is drawn by the renderer from the item's grid where that is flat,
else from `map_field`, a plane the session samples (`_map_plane`), which under
the rule's grid slides with a dragged sensor (`_slid_on`); with the lines off,
the plane is the item's grid. `map_levels`, the map's 1st to 99th percentile, is
the sensor's colour range while the map shows (`colorbar.mjs`). A run's frames
lay the same grids (`_frame_field`), and a saved page lays them itself
(`pagefield.mjs`), held to python by `tests/test_page_field.py`.

**A saved page's editor** (`pageEditor` in `pagefield.mjs`) answers the view's
`begin`, `preview`, `commit`, undo and reset as a session does, from the
`page_field` the export puts in the payload (`fieldlines.page_field_why`): each
source in its own frame with `keys`, the ids it is drawn under out to the
outermost group, each sensor the page draws again, the grid rules, and
`movable`, the magnets, coils and groups of them the session lets it move
(`_page_movable`,
[0061](decisions.md#0061-a-page-moves-magnets-where-nothing-is-solved)). A
sensor dragged keeps its grid while its pixels are on it, as `_field_lines`
does. A source dragged moves every source whose `keys` hold its id, by the rigid
move its edit makes against the payload's `anchors` and `orientations`
(`moveOf`, `reposed`). On each sensor's grid, laid at the drag's first frame
round the sources where they stood, the field of what stays still is computed
once and the moved sources' every frame (`splitSources`). At the release every
sensor's lines are laid again at rest. A magnet of triangles keeps its
`ChargeSheet`, built in its own frame, and its body is laid again in the world.
What the moved objects draw is carried rigidly (`carried`), and every sensor's
pixels read the field again (`pixelsAt`).

It says the scene's scale one of three ways (`setAxes`, the widget's `axes`): by
default a view cube and a scale bar, drawn into the canvas's corner after the
scene in the same frame -- at rest only the cube's x, y, z arrows, small, seen
in perspective and fading where they point away, which grow with the cube round
them while the pointer is on the corner -- the cube a click away from twenty-six
views, turned to over a few frames (`axisView`, as the 1, 3 and 7 keys), and the
bar a round length at the orbit centre, low in the middle of the foot beside the
axes at rest, said in the unit that reads best, kept by the PNG where the corner
is not; the graduated box round the scene; or neither
([0027](decisions.md#0027-the-scale-is-said-round-the-scene-or-in-its-corner),
[0030](decisions.md#0030-the-view-cube-is-the-default-scale),
[0035](decisions.md#0035-the-corner-shows-the-axes-and-grows-the-cube-on-hover),
[0036](decisions.md#0036-the-corners-axes-say-which-way-they-point)). A view
first looks from where matplotlib's does. A sensor whose pixels the field
colours carries, on its pixels' item, each pixel's |field| and the table its
lines are coloured from (`threejs._colour_scale`): `colorbar.mjs` draws it as a
bar whose handles cut a range, the widget's `color_range`, and says what each
sensor on screen is coloured over -- its cut, or a scale shared with the sensors
on its table (`color_shared`) -- from which the renderer colours the pixels and
the lines again (`setColorRanges`), in place and with no trip to python
([0033](decisions.md#0033-the-colour-bar-cuts-a-sensors-colours-as-a-view-setting)).
A drag goes through `static/drag.mjs`: open an undo group, pace previews with
one request in flight, send the final pose through `apply_edits`, close the
group. `apply_edits` turns the view's edits into `set_transform` / `set_param`
calls in the session, batched into one undo step, for every host; with `define`,
a bare variable's name typed where a number was, that the document lacks, is
made at the value it replaces, in that kind of unit, in the same step. The
payload says the scene's `units` and the `expressions` written behind the pose
fields, so the view's readout shows `gap` in the scene's millimetres and reads
`15 mm`, `5°` or a name back through `quantity`.

Every scene also says which objects overlap
([0029](decisions.md#0029-overlapping-magnets-are-found-and-said-as-you-edit)):
`overlaps`, pairs of ids, with `overlap_depths`; `intended_overlaps`, the pairs
marked as meant; and `overlaps_by_step` where something moves along a path. Two
objects overlap when they interpenetrate by more than a nanometre, touching
never, each where its path ends; a magnet inside a pattern's copied group is
named by the copy that holds it, and a solved sheet overlaps as the part it was
solved from. `collisions.py` decides it from the magpylib objects alone, keeping
each shape built while it is unchanged, so a drag rebuilds only what moved.
`get_overlaps` lists the pairs, `get_gap` measures two objects,
`set_overlap_intended` marks a pair, kept in the document's `intended_overlaps`
and carried through the script tab, and `list_objects` names each object's
partners, which the Objects tree marks as it marks a broken mesh. The view marks
each overlapping object in amber, its own traces only, and hatches the region
two solids share where each is convex or a ring segment's convex wedges, worked
out from the shapes it draws; in a run, the pairs of the step shown. A selected
one keeps its green. The legend marks each overlapping row, passed up to a
folded collection, faint for a pair marked as meant; above the list it counts
the pairs, a click stepping through them with a way to mark the one shown, and
with two objects selected says how far apart they are. A read-only view works
the overlaps out from the objects it was given, keyed as its payload. A check
that fails leaves `overlaps` empty and says why in `overlaps_error`.

**The ruler**
([0053](decisions.md#0053-the-ruler-measures-features-in-every-pane)) is the
renderer's alone, nothing asked of python, so a saved page and the VS Code panel
measure as a notebook does. A measurement is two ends, each a feature, not a
point: `{kind, objectId, part, index}`, the object, which of its drawn parts
(`rulerParts`, in the order its node holds them), and which corner, edge, flat
face, round surface or curve of that part's geometry (`rulerFeatures`, worked
out once a geometry, when a ray first meets it). Each frame puts the ends where
those features are now, so a measurement follows a drag and a run's steps, and
names the same corner in a pane drawn at another variant; a pane without the
feature draws no line.

- **Features**: a corner is where faces meet at more than `EDGE_ANGLE`, or a
  wire's end or bend; an edge runs corner to corner; a flat face is a plane's
  triangles meeting those round them at an edge. The rest of a shape is round
  surfaces, fitted as a cylinder's side or a sphere to 1e-4 of the radius and
  measured exactly, by nearest points taken in turn from three starts, else on
  their facets. A wire's bent run (`wireCurves`) is a circle where its points
  lie on one (`circleOf`), else its segments. A dipole and a sensor's pixels are
  points (`origins`, from `threejs._mark_dipoles`, and glyph anchors), never the
  boxes they are drawn as.
- **What is measured** follows from the pair: a distance between nearest points,
  or the angle of two edges or faces that touch or cross. A distance ending in a
  face's plane off the face runs on to it dashed (`extensionOf`). A pair
  measured already, either way round, or one with the same line, is not measured
  again (`measuredAlready`).
- **Picking**: what a pick looks at -- the parts with a bounding sphere each,
  and the points and wires -- is made again once the camera, the scene or a
  run's step has stood still 120 ms; a hover casts five rays, tested on the
  spheres first. On a sealed body of 4,096 cells, headless Chrome on an M4, a
  hover's look is 0.8 ms at the median and 3 ms at worst.
- **Drawn on the canvas**, the labels as textures as the scale bar is, so the
  PNG and the split one have them.
- **In a notebook**, `view.measurements` holds the ends and what each reads, a
  length in metres or an angle, and a saved page carries it. `view.measure`
  gives ends as an object and a point (`{objectId, near}`), which the view names
  the first time the object is drawn (`nameEnd`, a corner before an edge, a
  curve, a face, then a round surface) and tells back. Split, the panes are
  handed the scene's view's list.

**The notebook widget**, `SceneWidget`
([0010](decisions.md#0010-the-notebook-widget-edits-with-the-package-alone)), is
that renderer as an anywidget with a legend that nests the objects, tools,
export to one HTML file (`write_html`) and PNG. A scene written in code, or a
path, is shown as its own session with the handles away; `editable=True`, or the
pencil among the view's tools later
([0018](decisions.md#0018-a-view-is-read-only-until-its-pencil-is-pressed)),
puts them out, and for the cell's own objects first copies them into a session
in the kernel, named from the cell's variables as read when they were given. The
view calls `rpc.handle` over its connection, restricted to a short allow-list,
and a `revision` trait and `last_edit` fire once per settled edit, never per
preview frame. A run's transport writes a `step` trait, counted in the path's
steps through the payload's `path_indices` where magpylib kept fewer frames,
when the run stops on one or is scrubbed (every 100 ms at most), never per frame
played; a step set from python is drawn and written back once, for marimo
([0055](decisions.md#0055-a-plot-follows-the-run-by-its-step)). With the
handles, the sliders toggle at the foot of the edit column opens **the variables
panel** in a column beside the view, which refits to what is left, or in a sheet
below a view narrower than 720px, the widget growing by it
(`static/variables.mjs`,
[0019](decisions.md#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them),
[0024](decisions.md#0024-the-panels-dock-beside-the-view-and-below-a-narrow-one)):
a slider per variable with a range, a dropdown for a choice, a box that reads
`15 mm` through `quantity`; a value under the pointer is a `set_variable` marked
`preview`, applied without a word to the notebook, and answered with the scene
when the message asks (`scene`), so a frame of a slider's or a handle's drag is
one message where it was two; the release settles as one edit. With variants,
one row above the sliders: a toggle per variant, the one the values are in
pressed, one press a `use_variant` settled as one edit, an unusable one shown
and not offered -- or a dropdown, past four or names too long for a row.
`view.save_variant(name)` keeps the values as they are and hands back, for the
mark, those of the scene function's parameters. A `variables` trait,
`{name: value}` as resolved, follows the session, so a cell reads the knobs;
assigned, it sets what differs as one change (`set_variables`: one rebuild,
checked as the combination it makes, no step for values the scene already has),
so another control's trait links to it both ways (`traitlets.link`), the view's
model owning the numbers. Beside the sliders, an object toggle opens **the
object panel** (`static/inspector.mjs`, the studio's Inspector, compact): the
selection's parameters and pose, in the scene's units, expressions as written,
and its style tree folded under one heading, read when opened; it follows the
selection. A value typed is read through `read_values`, and set with `define`,
so a bare name the scene lacks is made at the value it replaces; a style
property set is `apply_edit`, settled and told as a `set` of `style.<path>`. One
of the two panels is open at a time. The bundle `static/widget.js` is committed
so installing needs no node; `npm run check:widget` fails when it no longer
matches its sources, and a CI job installs the wheel alone and runs an edit
through a fake connection.

**The studio panel draws the widget** ([0011](decisions.md#0011-one-view)): the
package's `static/host.mjs` holds the model a host with no kernel runs it
against (`payload`, the engine's `object_tree`, `selected`, `hidden`), and
`mountWidget(el, host)` takes from the host only what it alone can do -- the
engine's calls, an editor, a pick, hiding, the field lines' switch, a variant
used. `media/studioView.mjs` is that host: it sends the drag's messages to the
extension host, which refreshes the tree, the Inspector, the field view, the
history and the script tab, and marks the scene unsaved. In the studio hiding is
an edit; in a notebook a view setting; the model decides. Fading is a view
setting in both. Chart mode swaps in the read-only plotly figure.

**The extension carries no view**
([0056](decisions.md#0056-every-host-draws-with-the-packages-view)): the scene
tabs, the script panel and the side bar's Variables and Inspector load
`widget.js`, `widget.css`, `host.mjs`, `variables.mjs` and `inspector.mjs` from
the package that wrote what they draw -- the engine's, which `version` names, or
the one a script's figure names (`static`, payload 3) -- by their real paths,
each folder a root the webview may load from (`src/packageView.ts`). A view is
then always of its payload's version, which changes with every release and so is
no protocol's business. A view is its files' real paths and the times they were
written: an engine started in another interpreter, or on a package upgraded in
place, draws everything again with its own; a page drawn while the package on
disk is no longer the running engine's says so, with Restart Engine
([0057](decisions.md#0057-the-host-glue-is-the-packages-and-a-changed-view-is-said)).

**A script's figure** is drawn by the package that drew it, through its
`static/host.mjs` (`mountFigure`): the figure's model, its run's frames and what
a re-run keeps -- what is hidden and picked -- are the package's; the script
panel's `media/scriptView.js` passes the figure on and saves the picture.

**The JupyterLab tab**
([0058](decisions.md#0058-a-scene-file-opens-in-jupyterlab-as-a-tab)): a
`.magpy.json` opens as `SceneWidget(file, editable=True)` in a kernel of the
document's own, shown with the widget manager JupyterLab makes for a notebook.
JupyterLab keeps the file: after each settled edit the kernel sends
`view.document` over a comm into the tab's text model, and a text the model
takes from disk goes back as `view.take_document(text)`, one step to undo.
`npm run check` in `jupyterlab-extension/` drives it in a private JupyterLab.

**Field views**: `get_field` (summed B, H, J or M at points or along a sensor,
with `skipped` and `warnings` inline), `get_field_figure` (magpylib's own 2D
rendering along the sensors), `get_field_map` (a heatmap on a plane or off a
sensor's pixel grid, sized from the scene's extent), `get_sweep_figure` (the
field against a variable), `goal_seek` (the values of a variable where one
reading meets a target: a scan, each crossing refined by Brent's method, each
value tried on a copy of the session as a slider sets it, so its follower
answers and its solved parts are solved again; the nearest set as one step;
[0054](decisions.md#0054-a-goal-seek-moves-one-variable-to-a-reading)).

**Scripts draw in the window they were run from**
([0014](decisions.md#0014-the-window-stamp-says-where-never-whether)): the
extension stamps `MAGPYLIB_STUDIO_DROP` on its terminals, and the
`drawScriptsHere` setting, on by default, makes a plain `magpy.show()` draw in a
panel; a test run is excepted. Elsewhere a script's figure opens as a saved page
in the browser, saying where.

## The extension

`src/extension.ts` spawns `python -m magpylib_studio` (resolution: the
`magpylib-studio.pythonPath` setting, then `.venv` in the workspace or the repo,
then `python3`; **Install the Engine** sets one up) and holds one engine with a
session per open scene.

**A scene is a tab.** `.magpy.json` opens in a custom editor
(`magpylibStudio.scene`, `src/scenes.ts`): its document is the scene's object in
the extension -- the file, the engine session (a random name, a new one when an
engine restarts), the panels showing it, the selection, the script tab's state,
and the last document it settled on, taken a second after each edit. VS Code's
Save, Save As, Revert, hot exit and unsaved dot are the scene's; undo stays the
studio's, so the dot is told once per edit (`CustomDocumentContentChangeEvent`)
and cleared only by a save or a revert. Save As and a rename or a move in the
Explorer hand the session to the new file's document -- its undo, its unsaved
changes, its mesh paths rebased -- since VS Code reopens the new name from the
file. Each scene's file is watched: a change made elsewhere comes in as one undo
step named "changed on disk", a file that does not read is not loaded and its
row says so, and a save checks the file first. Each scene keeps a recovery copy
in extension storage, because VS Code brings unsaved work back after a crash
only from the editor state it saves about once a minute; on the next start a
copy newer than what its tab loaded is offered back. An engine that dies is
given every scene back, one at a time, the one going back named on disk so that
a scene whose restore stops it too is kept out the next time, marked lost and
never saved. Scene tabs an extension-host restart leaves without a document are
reopened.

**The scene in front** is the one the side bar shows and the commands act on:
the scene tab last used or the row last clicked, which stays in front while the
focus is in the side bar or another editor. A command acts on the scene it
started in through every question it asks (an `AsyncLocalStorage` holds it); a
side view names the scene it was drawn for in every request.

The sidebar, as Source Control's Repositories and Changes: Open Scenes, hidden
until a second scene opens and then the person's to show or hide from the views
menu (a line per open scene, its file's commands on it -- Save, Close, Save As,
Revert, Export, Reveal; picking one, or several with Cmd-click, picks what
Objects shows; while it is hidden those commands are in Objects' title bar
instead), Objects (the scenes picked, each under its own heading, or one's
objects at the top, nested as grouped with each object's steps under them; drag
and drop to reparent within a scene and to copy into another, rename, copy, cut,
paste -- across scenes a copy, a Cut moving it, one undo where it landed putting
it back in both -- delete, hide), the Inspector (a webview whose widgets are
built from the style schema; properties and pose take expressions, shown in the
scene's units), the Variables view (a webview, because a tree row cannot hold a
slider: the package's `variables.mjs`, the widget's own panel, with its calls
routed through the extension host, and the variants kept, renamed and deleted
from its title bar; the Inspector is `inspector.mjs` the same way, in full), the
Undo view, and the Field panel on demand, which belongs to the scene it was
opened for. Each scene has its script tab: a real file in extension storage,
named after the scene in a folder keyed by where the scene is, holding
`to_builder_script()`, regenerated on every edit unless it is dirty or holds
refused text, applied to its own scene on a deliberate save. Only
`broadcastMutation()` marks a scene unsaved, redrawing does not. Cmd/Ctrl+Z in a
box of a webview undoes the typing: the webviews say when a box has the focus
(`magpylib-studio.textFocus`), and in a scene's tab, which VS Code's own undo
never reaches, the host asks the page to undo it.

**Load Example Scene…** opens the example gallery (`src/gallery.ts`,
`media/gallery.mjs`): one tab of cards, one per example the gallery offers
(`magpylib_studio/examples/`, each a scene function written once, which the docs
and the marimo notebooks read too) as `list_examples` gives them, each with its
picture from `media/gallery/` in the editor's theme. A card opens its example as
the command passed a name does, in a preview tab, clean until edited. The
pictures are drawn by `npm run gallery`, the studio taking each example in
headless Chrome ([0039](decisions.md#0039-examples-open-from-a-gallery)). Two
examples are loaded by name and not shown: the Halbach stack and the solenoid
the tests are written against.

Webview JavaScript lives in `media/*.js|mjs` under a nonce CSP, never inside
TypeScript template literals; `harness/` checks that, the message contract, the
declared commands and menus, the scene bounds, and runs a panel's real script
against a real engine (`npm run inspect -- halbach`). All of it runs in
`npm run compile`. `npm test` runs the integration tests in a real Extension
Development Host. The 24 language-model tools for Copilot Chat were removed
([0009](decisions.md#0009-agents-write-builder-code-through-a-skill)); agents
reach the studio through scene functions and the skill.

## Agents

An agent writes a scene function, runs it with plain Python, reads the field
through `fn.build().session`, and hands the person the script or the saved
`.magpy.json`, which the studio opens whole. The skill teaches that and what
each refusal means; its reference is generated from the docstrings and tested,
and every example in it is run by the tests. `evals/` measures the same tasks
with and without studio (`evals/README.md`).

## JSON-RPC protocol (stdio)

The host spawns `python -m magpylib_studio` and exchanges one JSON object per
line — no ports, no framework.

```
-> {"id": 1, "method": "get_schema", "params": {"object_id": "cube"}}
<- {"id": 1, "result": { ...JSON Schema... }}
<- {"id": 2, "error": {"type": "KeyError", "message": "..."}}
```

**One engine, a session per scene.** `open_session(session, scene?, path?)`
opens a session under a name the host chooses and loads it in the same call;
from then on a request names its session beside the method, and the answer names
it back. `close_session` drops one. A name is used once, closed ones included,
so a stale one can only miss. A request that names no session goes to a session
of its own only on a connection that has never opened one by name -- the
one-scene host, the "Try it" below; after an `open_session` it is refused
(`SessionError`), so a call that forgot its scene fails rather than reading an
empty one. `version` says the package's version, the protocol number
(`rpc.PROTOCOL`: 2 since sessions, 3 since it says where its view is), the
newest document version read and the package's view (`static`). Every session
resolves meshes through one cache per process, keyed by what the source read, so
a part in two scenes is reoriented once.

```
-> {"id": 3, "method": "open_session", "params": {"session": "4f2a9c", "path": "ring.magpy.json"}}
-> {"id": 4, "session": "4f2a9c", "method": "undo"}
<- {"id": 4, "session": "4f2a9c", "result": {...}}
```

| group     | methods                                                                                                                                                                                                                                                                                                                                                                                        |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| engine    | `open_session` · `close_session` · `version`                                                                                                                                                                                                                                                                                                                                                   |
| inspect   | `list_objects` · `object_tree` · `get_schema` · `get_values` (style) · `get_params` (physics) · `get_transform` · `get_history` · `inspect_mesh`                                                                                                                                                                                                                                               |
| structure | `add_object` · `remove_object` · `copy_object` · `move_object` (reparent) · `set_visible` · `export_object` · `import_fragment` (across scenes)                                                                                                                                                                                                                                                |
| edit      | `apply_edit` (style) · `set_param` · `reset_style` · `apply_edits` / `apply_calls` (what a view's drag sends) · `begin_interaction` · `end_interaction`                                                                                                                                                                                                                                        |
| transform | `move` · `rotate` · `set_transform` · `clear_path` · `set_pixel_grid`                                                                                                                                                                                                                                                                                                                          |
| patterns  | `duplicate_around` (circular) · `duplicate_along` (linear; twice = a grid) · `mirror`                                                                                                                                                                                                                                                                                                          |
| variables | `get_variables` · `set_variable` · `set_variable_bounds` · `set_variable_unit` · `set_model_unit` · `set_field_unit` · `get_units` · `quantity` · `read_values` · `field_units` · `unit_kinds` · `rename_variable` · `remove_variable` · `unknown_variables` · `expression_help` · `check_expression` · `set_variables` · `use_variant` · `save_variant` · `rename_variant` · `remove_variant` |
| history   | `get_events` · `edit_event` · `move_event` · `remove_event` · `set_rollback`                                                                                                                                                                                                                                                                                                                   |
| view      | `get_scene` (3D payload) · `get_overlaps` · `get_figure` (plotly) · `get_field_figure` · `get_field_map` · `get_sweep_figure`                                                                                                                                                                                                                                                                  |
| field     | `get_field` · `sweep`                                                                                                                                                                                                                                                                                                                                                                          |
| undo      | `undo` · `redo` · `goto_history`                                                                                                                                                                                                                                                                                                                                                               |
| I/O       | `load_scene` · `set_base_dir` · `load_script` · `load_captured` · `apply_builder_script` · `list_examples` · `load_example` · `clear_scene` · `to_dict` · `to_script` · `to_builder_script`                                                                                                                                                                                                    |
| bulk      | `batch` — many mutating ops in one call, one undo step                                                                                                                                                                                                                                                                                                                                         |

Mutating methods return `{"ok": bool, "error"?: str}`
([0012](decisions.md#0012-validation-is-shared-and-reported)). Everything is
JSON-serializable in both directions; `get_figure` is
`json.loads(fig.to_json())` so plotly's encoder handles numpy. `serve()` is a
strictly serial blocking loop with no threads: a long operation freezes every
view, which is why FEM jobs need a worker (roadmap).

Try it:

```sh
printf '%s\n' \
  '{"id":1,"method":"load_example"}' \
  '{"id":2,"method":"list_objects"}' \
  '{"id":3,"method":"get_field","params":{"points":[[0,0,0]]}}' \
  '{"id":4,"method":"to_script"}' \
| python -m magpylib_studio
```
