# Decisions

One record per decision, numbered in the order taken, append-only. A record is
never edited after it is written: to change a decision, add a new record that
says which one it supersedes, and add "superseded by NNNN" to the old one's
status line, nothing else. Each record says what was decided, what was rejected
and why, so the question is not re-litigated later. Code cites a record by its
anchor, `docs/decisions.md#0008-units-are-metadata`, which never changes.

| #                                                                                              | Decision                                                     | Status                                                               |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------ | -------------------------------------------------------------------- |
| [0001](#0001-the-document-is-the-log)                                                          | The document is the log                                      | accepted, July 2026, as built                                        |
| [0002](#0002-record-the-call-not-the-result)                                                   | Record the call, not the result                              | accepted, July–August 2026, as built                                 |
| [0003](#0003-expressions-are-hermetic)                                                         | Expressions are hermetic                                     | accepted, July 2026, as built                                        |
| [0004](#0004-script-generation-is-one-way)                                                     | Script generation is one-way                                 | accepted 2026-08-24 (`9932f4f`), argued in                           |
| [0005](#0005-undo-is-snapshots)                                                                | Undo is snapshots                                            | accepted, August 2026                                                |
| [0006](#0006-a-scene-written-in-code-records-through-the-session)                              | A scene written in code records through the session          | accepted 2026-10-01 (B1, `bec78f6`), 2026-10-05 (B2), with step      |
| [0007](#0007-the-script-tab-is-builder-code)                                                   | The script tab is builder code                               | accepted 2026-10-06 (roadmap R1, `2c90793`)                          |
| [0008](#0008-units-are-metadata)                                                               | Units are metadata                                           | accepted 2026-10-06, extended 2026-10-07 (roadmap R2, #28)           |
| [0009](#0009-agents-write-builder-code-through-a-skill)                                        | Agents write builder code through a skill                    | accepted 2026-10-06 and 2026-10-07 (roadmap R3 and its four          |
| [0010](#0010-the-notebook-widget-edits-with-the-package-alone)                                 | The notebook widget edits with the package alone             | accepted 2026-09-29 (#18 and `094150d`; TASKS W1)                    |
| [0011](#0011-one-view)                                                                         | One view                                                     | accepted 2026-09-30 (`f5cb85d`; TASKS W2)                            |
| [0012](#0012-validation-is-shared-and-reported)                                                | Validation is shared and reported                            | accepted, July 2026, as built; restated for agents in `plans/fem.md` |
| [0013](#0013-the-saved-file-is-the-document)                                                   | The saved file is the document                               | accepted, August 2026, as built                                      |
| [0014](#0014-the-window-stamp-says-where-never-whether)                                        | The window stamp says where, never whether                   | accepted, August 2026 (v0.4.0)                                       |
| [0015](#0015-the-name-stays-magpylib-studio)                                                   | The name stays magpylib-studio                               | accepted 2026-10-06                                                  |
| [0016](#0016-released-magpylib-through-a-shim-until-the-release)                               | Released magpylib through a shim until the release           | accepted, August 2026 (`style_compat.py`); the same pattern is       |
| [0017](#0017-the-scene-is-a-function-in-plain-magpylib-recorded)                               | The scene is a function in plain magpylib, recorded          | accepted 2026-10-09, as built                                        |
| [0018](#0018-a-view-is-read-only-until-its-pencil-is-pressed)                                  | A view is read only until its pencil is pressed              | accepted 2026-10-09, as built; amended 2026-10-10                    |
| [0019](#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them)                        | The editor's panels are the widget's, and a host mounts them | accepted 2026-10-09, as built                                        |
| [0020](#0020-a-bare-sensor-is-drawn-at-the-studios-size-and-magpylibs-defaults-are-left-alone) | A bare sensor is drawn at the studio's size                  | accepted 2026-10-09, as built; superseded by 0040                    |
| [0021](#0021-a-frame-is-one-message-and-a-readings-pixels-are-instances)                       | A frame is one message, a reading's pixels instances         | accepted 2026-10-10, as built; its pixels superseded by 0043         |
| [0022](#0022-what-the-widget-is-and-is-not)                                                    | What the widget is, and is not                               | accepted 2026-10-10                                                  |
| [0023](#0023-the-inspector-is-the-widgets-object-panel-compact)                                | The Inspector is the widget's object panel, compact          | accepted 2026-10-10, as built                                        |
| [0024](#0024-the-panels-dock-beside-the-view-and-below-a-narrow-one)                           | The panels dock beside the view, below a narrow one          | accepted 2026-10-10, as built                                        |
| [0025](#0025-a-panel-is-a-widget-of-its-own-where-a-host-places-it)                            | A panel is a widget of its own where a host places it        | accepted 2026-10-10, as built                                        |
| [0026](#0026-variants-are-named-value-sets-inside-a-scene)                                     | Variants are named value sets inside a scene                 | accepted 2026-10-11, as built (#32)                                  |
| [0027](#0027-the-scale-is-said-round-the-scene-or-in-its-corner)                               | The scale is said round the scene, or in its corner          | accepted 2026-10-12, as built; superseded in part by 0030 and 0035   |
| [0028](#0028-marimos-slow-answers-were-its-own-fixed-in-0251)                                  | marimo's slow answers were its own, fixed in 0.25.1          | accepted 2026-10-17                                                  |
| [0029](#0029-overlapping-magnets-are-found-and-said-as-you-edit)                               | Overlapping magnets are found, and said, as you edit         | accepted 2026-10-18, as built (#47)                                  |
| [0030](#0030-the-view-cube-is-the-default-scale)                                               | The view cube is the default scale                           | accepted 2026-10-18                                                  |
| [0031](#0031-the-legends-eye-fades-as-a-view-setting)                                          | The legend's eye fades, as a view setting                    | accepted 2026-10-18, as built                                        |
| [0032](#0032-field-lines-are-switched-in-the-scenes-document)                                  | Field lines are switched in the scene's document             | accepted 2026-10-18, for the field-lines prototype                   |
| [0033](#0033-the-colour-bar-cuts-a-sensors-colours-as-a-view-setting)                          | The colour bar cuts a sensor's colours, as a view setting    | accepted 2026-10-23, as built (#66)                                  |
| [0034](#0034-a-model3d-trace-is-kept-as-data)                                                  | A model3d trace is kept, as data                             | accepted 2026-10-23 (#77)                                            |
| [0035](#0035-the-corner-shows-the-axes-and-grows-the-cube-on-hover)                            | The corner shows the axes, and grows the cube on hover       | accepted 2026-10-23, as built; its arrows' look superseded by 0036   |
| [0036](#0036-the-corners-axes-say-which-way-they-point)                                        | The corner's axes say which way they point                   | accepted 2026-10-24, as built                                        |
| [0037](#0037-fem-is-material-responses-extra-and-studio-calls-it)                              | FEM is material-response's extra, and studio calls it        | accepted 2026-10-24                                                  |
| [0038](#0038-the-selection-is-outlined)                                                        | The selection is outlined                                    | accepted 2026-10-25, as built                                        |
| [0039](#0039-examples-open-from-a-gallery)                                                     | Examples open from a gallery                                 | accepted 2026-10-27, as built                                        |
| [0040](#0040-sensors-and-dipoles-keep-their-size-on-screen)                                    | Sensors and dipoles keep their size on screen                | accepted 2026-10-27, as built                                        |
| [0041](#0041-a-solved-face-charge-sheet-is-data-in-a-document)                                 | A solved face-charge sheet is data in a document             |
| [0042](#0042-a-ring-segment-is-hatched-as-its-wedges)                                          | A ring segment is hatched as its wedges                      |
| [0043](#0043-sensor-pixels-come-from-magpylib-as-data)                                         | Sensor pixels come from magpylib as data                     | accepted 2026-10-30, as built                                        |
| [0044](#0044-the-applied-field-is-an-arrow-in-the-corner)                                      | The applied field is an arrow in the corner                  | accepted 2026-10-31, as built                                        |
| [0045](#0045-a-notebook-answers-an-edit-in-its-step)                                           | A notebook answers an edit in its step                       |
| [0046](#0046-a-uniform-field-is-a-source)                                                      | A uniform field is a source                                  |
| [0047](#0047-a-script-writes-h_ext-as-a-uniform-field)                                         | A script writes H_ext as a uniform field                     |
| [0048](#0048-the-engine-solves-a-sheet-again)                                                  | The engine solves a sheet again                              |
| [0049](#0049-a-scene-function-refuses-what-a-solve-makes)                                      | A scene function refuses what a solve makes                  |
| [0050](#0050-a-saved-page-carries-its-variants)                                                | A saved page carries its variants                            |
| [0051](#0051-a-choice-picks-a-structure-with-a-switch)                                         | A choice picks a structure, with a switch                    |
| [0052](#0052-a-solve-that-cannot-be-done-again-is-said-out-of-date)                            | A solve that cannot be done again is said out of date        |
| [0053](#0053-the-ruler-measures-features-in-every-pane)                                        | The ruler measures features, in every pane                   | accepted 2026-11-06                                                  |
| [0054](#0054-a-goal-seek-moves-one-variable-to-a-reading)                                      | A goal seek moves one variable to a reading                  | accepted 2026-11-07                                                  |
| [0055](#0055-a-plot-follows-the-run-by-its-step)                                               | A plot follows the run by its step                           | accepted 2026-11-07                                                  |
| [0056](#0056-every-host-draws-with-the-packages-view)                                          | Every host draws with the package's view                     | accepted 2026-11-08                                                  |
| [0057](#0057-the-host-glue-is-the-packages-and-a-changed-view-is-said)                         | The host glue is the package's, and a changed view is said   | accepted 2026-11-08                                                  |
| [0058](#0058-a-scene-file-opens-in-jupyterlab-as-a-tab)                                        | A scene file opens in JupyterLab as a tab                    | accepted 2026-11-08                                                  |
| [0059](#0059-a-sensors-field-region-and-map)                                                   | A sensor's field region and map                              | accepted 2026-11-23                                                  |
| [0060](#0060-an-old-h_ext-opens-as-a-uniform-field)                                            | An old H_ext opens as a uniform field                        | accepted 2026-11-24                                                  |

---

## 0001. The document is the log

**Status:** accepted, July 2026, as built. **Record of:** the handoff notes
("The document IS the log") and `architecture.md`.

### Context

A scene needs undo, an editable history, and a rebuild whenever a variable
changes. Two stored representations of one structure would drift.

### Decision

- `doc["events"]` is the whole scene: `create`, `remove` and `reparent`
  alongside the transforms and the patterns. `doc["objects"]` is a projection,
  rebuilt by `_project()` on every build and never written to. Strip it from a
  document and the log reconstructs the same scene, ids, parents and field
  included; a test checks exactly that.
- `_build` is one pass that folds the whole log from the start: create →
  construct and attach, remove → detach the subtree, reparent → move it,
  transforms → replay. 1.7 ms for the 24-object example, so there is no
  invalidation machinery: editing an early event re-applies every later one for
  free.
- **What an object _is_ lives on its create event and is edited in place**:
  `set_param`, `apply_edit`, `reset_style` and `set_visible` change that event
  rather than appending. A CAD history lets you change the box you made rather
  than recording that you changed it, and it keeps the log finite under a slider
  drag.
- **What happened _to_ it is appended**: transforms, removals, reparents. A
  removal does not delete the earlier events; they ran while the object existed.
  A reparent's position in the log decides which group transforms carried it,
  which is why it is not a rewrite of the create.
- A pose pin supersedes the pin it follows: `set_transform` rewrites the
  trailing pair when they are the last thing in the log and belong to the same
  object; once anything else has happened, order matters and it appends.
- One bad event does not break the document: the fold catches per-event failures
  into `_broken` and carries on; `get_events` marks them. Ordinary edits are
  strict (rolled back and reported); edits to the log itself (`edit_event`,
  `move_event`, `remove_event`) apply and return what fell over under `broken`,
  because history that is only editable when nothing depends on it is not the
  interesting case. `load_scene` is tolerant for the same reason.
- Rollback (`set_rollback`, "Build Up To Here") is a view over the same fold;
  `to_dict` and `to_script` still see the whole document. Editing while rolled
  back inserts at that step.

### Rejected

- A stored object list beside the log: drift.
- An append-only log for parameter edits: the log would grow on every slider
  drag, and undo would then be the only way to see a previous value. Undo is
  snapshots instead ([0005](#0005-undo-is-snapshots)).

### Consequences

An event cannot be reordered above its object's create. A document with neither
`objects` nor `events` is rejected. `copy_object` clones an object's events onto
the new ids; `remove_object` drops its subtree's events. `to_script` folds the
log in order rather than hoisting definitions, because an object added to an
already-patterned group must not end up inside every copy.

---

## 0002. Record the call, not the result

**Status:** accepted, July–August 2026, as built. **Record of:** the handoff
notes on transforms, meshes and patterns; `architecture.md`.

### Decision

**Transforms are recorded magpylib calls, not derived poses.** Each event is
`{id, target, op, ...}` with `op` in `move`, `rotate_from_angax`,
`rotate_from_rotvec`, `position`, `orientation`, in the one ordered log.
magpylib owns every semantic: paths, anchors, `start`, and a Collection
transform carrying its whole subtree. `set_transform` is an absolute world pose
recorded at the end of the log, so no parent-frame correction is needed. Legacy
per-object `transforms`/`rotations` fold into the log on load, children before
parents, verified pose- and field-identical.

**A mesh is recorded as where it came from.** `TriangularMesh` is the one class
whose parameters nobody types, so a create event holds `mesh_source`: the file,
its scale and a sha256 of what was in it; the point cloud to take the hull of;
or the superquadric to sample. `_resolve_params` performs it on every build.
Named `mesh_source` because magpylib's `mesh` kwarg already means the triangle
array.

- Not inline, measured: a 1000-vertex part is a 207 KB document and a 103 KB
  script on one line, and a real CAD export is twenty times that.
- The cache is not an optimisation, measured: 20k faces reorient in 16 s and
  construct in 0.1 ms once the faces are right, and a rebuild happens on every
  slider drag. Keyed by realpath, mtime, size, scale and reorient; in memory
  only.
- Validity is data, not a warning: open, disconnected, self-intersecting, and
  `flipped`, carried on `list_objects`, `get_params` and as `warnings` on
  `get_field`, because an open mesh still computes a field and that field is
  wrong.
- What each source kind is trusted for differs: a file gets every check; a hull
  skips the self-intersection test a convex body cannot fail; a superquadric
  skips the quadratic face repair (consistently wound by construction, so one
  signed volume points it outward) and the self-intersection test. Skipped
  answers are recorded as False, not None: None reads as unasked and magpylib
  re-asks it on every redraw.
- A relative mesh path is relative to the document, which only the host knows:
  `set_base_dir(path, rebase=)`, where _opened_ paths already mean what they say
  and _moved_ ones (Save As) are rewritten.

**A pattern is one event standing for N copies.** `duplicate_around` (circular,
with `spin` per index: a Halbach ring is `spin = 360/count`), `duplicate_along`
(linear; a grid is the linear pattern applied twice, so there is no grid op to
keep in step), and `mirror`, which carries real physics: a reflection has
determinant −1 so a mirrored frame cannot be stored as a proper rotation, and
polarization is an axial vector, so the body's own z-flip symmetry `T` gives
`orientation' = S·R·T` and `polarization' = −T·J`, tested against the field
(`2(B·n)n − B` at the mirrored point). Only shapes with that symmetry can be
reflected. Copies are generated at build time, registered as real sources,
reported with `derived`, read-only but selectable, named after their source and
numbered like their id. `count` and `spin` may be expressions. A removal takes
the copies with it. Copies are added to their group in one `add` call: adding n
children one at a time is quadratic (400 ms against 1 ms for 2000, measured).

### Rejected

- Inline mesh vertices (size), and resolving a mesh on every rebuild (16 s).
- Mirroring a Tetrahedron, mesh or Polyline: it means flipping vertices, a
  different object rather than the same one placed differently. Refused by name.
- `int()`-ing a fractional pattern count: one magnet fewer than the scene
  claimed, silently. Refused (`_whole`).

### Consequences

`DOC_VERSION` 3. `to_script` emits only what happened to objects the log still
holds, and names copies after their source. The same rule, applied to writing a
scene in code, is
[0006](#0006-a-scene-written-in-code-records-through-the-session).

---

## 0003. Expressions are hermetic

**Status:** accepted, July 2026, as built. **Record of:** the handoff notes on
variables and expressions; `architecture.md`.

### Decision

- Any numeric value in a parameter or event may be an expression over
  `doc["variables"]`. The rule is spreadsheet-style: **a string starting with
  `=` is an expression, anything else is a literal**, so `"z"` stays an axis
  name and `"=360/n"` is arithmetic, with no per-field whitelist.
- Evaluated from the AST against an allow-list (arithmetic, a handful of math
  functions, `pi`/`e`/`tau`), **never `eval`**: a document is something you open
  from someone else. No attribute access, subscripts or comprehensions. Stored
  in canonical spacing, so a script is a fixed point from the first save.
- `expression_help()` and `check_expression()` are read off the allow-list that
  enforces them, with a test comparing the two, so the help cannot drift from
  what evaluates. Names are deliberately not checked while typing: one that does
  not exist yet is well formed and gets offered for creation.
- Variables carry hard bounds enforced **in `_build`**, however the value
  arrived (including through another variable's expression), soft bounds that
  only span a slider, `integer` for anything that counts (a count of 7.3 is
  refused, not rounded), and `options` for a choice such as an axis.
- A rename rewrites every expression through the AST, not the text.
- Every numeric field in the UI takes an expression; `get_params` and
  `get_transform` report the value as `written` beside the resolved one, so an
  editor touching a neighbouring axis does not resolve an expression to a
  number. Naming an unknown variable in any box creates it, prompting for a
  value.
- `sweep(variable, values, ...)` re-folds the document once per value, records
  nothing and leaves the document where it started. Affordable only because a
  rebuild is milliseconds, and it is what variables are for.

### Rejected

- `eval`, or a general-purpose language in the document
  ([direction.md](direction.md) §4, §5.4): hermeticity solves the trust problem
  rather than trading it.
- Unit-carrying values: see [0008](#0008-units-are-metadata).

### Consequences

The builder's handles write exactly these expressions
([0006](#0006-a-scene-written-in-code-records-through-the-session)). Growing the
expression language toward Starlark is deliberately unscheduled.

---

## 0004. Script generation is one-way

**Status:** accepted 2026-08-24 (`9932f4f`), argued in
[direction.md](direction.md) §2, §5.1, §6 and §7.

### Context

`to_script` wrote plain magpylib and `parse_script` read it back. The structured
tier was defined by whatever `to_script` happened to emit: matched emitter and
parser idiom pairs (`_mirror`, `_superquadric`, the `for i in range(1, n)` loop,
the `_name_copy` line emitted and then skipped), and a cliff. A helper function,
an `if`, a scipy call or an unrecognised loop dropped an expert to the flat
tier, where variables, patterns and editability are gone.

### Decision

- `parse_script` is deleted with the idiom pairs. `to_script` is export only.
  Nothing parses code back into the document.
- `load_script` imports any script by executing it with `show()` intercepted,
  and names the variables it turned into numbers.
- The document stays the artifact. Every project surveyed generates one way
  (Bazel, Jsonnet, CDK, Onshape, Godot, Terraform, marimo).

### Rejected

- **Code as the source of truth**, with structure recovered by tracing
  (direction §7): Godot shows a structured format can compose with instancing;
  Starlark shows hermetic restriction solves the trust problem; Bazel spent
  eight years walking back from Python as the config surface. It is also a
  one-way door.
- **An opaque `code` event** executed but never parsed (direction §6): the
  moment it exists, resolving a document means executing it, so the inert
  property dies while the document's limits stay.
- **Applying an edited plain script on save by execution**: tried after the
  deletion and worse than the cliff. A save that changed nothing resolved every
  expression to a number, flattened every pattern and dropped the slider limits.
  What replaced it is [0007](#0007-the-script-tab-is-builder-code).

### Consequences

`importer.py` went from 1133 to 372 lines. Writing a parametric scene in code
needed a new way in, which is
[0006](#0006-a-scene-written-in-code-records-through-the-session).

---

## 0005. Undo is snapshots

**Status:** accepted, August 2026. **Record of:** the handoff notes.

### Decision

`_undo` holds whole document copies, capped at 100 and gone on reload; `undo`,
`redo`, `goto_history` and the History view are those checkpoints. A batch is
one step, as is a drag (`begin_interaction` / `end_interaction`).

### Rejected

Undo as a pointer into the event log. It cannot be: the log is deliberately not
append-only ([0001](#0001-the-document-is-the-log)), what an object is lives on
its create event and is edited in place, so the log does not hold the previous
value to step back to. Making it hold one means appending every slider drag.
Variables and bounds are not events either. AEDT has the same shape, a history
tree plus a separate undo, for the same reason.

---

## 0006. A scene written in code records through the session

**Status:** accepted 2026-10-01 (B1, `bec78f6`), 2026-10-05 (B2), with step
order decided 2026-10-06 (`320b80a`). Design in
[plans/builder.md](plans/builder.md), which stays while
[plans/recording.md](plans/recording.md) proposes a new spelling for the same
rules.

### Context

[0004](#0004-script-generation-is-one-way) removed the only way to write
parametric code and get a document back. What remained was the session's
protocol used as an authoring API, `=`-strings in dicts and `{"ok": …}` results
to check by hand: AEDT's IronPython stage. PyAEDT fixed that without touching
the architecture, with an API designed for writing.

### Decision

- **`magpylib_studio.build`: a builder over a session.** Every call goes through
  the session operation the panel uses, so there is one implementation of what
  an edit means and nothing reads code back. Executed, never parsed.
- **Variables are handles, not numbers.** Arithmetic on a handle builds an
  expression (`360 / n` → `"=360 / n"`), built as an AST and unparsed so the
  text is what `expressions.normalized` would write; the allowed functions come
  as handle-aware versions read off `expressions._FUNCTIONS`.
- **Anything the document cannot hold fails at its line**, naming the
  alternative: `if radius > …`, `range(n)`, `float(radius)`, `math.sin(radius)`,
  `np.linspace(0, radius)`. Never evaluate silently; that is the cliff come
  back. Every system that records a program by running it refuses to branch on
  what it records (JAX, torch.fx, CDK tokens, Pulumi outputs). Control flow over
  literals stays ordinary Python.
- **Names follow magpylib**; where magpylib has no word, the word is studio's:
  `variable`, `duplicate_around`, `duplicate_along`, `mirror`, `sampled`.
- **Errors are raised, not reported**: a `{"ok": False}` comes back as
  `BuildError` at the call. Same guardrail, one more way of saying it
  ([0012](#0012-validation-is-shared-and-reported)).
- **A create is recorded lazily.** magpylib builds first and groups after, but
  the session's reparent pins the object's world pose as numbers, which would
  freeze `position=(radius, 0, z)`. So constructing records nothing; the create
  is written when the object first enters the scene (added to a collection,
  touched, or at the end at the root). An `.add()` of an object that already has
  steps is a real reparent and the builder warns. Hence outermost first.
- **Ids:** `id=` if given, else the label, else the class (`cuboid`,
  `cuboid_2`), reserved at construction so a clash is reported at that line.
- **Live or detached:** `Scene()` builds a document of its own; `Scene(session)`
  writes into a session that already holds one.
- **numpy:** its arithmetic and the functions an expression has are written as
  expressions through `__array_ufunc__`; everything else refuses, and an array
  of handles refuses.
- **Steps go in the order written** (2026-10-06): `m.duplicate_around(…)` then
  `m.move(…)` moves `m` alone, as magpylib reads it, where the panel's drag goes
  in front of the pattern so the copies follow. An agent that means the ring
  moves the collection. This closed the last gap in `to_builder_script`.
- **A run of points is a formula**: `s.sampled(of, count=, over=)` calls `of`
  once with a symbolic `t` and writes the node, so `density` still decides how
  many arrows there are.
- **`Scene(values=path)`**: a number in the script is a default and the saved
  file wins; an expression is a definition and the script wins. OpenSCAD's
  Customizer makes the same split.
- **`to_builder_script()`** writes one builder call per step, and that running
  it rebuilds the same document is a property tested over every example and over
  a scene edited the panel's ways.

### Rejected

- The session protocol as the authoring API (above).
- An explicit `parent=` keyword instead of lazy create: harder to get wrong, but
  not magpylib's spelling. Provisional; revisit with use.
- Supporting every numpy function on handles: one way to say it.

### Consequences

The halbach as builder code is about 25 lines where its document is hundreds of
lines of JSON. The builder became the agent's way in
([0009](#0009-agents-write-builder-code-through-a-skill)). The stand-in objects
("looks like magpylib but isn't") are the cost the recording plan addresses; the
rules above carry over unchanged.

---

## 0007. The script tab is builder code

**Status:** accepted 2026-10-06 (roadmap R1, `2c90793`). **Record of:**
[plans/builder.md](plans/builder.md) §5 and the roadmap's R1.

### Context

After [0004](#0004-script-generation-is-one-way) the tab could show plain
magpylib but not apply it: running an edited plain script recovers only the
objects it leaves behind. For a while saving offered "Build a new scene from
this", the same flattening import asked for by name.

### Decision

- The tab renders `to_builder_script()` under a header that says what a save
  does. A deliberate save runs it (`apply_builder_script`), takes the `Scene` it
  built and replaces the document as one undo step. Auto-save, on a delay or on
  leaving the tab, does not apply and holds the text.
- **Compared with the tab, not with the scene.** What the edited script built is
  set beside the open scene rebuilt from its own tab (`build.rebuilt`). The
  same: nothing happens and nothing is recorded, so a reflexive Cmd+S is free
  whatever the tab cannot say. Different while the tab does not build the open
  scene back exactly: the save is refused and names the first line that differs,
  so a gap not found yet cannot ride along with an edit.
- **What a save refuses**, leaving the scene as it was: a script that raises
  (with its line; the tab keeps the text), one that builds no `Scene` or
  several, one that would change more than its edit, and plain magpylib, which
  gets a pointer to Open in Magpylib Studio and is never flattened.
- A save asks first when the scene changed after the tab was written: a drag, an
  agent's edit, an undo would be undone by applying it.
- The tab is the studio's view, regenerated after a save: a helper or a loop
  typed into it comes back as the steps it made, and comments go. Code to keep
  is **Export as Builder Script…**, which nothing regenerates.
- An expression a resize set aside (`overridden`) cannot survive a save that
  changes something; the tab's header and the save's result say so.
- A relative mesh path in the tab resolves against the scene's folder; in a
  builder script opened in the studio, against the script's.

### Rejected

- Applying plain magpylib by execution: silent degradation on Cmd+S (see 0004).
- Keeping "Build a new scene from this": replaced, since builder code is
  lossless by test.

### Consequences

It is a round trip through execution, not parsing: the emitter has one call per
operation to produce, and the property that `exec(to_builder_script(doc))`
rebuilds `doc` is tested, not an idiom-by-idiom agreement between an emitter and
a parser. Poses are the one subtlety: the panel merges a pin into the pin it
follows, so a pose is written as one `set_transform` with both halves.

---

## 0008. Units are metadata

**Status:** accepted 2026-10-06, extended 2026-10-07 (roadmap R2, #28). **Record
of:** `plans/fem.md` §6, "As built".

### Context

magpylib wants bare SI. AEDT wants `"5mm"`. The UI wants `gap: 5 mm`. And
`"5mm"` does not start with `=`, so under [0003](#0003-expressions-are-hermetic)
it is a string literal; making it a quantity would break the one rule that keeps
`"z"` an axis name with no per-field whitelist.

### Decision

- **The document stays bare SI. Units are metadata.** A variable may carry a
  unit _kind_ in `variable_bounds`, beside `integer`, because it is the same
  kind of statement: `length` (m), `angle` (degrees, as magpylib turns), `field`
  (T), `current` (A), `dimensionless`. A variable with options takes none.
- A document declares the units it is _shown_ in: `model_unit` (`m`, `cm`, `mm`,
  `µm`; **metres when absent**, decided 2026-10-06) and `field_unit` (`T`, `mT`,
  `µT`; tesla when absent). Everything is SI until a scene says otherwise, and a
  unit typed (`15 mm`) is always read as itself.
- Views convert at the boundary through the engine: `get_variables`,
  `get_params`, `get_transform` and `get_events` say how each value is `shown`;
  `quantity(name, text)` and `read_values` read what was typed, in decimal, so
  1.1 mm is 0.0011. Emitters will convert at their boundary (M6, not built).
- Angles are stored and shown in degrees; `rad` typed is converted; `radians()`
  and `degrees()` in expressions are untouched.
- The builder takes `variable(…, unit=…)` and
  `Scene(model_unit=…, field_unit=…)`; a plain export says what a number
  measures in a comment. A kind or unit this engine does not know is carried and
  named, not written.
- A variable typed into a box measures what the box does (`field_units`).

### Rejected

- Unit-carrying values (above).
- Dimensional checking: `gap * current` is not caught. magpylib does not check
  dimensions either, and a dimensional algebra to serve a display concern is the
  tail wagging the dog.

### Consequences

No document migration: one that never said a unit loads, lists and saves exactly
as before (`tests/test_units.py`). A magnetization and a moment stay A/m and
A·m², which no setting covers; numbers inside a formula are SI whatever the
scene is shown in.

---

## 0009. Agents write builder code through a skill

**Status:** accepted 2026-10-06 and 2026-10-07 (roadmap R3 and its four
questions, `75d8ab7`, `a883840`, `ad08dae`). The remaining steps are roadmap R3
step 2, R4 and R5.

### Context

The extension exposed 24 language-model tools mirroring the engine's operations
one for one (`addObject`, `setParam`, `rotate`, …): the wrapper shape
Anthropic's tools guideline warns against, callable only from Copilot Chat,
invisible to an agent in a terminal. [direction.md](direction.md) §8 found the
agent evidence split: structured operations beat code for constructing geometry,
code beats discrete tool calls for orchestration, and error rates track API
surface and training-data density rather than language. Its reconciliation: the
correction loop, not the representation.

What the field did next settled it. marimo pair shipped read-only MCP tools plus
file edits, dropped them for code in the live kernel with edits "queued and
checked as a whole, as one transaction", and kept MCP only as lower-level
read-only tools. Anthropic's "Code execution with MCP" put a number on the token
cost of tools called one at a time. Onshape's reason for having agents write
FeatureScript rather than geometry: once the code exists it runs like any other
feature, no ongoing token expense, and the result is shareable and parametric.

### Decision

- **One way in: the agent's Python, written with the builder**
  ([0006](#0006-a-scene-written-in-code-records-through-the-session)). Plain
  Python whose every call is a validated operation is both of §8's halves at
  once. Reads and the field are not fixed tools: what the agent needs to look at
  depends on the task, and helpers are conveniences inside the code.
- **The agent works on its own copy first, on the open scene after.** Step 1,
  built: an Agent Skill inside the package at
  `magpylib_studio/.agents/skills/magpylib-studio/`, the library-skills layout
  magpylib's own skill uses, linked into a project by `uvx library-skills`. Its
  API reference is generated from the builder's docstrings
  (`tools/write-skill-reference.py`) with a test that the two agree, and every
  example in it is run by the tests; present tense and current capability only.
  Step 2, planned: the engine listens on a local connection only the person's
  account can use, and `magpylib-studio run script.py` runs builder code against
  the open scene, one undo step per run, refused whole with its line, as the
  tab's save is; the engine tells the panel its scene changed.
- **The gate for agent-written code is the agent's host**, as for any command it
  runs. Python cannot be fenced in honestly; the engine adds an owner-only
  connection, one undo step per run, and documents that never run code when
  opened.
- **A skill first, MCP only when a chat host needs it** (with R5's view in the
  chat): a skill is what terminal agents read, it is where marimo pair ended up,
  and it adds nothing to trust.
- **The 24 LM tools go**, breaking or not: only Copilot Chat called them, and
  the evaluation has a better baseline.
- **Evaluate with agents, before adding more** (R4): magnetics tasks with
  checkable targets, run by the same agent with plain magpylib and with the
  skill, headless and sandboxed; success, turns, tokens, cost and refusals
  recorded and kept in `evals/`. The closest prior art measured nothing.

### Rejected

- Four MCP tools first, with reading and the field as fixed tools around one
  that runs code: fixed views are what marimo outgrew.
- Keeping the LM tools for Copilot Chat.
- A text-to-geometry generator, a general CAD tool, or more one-call-per-
  operation tools (roadmap, "not to build").

### Consequences

The first evaluation pass (2026-10-08, one run each): plain 8 of 8, studio 10 of
10, studio at about twice the cost on shared tasks, the gap largest where the
agent searched one guess per run. Studio's measured case is the design a person
goes on working on, not a one-off calculation. The skill's own cost in tokens
and the spelling's distance from magpylib are what
[plans/recording.md](plans/recording.md) addresses.

Sources: Anthropic, _Writing effective tools for agents_ (2025-09) and _Code
execution with MCP_ (2025-11); MCP Apps (2026-01); the Agent Skills standard;
marimo pair, marimo-lens and marimo-studio (2026); Zoo's Zookeeper; Embodied CAD
(arXiv 2606.31252); Onshape's AI Advisor.

---

## 0010. The notebook widget edits with the package alone

**Status:** accepted 2026-09-29 (#18 and `094150d`; TASKS W1). Its marimo
measurement explained by
[0028](#0028-marimos-slow-answers-were-its-own-fixed-in-0251). **Record of:**
the editable-widget plan, now deleted.

### Context

Editing worked only in VS Code, yet the engine and the view both ship in the
Python package: a notebook can have it with nothing else installed.
`pip install "magpylib-studio[widget]"` and no extension has to be enough, and
the dependency must stay one way: the extension uses the package, never the
reverse.

### Decision

1. **The session in the kernel owns the objects.**
   `SceneWidget(..., editable=True)` builds a `MagpylibStudioSession` from the
   objects through `document_from_objects`, or from a script or `.magpy.json`.
   Editing is a flag on the view people already use, not a second class; a view
   cannot be made editable after the fact. The objects are copied into the
   session, not edited in place, so the cell that made them stays as it was.
2. **Transport: `rpc.handle` over the widget's kernel connection**, restricted
   to a short list of its own (`begin_interaction`, `end_interaction`,
   `apply_edits`, `undo`, `redo`, `get_scene`) and nothing that runs a file.
3. **Edits become calls in Python, once.** `apply_edits(edits)` in the session,
   with the batching; the VS Code host calls it too.
4. **The drag glue is one module**, `magpylib_studio/static/drag.mjs`, handed an
   `rpc` and a `render`; the panel passes webview messages, the widget its
   connection. JavaScript both sides use lives in `magpylib_studio/static/` and
   the extension copies it.
5. **The view ships built.** `magpylib_studio/static/widget.js` is committed
   with the renderer bundled in (`tools/build-widget.sh`), so installing needs
   no node; a check fails the build when it no longer matches its sources.
6. **Notebook updates once per settled edit**: a `revision` trait, and
   `last_edit`; previews during a drag go as messages, never traits, so nothing
   re-runs per frame. Without an answer from Python within 4 s the view goes
   back and says so.
7. **A CI job installs the built wheel alone**, in a fresh environment with no
   node and no extension, and runs an edit through a fake kernel connection
   (`tools/check-package-alone.py`), so a hidden dependency fails the day it
   appears.

### Rejected

- Letting the widget move the live objects in place: a notebook's objects belong
  to the cell's code; the edit is lost the next time the cell runs and the code
  stops describing what is on screen. Edits need an owner, the session.
- Porting the host's drag logic to JavaScript: a second copy to drift.
- Starting the engine as a subprocess from the widget: the kernel is Python
  already.
- Exposing all of `rpc._PUBLIC` to the view.
- Previews as traits: every frame would re-run marimo's dependent cells.

### Measured

One drag frame (a pose sent, the scene asked for again), median of 20, M4 Pro:

| magnets | stdio (the panel) | JupyterLab | marimo | scene sent |
| ------- | ----------------- | ---------- | ------ | ---------- |
| 2       | 0.9 ms            | 4.1 ms     | 3.4 ms | 5 KB       |
| 100     | 21 ms             | 27 ms      | 102 ms | 53 KB      |
| 1000    | 309 ms            | 341 ms     | 475 ms | 513 KB     |

The engine's own time dominates, as in the panel. marimo adds 60–85 ms to a call
slower than about 20 ms, cause unknown.

---

## 0011. One view

**Status:** accepted 2026-09-30 (`f5cb85d`; TASKS W2). **Record of:** the
one-view plan, now deleted.

### Context

Three places drew a scene with the studio's renderer: a notebook cell and the
script panel through the widget, and the studio panel through `studio.mjs` and
its own HTML controls. Two interfaces around one renderer: the mode keys, axis
locking, snapping and playback existed twice, and had drifted.

### Decision

1. **An editor seam in the widget**: it talks to _an editor_ (`begin`,
   `preview`, `commit`, `scene`, `undo`, `redo`) instead of the session's
   methods by name. In a notebook the editor is the kernel's calls; a host with
   its own supplies it on the model. The widget stays unaware of VS Code.
2. **The studio's editor goes through the extension host**, which already
   refreshes the tree, the Inspector, the field view, the history and the script
   tab, marks the scene unsaved and writes the crash backup.
3. **A model the studio panel holds** (`media/studioView.mjs`): `payload` from
   `get_scene`, `tree` from the engine's `object_tree` (the notebook's legend
   uses it too), `selected` kept in step with the sidebar, `hidden` read from
   what the engine says is not visible. In the studio, hiding is an edit, saved
   and undoable; in a notebook it is a view setting. The widget cannot tell them
   apart and does not have to: the model decides what the eye does.
4. **What the panel had and the widget lacked moved into the widget**: the typed
   readout and the key list, for the notebook too. Chart mode (Plotly, read
   only) stays the panel's.
5. **What went**: `studio.mjs`, the panel's status bar and controls, the second
   copies of the mode keys, `DRAG_WRITES`, axis, snap and playback code.

### Rejected

Keeping two interfaces: every control and fix made twice, or drift.

### Measured

Nothing on a drag's path changed. A redraw of the 1000-cuboid array example was
468–527 ms in the old panel and 452 ms in the new; the first try was slower
because the widget's floating panels were blurred behind (`backdrop-filter`),
composited again on every frame, 15–20 % of a frame without a GPU. The panels
are nearly opaque now and not blurred. The legend is lost in the noise.

The parity checklist tried by hand after the change is in
[CONTRIBUTING.md](CONTRIBUTING.md).

---

## 0012. Validation is shared and reported

**Status:** accepted, July 2026, as built; restated for agents in `plans/fem.md`
§13.2.

### Decision

- Every edit goes through magpylib: style through the property tree, parameters
  through the constructors, transforms through the calls. There is no second
  validation layer.
- A mutating session method returns `{"ok": bool, "error"?: str}`. A structural
  edit that fails is rolled back by `_mutate_doc` and reported, so a GUI shows
  the message and an LLM self-corrects. The builder turns the same result into a
  `BuildError` at the call, because a script author wants the traceback line
  ([0006](#0006-a-scene-written-in-code-records-through-the-session)).
- **The caveats go in the payload, not the prompt.** `get_field` returns
  `skipped` and `warnings` beside its values: a reading that silently leaves out
  a source the caller can see is the wrong kind of quiet, and a field in the
  JSON being summarised cannot be dropped the way a prompt instruction can.
- **The engine refuses; the skill explains.** Skill text is advisory and an
  agent under pressure drops it, so a skill that tried to be the guardrail would
  be the second validation layer this project does not have.

### Consequences

For the planned FEM jobs the same rule becomes refusal-first: no residual
without convergence metadata, no solve past budget, no comparison mixing `ideal`
and `physical` (`plans/fem.md` §12.4, §13.5), designed before anything depends
on permissive behaviour.

---

## 0013. The saved file is the document

**Status:** accepted, August 2026, as built. **Record of:** the handoff notes,
design decision 5.

### Decision

- A scene saves as `.magpy.json`: exactly what `to_dict()` returns, with no
  serializer in between to drift from it. The JSON Schema at
  `vscode-extension/schemas/magpy-scene.schema.json` is registered for
  validation, and the Python suite validates every example against it, so it
  cannot describe a format the engine stopped writing.
- `DOC_VERSION` is stamped by `_canonical`, so every document that passes
  through a session carries it. Absent means the format from before the field,
  and is migrated. **Higher than we know is refused** in `load_scene`, checked
  before the "is this a scene" test, because a future format need not spell
  those keys our way.
- **Unknown keys survive.** Top level and events are stored verbatim; since
  `objects` is a projection, unknown keys there are moved onto the create event
  and projected back. Without this, opening a newer file in an older studio and
  saving would silently delete what the newer version added.
- **The script is an export, not a save.** Measured: a round trip of the halbach
  example through the plain script differs in exactly `variable_bounds` and
  `visible`. Physics survives; studio state does not.
- **Redrawing is not editing.** `refreshSurfaces()` redraws; only
  `broadcastMutation()` marks the scene as differing from its file. They were
  one function, and a view action put an unsaved mark on a saved scene.

### Rejected

A serializer or a second format between the engine and the disk.

---

## 0014. The window stamp says where, never whether

**Status:** accepted, August 2026 (v0.4.0). **Record of:** the handoff notes,
design decision 8.

### Context

A script run from a studio window should be able to draw in that window's panel.
The extension stamps `MAGPYLIB_STUDIO_DROP` on its terminals, so a script knows
where to draw. Whether it _should_ is the question, and it cannot be inferred.
Measured one launch method at a time:

| launched by                   | stamped | right?                                                               |
| ----------------------------- | ------- | -------------------------------------------------------------------- |
| integrated terminal           | yes     | yes                                                                  |
| Run button                    | yes     | yes                                                                  |
| F5 / debug                    | yes     | yes, debugpy's default console is that terminal                      |
| Interactive Window            | no      | yes, the kernel is spawned from the extension host and claims plotly |
| `pytest` in the same terminal | yes     | **no**                                                               |

A test run and a human run differ in nothing the stamp can see: `isatty()` is
True for both. The only discriminator is `PYTEST_CURRENT_TEST`, and the set it
belongs to (nox, tox, sphinx-build, nbconvert) cannot be enumerated.

### Decision

- The address is stamped always and unconditionally. The backend name is a
  separate variable, written only because a setting says to:
  `magpylib-studio.drawScriptsHere`, shipped **on** as a default rather than an
  inference, visible in `echo $MAGPYLIB_STUDIO_BACKEND`, announced once, one
  click to turn off.
- Test runs are excepted by two checks: `PYTEST_CURRENT_TEST`, which is absent
  during collection, and `pytest in sys.modules`, which covers that moment. A
  courtesy, not a general answer; the setting is the control.
- Nothing may sniff `VSCODE_*`: those are inherited by everything the extension
  host spawns, including the Interactive Window's kernel, which the notebook
  rule already owns. The stamp crosses interpreters; the package does not.

---

## 0015. The name stays magpylib-studio

**Status:** accepted 2026-10-06.

### Context

`marimo-studio` reached PyPI on 2026-07-30, a day before `magpylib-studio`, and
in the notebook ecosystem the widget is for, "studio" now names a marimo product
too.

### Decision

Keep the name. The package, extension and import names differ from marimo's, the
prefix matches the org's other packages, and a rename would touch PyPI, the
Marketplace id, the repository and every document.

---

## 0016. Released magpylib through a shim until the release

**Status:** accepted, August 2026 (`style_compat.py`); the same pattern is
proposed for recording (`plans/recording.md` §5).

### Context

Studio depends on magpylib APIs that are on main and in no release: the style
property tree's `schema()`, `set`, `set_values()` and resolved `get_style`;
later the display-backend API; proposed, a recording hook. Studio cannot wait
for a magpylib release, and the change must not show when it comes.

### Decision

Studio uses the API where magpylib has it and reproduces it from outside where
it does not, in one version-gated module per API (`style_compat.py` rebuilds the
four style operations from `style.update()` / `style.as_dict()` and serves a
generated copy of main's schema). The test suite runs against both magpylibs in
CI. When the release comes, studio's minimum moves to it and the shim goes;
nothing a user wrote or saved changes.

### Cost

A shim reaches into `magpylib._src`, which is private; it is tested on each
magpylib studio supports, and it can be slower (recording on 5.2.3 was 15 ms
against 4 ms for one scene). The 3D scene graph has no shim: without the
display-backend API the studio draws the plotly figure instead.

---

## 0017. The scene is a function in plain magpylib, recorded

**Status:** accepted 2026-10-09, as built; supersedes the spelling of
[0006](#0006-a-scene-written-in-code-records-through-the-session), whose rules
carry over. **Record of:** the recording plan, now deleted.

### Context

The builder's objects were stand-ins: `s.magnet.Cuboid` recorded, but `getB` on
it was nothing, and the spelling had to be kept in step with magpylib's by hand.
The agent evaluations counted the cost of every place the spelling differed.
Plain magpylib an agent already knows, and magpylib's own docs are the widest
set of real scripts there is.

### Decision

- **A scene is a function whose parameters are the variables.** Bounds are
  `annotated_types` constraints inside `Annotated`, as pydantic and wigglystuff
  read them; a choice is `Literal`; the unit and the slider range ride along as
  studio's metadata; `Length`, `Angle`, `Count` and `Bounds` are grouped
  metadata that expand to the standard constraints. A variable defined by a
  formula is `derived(name, formula)` in the body. Parameters need a default
  each; a `bool`, or a name without its `Literal`, is refused at the decorator.
- **One function, three callers.** Called plainly it is magpylib: numbers in,
  objects out, patterns as real copies. `fn.build()` calls it with the
  parameters as handles and records what it does into the document;
  `fn.build(values=path)` takes a saved scene's values. A notebook's view takes
  the function, marked or plain, and builds it (amended 2026-10-10); in a file
  the mark says which function is the scene. The decorator returns a wrapper
  that is the plain function when called; one that recorded at definition time
  would make `ring(n=12)` a document.
- **magpylib reports its calls through a hook**, `record(on_event, resolve)`:
  every top-level construction, property assignment and transformation, with the
  arguments as written; magpylib's own nested calls are not. `resolve` turns a
  handle into a number before magpylib sees it. The hook is proposed upstream
  (`magpylib.record`, always on, about 0.1 µs a call); until it ships, studio
  carries a copy and wraps magpylib's classes from outside
  ([0016](#0016-released-magpylib-through-a-shim-until-the-release)). The two
  write the same documents, checked on released 5.2.3 and main.
- **The call is the recording scope.** Whatever is constructed during it is the
  scene, whoever constructed it; an object made before is refused by name. The
  session's own rebuilds, the mesh resolver and a pattern's copies run as
  magpylib's own work and are not recorded.
- **A construction is a create step at the root.** `group.add(obj)` on a fresh
  object moves its create inside the group, as if made there; on one with steps
  it is a reparent, with a warning. `obj.parent = group` is a reparent outright,
  keeping the pose, as the tree's drag does. Arguments are kept in the order
  written. An id is the variable the object is assigned to, where that name held
  no other object while the function ran -- read off the running function's
  frame, never parsed from its source; else the label, else the class, settled
  once the function has returned. `name(obj, id)` still says one outright, and
  the writer emits it only where the name it writes cannot be the id -- since
  2026-10-12; before, ids came from labels and every built-in example's script
  named each object by hand.
- **Style is read between calls**, as magpylib keeps what an object was given
  before its style is ever made, and written as edits by dotted path; the
  recorder never creates a style, since `copy()` labels a copy differently once
  one exists.
- **A property read is today's number, and a warning says so** where the value a
  scene holds there is a variable: the one silent cliff the function form cannot
  close.
- **Studio's words**: `derived`, `duplicate_around`, `duplicate_along`,
  `mirror`, `place`, `sampled`, `hide`, `show`, `remove`, `TriangularMesh`,
  `name`. Everything else is magpylib's.
- **The writer emits the same form**: `@scene def design(...)`, parameters
  annotated, `derived` lines, one line per step, `place` for a pose pin,
  `obj.parent = group` for a reparent, `hide` and `show` at the end, and a
  `return` of the root objects, with imports aliased where a variable takes a
  word's name. The tab, Open in Magpylib Studio and the skill moved with it.

### Rejected

- The listening object (`Scene()` recording from the moment it is made): global
  state, a `paused()` block, a takeover and a warning on save, where the
  function needs none of it.
- The builder's spelling kept as an alias: never released, so nothing used it.
- Recording magpylib calls as a new document format, and array-API tracing (the
  plan's §4).
- A grouped-metadata sugar in bare annotation position: an invalid type form to
  pyright and Pylance.
- `name(obj, id)` in generated scripts (2026-10-12): the variable an object is
  assigned to already names it, so it is the id, read off the running function;
  `name()` stays for an id no variable gives.
- Dropping `derived` for a plain `stagger = 360 / (2 * n)` (decided 2026-10-12,
  kept): unlike `name()`, it says what Python cannot -- that the formula is a
  variable of the scene, listed in the panel and named in every formula that
  uses it, and its unit. Without it, `stagger / 2` would carry the formula's
  text, already pasted in by the time anything records it, and the unit would be
  a guess from the first use. Its double name is the `x = Symbol('x')` idiom. It
  stands with the pattern words, which also say what plain magpylib cannot.

### Measured

Every built-in example round-trips through the writer to the same document on
magpylib main and on released 5.2.3; the Halbach function builds the example's
document and, called plainly, its field at the defaults and at other values.
magpylib's own docs through the recorder
(`tools/replay-magpylib-docs.py --studio`, each page's cells as one scene
function's body, the document's objects set beside the live ones): of the 23
pages that run in this environment, 19 are exact, pose and field, one differs
only in `model3d` traces (the data gap), two are refused at their line for a
`CustomSource` (the code gap), and one, with 1,215 objects, times out at ten
minutes, since every recorded call rebuilds the scene. Twelve pages need a
package this environment lacks.

## 0018. A view is read only until its pencil is pressed

**Status:** accepted 2026-10-09, as built; amended 2026-10-10: the view for
looking only is spelt `editable="never"`, `None` kept as the same thing.
Supersedes the sentence in
[0010](#0010-the-notebook-widget-edits-with-the-package-alone) that a view
cannot be made editable after the fact. The rest of 0010 stands. **Record of:**
where `editable` is decided, raised over the view's toolbar.

### Context

`editable` was decided when the view was made, and most views are read only: a
cell shows objects to look at, and only now and then does someone want to move
one. Asking for the handles meant going back to the cell and writing
`editable=True` into a view already on the page. The session is still the only
place an edit can be kept: a view of the cell's own objects has nowhere to put a
drag.

### Decision

- **Read only by default, with a pencil among the view's tools that puts the
  handles out.** `editable` is whether they are out: `editable=True` from the
  start, the pencil later, `view.editable = True` from code. The view sets the
  trait itself and saves it, so in marimo the cells that read the view re-run as
  they do for a selection. `editable="never"` (first spelt `None`, still read
  so) is a view for looking only, a figure handed to someone else: no pencil,
  and the trait refuses to turn on.
- **A scene written in code, or a path, is shown as its own session.** Nothing
  is copied: the document is the one source, so its field, its file and its code
  read the same session the view draws, a drag is a step in that scene, and a
  variable set from a notebook control rebuilds it with the drag's pins on top.
  The pencil only puts the handles out there.
- **The cell's own objects are copied on the press**, under the names the cell
  gave them, as `editable=True` does at the start. `update` reads its caller's
  variables when the objects are given and keeps only the names of what is
  shown, so the view holds nothing else of the namespace. The session's first
  drawing is no edit: `revision` stays.
- **One way for the session.** A view with a scene of its own is not re-pointed:
  `update` after the pencil is refused, naming the pencil, since re-pointing
  would throw the edits away. Set back, `editable` only puts the handles away;
  the session stays. A view of other objects is a new one.
- **Undo stops where the scene started, and `reset` goes back there.** A load is
  where a scene begins, not an edit of what was open: `load_scene` starts the
  history itself, so in the panel the first undo after opening a file or a
  script takes back the first edit, never the scene. A scene function's build
  forgets its own steps once built, and the view forgets what a session did
  before it: neither is an edit. The script tab's save and a reset replace the
  document too, but as edits, kept as one step each. The view keeps a snapshot
  from its start, and `reset()`, or the arrow under the undo buttons, restores
  it as one step that undo takes back.
- **Shown only where it can act**: not on a saved page, which has no python, and
  not on a bare `show` that handed over no objects. The studio panel is left as
  it was, the view being the editor there.

### Rejected

- A pencil that forks every view into a copy, a built scene's included: built
  first. After a press the notebook's field, file and code described the
  function's document while the view showed a copy, and the next knob drag
  rebuilt the document and stranded the edits. A built scene is a session
  already; the view shows that one.
- A pencil that only shows and hides the handles everywhere, with
  `editable=True` still deciding at construction whether a session exists: the
  common case, a cell's own objects already on the page, would still have to be
  declared in code to be edited.
- A module-level default read when the argument is left out: it moves the choice
  out of each call but still decides at construction, and is a second place a
  notebook's behaviour comes from.

## 0019. The editor's panels are the widget's, and a host mounts them

**Status:** accepted 2026-10-09, as built for the Variables panel
(`feat/variables-in-widget`). **Record of:** `plans/variables-in-widget.md`,
deleted when merged.

### Context

The VS Code extension carried the editor's chrome -- the Scene tree, the
Inspector, the Variables view, the history, the script tab, the field view -- as
sidebar views of its own: about eleven thousand lines with no life outside VS
Code, while the direction says the package is the product and the extension one
consumer ([direction.md](direction.md) §1, §5.3). The notebook widget had the
view, the handles and the legend, and for the variables an ipywidgets control
beside it (`variable_sliders()`); the marimo demo spent two cells explaining
that its knobs let go of the view once the pencil was pressed, because the view
had no knobs of its own. The sidebar's scripts turned out to be host-neutral in
everything but transport: `inspector.js` and `variables.js` reach the engine
through one `rpc(method, params)` that posts a message to VS Code, the seam the
widget points at its kernel connection.

### Decision

- **The editor goes into the widget; the host keeps what is host-shaped.** A
  panel about the scene the view draws -- the variables now; the Inspector and
  the history next -- is a module in `magpylib_studio/static/`, handed an `rpc`
  and what else it needs, knowing no host. The widget floats it over the view;
  the VS Code sidebar mounts the same module in its webview
  (`media/variables.mjs`, a wrapper routing the calls through the provider), so
  the layout there stays and the logic lives once. The checks that drove the
  sidebar's script under the DOM shim drive the module (`webview-harness.js`,
  `mountVariables`).
- **Field views and script editing stay with the host.** Every host renders a
  plotly figure natively, and plotly.js would triple the bundle; a code editor
  inside the widget fights the notebook for focus and keys, and the notebook has
  one. So do the file, the process, the terminal stamp and the structural
  dialogs built on QuickPick.
- **The widget's variables panel shows with the handles**, as an edit surface: a
  view is read only until its pencil is pressed
  ([0018](#0018-a-view-is-read-only-until-its-pencil-is-pressed)), and moving a
  variable is an edit like a drag. Not on a saved page, and not in the studio
  panel, whose host shows the variables in its sidebar. A value under the
  pointer is a `set_variable` marked `preview` on the view's message, applied
  and answered without a word to the notebook, the view redrawing from
  `get_scene`; the release settles once, `last_edit` reading
  `{"by": "set_variable", "variable", "value"}`. A `variables` trait,
  `{name: value}` as resolved, follows the session, so a cell reads the knobs
  without re-pointing the view. `VIEW_CALLS` grows by `get_variables`,
  `set_variable`, `restore_variable`, `quantity` and `expression_help`: still
  nothing that runs a file.
- **The view's model owns the numbers.** `variables` is assignable: what differs
  is set as one edit, and the trait reads the scene back. Another control's
  trait is tied to it with `traitlets.link` -- the demo's call expression,
  linked widget to widget in a cell that names no marimo element, since one
  naming an element re-runs on its every change -- and is an input and a
  display, never a second owner. marimo re-runs a cell only on a change the
  frontend made (a trait set from python is a mutation it does not track), so
  cells read the view, not the control.
- **Nothing over the view that cannot act.** A panel in the widget is compact:
  the rows, the limits in the tooltips, no help block, no action without a host
  action, a choice as its dropdown alone, its inputs underlined as the readout's
  are, its toggle at the foot of the edit column, the editor's one home, the
  hover bar above being the view's. The sidebar keeps the fuller form through
  the module's options, not a second copy. Looked at in a real browser before it
  is called done.

### Rejected

- Everything into the widget, field views and script tab included: plotly.js and
  a code editor in every cell, for what the host does better.
- Sliders of the widget's own with the sidebar's script kept: every control and
  fix made twice, which [0011](#0011-one-view) refused once already.
- The panel inside the studio panel too: the host would have to be told of each
  commit, and nothing asks for it while the sidebar shows the same rows.
- Adding, renaming and removing variables from the widget: in a notebook the
  scene function is where that happens.
- Two owners for one number: host knobs pushed into the session by a cell. The
  cell re-ran on the view's edits too, could not tell a knob that moved from a
  variable the view moved, and wrote the knobs' values back over the slider.
- The history as a widget panel: the widget has undo, redo and reset; the steps
  list, with moving, dropping and editing events and rollback, is the structural
  surface direction.md §5.3 keeps minimal, and in a notebook the scene function
  is the log. It stays the extension's tree.

### Consequences

`variable_sliders()` stays, unreleased; removing it is a line of its own once
the panel has been used. The marimo demo shows the view editable from the start,
its call expression linked to the view's variables, and reads the view. The
sidebar lost no behaviour; `restore` moved from a host action to a call the
panel makes itself. The Inspector is the next panel, once the engine answers an
expression naming a variable the scene lacks -- today a VS Code dialog, its one
host-side behaviour beyond transport (roadmap). Slots for a host's own layout,
and a widget per panel for hosts that place outputs apart, wait for a host that
asks; JupyterCAD 3.1 put its toolbar and side panel in the cell widget the same
way, for JupyterLab alone.

## 0020. A bare sensor is drawn at the studio's size, and magpylib's defaults are left alone

**Status:** accepted 2026-10-09, as built; superseded by 0040.

### Context

The studio draws sensors and dipoles at their stated size rather than scaled to
the scene, so that moving one object cannot rescale every other
([architecture](architecture.md), the 3D view). The engine's own `add_object`
wrote `SENSOR_SIZE`, 5 mm, into every sensor it made, and the comment beside it
said why: magpylib's default size of 1 is then one metre of glyph. A sensor made
in a scene function, or passed as a plain object, carried no size, and a 25 mm
ring drew with a metre-long probe over it; the marimo demo had sized its sensor
by hand. The pin was also a change to `magpy.defaults` that stayed, so once the
studio had drawn in a kernel, a notebook's own `show()` of a bare sensor was a
metre across too.

### Decision

- **The pin is a context.** `threejs.pinned_scene_units()` sets metres, absolute
  sizing and the studio's default size for sensors and dipoles, and puts every
  default back on the way out. `get_scene` and the chart's `get_figure` draw
  under it; nothing else touches `magpy.defaults`.
- **A size the style does not say is the studio's**, 5 mm, at draw time: the
  document stays what the person wrote. A size the style does say is kept.
  `SENSOR_SIZE` lives in `threejs.py`; the examples go on writing it into their
  sensors, so their scripts say it.

### Rejected

- Writing the size into every document at create, for the recorder and the
  import as `add_object` does: one convention instead of two, but a presentation
  value in every saved scene, which is direction.md §11's open question.
- Keeping the pin global and adding the size to it: a 5 mm probe is a better
  surprise than a metre, but a notebook's own figure still changed because the
  studio had drawn once.

## 0021. A frame is one message, and a reading's pixels are instances

**Status:** accepted 2026-10-10, as built; its pixels superseded by 0043. Its
marimo premise explained by
[0028](#0028-marimos-slow-answers-were-its-own-fixed-in-0251).

### Context

Dragging a variable or a handle in a notebook was slower in marimo than in VS
Code. Measured on the demo's Halbach, the engine cost the same everywhere, 13 ms
a frame; what differed was the transport. Each frame was two messages, a preview
and `get_scene`, of which the second carried 127 KB, 101 KB of it the 7 × 7
probe's field arrows as one merged mesh; and
[0010](#0010-the-notebook-widget-edits-with-the-package-alone) had measured
marimo adding 60 to 85 ms to any message past 20 ms, where stdio adds nothing.
Two such trips a frame is a drag at eight frames a second.

### Decision

- **A preview's answer carries the scene when the view asks.** The view's
  message says `scene`, python puts `get_scene()` into the answer, and the view
  redraws from it: one message a frame, in the panel's drag and the variables
  panel's alike. Not a trait: nothing is told to the notebook per frame, as
  before. A host's own editor, the VS Code panel's, goes on asking.
- **A sensor whose pixels read the field is a `pixels` item**: a position, a
  direction, a size and a colour per pixel, which the renderer draws as
  instances of one shape, the arrow magpylib draws, a cone, or a cube. The sizes
  and colours are computed as `make_Sensor` computes them, with magpylib's own
  helpers; magpylib is kept from drawing the pixels itself by a pixel size of 0
  for the length of the capture, and keeps the sensor's axes. The frame is 38
  KB, and the payload's `ranges` reach the arrows. A run's frames keep
  magpylib's whole drawing, so playback is untouched; the 2D `arrow` symbol
  stays magpylib's lines.

### Rejected

- Binary buffers for the mesh: a third of the bytes, but the arrows would still
  be built as a mesh every frame, and marimo's support for buffers is
  unverified.
- Rounding the mesh's floats: half the bytes, for the same mesh.
- Instancing in a run's frames too: the run machinery fits traces frame to
  frame, and pixels are not traces; nothing plays a run while dragging.

### Measured

The demo's Halbach, 24 magnets and a 7 × 7 probe: 127 KB and two messages a
frame before; 38 KB and one after. `get_scene` 10.4 ms before, 9.6 ms after, the
field being computed twice.

## 0022. What the widget is, and is not

**Status:** accepted 2026-10-10. The boundary the editor's panels move inside
([0019](#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them)),
written down before the next one so that it is not drawn by accident.

### Decision

The widget is **the view of one scene, and its editor.**

- It draws the scene the same in every host that can show an anywidget or a web
  view: a notebook cell, the VS Code panel, a saved page.
- It edits what is in the scene and where: the handles, the variables, the
  selection's properties, undo. Its panels hang on the edit column and show only
  what can act; state stays in sight, commands hide until reached for.
- It tells its host once per settled edit and reads back what the host sets,
  through traits and nothing else. A frame of a drag is one message.
- It asks the engine for everything it shows. It never computes a field,
  resolves an expression or sizes an object itself.

It is **not**:

- an analysis surface: no field maps, sweeps, tables or plots. Those are the
  host's cells and panels, on the engine's calls.
- a code surface: no script editing, no agent in it. The scene function lives in
  the notebook or the file; the script tab is the editor's.
- a file or project manager: it exports a page and a picture; the host opens and
  saves, and holds several scenes.
- a framework for pages, reports or dashboards. marimo-studio, Panel and the
  hosts do that; the widget is what they place.
- a second implementation of anything the engine does.
- a place to add, remove, group or pattern objects: it edits what exists. In a
  notebook that is written in code; in VS Code it is the sidebar's dialogs.

### What follows

The readout, the numbers the handles write, may take units and a variable's
name, since those are about where things are; it stays the fields the handles
write. The Inspector, the selection's properties, is the next panel on the
column. A figure of the field, a table of the scene or a script never is.

### Rejected

- Growing by what is easy to add: each panel is a tax on a reader of the view,
  and a cell is a bounded box.
- No boundary at all, deciding each panel on its merits: that is how the VS Code
  sidebar came to carry eleven thousand lines.

## 0023. The Inspector is the widget's object panel, compact

**Status:** accepted 2026-10-10, as built. **Record of:**
`plans/inspector-in-widget.md`, deleted when merged.

### Context

The second of the editor's panels to move into the widget
([0019](#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them)),
inside the boundary of [0022](#0022-what-the-widget-is-and-is-not): the
selection's properties. The sidebar's Inspector was a thousand lines of vanilla
JavaScript whose only host-bound line posted the message, plus one host-side
behaviour: a value naming a variable the scene lacks was asked about in a VS
Code dialog before the engine saw it.

### Decision

- **One module, two densities.** `static/inspector.mjs` is the Inspector, handed
  an `rpc`. The sidebar mounts it in full -- header, step, parameters, pose, the
  style tree with its filter -- through a thin wrapper. The widget mounts it
  compact: the header, the parameters and the pose of the selection, and the
  style tree folded under one heading, read when it is opened and not before,
  its filter inside. The tree is thirty-odd properties in eight groups for a
  plain magnet, the panel's whole height open and one line closed; the steps
  belong to the tree that shows them, and a cell is a bounded box.
- **It hangs on the column, one panel at a time.** An object toggle beside the
  sliders opens it; opening either panel closes the other; both go with the
  handles. It follows the selection, and reads the scene back once an edit
  settles.
- **The engine makes a name the scene lacks.** `set_param` and `set_transform`
  take `define`, as `apply_edits` does, and make a bare name at the value it
  replaces, in the field's kind of unit, in the same step; the module asks for
  it on every write and says what was made. The sidebar's dialog stays in front
  for now and goes with its own line.
- **The readout stays.** Its numbers move at pointer rate while a handle moves;
  the panel's pose row is the same numbers at rest. If the two read as one thing
  said twice, the readout folds into the panel's row later.

### Rejected

- No style in the widget, the first cut: a notebook has no sidebar to send the
  colour of a magnet to, and the view's objects are its own copies, so a style
  set on the kernel's object afterwards is not in the view.
- A curated few instead of the tree, label and colour and opacity: the next
  three would be asked for, and it is a second list to keep. The whole tree
  folded costs one line and keeps one form.
- The step editor in the widget: a step is picked in the tree, which the
  widget's legend is not.
- A second implementation of the forms for the widget: every field made twice,
  which [0011](#0011-one-view) refused once already.

## 0024. The panels dock beside the view, and below a narrow one

**Status:** accepted 2026-10-10, as built, after a spike that rendered three
layouts at three widths (commit a4d3dfe).

### Context

The variables and object panels floated over the right of the view, docked
beside the edit column
([0019](#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them)). In a
cell 480 pixels wide the object panel covered the scene, and a float has nowhere
to go on a narrow view: the trouble is room, not position. The VS Code sidebar's
answer, panels a host lays out anywhere, is the host's; a notebook has hosts
too, and the widget is not a window manager
([0022](#0022-what-the-widget-is-and-is-not)).

### Decision

- **A column, not a float.** A panel opens in a column beside the view, a third
  of the width, and the view refits to what is left. A handle on the column's
  inner edge drags its width. One line of title and the mark that closes it; the
  column's toggles, pressed, say which panel is open, so the dock has no tabs of
  its own.
- **A sheet below a narrow view.** Under 720 pixels the column becomes a sheet
  below the view, and the widget grows by it, up to 260 pixels, the sheet
  scrolling past that: the view keeps its height, and the edit column beside it
  the room it needs.
- **Only what the moment needs.** With the object panel open the readout is put
  away, its numbers being the panel's pose row, and comes back for the length of
  a drag, when they move faster than a panel reads. Pose and properties are
  headings, not folds; style folds. `V` and `O` open the panels from the
  keyboard, for the hand that pressed `W`.
- **Hosts that place things get a widget per panel**, later, as the roadmap has
  it: the column is the default when nothing else is arranged.

### Rejected

- Dragging the panels about the view: a position to remember, lost on re-render,
  and no room gained where room is short.
- A left or right choice: the legend is top-left, the tools top-right, the
  column right; beside the column is the one place.
- Tabs in the dock's head: the column's toggles already switch, and the same
  control twice is clutter.
- The view giving up its lower part to the sheet, the cell keeping its height:
  rendered, a 460-pixel view left the edit column clipped at both ends, since
  the column and a sheet together want more than the view has; and a notebook's
  outputs grow with what is in them anyway.

## 0025. A panel is a widget of its own where a host places it

**Status:** accepted 2026-10-10, as built.

### Context

The widget docks its panels beside its view
([0024](#0024-the-panels-dock-beside-the-view-and-below-a-narrow-one)), and that
is the whole answer where a cell is the only layout there is. Notebook hosts
have layouts of their own -- an ipywidgets box, marimo's columns and sidebar,
JupyterLab's sidecar -- and a person who wants the sliders in a side column has
them in the host's hands already, if the panel is a thing the host can place.
[0019](#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them) left
room for it: "a widget per panel for hosts that place outputs apart, when a host
asks".

### Decision

- **`view.panel(kind)` is a widget.** `ScenePanel` mounts the same module the
  view docks, under a model of its own, against the view's session through the
  view: a call is answered under the panel's model, and the view draws and tells
  the notebook as it does for its own panels. The view's revision, selection and
  theme are mirrored to it as traits.
- **The view stays the editor.** A panel apart adds no entry point to the
  session: it may call what the view may call, and a previewed value redraws the
  view by handing it the scene, where the view's own panel redraws from the
  answer. The notebook is told at the release, as for a drag.
- **One source, two bundles.** `panel.js` is the editor's modules without the
  renderer, built from the same sources under the same stamp, and checked
  against them as `widget.js` is.

### Rejected

- A second model inside the view's widget, one per panel: anywidget has one
  model per widget, and a panel the host can place is a widget.
- The panel talking to the kernel on its own: two editors of one session, each
  drawing and telling the notebook, where the view already does both.

## 0026. Variants are named value sets inside a scene

**Status:** accepted 2026-10-11, as built (#32). **Record of:**
`plans/several-scenes.md` and the review of #32.

### Context

A second setting of the same design -- a compact ring and a wide one, a nominal
and a worst case -- was a second file: a copy of the whole scene, drifting from
the first with its first edit. Roadmap R9 named variants as not separate scenes:
"a named value set inside the scene, as OpenSCAD's Customizer keeps presets".

### Decision

- **A variant is a named set of values for the variables that hold one**: a
  finite number, or a choice's name; never a formula, which is what a variable
  is rather than a value it was left at. The document keeps them as
  `variants: {name: {variable: value}}`, in the variables' order. An older
  studio carries the key untouched
  ([0013](#0013-the-saved-file-is-the-document)), so the version stays 3.
- **Not a mode.** Using one sets the variables it names, as one step to undo.
  Which one the scene is in is read off the variables, never stored: of those
  whose values hold, the one naming the most. A variant may leave variables out,
  and those keep their values.
- **Checked as the combination it makes.** Values the limits refuse, its own or
  a formula's following them, are refused when it is saved; a change of limits
  that would strand one is refused, naming it; one a later formula strands is
  listed as unusable, shown and not offered.
- **In code, the mark holds them**: `@scene(variants={...})`, each value checked
  against its parameter's annotation where it is written. `ring.variants[name]`
  is a plain mapping, so `ring(**ring.variants["wide"])` is plain magpylib at
  those values. The script tab writes them back in the signature's order, and
  names at its top what the mark cannot hold. A saved scene's variants are laid
  over the mark's by name when the document is first read; one the scene can no
  longer take whole is left out with a warning, and the mark's of that name
  stays.
- **In the panel, a toggle each**, the one in force pressed, one press one step;
  a dropdown past four. In a notebook, `view.save_variant(name)` keeps the
  values from a cell and hands back the scene function's parameters, for the
  mark; making, renaming and removing variants there is code's
  ([0022](#0022-what-the-widget-is-and-is-not)).
- Saving, renaming and removing a variant rebuild nothing: no object follows a
  variant until it is used.

### Rejected

- **Variants as files**, a copy of the scene per setting: the copies drift apart
  with the first edit.
- **A sidecar file of values**, as OpenSCAD keeps its presets beside the
  `.scad`: a second file to move, rename and version with each scene, for what
  is part of what the scene says.
- **An active variant that slider edits are written into**, as CAD
  configurations have it: sliders with a mode, and where an edit lands a matter
  of state.
- **Formulas in a variant**: one that put a number in a formula's place would
  undo a definition each time it was used.
- **The dropdown alone**: two clicks, and plain, where a few toggles take one.

## 0027. The scale is said round the scene, or in its corner

**Status:** accepted 2026-10-12, as built; its default superseded by
[0030](#0030-the-view-cube-is-the-default-scale), and the cube's look and its
snap by [0035](#0035-the-corner-shows-the-axes-and-grows-the-cube-on-hover).
**Record of:** `plans/view-cube.md`, now deleted.

### Context

The view said its scale one way: the graduated box, Plotly's, round the scene
and ticked on three edges. Right for a figure, and in the way while editing: it
frames the scene a little wider than the objects, and its numbers sit over
whatever is near its edge. CAD views say the same two things -- which way the
scene faces, and how big it is -- in a corner instead: a view cube and a scale
bar.

### Decision

- **`axes` takes three values**: `"box"`, the default; `"cube"`; and `"none"`.
  `True` and `False`, which the trait took before there was a choice, are read
  as the box and none, so a cell that says `axes=False` and a page saved before
  this keep working. The widget's button goes round the three.
- **The cube is a control, the bar is part of the picture.** A click on a face,
  an edge or a corner of the cube looks from there -- twenty-six views, through
  `axisView`, snapped as the 1, 3 and 7 keys snap; a press on it never picks
  what is behind it, and the handles stand down until it is let go. The PNG a
  view saves keeps the bar, in the corner the cube left, and not the cube.
- **Both are drawn by the renderer into its own canvas**, after the scene in the
  same frame: a second scene in a corner viewport, and a plane in pixel space.
  No frame of their own: a view at rest still draws nothing.
- **Lengths are said in the unit that reads best** -- `1 mm`, not `0.001 m` --
  whatever unit the payload's axis labels name: the bar's length, and the box's
  numbers and axis names, in one unit for all three axes so their numbers
  compare.
- **The bar is measured at the orbit centre**: a round length, 1, 2 or 5 times a
  power of ten. Exact in a parallel view; in perspective, exact at the depth of
  the point the view turns about, which is what F puts on the selection.
- **The host says what it floats over the corner** (`keepClear`): the rectangles
  of its editing column and its transport, whenever either comes, goes or moves.
  The square stands clear of them, and the renderer measures nothing between
  times.

### Rejected

- **three's `ViewHelper`**: a ball of axes, not a cube, and its views assume y
  up -- in a z-up scene they come out rolled.
- **The cube as HTML over the canvas**: it would stay behind when a pooled
  renderer moved on, and be missing from a resting view's picture.
- **A scale bar only in parallel view**, where it is exact everywhere: the
  default view is perspective, and a bar exact at the orbit centre says more
  than none.
- **Animated turns to the chosen view**: the keys snap, and so does this.
- **The host's insets as CSS properties the renderer reads**: a style read per
  frame and per pointer move, for a value that changes when a column comes or
  goes.

## 0028. marimo's slow answers were its own, fixed in 0.25.1

**Status:** accepted 2026-10-17. Supersedes the line in
[0010](#0010-the-notebook-widget-edits-with-the-package-alone)'s measurements
that marimo adds 60–85 ms to a call slower than about 20 ms, cause unknown,
which [0021](#0021-a-frame-is-one-message-and-a-readings-pixels-are-instances)
started from. Both decisions stand. **Record of:** a drag bench on the marimo
demo's Halbach, in every host, kept out of the repo and since removed; a drag in
a real marimo is measured by `vscode-extension/harness/drag-rate.mjs`
(`npm run drag-rate`).

### Context

0010 found marimo slower than JupyterLab and the VS Code panel by a near-fixed
amount on any call past about 20 ms, and could not say why. 0021 halved the
messages a drag frame sends on account of it. Measured again, with the frame the
view sends today, the amount was marimo's and is gone.

### Decision

- **The cause was marimo's run mode, and marimo has fixed it.** Under
  `marimo run` the kernel is a thread of the server. In 0.24.0 it handed each
  message to the websocket writer from a thread of its own, with
  `asyncio.Queue.put_nowait`, which does not wake the server's event loop: the
  answer waited until the loop woke for something else, about every 100 ms. A
  short call was answered while the loop was still awake from the request that
  brought it, which is why only calls past about 20 ms paid, and a frame came to
  the next 100 ms tick: 0010's 102 and 475 ms. `marimo edit`, whose kernel is a
  process the loop reads itself, never had it. 0.25.1 hands over with
  `call_soon_threadsafe`.
- **Nothing in the widget works round it.** A notebook's transport costs about 3
  ms a frame over the panel's stdio, in JupyterLab and marimo alike: a
  millisecond to python and one and a half back.
- **0021 stands.** One message a frame is a round trip fewer on every host, and
  the 38 KB frame is what every host carries.

### Rejected

- **Keeping marimo's loop awake from the widget**, a timer poking it: reaching
  from the kernel into marimo's server, for a bug its release has fixed.
- **Asking for marimo 0.25.1 in the package**: marimo is not a dependency, and
  the demo's instructions install the latest.

### Measured

One frame of a magnet dragged, `apply_edits` with the scene in the answer,
median of 30, M4 Pro. The radius slider, `set_variable` as a preview, is the
same to a millisecond. The engine is 9.5 ms of the demo's frame and 45 ms of the
heavier one's; not counted are the renderer, the same everywhere, and the VS
Code webview's messages.

| host                  | demo: 24 magnets, 7 × 7 probe | 96 magnets, 25 × 25 probe |
| --------------------- | ----------------------------- | ------------------------- |
| VS Code panel (stdio) | 8.9 ms                        | 44 ms                     |
| JupyterLab            | 12.2 ms                       | 51 ms                     |
| marimo 0.25.1, run    | 12.3 ms                       | 51 ms                     |
| marimo 0.25.1, edit   | 11.7 ms                       | 51 ms                     |
| marimo 0.24.0, run    | 101 ms                        | 103 ms                    |
| marimo 0.24.0, edit   | 11.7 ms                       | 51 ms                     |
| scene sent            | 34 KB                         | 132 KB                    |

## 0029. Overlapping magnets are found, and said, as you edit

**Status:** accepted 2026-10-18, as built on #47. **Record of:** the parts of
`plans/overlaps.md` that are built; the plan keeps what is not.

### Context

Magpylib adds the magnetizations of two magnets wherever they overlap. A magnet
pushed into its neighbour therefore computes a field that looks right and is
not, and nothing says so: the most common silent mistake in a scene. Touching is
not that mistake. A Halbach ring, a stack, a shaft in its bore and a coil on its
core all touch on purpose, and many touch along a face, a line or a point that a
looser test reads as an overlap.

### Decision

- **Two objects overlap when they interpenetrate by more than 1 nm**
  (`collisions.TOL`); touching never counts. Every solid is shrunk by half that
  before it is tested, so faces that touch end up apart.
- **Every shape is convex pieces with exact support functions.** Cuboid,
  Cylinder, Sphere, Tetrahedron and a convex mesh are one piece each, with
  nothing curved turned into triangles. A CylinderSegment is cut into wedges,
  each between an outer convex stand-in and an inner one, halved while the two
  disagree, and cleared at once by its bore. A mesh that is not convex is its
  triangles and a check that nothing sits wholly inside it. A current loop is
  cut like a ring; wires and sheets are checked against magnets, never against
  each other; sensors and dipoles never overlap.
- **Two pieces are decided by MPR**, on 72,000 near-contact cases all right.
- **The check takes magpylib objects and imports nothing from studio**
  (`magpylib_studio/collisions.py`), so it can move into magpylib whole.
- **Every scene says which pairs overlap**, a drag's previews included, how deep
  each goes, and -- where something moves along a path -- the pairs at each
  step. A view nobody edits says it too. `get_overlaps` lists them, `get_gap`
  measures two objects, and `list_objects` names each object's.
- **It is said where the eye is**: an amber outline in the 3D view, a warning at
  the end of each overlapping row of the legend and of the Objects tree, and
  above the legend a count that steps through the pairs.
- **An overlap meant -- a cut-out -- is marked by the person**, pair by pair
  (`set_overlap_intended`), kept in the document as `intended_overlaps`, carried
  through the script tab, one step to undo. Marked, it is counted apart and
  drawn faint, never hidden.

### Rejected

- **Triangulating every shape**: a tessellated cylinder is smaller than the
  cylinder, so a shaft touching its bore reads as a gap or an overlap depending
  on which side the facets fall.
- **GJK's yes/no form**: it called up to 12 % of exactly touching curved pairs
  overlapping. **GJK's distance form** for the yes/no: it missed 21 % of slight
  sphere overlaps within its iterations. It measures gaps instead.
- **Guessing intent from opposite polarizations**: a magnet reversed by mistake
  inside another is exactly the error to report.
- **The check in the browser**, at pointer rate: a second implementation, and
  notebooks, agents and the RPC would not have it. A drag frame costs a few
  milliseconds in Python, with the shapes of what did not move kept.
- **A red outline**, which vanished on magpylib's red north poles; **magenta**,
  which said nothing about what was wrong. **Lines joining an overlapping
  pair**: the two are already in contact, so the line is a few pixels inside
  them.

---

## 0030. The view cube is the default scale

**Status:** accepted 2026-10-18; supersedes the default of
[0027](#0027-the-scale-is-said-round-the-scene-or-in-its-corner), whose other
rules carry over.

### Context

0027 gave the view three ways to say its scale and made the graduated box the
default. Its own context says what the box costs while editing: it frames the
scene a little wider than the objects, and its numbers sit over whatever is near
its edge. Alex chose the cube as the default instead.

### Decision

- **`axes` is `"cube"` unless something says otherwise**: in the widget, in the
  studio's panel, in a figure the `studio` and `widget` backends draw, and in a
  page saved without a choice.
- **The button goes round from it**: cube, box, none, and the cube again. The
  default's next is still the other way to say the scale, and none still comes
  last.
- **`True` is still the box**, and `False` none. A page saved with a choice
  keeps it.

### Rejected

- **Reading `True` as the cube**: `True` is what a view held when the box was
  the only scale there was, so it says the box, and a cell or a saved page from
  then still draws what it drew.

---

## 0031. The legend's eye fades, as a view setting

**Status:** accepted 2026-10-18, as built, after trying it in a saved page.

### Context

To see a sensor inside a Halbach ring, the ring had to be hidden, and then it
was gone. Its opacity is in the Inspector's style tree
([0023](#0023-the-inspector-is-the-widgets-object-panel-compact)), but set there
it is an edit of the scene, made to look inside.

### Decision

- **Press the eye and slide sideways.** Left fades what the row holds, right
  brings it back, 100 pixels from a tenth to whole. A press that does not slide
  is the click, which hides as before. While it slides a thin bar along the
  row's foot shows the level; at rest the eye is filled to it and stays in
  sight, as a hidden row's does. A collection's row fades what it holds.
- **A share of the object's own opacity, kept by id**: the widget's `faded`,
  beside `hidden`, carried over a rebuild and kept by a saved page. The renderer
  draws each step of a slide; the model is told once, at the release.
- **A view setting in every host.** In the studio the panel's model keeps it and
  does not tell the host: not saved, not undone. The scene's opacity stays the
  Inspector's.
- **A faded object is looked through.** It stops writing depth, so what is
  inside it shows whole, and a click in the view goes on to the first object
  behind it that is not faded, taking the faded one only where nothing else is.

### Rejected

- **An opacity gizmo among the handles**: one number, with no direction in space
  to drag along, and the handles edit what is in the scene and where
  ([0022](#0022-what-the-widget-is-and-is-not)).
- **A slide on the row**: the row selects three ways, frames on a double click
  and points on hover, and a select click that wobbled would fade.
- **Both the eye and the row**: two gestures for one thing.
- **A see-through key** that fades all but the selection: sliding the outer
  collection's eye does it, on the thing to look through.
- **An edit in the studio, as hiding is there** ([0011](#0011-one-view)): a look
  inside would be an undo step and a line in the script and the file, and a
  written opacity would replace the object's own, which a fade multiplies.
- **The level as a percentage beside the eye**: it covered the end of the row.
- **Sliding to nothing hides**: hiding stays the click's, so faded and hidden do
  not blur.

## 0032. Field lines are switched in the scene's document

**Status:** accepted 2026-10-18, for the field-lines prototype
([#45](https://github.com/magpylib/magpylib-studio/issues/45)).

### Context

The lines' switch was a widget trait and a flag on the session: gone when the
view went, never in the scene's file, and nowhere in the VS Code panel, whose
view has no kernel to set a trait on. #45 asked where to keep it: a magpylib
style property, or the studio's document.

### Decision

- **The document's**, as `"field_lines": true`, beside `intended_overlaps`: a
  key the engine carries and does not build from, so the script tab keeps it.
  `set_field_lines(on)` switches it as one step to undo, with no rebuild, and
  over RPC.
- **Saved, unlike a fade
  ([0031](#0031-the-legends-eye-fades-as-a-view-setting))**, because it says
  what the scene shows of the field, as hiding does, and a file reopened without
  its lines would look like a different scene.
- **Every host reads it there.** A notebook's `field_lines` trait follows the
  document after each edit, undo and redo; asked for when a view is made, it is
  where editing starts, not an edit. The panel takes it from the scene the
  engine sends and tells the host when its button flips it, as hiding is told.
- **On or off for the whole scene**, for every sensor that reads the field.

### Rejected

- **A magpylib style property per sensor** (`style.pixel.field.lines`): the
  right home in the end, since the lines are that sensor's drawing and every
  backend could read it, but an API change to magpylib after 6.0. When it lands,
  the document's key becomes the sensors' property.
- **A view setting, not saved**, as a fade is: lost on every reopen, and the
  panel's view would have nothing to keep it in.

## 0033. The colour bar cuts a sensor's colours, as a view setting

**Status:** accepted 2026-10-23, as built
([#66](https://github.com/magpylib/magpylib-studio/pull/66)).

### Context

A sensor whose pixels the field colours showed its colours with no scale: they
said more and less, not how much. Its strongest spot, next to a magnet, took
most of the colormap and left the rest of the plane one colour. Two sensors,
each coloured over what it reads, gave the same colour to different fields.

### Decision

- **A bar on the right, beside the editing column**, for the selected sensor or
  else the first the field colours, in the table its pixels and field lines
  already take (`fieldlines.colours`), so the three agree. None for a hidden
  sensor, or one whose pixels and lines are both hidden.
- **Two handles cut a range.** The table stretches over the cut, and the field
  past either end takes that end's colour, on the pixels and the lines alike,
  recoloured in the browser with no trip to python. A typed value may reach past
  what the sensor reads, so two scenes can be coloured on one scale; the bar
  then reaches the cut and marks where the readings end.
- **A view setting, as a fade is
  ([0031](#0031-the-legends-eye-fades-as-a-view-setting))**: `color_range`,
  `{id: [low, high]}` in SI, and `color_shared`, carried over a rebuild and kept
  by a saved page. The studio panel keeps both and does not tell the host: not
  in the document, not undone.
- **One scale for the sensors whose tables are one**, by a switch under the bar:
  the same colormap, scaling and field, which is what a table depends on besides
  its sensor's span. They colour over what they read together, a cut is all of
  theirs, and one bar, "4 sensors · |B|", stands for them. A pattern's copies
  come under their source's id and are that sensor: one scale over all they
  read, always.
- **The bar says what each sensor is coloured over** (`colouring`): a range per
  sensor on screen, cut or shared. The renderer groups nothing, so what it draws
  is what the bar says.
- **It steps aside while a run plays or shows a later step**: those steps are
  magpylib's drawing, in its colours for that step.
- **The PNG carries it**, as it carries the scale bar: a field's colours without
  their scale say nothing.

### Rejected

- **Ticks along the bar**: on a 13-pixel bar they crowded out the values. Its
  ends, the cut's ends and the value under the pointer say what is read.
- **Grey past the cut**, as some tools draw what is out of range: there the
  pixels take the end colour, so the bar shows that colour, hatched.
- **A card round the bar**: it covered the scene. A halo keeps the text legible.
- **Saved in the document, as the field lines' switch is
  ([0032](#0032-field-lines-are-switched-in-the-scenes-document))**: the cut is
  a way of looking at the field, as a fade is a way of looking inside, not a
  change to what the scene shows.
- **Grouping in the renderer as well as in the bar**: it counted a hidden sensor
  the bar left out, and the two disagreed.
- **A bar per sensor, on screen or in the PNG**: three crowd the view and a
  hundred cannot be drawn. A shared scale lets one bar say them all.
- **The name as the button to the next sensor's bar**: it lies over the band, so
  a press there has to drag. Arrows under the bar do it instead.

## 0034. A model3d trace is kept, as data

**Status:** accepted 2026-10-23, with Alex
([#77](https://github.com/magpylib/magpylib-studio/pull/77)).

### Context

A script whose object had a `model3d` trace did not open: `style.set_values()`
hands back the traces as magpylib objects, the import put them in the document,
and the runner died writing it as JSON, saying only that no scene came back. A
scene function dropped every trace, with a warning.

### Decision

- **A trace is held as the values set on it**, what `add_trace` takes, numpy as
  lists: kept by the import and the recorder alike, drawn in the 3D view, and
  written into both scripts. JSON has no tuple, so `args` is made one again
  where magpylib takes it.
- **A trace made at show time is left out and said**: an `updatefunc`, or `args`
  given as a function, is code, and the document holds data. The import names
  the object; the recorder warns, as it did.
- **A runner answer that is not JSON is an error naming the value**, not a
  process that ends without a word.

### Rejected

- **Leaving every trace out with a warning**: smaller files and nothing new to
  round-trip, but a script's custom shapes would not survive opening it, though
  they are plain data. A large mesh makes a large document and a long line in
  the script tab; that is the cost taken.

## 0035. The corner shows the axes, and grows the cube on hover

**Status:** accepted 2026-10-23, with Alex, as built; supersedes the look of
[0027](#0027-the-scale-is-said-round-the-scene-or-in-its-corner)'s cube and its
snap, whose other rules carry over. Its arrows' flat look superseded by
[0036](#0036-the-corners-axes-say-which-way-they-point).

### Context

0027's cube sat in the corner at full size whatever the pointer did: flat faces
shaded a step apart, names in the axis colours, a green slab under the pointer,
and a click that jumped the view. Ten other looks were tried side by side, live,
in a page: one rounded cube with four rules for x, y and z arrows (never,
always, only on hover, only at rest), a cube that stays small until the pointer
reaches it, glass, a chamfered cube, faces tinted by axis, a line drawing, and
axis balls. Alex chose the small one, with the axes alone at rest.

The first view was asked about at the same time: magpylib's backends were
thought to show +y running down to the left. Rendered, none does. All four look
from the same side -- matplotlib by its default (30 degrees up, -60 round),
Plotly from `eye=(1, -1.5, 1.4)` (38, -56), pyvista from its isometric view
turned by `azimuth=-90` (35, -45), the widget from (29, -51) -- so +x runs down
to the right and +y up to the right in each. Matplotlib's is the reference: the
others start near it.

### Decision

- **At rest the corner shows the axes alone**: x, y and z arrows in the handles'
  colours, named at their tips, at 70 % of their size grown. They say which way
  the scene faces at a glance, which is what the corner is for while nothing
  points at it.
- **With the pointer on the corner's square, it grows**, and a cube comes up
  round the arrows, which move out to run along its edges from its -x, -y, -z
  corner. What the cube hides of them shows faintly. The cube is rounded, lit
  from the upper left, its faces named in the theme's ink. The part a click
  would look from is lit in the focus colour, by the same rule the click is
  decided by, and asked again as the cube grows or turns under a pointer that
  has stopped.
- **A click turns the view over 0.4 s**, as the 1, 3 and 7 keys do. A drag, the
  wheel, framing or a camera handed in takes over from a turn on its way. With
  less motion asked for, it jumps, and the corner grows at once.
- **The square is 84 pixels at rest**, as the cube's was, room for the axes
  turned any way, and that is what stands clear of what a host floats over the
  view. Grown it is 112, up and left out of the corner, room for the arrows past
  the cube; it may reach in under a column that stops short of the corner.
- **The bar stands low in the middle of the foot**, beside the axes at rest --
  left of them only in a view too narrow for both. A picture leaves the corner
  out and keeps the bar where it is on screen.
- **A view first looks from where matplotlib's does**: 30 degrees up, -60 round.

### Rejected

- **Arrows only on hover, on a cube shown always**: gone when a glance wants
  them. **Only at rest**: taken away under a pointer that is aiming.
- **A cube always shown, with the arrows always on it**: Alex wanted the corner
  out of the way.
- **Glass, a chamfered cube, faces tinted by axis, a line drawing**: tried, and
  not chosen.
- **Six axis balls in place of a cube**: six views instead of twenty-six.
- **The arrows from the cube's middle**: through the faces' names.
- **The square at 112 pixels at rest too**: in a short view the edit column and
  the colour bar beside it reach down within that of the foot, and pushed the
  axes left of both.
- **The bar beside the corner**, as 0027 had it: Alex wanted the axes in the
  corner and the bar in the middle, low beside them.
- **Plotly's first view, or pyvista's**: each is magpylib's to set, and both
  start near matplotlib's, which the widget now takes exactly.

## 0036. The corner's axes say which way they point

**Status:** accepted 2026-10-24, with Alex, as built; supersedes the flat look
of [0035](#0035-the-corner-shows-the-axes-and-grows-the-cube-on-hover)'s arrows,
whose other rules carry over.

### Context

At rest the corner showed three arrows drawn flat, one colour each, in a
parallel view. Nothing in that picture said which end of an arrow was nearer: an
arrow coming toward the eye and one going away at the same angle were drawn the
same, and the cross read as well from below as from above. Alex found it had no
sense of depth. The arrows are thin at rest -- a shaft under two CSS pixels, a
head about four -- so a cue has to show at that size. Six looks were rendered
side by side, at four views and in both themes: as it was, faded with depth,
faded and shaded, in perspective, in perspective and faded, and that with the
names grown with depth.

### Decision

- **The corner is seen in perspective**, through 30 degrees, whatever the view
  is seen in. An arrow coming toward the eye ends in a larger head and name than
  one going away. The square sees as far round the cube's middle as it did, at
  the middle's depth; 30 degrees is narrow enough that what comes nearest still
  stands inside it. The cube, grown, is seen the same way.
- **An arrow fades as it goes behind**, along its length: whole where the axes
  start, down to 40 % where it would be an arrow's length behind. Its name fades
  with its tip. In the screen's plane, or coming nearer, it is drawn whole.

### Rejected

- **Shading the arrows**, lit as the cube is: at rest a shaft is under two
  pixels across, and no light shows on it.
- **Growing the names with depth**, past what perspective does: the near name
  came out too large for the corner.
- **A stronger fade**, eased down to 35 %: in the first view y points away, and
  its name was hard to read on a dark page.
- **The corner in the view's own projection**, parallel in a parallel view: the
  depth the arrows say would go, in the view where nothing else says it.
- **Fading toward the page's colour, as fog**: over a magnet behind the corner,
  a faded arrow would show the page's colour instead of the magnet.

## 0037. FEM is material-response's extra, and studio calls it

**Status:** accepted 2026-10-24, on Alex's go-ahead; amends `plans/fem.md` §4,
§5 and §9 and the order of [roadmap](roadmap.md) R7.

### Context

`plans/fem.md` §4 split FEM at its seam: a `magpylib-fem` package for what works
on magpylib objects (the physics layer, solver drivers, the comparison), studio
for what needs the document (variables, `sweep()`, the residual view). Roadmap
R7 then put tier 0 on a Maxwell seat before any open solver, because the open
solver was far off and tier 0's oracle is magpylib itself.

On 2026-10-23 magpylib-material-response took FEM on as an optional `[fem]`
extra on NGSolve, scoped to verification: `fem_study` and `compare` beside
`mesh_study`, the same magpylib objects in, each value with its error
([material-response#82](https://github.com/magpylib/magpylib-material-response/issues/82)).
Its first milestone is magnets and soft parts in a uniform field; coils and
saturation follow. NGSolve at order 4 met tier 0 on the first mesh tried, 0.31 %
on a 10 mm cube, and its moments agree with material-response's within their
errors (#56 here; the refinement and domain sweeps G3 also asks for are still
owed).

### Decision

- **The objects' half of §4 is material-response's `[fem]` extra**, not a
  package of its own. Studio builds no solver: its validation calls `fem_study`
  on the objects a scene builds, and adds what needs the document -- a
  comparison across a variable through `sweep()`, the solve as a job off the
  engine's loop (V3), refusals before results (V4). M1 to M4 of §9 are
  material-response's work, under #82.
- **The solver is NGSolve**, the answer to §5's spike, with G3's sweeps owed in
  material-response.
- **The open route comes first, the pyAEDT emitter (M6) after.** CI can run it,
  and it is being built anyway. The emitter stays, for people who check a design
  in Ansys (R8), and its tier 0 is checked against magpylib and the open solver
  both, as G6 planned.
- **μr is material-response's documented attribute**, `obj.susceptibility`, a
  scalar or one value per axis: the shared convention §11.1 asked for. Studio's
  part is to carry it in the document, which it does not yet.

What would reverse it: studio needing FEM for what verification is not -- a
field the method of moments cannot give, eddy currents, hysteresis -- which is
the case material-response#82 names for a `magpylib-fem` of its own.

### Rejected

- **A solver in studio** (§4's option B): a second NGSolve integration beside
  material-response's, two to keep in step, and solver wheels in a package whose
  point is a light engine.
- **`magpylib-fem` now** (§4's option A): material-response#82 keeps it for FEM
  that does what the method of moments cannot, and nothing here asks for that.
- **Maxwell first**, as R7 had it: its reason was an open solver far off. A
  Maxwell check is a manual run on a licensed seat, and the open route no longer
  waits on anything studio does.

---

## 0038. The selection is outlined

**Status:** accepted 2026-10-25, as built; superseded in part by 0042; Alex
chose it in steps -- a glow from a page of five looks, the overlap's hatching
with it, then neon green and the rest faded, the glow alone being barely
visible; then an outline in place of the glow, and no fade, since dragging a
sensor's field lines faded everything else; then the outline bolder, with a
short halo, to be seen.

### Context

The view marked a selection by drawing every edge of its shapes in neon green,
and the edges they hid faintly through them; an overlap the same way in amber.
Alex found it old-fashioned, and nothing happened when the pointer was on an
object. The edges had been chosen over a glow for three reasons, written at
`highlight`: colour is the data -- a magnetization's direction, a field's size
-- and must not be painted over; a glow is a second render of every frame; and
its halo bleeds onto the neighbours in a ring of magnets, where telling them
apart matters.

### Decision

- **A neon green line round the outline of each selected shape**, three CSS
  pixels wide, and a halo fading out from it over some ten more: its silhouette,
  not every edge, so a meshed body is one shape and not a mesh; never a colour
  on its faces. The shapes are drawn flat into a mask -- every opaque shape in
  black first, then each mark faintly through it and in full where it shows --
  the line drawn where the mask steps down, faint round what something in front
  hides, as the old edges were drawn through it; the halo from the mask blurred
  at half size, held to half over another shape. A shape too small on screen to
  cover a pixel of the mask is marked by a dot as well. The handles are drawn
  over the marks.
- **Drawn only where something is marked**: the passes run while a shape is
  marked, kept to the box round the marks on screen, and their targets are let
  go when nothing is.
- **What the pointer is on gets a faint line and halo**, as a legend row under
  it did: looked for once a frame while the pointer moves, never through a
  handle, a grip or the view cube.
- **An overlap is hatched where it is**: the region the two share, in amber,
  drawn through what stands in front of it, with an amber line round each. The
  view works it out from the shapes it draws, for convex solids -- each clipped
  by the other's faces -- so a ring segment is marked round only.
- **Motion once, then still**: an overlap blinks twice as it appears; a mark
  comes at once -- a hover's fade-in, shared by every faint mark, flickered them
  all as the pointer moved. Nothing pulses: a pulse draws every frame for as
  long as anything is selected. Reduced motion stills the blink.
- **The selection stays neon green**, `#39ff14`, on dark scenes and light. Amber
  stays the overlap's.

Measured on an M4 Pro at 2×, orbiting with a magnet selected, each frame read
back to its last pixel: a ring of eight magnets 3.3 ms against 2.8 with the
edges, and 3.8 against 2.9 with the CPU four times slower -- the mask's passes
cost a millisecond however little is marked; a body sealed from 5,888 cubes 8.6
against 9.7, and 17.0 against 18.4 at four times slower. Looking for what is
under the pointer over that body takes 1.3 ms at four times slower. A still view
draws no frame.

### Rejected

- **The edges, thinner and softer**: still a wireframe, only quieter.
- **A glow round the selection with a thin line**, in a mint or in neon: barely
  visible. **A line of two pixels alone**: not enough.
- **Everything else faded while something is selected**: it stood the selection
  out, but dragging a sensor's field lines faded everything else.
- **The whole selection tinted**: a red face turned orange; the colours lied.
- **A glow in from the edge, over the faces**: it blurred them.
- **Brackets round the object**: loose round a turned shape, crowded in a ring.
- **A pulse**: a frame drawn every frame, and the eye drawn to it all the time.
- **An overlapping pair outlined only**: it says that two overlap, not where.

## 0039. Examples open from a gallery

**Status:** accepted 2026-10-27, as built. Alex asked for the gallery, a tab of
pictures in place of the quick pick, with the notebook's Halbach rings in place
of the Halbach stack and its Helmholtz pair added, and then the solenoid taken
out, the pair showing it twice over; that the two stay loadable by name and that
the studio draws the pictures itself are as built, for him to review.

### Context

**Load Example Scene…** asked in a quick pick: a name and a line for each
example. An example is there to show what the studio can do, and a line of text
shows it less well than a picture. The first example was the Halbach stack,
while the README's picture and the marimo notebook show the notebook's own
design: two concentric rings, its field lines across the bore, a variant or two.

### Decision

- **A tab of cards**, one per example in `EXAMPLES`' order: its picture, its
  name, what it shows. A click opens it as a name passed to the command does --
  in a preview tab of its own -- and the gallery stays behind it for the next.
  The command passed a name still loads it without asking: keybindings, tasks
  and the tests use that.
- **The pictures are drawn by the studio** (`npm run gallery`): each example as
  it loads, saved as a page, taken in headless Chrome in the light theme and the
  dark, its flow held at one time, so the same scene makes the same file. They
  are plain files in `media/gallery/`, about 25 KB each, for the docs to use
  too, and 4:3, as every example picture in magpylib's docs is: a tall scene is
  a quarter bigger than at 16:10, and a wide one no smaller.
- **The notebook's two designs are the first two examples**, written in
  `designs.py` as the scene functions they are, a test holding them to the
  notebook's. The rings load with their field lines on, as the notebook shows
  them.
- **The Halbach stack and the solenoid stay loadable by name, unlisted.** The
  tests, the window checks and the evals are written against their ids and
  variables.

### Rejected

- **The quick pick, with the pictures as icons**: a quick pick's icon is a
  glyph, not a picture.
- **Pictures drawn by hand or taken from a screen**: they go stale as the view
  changes, and nobody would notice. Drawn by a script, a change to the view is
  one run away.
- **The stack moved out and the tests moved to the rings**: some sixty tests,
  the window checks and the evals rewritten, for nothing anyone sees.

## 0040. Sensors and dipoles keep their size on screen

**Status:** accepted 2026-10-27, as built; supersedes 0020. Alex asked for
sensors and dipoles to keep their size on screen as the handles do, unless their
style says absolute, and for #95 to be fixed with it; the share of the view, and
path frames sized each about its own step, are as built, for him to review.

### Context

Magpylib gives a scaled sensor's axes and a dipole's arrow --
`sizemode="scaled"`, its default -- `style.size` times a tenth of the scene, its
`autosizefactor`: right for a figure nobody zooms. The studio must not let one
object's move rescale another (0020), so it pinned magpylib's defaults to
absolute while it drew, a bare glyph at 5 mm. A style's `size` without a
`sizemode` inherited the pin and was read as metres: a 0.3 drew 300 mm where
`magpy.show()` draws 0.34 mm (#95), and the examples' `size=0.005`, 5 mm in the
studio, was next to nothing in `magpy.show()`. Zoomed in, a glyph covered what
it measured; zoomed out, it was gone.

### Decision

- **A scaled sensor or dipole keeps 7 % of the view**: `style.size` times
  `GLYPH_SHARE`, 0.07, of the view's height where it stands, whatever the zoom,
  as the handles keep theirs. Fitted, that is the size a bare sensor's 5 mm had
  across the shipped examples (Alex: a tenth was too big), and a little under
  `magpy.show()`'s tenth of the scene. `sizemode="absolute"` is metres, as
  stated.
- **Only what magpylib sizes by the scene**: the axes, the arrow, and pixels all
  on the sensor's origin, which magpylib sizes by the axes. Positions, pixels'
  positions and the size their spacing gives them stay metres; the axes never
  shrink under the pixels' least spread, as magpylib draws them. A copy
  `style.path.frames` draws keeps its share about its own step.
- **Sizes are read as magpylib reads them.** Nothing is pinned in magpylib's
  defaults but the unit: a size alone is scaled. The examples write no size.
- **The engine still draws them the same whatever else the scene holds**: at
  `GLYPH_SIZE`, 5 mm per unit, their styles made absolute for the capture and
  put back, each marked `glyph` -- its anchor, its share, the size it was drawn
  at, its floor. The view scales each about its anchor before every frame, after
  the pose a drag or a run gives it, and frames it at the size it was drawn at.

### Rejected

- **Magpylib's tenth of the scene, drawn as it comes**: one object's move
  rescales every other, and changes the scene's reach with it.
- **Matching `magpy.show()` exactly at the fitted view**: magpylib's tenth is of
  a padded cube round the scene, which no share of a view is for every scene.
- **A tenth of the view, magpylib's `autosizefactor` taken of it**: drawn so,
  every probe in the examples was a third bigger than the studio drew it before;
  too big.
- **Scaling in a shader**: nothing per frame, but picking, outlines and the fit
  would each need to know of it.

## 0041. A solved face-charge sheet is data in a document

**Status:** accepted 2026-10-29, as built (#100). Alex chose a sheet that moves
as a whole, the solve's mean polarization as a public argument of `ChargeSheet`,
and its colour level as the sheet's style (2026-10-30), both added in
magpylib-material-response before its first release with it.

### Context

`apply_face_charge` (magpylib-material-response) solves soft parts into
`ChargeSheet`s, `CustomSource`s whose field is their triangles and the charge at
each face's corners. `magpy.show(backend="widget")` drew them, but a document
named only magpylib's classes, so a view, field lines, saving and the script tab
left them out with "unknown object type None". A `CustomSource` keeps only its
shape, its field being a function (#34). A sheet's field is data.

### Decision

- **The type table names one class from beside magpylib**,
  `face_charge.ChargeSheet`, imported from material-response the first time a
  document names it; without that package, the step fails saying what it needs.
  A document still reaches nothing but the table.
- **A sheet is its constructor's arguments**: vertices, faces, charge densities,
  panels, and the `mean_polarization` its solve set. Read off the object, as
  `to_json` reads them, and written so by both scripts.
- **Its colour level is its style**, `charge.level`: the charge its colours are
  full at, which one solve gives all its sheets so that they compare. A document
  keeps it with the rest of the sheet's style, and the style panel edits it,
  with nothing of the studio's own.
- **A sheet is moved and turned as a whole**, as a sealed body is, and nothing
  re-solves: its arrays are not offered for editing. Saying a solve is out of
  date, and solving again, are #89 and #96.
- **Field lines stop at a solved body** as at a magnet: a sheet gives H inside
  it, where B lacks the magnetization. The inside is that of all sheets'
  triangles together, since parts solved as one leave out the faces they share.
- **An object of any other class a document cannot name is left out**, said by
  its label, class and package.

### Rejected

- **Material-response's private attributes** (`_saturation`, `_mean`): the
  script tab would have written them as lines setting private attributes, which
  the recorder does not see.
- **The level as a constructor argument** (`color_level`), as first built: it is
  for drawing only, and as an argument it needed its own line in the type table
  and in `to_json`.
- **A stand-in of `misc.Triangle`s with the sheet's trace as a model3d**: the
  field 0.2-5 % off near the parts, and two objects to keep in step.
- **A read-only sheet**: a lock per object the studio does not have, for a
  result a sealed body is not locked for either.

## 0042. A ring segment is hatched as its wedges

**Status:** accepted 2026-10-30, as built (#103). Supersedes the part of
[0038](#0038-the-selection-is-outlined) that marks a ring segment round only.
Alex, seeing a cylinder and a segment outlined where a sphere and a cuboid were
hatched, asked for it.

### Context

Hatching clips convex solids against each other. A `CylinderSegment` with a
bore, or wider than 180 degrees, is not convex, so every overlap with one said
that two overlap but not where -- the look 0038 rejected for overlaps in
general.

### Decision

- **A segment is taken as the wedges it is drawn in**, one between each pair of
  neighbouring columns of its mesh, as a body of convex cells. The view reads
  them off the four rows of corners it is given, and a mesh that does not hold
  to them stays outlined.
- **A body with too much to compare is marked round only**, whole: more than 512
  wedges on a side -- about 100 ring cells -- or, with wedges in the pair, more
  than 25,000 pieces of one against the other. 2,400 ring cells against a
  cylinder took 426 ms a step to drag, a ring through 5,832 cuboid cells 277 ms.

### Rejected

- **A flag from python naming the segments**: a field on every mesh of every
  scene, for what the mesh already shows, and an edit to each payload that draws
  one.
- **Boolean operations on the meshes**: any closed shape would be hatched, a
  non-convex `TriangularMesh` too, for a library in the bundle and a region many
  times slower to work out on every step of a drag.
- **Hatching the part of a body under the cap**: a smaller overlap on screen
  than the real one, which is worse than saying where it is not known.

## 0043. Sensor pixels come from magpylib as data

**Status:** accepted 2026-10-30, as built; supersedes 0021's pixels. Alex chose
pixels handed over as data in magpylib
([magpylib#1065](https://github.com/magpylib/magpylib/pull/1065),
`draws_pixels`), and the pin to magpylib 6.1 over keeping both paths.

### Context

0021 drew a reading sensor's pixels as instances by working round magpylib: each
sensor's `style.pixel.size` set to 0 for a capture, and its pixels rebuilt with
magpylib's helpers. A run kept magpylib's mesh of every arrow at every step, so
a 200-step run past a 7 × 7 probe was served a frame at a time; a sensor whose
pixels read nothing was a mesh of cubes, 7.7 MB for 100 × 100; a style given to
`show` fell back to the mesh; and a left-handed sensor's arrows pointed 13° to
51° off the field. Magpylib 6.1 hands a backend that declares `draws_pixels`
each sensor's pixels as a `pixels` trace: each pixel's centre, the field it
reads in world axes, its size and colour, and the shape.

### Decision

- **Every pixel is magpylib's trace.** A cube, a cone or an arrow3d is drawn as
  instances of that shape, in a still scene and in each step of a run, which
  carries the trace as it carries any; a 2D marker or arrow as the scatter
  magpylib's own backends draw. Beside cones, a pixel that reads nothing is a
  cube in the same item.
- **Studio adds what a view needs beyond the drawing**: the part, the glyph of
  pixels on the sensor's origin, the sensor's turn at each step, for its cubes
  -- the trace has none -- and the colour bar's |field| and table, the table
  spanning what magpylib read in the capture. Not the table where a style was
  given to `show`, or may have been -- a script's `magpy.show` -- which a table
  read off the sensor's own style would not know of: no colour bar there, as
  before.
- **The field is read once.** Where studio has read it already -- for field
  lines, or a drag's frame, which captures a reading sensor beside only what
  moves -- magpylib is handed it, the whole scene's, through a wrap of its
  private reading. Where that cannot be wrapped, a drag's trace is rebuilt from
  the field by magpylib's own `make_PixelsData`.
- **The engine needs magpylib 6.1.**

### Rejected

- **Handing magpylib every source with its shape off**, for it to read the whole
  scene itself: it still styles and walks each object, 227 ms a capture on 5,832
  cells against 109 ms for the field alone.
- **A magpylib API for a precomputed field**: only studio would use it.
- **Both paths behind a version check**: the size-0 swap and the rebuilt pixels
  kept until a later pin.
- **Instanced 2D markers and arrows**: a renderer feature nothing asks for yet;
  drawn as magpylib draws them, they look as they did.

### Measured

M4, magpylib's main, studio's main against this:

| case                                             | before                        | after                      |
| ------------------------------------------------ | ----------------------------- | -------------------------- |
| a 200-step run past a field-coloured 7 × 7 probe | 437 ms, served frame by frame | 54 ms, 599 KB, plays alone |
| a plain 100 × 100 pixel grid                     | 120 ms, 7.7 MB                | 2 ms, 408 KB               |
| the probe example's `get_scene` (51-step path)   | 4.4 ms, 41 KB                 | 4.4 ms, 41 KB              |
| a slider's drag frame, 40 × 40 probe             | 4.3 ms                        | 3.8 ms                     |
| the same, field lines shown                      | 8.4 ms                        | 8.2 ms                     |

## 0044. The applied field is an arrow in the corner

**Status:** accepted 2026-10-31, as built. Alex chose an axis in the corner from
25 ideas, then this variation of it from 12: long, past the square, in magenta,
with the tag above.

### Context

`H_ext` (magpylib-material-response) is a uniform applied field, mu0 H in tesla,
set as an attribute on an object or a parent collection. It has no place in the
scene, so nothing drew it, and a document dropped it: a script opened in the
studio and written out again had lost it. A vector field would say "everywhere"
and bury the model.

### Decision

- **An arrow through the corner's middle**, 3 long where x, y and z are 1.36:
  about 90 px in the 84 px square at rest, so it is the longest thing in the
  corner and its ends reach a few pixels past the square. It is drawn on a
  square 2.5 times as wide about the same middle, from the same eye, so the
  corner's picture is unchanged and depths still compare with the cube's.
- **Through the middle, not from where the axes start**: from there it covers an
  axis the field runs along, and a field along z is an ordinary one.
- **Magenta**, which no pole, axis, overlap or selection uses. Violet stood too
  near the z arrow's blue.
- **A tag above the corner says it**, "H_ext 100 mT", not a name at the arrow's
  tip: that moved as the view turned and ran into the axes' names.
- **Seen end on, a ring with a dot or a cross**: an arrow with nothing left of
  its length says neither which way nor that it is there.
- **One value**: an object's own or its nearest parent's, as material-response
  reads it. What sets none is not counted, so a soft part with none beside one
  with a field still shows the arrow. Several values draw no arrow and the tag
  says "differs".
- **A document keeps it** on the object's create step, as it keeps `sealed`, and
  both scripts write `obj.H_ext = (x, y, z)`. Read once a scene script has run,
  in one step, because no call reports an attribute being set. It is not edited
  in the studio yet.
- **A picture keeps the arrow and the tag**, as it keeps the scale bar, and
  leaves the axes out.
- **Only with the corner**: in the box or no-axes modes nothing shows it.

### Rejected

- **Moving dashes along it**: the corner shares a canvas with the scene, so the
  whole scene would redraw every frame, for a field that flows nowhere.
- **Three parallel arrows, a tinted disc, dimmed axes, a bigger square**:
  compared on a page at true size; Alex chose length.

## 0045. A notebook answers an edit in its step

**Status:** accepted 2026-11-01, as built (#106). The notebook half of
[#96](https://github.com/magpylib/magpylib-studio/issues/96): its first and
third items. A solver the studio's own panel calls, and saying that a solve is
out of date (#89), stay open.

### Context

magpylib-material-response 0.8 gave `apply_face_charge` `reuse`: while the
solved parts stay as they were, a call is a new load and a back-substitution, 15
ms on the U-core at level 2 against 150 ms for a whole solve. That is fast
enough for every step of a drag. A view had no way to use it: it tells the
notebook of an edit only at the release, `revision` then being the only hook,
and `set` from that hook is a step of its own. An undo took back the solve and
left the magnet, which the hook then solved again, and the redo was gone.

### Decision

- **`view.follow_edits(answer)`**: `answer(objects)` is called after each edit
  made in the view, every step of a drag and of a slider included, in the
  kernel's answer to that step, and returns `{id: {parameter: value}}`. The view
  has nothing new to learn.
- **The answer is part of the edit**: one step to undo, the first step of a
  panel edit being grouped for it. An undo calls nothing, since the document it
  comes back to holds the solve that went with it.
- **What it sets is one change**: `session.set_params` writes every parameter of
  every object and then builds once, since a sheet's new mesh and its new charge
  refuse each other one at a time.
- **A new charge on the same mesh is not built**: the arrays go in the document
  and on the live sheet, and the sheet's enclosed points are kept for the
  gesture. At level 3 a step took 290 ms, and 180 without the builds. The sheet
  keeps the colour level it was drawn at, so that a drag shows the charge
  change.
- **A failed answer is said in the view, and the edit stays**: a solve that
  fails does not take the magnet back from under the pointer.
- **Edits from code are the code's**: `set` and `set_variable` do not call it,
  since the code that made them can solve in the same breath.

Measured on an M4 Pro, on the demo: 9.5 scenes a second in `marimo run` at level
2, 180 KB a scene; 100 ms a step in the python, of which about 40 ms is the
solve and most of the rest the field of the sheets on the field lines' grid.

### Rejected

- **A hook on `revision`, with a `set` that takes several objects**: no drag,
  and the undo above.
- **`set_parts`, swapping a sealed body's parts**, as #96 first proposed: a
  sheet solved again is the same object with other arrays; nothing needs
  swapping, and a sealed body's parts have no id to answer with. A meshed body
  solved by `apply_demag` would want it; it is thousands of objects, and does
  not keep up with a drag.
- **A solve inside the studio**: which model a sheet was solved from is the
  notebook's, and the engine stays free of material-response at import.

## 0046. A uniform field is a source

**Status:** accepted 2026-11-02, as built (#109). Alex chose the sum at rest
with the parts on select, a row that is edited, and no handles. Supersedes the
part of [0044](#0044-the-applied-field-is-an-arrow-in-the-corner) that has one
value, and the tag's "H_ext", for a `UniformField`; the arrow itself stands.

### Context

magpylib-material-response replaced the attribute `H_ext` with a source,
`UniformField` (material-response#163), and a model can hold several. `getB`
includes it, where it left `H_ext` out, so field lines are right by themselves.
`H_ext` keeps working there for one release, and a model with both raises in the
solvers. A `UniformField` was left out of a document, with a warning.

### Decision

- **It is an object of the type table**, as a `ChargeSheet` is, by the name
  `to_json` gives it, its one argument `B`. It is created, saved, written in
  both scripts and removed like any source, and takes a variable. `H=` is
  written as `B`; `H=` in a variable is refused and says so, since a document
  has one form.
- **The corner draws the sum at rest**, one arrow as before, and the tag says "B
  128 mT (2 fields)". Selecting fields draws the sum of those, thicker and in
  the selection's colour. Hidden ones are not added, while field lines keep
  them, as for any hidden source. Fields that cancel draw no arrow, and the tag
  says 0.
- **Told at every step of a gesture**, as `fields`, global, in tesla: a slider
  or a parent's turn changes them, and they are a few numbers. Found once a
  build, so a scene with none, or thousands of cells, pays nothing per step.
- **A row in the legend**, where the model holds it, in the arrow's colour. The
  object panel offers `B`, its turn and its label: its position changes nothing,
  and nothing else of its style is drawn.
- **No handles, and no place in the scene**: magpylib's marker for what has no
  shape is kept from being drawn, or it would frame the scene round the origin.
- **`H_ext` stays apart**: its own arrow and pill, from the old path, never
  added to the sum, because `getB` leaves it out and includes a `UniformField`.

### Rejected

- **One arrow per field at rest, sum on select**, and one per field with no sum:
  Alex chose the sum, for what it says of the field in space, in the corner's
  room.
- **An aim handle through the middle of the scene**: a kind of gizmo with no
  body under it, for what the panel can type.
- **Setting `model3d.showdefault` during the capture**: a style cannot unset a
  value, so the user's object came back with it marked as set, and "Reset style"
  showed on a field nobody had styled.

## 0047. A script writes H_ext as a uniform field

**Status:** accepted 2026-11-02, as built (#112). Supersedes the part of
[0044](#0044-the-applied-field-is-an-arrow-in-the-corner) that has both scripts
write `obj.H_ext`. Superseded by
[0060](#0060-an-old-h_ext-opens-as-a-uniform-field).

### Context

magpylib-material-response 0.9 warns on `H_ext`, and drops it in its next
release. Setting an attribute nobody reads raises nothing, so a script that
studio wrote would then solve with no applied field and say nothing about it.

### Decision

- **Both scripts write one `UniformField`** for the document's `H_ext`, under
  the objects, when one value says it. The document keeps the attribute until a
  script is run or saved back, which is when it becomes the field.
- **Said in a comment over it**, since two things change with it: `getB`
  includes the field, and it acts on every part, where `H_ext` on one part acted
  on that part. A document does not hold what is soft, so a script cannot tell
  whether another part would feel it.
- **What one field cannot say stays `H_ext`, with a comment:** values that
  differ, or a `UniformField` beside it, where it would count twice and the
  solvers refuse the attribute. Such a script needs a hand before that release,
  and says so.

### Rejected

- **Turning a document's `H_ext` into a field on load**: it would change the
  field lines of a saved scene on opening it, for a release in which the
  attribute still works as it did.
- **Adding different values up, or one field per value**: each would change what
  acts on which part, with no word.

## 0048. The engine solves a sheet again

**Status:** accepted 2026-11-02, as built (#115), on Alex's word. Supersedes the
part of [0041](#0041-a-solved-face-charge-sheet-is-data-in-a-document) that
nothing re-solves, and the part of
[0045](#0045-a-notebook-answers-an-edit-in-its-step) that rejected a solve
inside the studio. Closes #96.

### Context

A view showed a moved magnet beside the charge of the old solve, and its field
lines were quietly wrong. `follow_edits` answered it from a notebook, with a
page of code that knew the model. The VS Code panel has no notebook.
magpylib-material-response 0.9.1 has each `ChargeSheet` keep the part it was
solved from, so what a solve needs is in the scene.

### Decision

- **A document holds a sheet's `part`**, as material-response's `to_json` writes
  it, and the scene's `solve_level`, which a result says and a sheet does not.
- **The engine solves when a host's edit changes what drives the solve**: every
  source's pose and what it is made of, and a sheet's pose. A probe dragged or a
  colour set asks nothing. `rpc.handle` is the one place, so the panel, the
  notebook and any other host are alike; what a script builds step by step is
  not a host's edit. Edits from code, `set` and `set_variable`, solve too.
- **All sheets that keep a part are one solve**, and every other source in the
  scene drives it, whether or not it was there at the first solve: what the view
  shows acts.
- **In the edit's step**, so one undo takes back the magnet and its solve; an
  undo solves nothing.
- **A slow solve waits for the release.** Two steps in a gesture over 0.25 s
  stop it asking, and over about 5,000 unknowns, where a factorization kept
  takes 200 MB, it waits from the start.
- **On by default, for a sheet that has a part.** `follow_edits` replaces it,
  and a sheet without a part stays as it is (#89).
- **A solve that fails is said** (`not_followed`) and the edit stays.

### Rejected

- **A function registered with the session**, as #96 proposed: a document cannot
  hold one, and the panel has no kernel to run it.
- **Recording the call that solved, and deriving the sheets**: it would want the
  model in the document in place of its results, and a script's solve taken
  apart. Larger, and not needed for this.
- **A switch in the panel**: nothing yet has asked to turn it off.

### Limits

- `to_script` keeps the parts and not the level, so a plain script's sheets
  solve again at `solve_face_charge`'s default. A scene function keeps it, as
  `@scene(solve_level=)`.
- `apply_demag`'s cells keep no part, and do not keep up with a drag.
- A long solve holds the engine, with nothing to say it is working.

## 0049. A scene function refuses what a solve makes

**Status:** accepted 2026-11-03, on Alex's word (#114).

### Context

Inside a `@scene` function, magpylib-material-response's calls work on magpylib
objects of their own. Recorded, a solve's working copies added their field to
the scene, 0.69 T for 0.43 T; unrecorded, `mesh_all`, `solve_cells` and
`sheet.part` were refused as made outside the function, which they were not.

### Decision

- **A magpylib call that comes from inside such a call is refused**, naming the
  function the scene called, and saying to call it outside and make what it
  returned inside, from its numbers. Found by the stack, between the hook and
  the scene function, so it holds for any function of the package.
- **`from_json` and the package's constructors stay**: what they make is the
  user's. A part `from_json` places before adding it is not warned about.
- **`sheet.part` used as an object of the scene says it is that copy.** Passed
  as `part=` to a sheet made inside, it is the sheet's data, and fine.

### Rejected

- **Making a solve inside work**: the recorder would have to tell the package's
  working copies from the user's objects, and the function would solve again at
  every build. The engine solves a sheet again by itself
  ([0048](#0048-the-engine-solves-a-sheet-again)); a cell body is #89.

### Limits

- A package beside material-response that makes objects of its own is not on the
  list (`_LIBRARIES`).

## 0050. A saved page carries its variants

**Status:** accepted 2026-11-03, on Alex's word (#118).

### Context

A page saved from a view has no python behind it, so its variables panel does
nothing, and the edit column it lives in is not shown. A scene's variants are a
list known when the page is written: a colleague without Python could click one
and see the model move, as #118 asks for an MTU's eight operating steps.

### Decision

- **Drawn ahead, when the page is written**: each variant's scene and tree, in a
  copy of the session, so the view is left as it is. Each from the scene as it
  is then, and solved again as an edit there would be (`followed`), so a sheet
  shows the charge for that variant.
- **What they share is held once**: a pool of the payload's items, each scene
  the places of its own. A mesh no variant moves is stored once; the field lines
  are each variant's own.
- **A row along the foot of every view of a scene with variants**, over the
  scale bar, the panel closed or open: the variables panel's toggles alone
  (`variantsOnly`), ten across before it is a dropdown, and the widget's panel
  without them, so they are in one place. A live view asks its session; a page
  answers `get_variables` and `use_variant` itself. Selection, hiding, fading
  and the camera stay across a click. Not in a view made for looking only, where
  a click would edit the scene, nor in the studio panel, whose sidebar lists
  them.
- **The pressed toggle slides**: dragged sideways, each variant it passes is
  shown as a preview, the one let go on used, and the slide is one step to undo,
  the notebook told once. Chosen from four prototypes on a saved page; the
  others put a track under or over the row, or a pill that opens into a slider.
- **On by default**, for `write_html` and the Export button. `variants=False`
  leaves them out, a list keeps those named, and a page nobody named
  (`magpy.show`) past its size limit leaves them out with a warning.

### Rejected

- **Slider values computed ahead**: their combinations grow with each variable;
  only the named variants are a list.
- **Pyodide in the page** (#69): tens of megabytes and seconds before the first
  click, and no material response or FEM.

### Limits

- A run beside variants is carried whole: each variant holds its own run, every
  frame drawn ahead with its sheets solved and its lines drawn at its step,
  pooled with the rest -- three variants of two magnets on a 50-step run with
  field lines are 1.5 MB gzipped; of `run_with_variants.py`'s solved plate, 1.5
  MB at its 13 steps and 5.6 MB at 50, written in 5 and 21 s, which the foot of
  the view counts, and its Cancel stops: the view's export is written a piece of
  about 0.2 s at a time, each asked for by the view, so the kernel hears Cancel
  between them, with no thread; `to_html` from a cell is one go. A click shows
  the variant at the step its scene draws, the last; its transport plays its own
  run.
- While a slide is in hand the variables panel shows the values it began at, and
  reads them back at the release.
- A variant naming fewer variables than the scene has keeps the others as they
  were when the page was written, whichever was clicked before.

## 0051. A choice picks a structure, with a switch

**Status:** accepted 2026-11-03, on Alex's word (#119).

### Context

A choice variable could only be used as a value, an axis's name. A test unit's
ten versions differ in structure -- how many inlay pieces, which are notched --
so each was a scene of its own, picked outside studio. `if version == "v3"` in a
scene function cannot be recorded: only the branch taken runs.

### Decision

- **`versions = choose(version)` is a collection, and `versions.add("v3", ...)`
  puts objects in it for that value**: `switch` on its create, `branch` on each
  child's. Called plainly it is a collection of the chosen branch alone, the
  others held aside so that a pattern on them still runs.
- **Every branch is built, and all but the chosen one set aside** at the end of
  the build, out of the scene and out of the objects the view, the listing, the
  field, the overlaps and the solves read. Their steps apply, so an edit made to
  a branch stays while it is out. The document's tree keeps every branch.
- **The builder script writes the switch back**; the plain script, magpylib with
  no switch, writes the chosen branch alone.
- **A pattern of a switch, or of what holds one, is refused**: its copies would
  copy every branch. Pattern what a branch holds.
- **From a panel, an object goes into the branch shown**: added, moved or pasted
  into a switch, it lands in the branch in the scene, so it stays in the view; a
  copy beside its source stays in the source's. A script says its branch, or
  none for every one. The legend and the studio's tree name the branch each
  switch shows, and the tree lists no headstones for the other branches, whose
  objects are built and only not shown.

### Rejected

- **`hide` bound to a choice**: a hidden object still counts in the field.
- **One scene per version as the only answer**: it stays possible, and loses the
  one document with a dropdown.
- **Recording `if` by running the function once per value and merging the
  runs**: the runs name their objects apart, and matching them is guesswork.

### Limits

- An object with steps of its own goes into a branch as into any collection:
  moved in, its pose kept as numbers, with a warning.

## 0052. A solve that cannot be done again is said out of date

**Status:** accepted 2026-11-03, on Alex's word (#89).

### Context

A face-charge sheet that keeps no part -- solved before material-response 0.9.1,
or built from its arrays alone -- cannot be solved again
([0048](#0048-the-engine-solves-a-sheet-again)), nor can a body solved by
`solve_cells`. A variant that lifted the magnet off one left it at the first
solve's polarization, and nothing said so.

### Decision

- **Said, not refused**: such a sheet or body whose sources have moved since is
  marked solved for another arrangement -- a warning on its rows in the legend
  and the studio's tree, and `stale` in the notebook's `last_edit`. Refusing the
  edit would leave nothing to drag.
- **As it sees it**: what it was solved for is every other source's pose in its
  frame and what each is made of, so moving the whole assembly together changes
  nothing. A sealed collection counts as one, its parts keeping their places
  among themselves, so a body of many cells costs a pose, not a pose a cell.
- **A body solved by cells** is what material-response says it is: one in, or
  holding, a collection whose `solved_by` names `solve_cells`, and a magnet with
  a susceptibility that is not zero, so a meshed magnet beside it is a source,
  not a body, and so is a loop or a sensor under a soft parent. Studio keeps the
  body's own `solved_by`, as it keeps `H_ext`, through a saved document, a
  script and a scene function, and takes it off the copies the engine solves a
  sheet again with: there they are sources.
- **What another solve made is a cause**: a recoil magnet's polarization typed
  in leaves the core solved with it out of date.
- **From where the scene starts**: a load or a build, or a sheet's arrival, and
  again for each new answer, its charges or polarizations, as a notebook's solve
  or a value typed in gives one. Each answer keeps where it was solved for, so
  an undo back to the first is judged by the first. A second view on the scene
  keeps what it was solved for, and so does a saved page's copy of it. Put back
  as it was, it is right again, an undo included.
- **A pattern's copies count**, as charges the solve never saw: a copy of such a
  sheet away from it is stale, and so is the sheet.
- **A run's every step has its own field lines** (#129), as a frame is drawn
  afresh: coloured over the whole run, at a drag's grid, kept per frame, and the
  last step the scene's own. A sensor that stands still keeps one grid for the
  run, round its sources at every step, and the field of what stands still on it
  is read once a run: each frame adds what moves, as a gesture's frames do.
  Beside a core of 2,188 cells a frame takes 55 ms, not 840.

### Limits

- Studio keeps which bodies were solved, not their susceptibility: a script it
  writes cannot be solved again as it stands. A result of material-response
  older than 0.8.0 names no solve, and an FEM solution is a field a document
  cannot hold: neither is said.
- A sheet inside a sealed collection is not checked: its parts have no ids. Nor
  is a sheet or body inside a copied group, and a copy made by `copy_object` is
  taken as solved where it lands.
- A result of `solve_cells` from material-response before 0.9.3 loses a
  susceptibility set above the collection it was given, and its bodies are not
  said
  ([material-response#172](https://github.com/magpylib/magpylib-material-response/issues/172)).
- The mark reads the scene at its last step: a run's earlier frames over such a
  sheet or body draw its one answer, and say nothing. A sheet that keeps its
  part is solved at each frame's own step instead: material-response solves one
  configuration, not a path, so the engine hands it each step, and the view at
  rest the last -- from the moment a view opens, whatever pose the sheet was
  solved for in the notebook: the U-core opens in 0.46 s, not 0.30, and its
  first drag step reuses that solve. A build solves it and a view, once for what
  it stands as, where the level it was solved at is known (`solve_level`, or the
  result's own); a load, or a scene that names no level, takes it as solved.
  Each frame's solve reuses the last one's factorization, so a run is solved at
  every step only up to `_KEPT_UNKNOWNS` (5,000) unknowns, and not where
  `follow_edits` answers in place of the engine: then, or after a solve that
  fails, its frames draw the answer at rest, and the view says so once. A sensor
  on a path reads the whole field every frame.
- What a sheet was solved for is not saved: reopened, the scene is taken as
  solved for as it stands.
- A run of more steps than are captured whole (`MAX_DRAGGABLE_PATH`, 1024) is
  magpylib's own subsample, and its frames keep no lines.

## 0053. The ruler measures features, in every pane

**Status:** accepted 2026-11-06, on Alex's word (#125); the design is
[plans/ruler.md](plans/ruler.md).

### Context

The view measured only the gap between two selected objects, in the legend, from
python, in an editable view. Designing a part asks for more: a corner to a
corner, a corner to a face, a face to a face, an edge to an edge, and the angle
between two faces, in any view, a saved page included. With variants side by
side (#147), the same gap read in each variant is what a split view is for.

### Decision

- **One tool, in the renderer**: a ruler, the key M, whose two picks decide what
  is measured. A view setting, not an edit: nothing in the document, the undo
  history, the script or a saved page.
- **Several measurements at once**, each cleared by its ×, all of them by Esc
  with the ruler on. The ruler off, a click selects again and they stay,
  following a drag of what they measure.
- **An end is a feature, not a point**: an object's id, which drawn part of it,
  and which vertex, edge or face. It follows a drag and a run's steps, and names
  the same corner in a pane drawn at another variant.
- **Mirrored into every pane** of a split view, each at its own variant's value;
  a pane without the feature draws none.
- **Drawn on the canvas**, labels as textures, so the PNG has them; a saved page
  carries them since (Alex, 2026-11-07), and `view.measurements` says them to a
  notebook.
- **Round surfaces as their shapes**: a sphere's and a cylinder's side, found
  from the facets drawn, whose vertices are on the true surface, are measured
  exactly; any other curved surface on its drawn facets, and the label's tooltip
  says so (Alex, 2026-11-07). A wire's bent run is a curve, a circle where it is
  one, a Circle's loop measured exactly; and a dipole is its position however
  its arrow is drawn (Alex, 2026-11-07).
- **The legend's gap stays**, object to object, exact, beside the ruler, feature
  to feature.

### Rejected

- A point in the object's frame as an end: it follows a drag, not a variant that
  resizes the object.
- Labels as HTML over the view: out of the PNG.
- Exact values from python in the first version: a saved page has none, a view
  to look at no session.

### Limits

- A feature is a vertex, edge or face of what is drawn: a variant that changes
  how an object is drawn -- another number of facets -- may move or lose it.
- `view.measurements` reads the scene's view alone, not a value a variant; its
  ends are a view's object ids and a feature's number, not names a script knows.

## 0054. A goal seek moves one variable to a reading

**Status:** accepted 2026-11-07, on Alex's word: hard limits first, the nearest
solution applied.

### Context

"Which gap gives 50 mT at the sensor?" is the question a design is made of, and
the studio answered it by guesses: a slider dragged by hand, or a loop an agent
writes, one guess per turn in the evals (R4). A field is milliseconds, so the
engine can search what a person or an agent guesses at.

### Decision

- **One variable, one number.** `session.goal_seek(variable, target, ...)` reads
  one component of one field at one observer: a sensor with pixels or a path, or
  several points, is refused until `at` picks one. Several variables at once is
  an optimisation, with a goal to weigh, and stays a script's.
- **Over the variable's own range**: `within`, else its limits, a hard bound
  before a soft one on each side (Alex, 2026-11-07), so a value the slider does
  not reach but the scene allows is found. A variable with neither is refused,
  not guessed at. A count is searched over every whole number; a formula and a
  choice are refused.
- **Each value as a slider sets it**, on a copy of the session: the scene's own
  refusals, its follower answered and its solved parts solved again, so a
  reading is the one the person would see at that value, and the scene is
  untouched until the answer is set, followed in the same way.
- **Every crossing, the nearest applied** (Alex, 2026-11-07). A scan, then each
  crossing refined to the float; all are listed, and the one nearest the current
  value is set as one undo step, so the design moves least. `apply=False` only
  looks.
- **Nothing left out quietly.** A value the scene refuses is listed in
  `skipped`, a jump across the target in `jumps`, and with no solution the
  answer says what the field reads over the range and the closest value.
- **The engine's call first.** The RPC, the skill and a notebook have it; a
  control in the view waits until someone asks for one (0022).

### Rejected

- Searching the soft range only: it is where the slider sits, not what the
  design may hold.
- Applying only a single solution: two mirror-image heights are the common case,
  and refusing them both leaves the person where they were.

### Limits

- Two crossings closer together than the samples can both be missed; `samples`
  raises the density.
- A scene with a solve pays it at each value read, `evaluations` of them.

## 0055. A plot follows the run by its step

**Status:** accepted 2026-11-07, on Alex's word ("ok go"), the way magpylib's
own `show()` links its 2D plots to a run, without plots in the widget.

### Context

magpylib's `show()` draws a run in 3D beside subplots of what a sensor reads
along it, a marker on each at the step shown. The widget plays and scrubs a run,
but the step on screen lived in the browser alone: a notebook could plot the
field over the run and not say where the view was, nor move it.

### Decision

- **One trait, `step`, both ways.** The view says which step of the path it
  shows; a cell sets it and the run stops there. The plot is the host's, drawn
  with whatever the notebook uses, and the widget gains no panel
  ([0022](#0022-what-the-widget-is-and-is-not)).
- **Counted in the path's steps,** the rows of a field read along it, not in
  frames: a run magpylib kept fewer frames of (`animation_maxframes`) carries
  which step each frame is, a step set between two kept ones is the nearest
  kept, and the transport's counter counts the same steps.
- **Said when the run stops on one**: a pause, its end, a drag, the view let go
  of, a scrub -- at most every 100 ms while the thumb moves, its last place
  always, and a frame still on its way where it lands -- and never at each frame
  played, so a plot following it is not drawn again sixty times a second.
- **Set from code, said back once**, in the message that says `revision` back
  when an edit set both: marimo re-runs the cells that read a widget when the
  view says it changed, not when python does. While the run plays the trait
  holds where it started, so setting that same step does nothing.
- **A new scene opens where its step says**: python sets it with the scene, a
  capture's first step, a session's last; a step given to the constructor, or
  set before the view is drawn, is where it opens, and a saved page opens on it.

### Rejected

- Subplots in the widget, as `show()` draws them: an analysis surface, which
  0022 keeps out, and a second plotting library to keep.
- Telling every frame played: the kernel would hear sixty messages a second, and
  a plot redrawn each time would fall behind the run it follows.
- Counting in frames: the index would mean a row of `getB` only when magpylib
  kept every step.

---

## 0056. Every host draws with the package's view

**Status:** accepted 2026-11-08, on Alex's word ("yes"). Builds on
[0010](#0010-the-notebook-widget-edits-with-the-package-alone),
[0011](#0011-one-view) and
[0019](#0019-the-editors-panels-are-the-widgets-and-a-host-mounts-them).

### Context

The package is the product: its anywidget edits in any notebook, and the VS Code
panels mount the same widget and panels, so studio is not locked into one
editor. But the extension shipped a copy of that view, made at its build, and
the engine it talked to was whatever pip had installed. The two are released
together and installed apart. The payload between them changed with nearly every
release -- since protocol 2 it gained `applied`, `colors`, `fields`, `name`,
`partial` and the `pixels` kind -- and `rpc.PROTOCOL`, bumped by hand, did not
move. A mismatched pair passed the check and drew wrongly without a word: a
newer engine sends a uniform field as `fields`, which an older view does not
draw.

### Decision

- **The extension carries no view.** The scene tabs and the side bar's Variables
  and Inspector load the notebook widget's bundle and stylesheet and the two
  panels from the engine's package, which `version` names (`static`); the script
  panel from the package that drew the figure, which the figure names (payload
  3). A view is then always of its payload's version, and the payload stays the
  package's private business, unversioned.
- **By real path.** VS Code refuses a file whose real path is outside every
  root, and an installer may link a package's files from its cache; each file is
  resolved, and its folder made a root. Under remote development the extension
  runs where the engine does, and VS Code loads these as it loads the
  extension's own files: one code path, read in its source.
- **Protocol 3** says the engine names its view; the extension refuses an engine
  before it, or one whose view is not whole, with Install the Engine. A figure
  from an older package is refused by name, with the command that upgrades it in
  that interpreter; a plotly figure, which needs no view, is drawn from any.
- **Drawn again when the engine's view is another**: a view is its files' real
  paths and the times they were written, so an engine started in another
  interpreter, or on a package upgraded in place, redraws every tab and side bar
  view with its own, and a script run again after an upgrade redraws its panel.
  A tab says the engine is starting while it does, and why it cannot draw when
  it cannot; installing an engine or changing the interpreter tries again. The
  side bar does not start an engine to draw itself; until a scene opens it says
  so.
- **The payload's version covers what the panel reads around `body`**, the
  envelope: `body` is read by the view the payload names, and never bumps it.

### Rejected

- **Release in lockstep, refusing an engine of another version**: closes the
  gap, but asks everyone with a pinned engine to upgrade at each release, and
  keeps a copy that has to be the same version as something installed apart.
- **Bump the protocol whenever the payload changes**: it already failed, five
  keys without a bump; a rule kept by hand is the gap.
- **A public scene format, the view a library with bindings to other
  languages**: magpylib's backend protocol already says what a scene draws; a
  second format would be a second contract for the same picture, and the traces
  are built in python, so another language could only replay them.

### Consequences

- A feature lands in the package first; the extension adds only what needs an
  editor: files, saving and backups, the script tab, tabs, the side bar.
- `three` is a build dependency of the extension now, and the renderer's source,
  `vscode-extension/media/scene3d.mjs`, is left out of the extension: no webview
  there loads either raw. That source still sits in the extension's folder while
  the package builds it; moving it is a later change of layout alone.

---

## 0057. The host glue is the package's, and a changed view is said

**Status:** accepted 2026-11-08, on Alex's word ("merged, follow up now"), after
[0056](#0056-every-host-draws-with-the-packages-view) was merged; it finishes
what that one left, and the review of it found.

### Context

0056 had every VS Code view load the package's files, but the extension's
`media/studioView.mjs` still built the widget's model: the frames of a run read
off the payload, which children of a sensor are its parts, what the view's own
`frame` and `rpc` messages ask. That is the widget's knowledge, of the payload's
version, kept in the extension. And a view was known by its files at the moment
the engine started: a package upgraded under a running engine had a side bar
shown again, or a tab reloaded, load the new files against the old engine.

### Decision

- **The model is the package's.** `static/host.mjs` holds what anywidget holds
  in a notebook, for a host with no kernel, and `mountWidget(el, host)` asks of
  the host only what it alone can do: the engine's calls, an editor (0011), a
  pick, hiding, the field lines' switch, a variant used, a word in its bar.
  `media/studioView.mjs` is that host, and the read-only chart. The `host`
  object and what `mountWidget` returns are the extension's one contract with
  the view's code, which `rpc.PROTOCOL` covers; the side bar's `createVariables`
  and `createInspector` take callbacks of the same kind.
- **The renderer's source is the package's**, `static/scene3d.mjs`, bundled into
  `widget.js` and left out of the wheel; three.js stays the extension's, which
  the build finds through `NODE_PATH`.
- **A view is its files' real paths and the times they were written**, so an
  engine started on a package upgraded in place, or a script run again after
  one, draws everything again with it. A page drawn while the package on disk is
  no longer the running engine's -- upgraded in its interpreter, or rebuilt in a
  development install -- says so, once for each change, with Restart Engine. A
  script figure whose view changed so is said out of date when shown again,
  until a run of the script is drawn; saving the script does not clear it.
- **A tab says what it waits for**: the engine starting, at once, and why it
  cannot draw when it cannot; it tries again when an engine starts, is
  installed, or the interpreter changes -- not when it is looked at, as an
  engine that cannot start says so each time it is asked. The side bar does not
  start an engine to draw itself; until one runs it says so.
- **The payload's version covers what the panel reads around `body`**: `body` is
  read by the view the payload names, and never bumps it.
- **The extension goes to the Marketplace once PyPI serves its engine**: the
  release waits for this tag's `magpylib-studio` there, up to 30 minutes and
  before it signs in to Azure, which a wait that long could outlast, so Install
  the Engine always finds one the extension accepts.
- **The view's own code is linted**: `host.mjs` and `scene3d.mjs`, which the
  extension loads from the package as they are, by a second ESLint run from the
  repo root, since ESLint lints nothing outside the folder it is based in.

### Rejected

- **Leaving the glue in the extension, the protocol bumped by hand when the
  model changes**: the model changes with the widget, and a rule kept by hand is
  what 0056 found had failed.
- **Restarting the engine on its own when the view's files change**, watched:
  built and reviewed three times over. A restart puts every scene back without
  its undo history, so a development install lost it at every rebuild; pip
  writes a package one file at a time and may replace the folder watched, so the
  restart came too early or never; and its message said a crash.
- **Shipping the renderer's source in the wheel**: 380 KB nobody loads, as the
  bundle holds it.

---

## 0058. A scene file opens in JupyterLab as a tab

**Status:** accepted 2026-11-08, on Alex's word ("ok do what is best"), after a
prototype answered whether JupyterLab is a cheap host now that the view, its
model and its panels are the package's
([0056](#0056-every-host-draws-with-the-packages-view),
[0057](#0057-the-host-glue-is-the-packages-and-a-changed-view-is-said)).

### Context

The widget edits in any notebook, but a scene file opened in JupyterLab was JSON
text. Being able to edit outside VS Code was the reason for anywidget; a
`.magpy.json` that opens as a studio tab is what an editor gives, and JupyterLab
already has what the VS Code extension writes by hand around a document: the
unsaved mark, Save, Revert, a check that the file changed since it was read,
autosave.

### Decision

- **A tab is the notebook's editable widget in a kernel of the file's own.** The
  extension (`jupyterlab-extension/`) runs
  `SceneWidget.from_document(text, base_dir)` -- the tab's own text, saved or
  not -- in the document's session, which JupyterLab starts on the default
  kernel (`autoStartDefault`: a text file names no language to pick one by) and
  stops with the file; the output is trusted, as a notebook's own are. The
  widget manager is the one JupyterLab makes for a notebook
  (`registerWidgetManager`), shown the context with a model that has no widget
  metadata to restore.
- **One scene per file.** A second view of it -- New View for File -- shows the
  same widget; the kernel, the comm and the manager are the file's. A kernel
  restarted, or another chosen, makes the scene again in every view, from the
  tab's text, so what the tab had unsaved stays; the scene's names in the kernel
  are the file's, as two files may share one.
- **JupyterLab keeps the file**, in a text model of the tab's own name, so Open
  With › Editor is another document and its keystrokes never reach the scene.
  After each settled edit (`revision`) the kernel sends `view.document`, the
  `.magpy.json` text, over a comm into the model; the tab is unsaved while its
  scene differs from the file's -- an edit undone back is clean again -- and the
  same scene written another way is no change. Save writes it. A text the model
  takes from disk -- Reload from Disk -- goes back as
  `view.take_document(text)`, one step to undo. One the package cannot read,
  written by a newer studio, is said, and the view is read only, writing nothing
  over it, until a file it can read is reloaded.
- **The view fills the tab**: its height is set from the tab's as it is resized.
- **Shipped built in the wheel**, under `share/jupyter/labextensions/`, so
  installing needs no node, as `widget.js` is; a stamp of its sources, which
  `tests/test_labextension.py` recomputes, says when the build is stale.
  `npm run check` in `jupyterlab-extension/` drives a private JupyterLab in
  headless Chrome through open, edit, save, undo, reload, a refused file, a
  second view, a kernel restart, resize and close.

### Rejected

- **Moving the document logic into the package first**: JupyterLab's document
  model already does it; what a second host needed was two public methods.
- **A console's widget manager**: the function that makes one is not exported.
- **A package of its own**: two releases to keep in step for 24 KB, and the tab
  is only useful with the package's widget, of its version.

### Consequences

- marimo has no extension point for a file type: there the widget in a cell
  stays the studio.
- Not in the tab: the script tab, the several-scenes side bar, the field and
  history views, which are the VS Code shell's.

## 0059. A sensor's field region and map

**Status:** accepted 2026-11-23, on Alex's word ("ok review the plan an go"),
after a mockup of grips on the region and a map beside the lines; the colour
bar's span settled 2026-11-24 ("Yes").

### Context

A sensor's field lines ran on a grid the engine laid round its pixels
(`grid_around`), and nothing let the reach be changed: a Helmholtz pair's lines
kept to the pixels between the coils. Where the field is spread over a plane, a
map of |field| shows it better than lines.

### Decision

- **One region per sensor that reads B or H**: a rectangle in its plane where
  its lines keep to it, else a box. Unset, it is the rule's grid, unchanged byte
  for byte, so scenes, runs and saved pages draw as they did.
- **Set by face grips, as a Cuboid is resized** (`GRIPS.free`): 6 in a box, 4
  flat (`GRIPS.rect`), the opposite face staying put, ⌥ both. The region's
  dashed outline shows with the sensor picked; a click on it shows the grips,
  Esc or a click elsewhere lets go. R still spreads the sensor's pixels.
- **Kept in the sensor's own frame**, in the document (`field_regions`), so it
  turns and moves with the sensor and is saved with the scene. A drag is an
  `apply_edits` edit `{objectId, field_region}`, alone in its call, one step to
  undo, relayed by every host as any drag is; `field_region: null` gives the
  sensor back to the rule.
- **The grid covers the region, with the points it had** (`REST_POINTS`,
  `DRAG_POINTS`): a bigger region is coarser, a frame costs what it did. The
  item carries the region's box; lines stop at it, and a set region is seeded
  through, middle first, to a thousandth of the field at the pixels.
- **Its field is kept as the rule's is.** At rest, a step's room round the
  region lets a sensor let go a little way off slide its grid by whole steps and
  compute only where it is new. In a gesture the grid is `HELD_ROOM` times the
  region and fixed in the world while it covers it: the field of what stays is
  computed once. A sensor dragged past 1,000 still cuboids: 390–700 → 50 ms a
  frame, 1–1.9 s → 0.2–0.45 s to let go.
- **A map goes with its sensor.** The rule's grid stays in the world while a
  sensor is dragged, its lines traced from the pixels wherever they are; a map
  is the grid itself, so under a map the grid slides with the sensor by whole
  steps, the field computed only on the strip it moves onto: 88 ms a frame for
  the case above. The outline hangs on the sensor's node, carried with it
  between the engine's frames as its lines are.
- **The map is a switch of its own** (`field_map`), beside the lines'
  ([0032](#0032-field-lines-are-switched-in-the-scenes-document)): lines, map,
  both or neither, each a legend row under the sensor. It is drawn from the
  lines' grid where that is flat, else from a plane the engine samples for it --
  the region's own, or the rule's flat grid; with the lines off, the plane is
  all that is computed, and the region shows 4 grips. Coloured by the sensor's
  own table; lines lying on it are white.
- **The colour bar spans what is drawn**: with the pixels at size 0 the lines
  carry the pixels' table and levels (`colour_scale`); with the map on, the
  levels are its 1st–99th percentile of |field| (`map_levels`), and pixels and
  lines take them, a pixel past them the end colour. The field at a magnet's
  edge does not squeeze the rest of the map into one colour, nor do pixels
  inside a core: on the U-core they read up to 277 mT, the map 0.25–13 mT, and a
  bar spanning both left the map all its lowest colour.

### Rejected

- **Corner grips**: a face grip moves one side, as a Cuboid's does; a corner of
  a rotated box moves three, and of a flat one leaves its depth unsaid.
- **A region in the world**: it would stay behind a dragged sensor.
- **More points for a bigger region**: a frame's cost would follow a drag of a
  grip.
- **The pixels' levels and the map's together**: a pixel inside a core reads a
  hundred times the air round it, and the map was one colour.

### Consequences

- A saved page lays a set region's grid and the map's plane itself
  (`pagefield.mjs`, held to `fieldlines.py` by `tests/test_page_field.py`), and
  its grips resize the region there, as its sensors are dragged there (#176).
- A run's frames lay a set region's grid and the map's plane as the session does
  (`_frame_field`).

## 0060. An old H_ext opens as a uniform field

**Status:** accepted 2026-11-24, on Alex's answers. Supersedes
[0047](#0047-a-script-writes-h_ext-as-a-uniform-field), and the parts of
[0044](#0044-the-applied-field-is-an-arrow-in-the-corner) and
[0046](#0046-a-uniform-field-is-a-source) that keep `H_ext`.

### Context

magpylib-material-response 0.15 removes the attribute `H_ext` (its #71): its
solvers refuse an object that sets one, naming `UniformField`, so an old file
never solves without its field and says nothing. A document the studio wrote
still carries `H_ext` on its create steps, and both scripts wrote it back where
one field could not say it, which that release refuses.

### Decision

- **Opening a document turns its `H_ext` into one `UniformField`**, a create
  step after the objects', where every part that sets one sets the same and the
  scene holds no field already. `getB` now includes it, as #71 accepted. The
  field acts on every part, where `H_ext` acted only on the parts that set it or
  whose parent did: a part that responds to it -- a susceptibility not zero, or
  a solved sheet -- and set none is named in a warning, its solve changing; a
  magnet or a current that set none is not, nothing of theirs changing (Alex,
  2026-11-25, from the 0.18.0 release review).
- **Otherwise it opens without it, and says so**: values that differ by part, or
  a field beside it, which would count twice. The warning names each part and
  its value, to put back as fields by hand. Refusing to open would leave a hand
  edit of the JSON as the only way back in. A field of zero did nothing, and
  goes unsaid.
- **Nothing writes `H_ext` any more**: not a document, not either script. One
  that a scene function or a script sets on an object is said, and left out.
- **The corner draws `UniformField`s alone**: the old arrow and its "H ext" pill
  are gone, with the `applied` the view was sent.
- **No new document version**: a converted document holds what version 3 already
  reads, so an older studio still opens it.
- **The schema keeps `H_ext`, deprecated**, so an old file is not marked wrong
  before it is opened.

### Rejected

- **Refusing to open a file whose values differ**: nothing lost silently, but
  the only way back in is editing the JSON.
- **Keeping the corner's arrow until studio requires material-response 0.15**:
  it drew what that package had warned about since 0.9.

## 0061. A page moves magnets where nothing is solved

**Status:** accepted 2026-11-29, building #178 (Alex: "lets go then with 178").

### Context

A saved page drags its sensors and draws their field lines again with
material-response's compiled kernels (#176, #177), and moving a magnet or a coil
there costs about the same. What a page computes is the field of sources whose
polarization and current are fixed: a solved sheet's charge or a solved body's
polarization follows from where everything stands, and no page can solve again.

### Decision

- **A page moves a magnet, a coil or a group of them** where the session lists
  it in `page_field.movable`: no path on it or inside it, no sensor inside it,
  every source under it computed by the page.
- **A scene with a solved part moves its sensors only**: a face-charge sheet, a
  body a solve by cells set, or a source that takes a susceptibility. The view's
  export button says why its magnets stay where they are, as it says why a
  page's sensors cannot move; `write_html` says neither.
- **A pattern moves whole or not at all**: a group holding its source and every
  copy carries it, as the view carries such a group; the source or a copy alone
  stays, only a rebuild placing the rest.
- **A sensor whose pixels show the field the page does not draw again** -- one
  on a path, say -- keeps every magnet where it is: its readings would stay as
  saved beside a magnet moved.

### Rejected

- **Moving a solved scene's magnets with the solution as saved**: the lines
  would look right and be wrong.
- **The edit bar's dimension and polarization on a page**: the kernels take
  both, but every change of the page's makes the JavaScript copy of the grid
  rules larger; left for later.
