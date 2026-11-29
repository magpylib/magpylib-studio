# Changelog

What changed in Magpylib Studio: the VS Code extension and the `magpylib-studio`
Python package it runs on. Open an entry for its details.

## [Unreleased]

### Added

<details>
<summary>A magnet or a coil moved on a saved page has the field lines drawn again</summary>

On an editable saved page, magnets, coils and groups of them now move and turn
as its sensors do, and every sensor's field lines, map and pixels are drawn
again in the page. A scene with a solved part keeps its sources where they were
saved, and the view's export button says why
([0061](../docs/decisions.md#0061-a-page-moves-magnets-where-nothing-is-solved)).

</details>

## [0.18.1]

### Fixed

<details>
<summary>A magnet pushed into a solved body is said to overlap it</summary>

A solved body is drawn as its sheets of face charge, which the overlap check did
not take for a shape: a magnet sunk into a solved plate was not marked, counted
or listed by `get_overlaps`. A sheet now overlaps as the part it was solved
from, where the sheet stands, at every step of a run
([#184](https://github.com/magpylib/magpylib-studio/pull/184)).

</details>

## [0.18.0]

### Added

<details>
<summary>A sensor dragged on a saved page has its field lines drawn again</summary>

A page saved with `write_html` or the export button was read only. Now its
sensors move and turn there, with the pencil, and the page draws their field
lines and pixels again in the browser, by the live view's rules, with
material-response's compiled field kernels carried in the page. That works for
scenes of magnets (cuboids, cylinders, spheres, meshes), wire currents, dipoles
and solved sheets, up to about a hundred magnets; the export says why a page
cannot, and the magnets and currents stay where they were saved. It needs
magpylib-material-response 0.15.0, the first release whose wheel has the kernels
([#177](https://github.com/magpylib/magpylib-studio/pull/177),
[#179](https://github.com/magpylib/magpylib-studio/pull/179)).

</details>

<details>
<summary>A sensor's field lines run where its grips put them, beside a map of the field</summary>

A sensor's field lines ran on a grid laid round its pixels, which nothing
changed: a coil pair's lines kept to the pixels between the coils. Now the
region they run in shows dashed with the sensor selected; a click on it puts
grips on its faces, four in the sensor's plane, six in 3D, and a drag resizes
it, as a cuboid's grips do. The region turns and moves with the sensor, is saved
with the scene, and ↺ in the object panel gives it back to the automatic one.
Beside the lines, a **field map** row under each sensor draws |field| on its
plane, its eye a switch of the scene's as the lines' is (`field_map`); lines
over it are white, and the colour bar spans what it shows. The lines and map are
redrawn as the sensor or a grip is dragged, at the pace of the automatic grid,
and a run's frames and a saved page draw them too; a saved page draws a map that
was off when it was saved, at a click on its eye. The colour bar now also shows
for field lines drawn without pixels. In the legend, a sensor among others
starts folded, its row showing the lines and map it draws, and a sensor whose
lines are drawn lists its axes to hide them alone
([#180](https://github.com/magpylib/magpylib-studio/pull/180)).

</details>

### Changed

<details>
<summary>An old H_ext opens as a UniformField</summary>

magpylib-material-response 0.15 removes the applied field `H_ext`. A scene file
that sets it opens with one `UniformField` in its place when every part sets the
same value, and a warning names any soft part or solved sheet that set none,
which the field now reaches too; otherwise it opens without it, and a warning
names each part's value. Nothing writes `H_ext` any more, and the view's corner
draws `UniformField`s alone (decision 0060,
[#181](https://github.com/magpylib/magpylib-studio/pull/181)).

</details>

## [0.17.0]

### Added

<details>
<summary>An example of magnet balls let go, and why none is pushed away</summary>

The gallery's **Magnet balls, let go** drops eight or twelve balls at random on
a table and plays what follows: they turn, roll and snap into a chain. The runs
are worked out from the forces and torques between the balls, exact for spheres,
with their weight and friction where they touch: the first time the example
opens, some seconds, and from the user's cache after that. Its marimo notebook,
`docs/notebooks/magnet_balls.py`, works a run out live for any number of balls,
seed and friction, and says why none is pushed away: the push between two balls
falls off faster with distance than the turn, so each has turned toward its
neighbours before it could be pushed. A scene file's orientation step now takes
a path of rotations in the published schema, as the studio already wrote. The
gallery pictures fill their frame again, which they had stopped doing since the
variant panes.

</details>

### Fixed

<details>
<summary>A view taken away leaves nothing behind, and an unreadable reply fails its request</summary>

A view that a notebook replaces -- marimo re-running the cell that made it --
showed as bare HTML while the new one was on its way: its legend a list of
names, its tools a row of loose icons, the widget's stylesheet having gone with
its model. A view taken away now empties its element, which keeps its height
until the next view is in, so the page does not jump. And a reply from the
engine that VS Code cannot read now fails the request it answers, read off the
id that leads the line, rather than leaving it to wait forever
([#164](https://github.com/magpylib/magpylib-studio/issues/164)).

</details>

<details>
<summary>A field reading that is no number no longer stalls a request</summary>

magpylib reads NaN and inf where it gives no field, at a Dipole's own position
for one. The engine wrote them as bare `NaN` and `Infinity`, which are not JSON,
so VS Code dropped the reply and the request never came back
([#164](https://github.com/magpylib/magpylib-studio/issues/164)). A reading is
now `null`, and the engine writes every reply as strict JSON, any other NaN in
it `null` too.

</details>

## [0.16.0]

### Added

<details>
<summary>A scene file opens in JupyterLab as a studio tab</summary>

With magpylib-studio installed where JupyterLab 4.4 or newer runs, a
`.magpy.json` opens from the file browser as the editable view in a tab of its
own, in a kernel started beside the file. Edits mark the tab unsaved, ⌘S saves
the file, Reload from Disk takes the file's version in as one undo step, the
view fills the tab, and its toolbar picks the kernel, as a notebook's does.
Saved as, or renamed, into another folder, it takes its mesh files with it: a
relative path is rewritten to name the same file from there, as the VS Code
studio does (`view.moved(folder)` in Python). In Python, `view.document` is the
scene as the file's text, `view.take_document(text)` puts a file's scene in an
editable view, and `SceneWidget.from_document(text)` makes one.

</details>

### Changed

<details>
<summary>Scenes are sent smaller</summary>

A scene's coordinates are sent with twelve digits, which a snap still lands on
exactly, not a double's seventeen, and the engine writes its answers without
spaces: the every-kind example's first scene is 1.4 MB instead of 1.8 MB in VS
Code, and others 2 to 20% smaller. What is drawn is the same.

</details>

<details>
<summary>The extension draws with the engine's own view</summary>

The scene tabs, the side bar and the script panel load the view from the
installed `magpylib-studio` package instead of a copy inside the extension, so a
scene is always drawn by the view of the version that wrote it. Before, an
extension and an engine of different versions could pass the version check and
draw some things wrongly without a word, such as a uniform field. The extension
now needs an engine of this release or newer and offers to install one, as
**Magpylib Studio: Install the Engine** does from the palette, and Restart
Engine tries again an engine upgraded in a terminal; an extension of 0.15 or
older calls this engine too new until it updates itself; a script's figure from
an older package says how to upgrade it there. The extension is smaller too,
without three.js inside. Upgrading `magpylib-studio` while VS Code runs is said,
with a button to restart the engine on the new version, and a scene tab says
when the engine is starting, or why it cannot draw, and tries again.

</details>

<details>
<summary>The U-core example needs material-response 0.12</summary>

Its winding pack is drawn across the turn, along the coil's axis and outward, as
material-response 0.12 takes it in the polyline's own frame; the windings are
the same
([magpylib-material-response#191](https://github.com/magpylib/magpylib-material-response/pull/191)).
With an older material-response the gallery leaves the solved examples out, as
it does when material-response is not installed, rather than offering one that
cannot be drawn.

</details>

## [0.15.0]

### Added

<details>
<summary>A plot that follows the run: `view.step`</summary>

The notebook view says which step of the run it shows as `view.step`, the row of
a field read along the path, when the run pauses, ends or is scrubbed, a few
times a second while the thumb moves, so a plot of what a sensor reads can mark
where the run is; `view.step = 12` sends the run there. A run magpylib kept
fewer frames of counts in the path's steps all the same. The turning magnet's
notebook plots the field above the magnet beside the view, its marker following
the run, and a click on a curve sends the view to that step
([#157](https://github.com/magpylib/magpylib-studio/pull/157)).

</details>

<details>
<summary>Goal seek: the value of a variable for a field you want</summary>

`session.goal_seek("gap", 0.05)` finds every value of `gap` at which the sensor
reads 50 mT, over the variable's limits or `within=(low, high)`, and sets the
one nearest its current value as one step to undo; `apply=False` only looks. It
reads a field's magnitude or one component at one point, `at=` picking a
sensor's pixel or a path's step, and searches a count over whole numbers. Each
value is tried on a copy of the scene as its slider sets it, solved parts solved
again, so the scene is untouched while it searches. A value the scene refuses is
left out and listed, a jump across the target is named, and with no solution it
says what the field reads over the range and the closest value. The engine's RPC
and the agent skill have it.

</details>

<details>
<summary>A ruler in the view</summary>

The ruler among the view's tools, or M, measures what is drawn: a click on a
corner, a straight edge, a flat face or a round one -- a sphere, a cylinder's
side, exact, not its facets -- or a wire's curve, a Circle's loop as a true
circle -- then on another, and a line between their nearest points with its
length, in the scene's unit, its Δx, Δy and Δz in its tooltip; two edges, an
edge and a face or two faces that touch or cross, the angle between them, which
a distance's tooltip gives too; a distance to a face's plane that ends off the
face runs on to it dashed, and a pair is measured once. What is under the
pointer is what a click takes, shown as it hovers: a dipole, however its arrow
is drawn, a sensor and each pixel a point, and nothing behind a shape is offered
through it. It follows the objects as they move, holds several at once, each
taken away by its label's ×, and stays when the ruler is turned off, so an
object can be selected and dragged while they show; Esc takes back the corner
picked, then the measurements, the ruler on or, once nothing is selected, off.
It works wherever the view does, a saved page and the VS Code panel included,
edits nothing, and the PNG and a page saved from it keep the measurements;
`view.measurements` lists them for a notebook, a length in metres or an angle
each, and `view.measure` makes one from a script, each end an object and a point
at the feature meant, as the facing-magnets example's docs page opens
([#125](https://github.com/magpylib/magpylib-studio/issues/125)). Split into
panes, a measurement made in any is in every pane, at that pane's variant;
labels in one place stand one above the other.

</details>

<details>
<summary>Variants side by side</summary>

A variant's chip, lifted out of the view's foot and dropped on a side of the
view, splits it and shows that variant there, beside the scene, as VS Code
splits its editors: up to twelve panes, moved by their tags, resized by the line
between them and closed by their ×, a variant's chip out of the row while it has
a pane, and the variant the scene is at shown by the scene's own, its tag named
for it. In a notebook, `view.panes` lists the variants with a pane, and assigned
opens them; a click on a chip or a pane's tag selects its variant, Ctrl-click or
Cmd-click adds one, and `view.selected_variants` lists them;
`session.variant_session(name)` is the copy of the scene at each, to read its
field, as the coil pair's plot does for a curve per selected variant. The button
at the end of the row opens every other variant at once, in a grid, as many as
there is room for, and closes them all again; the scene's own × moves the scene
to the next pane's variant, that pane closing into it. Each draws the scene at
its variant's values, field lines and solved parts included, and they turn
together. The legend lists what any of them has, one colour scale covers them
all, the transport steps them together, and the cube and the scale bar stand
where they do in one view. After an edit, once the edits stop coming, the panes
are drawn again one by one, each from a copy of the session; a step of a run
that only moves is posed in every pane with no word to Python. A pane keeps the
values its variant names, and follows the sliders of those it does not. In a
notebook, on a saved page and in the studio's panel (#127). The camera's picture
holds every pane in its place, each with its tag
([#149](https://github.com/magpylib/magpylib-studio/issues/149)).

</details>

<details>
<summary>The export asks what the page carries</summary>

For a scene with a run or variants, the view's export button turns its foot into
a choice: two markers on the run's slider keep a stretch of steps, a click on a
variant's chip leaves it out, and Save or Cancel end the line. A run left out,
the page holds the step the scene is drawn at, and its variants theirs, with no
run of their own: a solved plate's page, a tenth of the size. `to_html` and
`write_html` take `run=False` and `steps=(first, last)` beside `variants=False`,
and a page saved with some variants named offers only those, where it listed
every one. The Halbach ring and coil pair notebooks name what they need in their
script header too, so molab installs it rather than asking
([#145](https://github.com/magpylib/magpylib-studio/pull/145)).

</details>

<details>
<summary>A docs site</summary>

The docs are a site, built as magpylib's and magpylib-material-response's are:
the README, the VS Code extension, the 3D view in a notebook, an API reference
and the changelog, and a page per example, written at each build from
`magpylib_studio.examples` with the example's text, its view as a saved page and
its scene function's source (#143).

</details>

### Changed

<details>
<summary>The example notebooks are with the docs</summary>

The six marimo notebooks moved from the repository's `examples/` folder to
`docs/notebooks/`, beside the docs pages of the scenes they import, as
magpylib's and magpylib-material-response's examples live in their docs:
`marimo edit docs/notebooks/coil_pair.py` from a clone, and each page's molab
link follows. The `examples/` folder is gone, with the Jupyter demo and
`scene_demo.py`, whose scenes the gallery's examples show.

</details>

<details>
<summary>Every 3D view on a page draws</summary>

A notebook's 3D views each had a WebGL renderer of their own, and a page holds
about sixteen: past eight, the views least looked at rested as a picture until
pointed at. They share one renderer now, which draws each view onto a canvas of
its own, so twenty views on a page draw, with one WebGL context, and the shaders
are compiled once for all of them. A view that a marimo cell run again takes off
the page lets go of what it held; one that JupyterLab puts back draws again,
looking where it was (#25,
[#146](https://github.com/magpylib/magpylib-studio/pull/146)).

</details>

<details>
<summary>The examples written once, as scene functions</summary>

The gallery's scenes are scene functions in `magpylib_studio.examples`, one
module each with its title, its line for the gallery and its text for the docs:
the gallery, the marimo notebooks and the docs read them from there, and the two
notebooks that kept a copy of theirs import it and show its source. They open as
the same scenes as before. A sampled curve with a coordinate that reads only
variables, such as a line at the height `lift`, written to a script came back
refusing to load. And a scene function that uses `pi`, `tau` or `e`, called
plainly, raised a TypeError where numpy met the constant: they are numbers there
now, and stay names in what a build records (#140, #143). Every marimo
notebook's scene is one of them now, and the gallery shows thirteen: unit
versions, every kind of object, the solved U-core, the run over a solved plate
and the Halbach stack joined it, the two solved ones when
magpylib-material-response is installed. Each notebook names what it needs in
its script header, and its example's docs page runs it in molab (#144).

</details>

### Fixed

<details>
<summary>A view no longer flashes blank while it is edited</summary>

Since one renderer draws every view
([#146](https://github.com/magpylib/magpylib-studio/pull/146)), each step of a
drag the engine answers -- a resize by an object's grips most of all -- cleared
the view's canvas, the same size given again, and the whole view flashed blank
till the next frame; so did each step of a resize of the window, the panel or a
sash between panes. The canvas keeps its picture now, and a resized view is
drawn in the frame it is resized in. And dragging a count up -- the coil pair's
turns -- drew each copy a step made in the next colour of magpylib's sequence,
pink, red, green, till the slider was let go: they are their coil's colour from
the first step now
([#153](https://github.com/magpylib/magpylib-studio/pull/153)).

</details>

<details>
<summary>A sweep reads a solved part solved at each value</summary>

`sweep`, and the Field view's plot against a variable, read a solved part -- the
U-core's core -- with the charges solved for the value the scene was at: the
U-core's field at 0, 100 and 200 A read 2.6, 3.3 and 4.0 mT, where it is 0, 3.3
and 6.6. Each value is now set as its slider sets it, solved again, as goal seek
does; a value the scene refuses is left out and listed in `skipped`, where a
magnet it could not draw was left out of the reading, and the plot's title says
how many ([#154](https://github.com/magpylib/magpylib-studio/pull/154)).

</details>

<details>
<summary>A uniform field shown with <code>backend="widget"</code> is its arrow alone</summary>

`magpy.show(magnet, field, backend="widget")` drew a uniform field twice: its
arrow in the view's corner, and the dot magpylib draws for an object with no
shape, at the origin. It is the arrow alone now, as in a session's view and the
studio's panel.

</details>

## [0.14.1]

### Added

<details>
<summary>magpylib's mark at the end of the view's tools</summary>

As Plotly's toolbar ends with its own mark, the view's ends with magpylib's:
"Built with magpylib-studio" under the pointer, and a click opens magpylib's
page on GitHub beside the notebook. A page saved from the view carries it
(#138).

</details>

### Changed

<details>
<summary>A saved page of a run beside variants is about half the size</summary>

A page saved from the view held each mesh's arrays again in every frame of every
variant, with float64 noise in their numbers: `0.08030000000000001` for 0.0803.
It now holds each array once, its coordinates kept to 12 digits and its colour
coordinates to 4 decimals, more than the view draws. The page of
`examples/marimo/run_with_variants.py` carries 0.82 MB of scene where it carried
1.98 MB. A page a script opens weighs a run and variants this way against its
limit too, so it leaves fewer out (#137, #141).

</details>

## [0.14.0]

### Added

<details>
<summary>A run beside variants, solved at every step, on a page too</summary>

A run over a solved face-charge sheet was not solved again at all:
material-response solves one configuration, not a path, and refused. The engine
now solves it at the last step at rest, from the moment a view opens -- a sheet
solved in a notebook for another pose showed that solve until the first edit --
and at each frame's own step as the run plays or scrubs, its field lines with
it. A saved page carries every variant's run, each frame drawn ahead, and plays
any of them with no Python behind it; it carried a run or variants, not both.
While the view writes it, its foot counts how far it has got, and its Cancel
stops it; the run's transport and the variants share that one line, under the
scale bar, and a slide through the variants starts from any of them, with no
click first. The marimo demo is now one notebook per example in
`examples/marimo/`, with a run beside variants among them, and fewer of them:
the Halbach example is one ring, the U-core a core and its coil, and the probes
there and in the coil pair draw their field lines without their pixels (#133).

</details>

### Changed

<details>
<summary>A slider dragged beside a solved plate five times faster</summary>

With field lines on, a solved sheet solved again where it stands keeps its mesh
and changes only its charge, so its field at the points the lines are traced
from is kept as one matrix, built the second time running that mesh is read
there (material-response's `field_matrix`, from 0.10.0): then each step reads it
in under a millisecond, where it took about 50 ms. Single precision, at most 150
MB in all (`fieldlines.MATRIX_MEMORY`, 0 for none); past it, and with
material-response 0.9.3 or earlier, the sheets are read as before. A sensor that
stands still reads what stands still once, and only what moves along its path: a
magnet sliding over a solved plate had the plate read at every one of its steps.
A scene's document is checked a row of numbers at a time, not a number at a
time. A step of the height slider in the solved example takes 25 ms, 128 before,
and its page with its variants is written in 2.9 s, 6.1 before. Beside a magnet
whose polarization changes along its path while it stands in place, the pixels
are read at every step; they were read at one. The agent skill has a reference
for the notebook view: its kinds, field lines, variants and runs, one HTML file
written from a script, and what takes the time (#134, #135).

</details>

## [0.13.0]

### Added

<details>
<summary>A solve studio cannot do again is said out of date, and a run's frames have their own field lines</summary>

A face-charge sheet that keeps no part to solve again from, or a body solved by
`solve_cells`, whose magnet or coil has moved since, is marked solved for
another arrangement in the legend and the scene tree, and `last_edit["stale"]`
names it; put back, the mark goes (closes #89). A run's every step now draws its
own field lines, scrubbed or played, in a notebook and on a saved page, where
they went away off the last step (#129).

</details>

<details>
<summary>A choice picks a structure: <code>choose</code></summary>

`versions = choose(version)` in a scene function, then
`versions.add("v3", ...)`: one document holds every version, and the one the
`version` dropdown has is in the scene, drawn, in the field and in the solves.
An edit made to a version stays while another is shown, and a variant can name a
version. Added, moved or pasted into the switch from the panel, an object goes
into the version shown, which the legend and the scene tree name (#119).

</details>

<details>
<summary>Variants along the foot of the view, and in an exported page</summary>

A scene's variants are a row of toggles along the foot of the notebook view, a
click each, panel open or not, where the variables panel had a dropdown past
four. Drag the pressed one sideways to slide through them, one step to undo. A
page saved with **Export** or `write_html` carries them: the same row, and a
click draws that variant, with its field lines and its solved parts, with no
notebook behind the page. Each is drawn when the page is written; what they
share is stored once. `write_html(path, variants=False)` leaves them out, and a
list of names keeps those (#118).

</details>

### Changed

<details>
<summary>Field lines half as thick</summary>

A field line and its pulses are half as wide as before, so they no longer read
as the wires of a current (#124).

</details>

### Fixed

<details>
<summary>Field lines on a scene with a path, and on a solved face-charge model</summary>

On a scene with a path, field lines failed now and then with "operands could not
be broadcast together": the threads that compute them shared each source, which
magpylib pads in place while it computes (magpylib#1074). Each is now given the
source at the step the view draws, which also computes one step instead of every
one: 16 coils on an 8-step path, about six times faster (#122). On a solved
face-charge model, or with a uniform field, they failed with "buffer source
array is read-only" on scipy before 1.18 (#123).

</details>

<details>
<summary>A solve inside a scene function is refused by name</summary>

Inside a `@scene` function, `solve_face_charge` added its working copies to the
scene, 0.69 T where the solved model gives 0.43 T, and `mesh_all`, `solve_cells`
and `sheet.part` were refused as made outside the function. Each is now refused
with the call's name, and the message says to solve outside the function.
`from_json` inside still works, without its two warnings (#114).

</details>

<details>
<summary>The scale bar stands over a run's transport, crisp</summary>

A run's transport covered the scale bar, which now stands over it, the variants
over both in a live view. At a pixel ratio that is not whole -- VS Code zoomed,
Windows at 125% -- the bar and the applied field's tag had a grey ring round
their halo and a soft name: they are now drawn on whole pixels, blended
premultiplied (#131).

</details>

## [0.12.0]

### Added

<details>
<summary>Uniform fields are sources, any number of them</summary>

A `UniformField` from magpylib-material-response 0.9 is an object in a scene: a
row in the legend, added from **Add Object…**, with `B` and its turn edited in
the object panel, and kept by a saved scene and both scripts. The corner draws
their sum, "B 128 mT (2 fields)", or the sum of those selected. Field lines
include them. An `H_ext` keeps its own arrow until material-response removes it
(#109). Both scripts now write an `H_ext` as a `UniformField` where one field
can say it, with a comment, since material-response drops the attribute after
0.9 (#112).

</details>

<details>
<summary>A solved part follows what you drag</summary>

Drag a magnet beside a part solved by `solve_face_charge`, change a coil's
current or a uniform field, in the panel or a notebook: the part is solved again
at every step, and its charge and the field lines follow, where they used to
stay as they were. One undo takes back the move and its solve. A solve that
takes long waits for the release. Needs magpylib-material-response 0.9.1, whose
sheets keep the part they were solved from, and 0.9.2 for a scene function that
loads a solved model with `from_json`, whose uniform fields 0.9.1 read there as
zero. `examples/ucore_solve_demo.py` shows it, with two uniform fields, and no
solver code of its own any more (#115).

</details>

### Fixed

<details>
<summary>A hidden collection's own traces</summary>

A collection's own `model3d` traces stayed drawn when it was hidden in an
editable view, while the legend said hidden. They now go with it (#111).

</details>

## [0.11.0]

### Added

<details>
<summary>A notebook can solve a part again while you drag</summary>

`SceneWidget.follow_edits` calls a function of the notebook at each edit made in
the view, every step of a drag and of a slider included, and sets what it
returns in that edit's step: one undo takes back the magnet and the solve. With
`apply_face_charge(model, reuse=solved)` from magpylib-material-response 0.8, a
step on the U-core takes 100 ms at level 2, in the python, field lines included.
A new demo, `examples/ucore_solve_demo.py`, shows it (#106).

</details>

## [0.10.0]

### Added

<details>
<summary>The applied field shows in the corner</summary>

A uniform `H_ext` from magpylib-material-response, on an object or a parent
collection, is a magenta arrow through the view's corner with a tag saying how
strong, or that the values differ. A scene keeps it, and both scripts write it,
where it used to be lost (#104).

</details>

<details>
<summary>Solved face-charge sheets in a scene, beside field lines</summary>

A `ChargeSheet` from magpylib-material-response's `apply_face_charge` comes into
a `SceneWidget`, the field lines, a saved scene and both scripts, where it was
left out with "unknown object type None". It is drawn coloured by its charge, as
`magpy.show()` draws it, the sheets of one solve on one scale; it moves and
turns as a whole, and nothing re-solves; field lines stop inside it as at a
magnet. Needs magpylib-material-response 0.7. An object of any other class a
scene cannot hold is left out, said by its label, class and package (#101).

</details>

### Changed

<details>
<summary>Sensor pixels come from magpylib as data, in runs too; needs magpylib 6.1</summary>

Magpylib 6.1 hands the view each sensor's pixels as data -- a position, the
field, a size and a colour each -- instead of a mesh of every arrow, and the
studio now needs it. A run past a probe whose pixels the field colours plays on
its own, its pixels drawn as instances in every step: a 200-step run took 437 ms
to open and was served a frame at a time, and takes 55 ms and 600 KB. A grid of
pixels that read nothing is instances of one cube: 100 × 100 was 7.7 MB, and is
408 KB. A left-handed sensor's arrows point along the field, where they pointed
up to 51° off it (#102).

</details>

### Fixed

<details>
<summary>A ring or a cylinder segment is hatched where it overlaps</summary>

Where a `CylinderSegment` overlaps another magnet, the region they share is
hatched in amber, bore and curves followed, as it is for a cylinder or a cuboid.
It was outlined only, because a segment is not convex. A mesh of another hollow
shape, or a body of very many ring cells, stays outlined only (#103).

</details>

<details>
<summary>A magnet dragged again is drawn where it is let go</summary>

From an object's second drag on, in an editable notebook view, the handles and
the readout went to where it was let go and the magnet stayed where the first
drag had left it, its overlaps as they were. Any kind of object, since 0.8.0
(#103).

</details>

## [0.9.0]

### Added

<details>
<summary>An example gallery, with the notebook's Halbach rings and Helmholtz pair</summary>

**Load Example Scene…** opens a tab of cards, one per example: its picture, in
the light theme or the dark as the editor is, its name and what it shows. Click
one to open it. The first two are the designs of `examples/marimo_demo.py`: the
Halbach rings, with their field lines, in place of the Halbach stack, and a
Helmholtz coil pair whose variants run the currents together or against each
other; the solenoid, which the pair shows twice over, is no longer listed. Both
still load by name, `load_example("halbach")` and `load_example("coil")`.
`npm run gallery` draws the pictures. In the probe placement example the probe
sits over the magnet, where the view sees it, its patch drawn as field arrows.
The Get Started walkthrough is rewritten for the studio as it is now, the
gallery its first step (#94).

</details>

<details>
<summary>⌥ on a legend eye: show only that row, or fade the rest</summary>

Option-click (Alt-click) a row's eye in the legend to show only what the row
holds and hide everything else; Option-click it again to put back what was
hidden before. Hold Option and slide the eye sideways to fade everything else,
the row staying whole -- as a slide without Option fades the row itself. The
eye's tooltip and the key list say so (#93).

</details>

### Changed

<details>
<summary>Sensors and dipoles keep their size on screen as you zoom</summary>

A sensor's axes and a dipole's arrow keep their size on screen as the view zooms
in and out, as the handles keep theirs: 7 % of the view, the size a bare sensor
had in the examples, where `magpy.show()` gives them a tenth of the scene.
`style.size` scales it, and `sizemode="absolute"` makes it metres. Positions and
a sensor's pixels stay as they are. A `size` given without a `sizemode` was
drawn in metres, a 0.3 as 300 mm, and is now read as `magpy.show()` reads it
(#98). The examples' sensors say no size any more; a scene saved from one says
`size: 0.005`, which is now a speck: take it out.

</details>

## [0.8.0]

### Changed

<details>
<summary>The selection is outlined; the pointer marks what it is on</summary>

The 3D view marks what is selected with a bold neon green line round its outline
and a short halo, where it drew every edge in neon green; its faces, whose
colours say the magnetization, are left alone. What the pointer is on is marked
faintly, so a click's target shows before the click. Where two magnets overlap,
the region they share is hatched in amber -- for cuboids, cylinders, spheres,
tetrahedra and meshed cells; a hollow shape such as a ring segment is marked
round only. An overlap blinks twice as it appears; with reduced motion asked
for, it does not. A view left still draws nothing. A view drawn read only counts
a sealed collection's overlap once, where it counted it once for each of its
cells (#90).

</details>

<details>
<summary>A magnet meshed into thousands of cells, with its field lines</summary>

A scene of thousands of objects -- a magnet meshed into cells and solved by
magpylib-material-response -- opens and drags in seconds or less where it took
minutes. Its field lines are computed once and drawn again while the sources
stay as they were: a sensor dragged past the cells and let go costs no new
field. Measured on the U-core of material-response's docs at 5,888 cells, with
field lines: open 47 → 8 s, a scene at rest 39 → 1.3 s, a drag step of the
sensor 5 → 0.7 s. A slider draws again only what its variable moves, from its
first step, and what it left alone stays as drawn when it is let go: a step of
the probe's density sends 110 KB instead of 4.7 MB and takes half a second of
Python instead of four, and letting go 0.7 s instead of 4. Sensors read the
field on four threads, and overlaps are not looked for again while only sensors
move. The field is computed a slice of the sources at a time, on four threads,
and whether a point lies inside a cuboid is answered without magpylib, as it
would answer it. Copying such a body into a view to edit no longer warns that
its cells were made in a loop and should be patterned: only copies of one object
are said to be that, and solved cells are not (#86, #91).

</details>

<details>
<summary>Thousands of magnets turn smoothly</summary>

A scene of many magnets -- a body meshed into cells, or a large array -- draws
its magnets a colouring at a time instead of one by one: orbiting the U-core of
magpylib-material-response's docs at 5,888 cells takes 2.5 ms a frame instead of
15, and with the computer four times slower 11 instead of 68. Selecting or
hiding one of them takes 4 to 15 ms instead of 20 to 30. Each magnet is still
picked, outlined, selected, dragged and played along its path on its own; a
hidden one is not drawn, and a faded one is drawn apart, see-through (#87).

</details>

<details>
<summary>A meshed magnet is one object: a sealed collection</summary>

A collection marked `sealed = True` -- a magnet meshed into cells, as
magpylib-material-response makes one -- is one object: one row in the legend,
its cells counted, picked by a click on any of them, moved and hidden whole. Its
cells are its data, with no ids, steps or variables of their own, and the script
writes them as its parts. It is styled as one magnet is: a property set on it is
set on every cell that has it, one its cells differ in shows as mixed, and a
reset gives each cell its own back. On the U-core of material-response's docs at
5,888 cells, a drag of the probe sends 113 KB a step instead of 1,963, and
orbiting with the whole body selected takes 10 ms a frame instead of 155 with
the computer four times slower. Any large selection is now outlined as one,
sealed or not, and sliding a variable only a sensor follows -- its pixels'
density -- no longer computes the field of the sources again (#88).

</details>

<details>
<summary>A pulse round the view while Python works</summary>

When the view waits on Python for longer than a third of a second -- a drag past
thousands of cells, a slider that builds the scene again -- a pulse of current
runs round the view's edge in the theme's accent colour, until the view has
caught up. The wait counts from when the slider moved, not from when its value
went out, so a slider or a drag that falls behind the pointer shows it once, for
as long as it is behind. Past four seconds the view says Python has not answered
and goes on waiting, the pulse still running: a slider or a drag holds its next
value back instead of queueing it behind the one Python is still working on. A
drag answered at pointer rate never shows it (#88, #91).

</details>

## [0.7.2]

### Changed

<details>
<summary>The view cube: small axes at rest, the cube on hover, a smooth turn</summary>

The corner of the 3D view now shows only small x, y and z arrows, in the move
handles' colours, until the pointer reaches it. Then it grows, and a rounded
cube comes up round the arrows; the face, edge or corner a click would look from
is lit in the focus colour. A click turns the view there over 0.4 s, as the 1, 3
and 7 keys now do, where it jumped; with reduced motion asked for, it still
jumps. The scale bar moves to the middle of the view's foot, low beside the
arrows. A view first looks from where matplotlib's does, 30 degrees up and -60
round: +x runs down to the right and +y up to the right, as in magpylib's other
backends (#79). The arrows say which way they point: an arrow coming toward you
ends in a larger head and name, and one going away fades (#81).

</details>

### Fixed

<details>
<summary>A script whose object has a custom 3D model opens</summary>

Opening a script failed when one of its objects had a `model3d` trace, saying
only that the script "ended its process before it handed back a scene". The
trace now comes across as data: drawn in the 3D view, saved with the scene and
written into the script tab, and a scene function keeps it too, where it was
dropped. A trace made when `show()` runs (`updatefunc`) is code a scene cannot
hold: it is left out, and the import names the object (#77).

</details>

<details>
<summary>The pencil keeps the scene in view</summary>

Pressing the pencil on a view of a cell's objects -- `SceneWidget(magnet)` or
`magpy.show(magnet, backend="widget")` -- left an empty view with a scale bar of
"20 m": the objects, drawn in the millimetres magpylib picked, came back from
the session in metres, and the camera stayed where it was, a thousand times too
far out. The camera now follows a scene that comes in another unit, which a
reactive notebook's `view.update` can also bring. A view made by `magpy.show`
names the objects by the cell's variables, as `SceneWidget` does, so the pencil
copies `magnet` and `sensor` rather than `obj` and `obj_2`. When Python cannot
copy the objects into a session, the pencil, or the field lines' eye, is put
back and the view says why, where it said "Editing" over a scene nothing could
edit (#78).

</details>

<details>
<summary>A sensor's field lines select it</summary>

With a sensor's pixels hidden from the legend, nothing of it could be clicked
but its axes, a few millimetres across, so there was no way to put the handles
on it and move it. A click on one of its field lines now selects the sensor.
Where a magnet is behind the line, the magnet takes the click, as it does
through a faded object (#80).

</details>

## [0.7.1]

### Fixed

<details>
<summary>Views drawn once, and in the right colours</summary>

A cell run again no longer shows its view dark for a frame: a renderer already
loaded drew the scene before the view was on the page, with nothing behind it to
take colours from, then drew it all again in the page's. The view now waits to
be placed and is drawn once (1000 cuboids in JupyterLab: 324 → 262 ms to the
finished picture). A Jupyter kernel's first view no longer imports marimo, where
it is installed, to find out marimo is not running it (~130 ms) (#72). A part
with no polarization -- a soft part before magpylib-material-response solves it
-- is drawn in its colour scale's neutral middle, as plotly draws it, rather
than the south pole's green (#74).

</details>

## [0.7.0]

### Added

<details>
<summary>A colour bar for a sensor's field colours</summary>

A sensor whose pixels the field colours gets a colour bar down the view's right
edge, joined to the editing column while that is out: its colormap from the
least to the most it reads, named for the sensor and its field (`bore · |B|`),
wider under the pointer, which it says the field at, beside the range in force
in the scene's field unit. Two handles, there while the pointer is, cut a range
from it: the colormap stretches over the cut, past either end the field takes
that end's colour, on the pixels and the field lines alike. Drag a handle, the
band between them to move both, click the bar to bring the nearer handle there,
double-click to take the cut away. A click on a value types one, in the scene's
unit or another, and may reach past what the sensor reads, to colour two scenes
on one scale: the bar then reaches the cut, and marks where what the sensor
reads ends; a focused handle takes the arrow keys. The cut's ends are said
beside its handles. With several such sensors the arrows under the bar show the
next one's bar, or the switch beside them gives those on one colormap one scale,
one bar standing for them all, so their colours compare however many there are;
and a picture of the view carries the bar as it carries the scale bar. The cut
is a view setting, `view.color_range`, kept by a saved page. The selected
sensor's bar shows, else the first's; while a run plays, or shows a step other
than the one its scene draws, the bar steps aside, as the steps are in
magpylib's colours. A view of a cell's own objects has the bar too, with or
without field lines: its sensors' pixels are drawn as an editable view's are,
their parts listed beneath them; `magpy.show(..., backend=...)` hands its
backend each sensor's pixels drawn into the sensor, and has none (#70).

</details>

<details>
<summary>Currents and field lines flow</summary>

Every current shows its current flowing, in place of its arrows: pulses run
along a Circle's or a Polyline's wire, down a TriangleStrip and over a
TriangleSheet, the way the current runs, in the notebook widget and the VS Code
panel, whether a run plays or not. A sensor's field lines flow too, the way the
field points. They rest while the view is off screen and stand still for whoever
asks the system for less motion. Arrows asked for in a style stay. The flow
button among the view's tools, shown where something flows, or
`SceneWidget(..., flow=False)`, puts the pulses away and the arrows back, and
stands the field lines still, which an export keeps (#63, #65).

</details>

<details>
<summary>A view that opens with its variables, and plays its paths</summary>

`SceneWidget(..., open_panel="variables")` opens an editable view with its
variables docked beside it, and `"object"` with the selection's properties. An
editable view of a scene with paths plays them, each step served by its session,
and a saved page carries them (#63).

</details>

<details>
<summary>Field lines through a sensor's pixels, following a drag (prototype)</summary>

A sensor whose pixels read B or H can draw the field's lines through them: the
eye on its field lines in the legend, `SceneWidget(..., field_lines=True)` or
`set_field_lines` on the session. The legend lists such a sensor's parts beneath
it, its axes, its pixels and its field lines, each saying the field it shows,
and hides and fades each apart (#65). In a plane of the field's symmetry the
lines keep to it, elsewhere they run in 3D, and they stop at magnets: they show
the field in the air, coloured as the sensor's arrows are. They follow a drag,
are saved with the scene and undone like an edit, and a saved page carries them.
In the notebook widget and the VS Code panel alike (#46). The field is computed
a slice of the grid at a time, so a meshed body of a thousand cells takes 0.6 GB
instead of 8 (#64).

</details>

<details>
<summary>Spread a sensor's pixels with the handles</summary>

R now resizes a Sensor with pixels: it spreads the pixel array about its centre,
the pixels and the sensor's axes keeping their size. A grid written over a
variable, such as its density, is stretched as that formula, so the variable
still decides it. The engine draws it as the drag goes. A sensor with one pixel,
or more than 256, keeps the Inspector (#59).

</details>

<details>
<summary>Resize by a handle on each face, and move single points</summary>

R shows a handle on each face of a Cuboid, a Cylinder or a CylinderSegment, and
on the rim of a Sphere or a current Circle, standing out of what it moves. A
face moves alone, the one opposite staying put; with ⌥ both move and the
position stays. A segment's radii and angles have handles too. A Tetrahedron, a
small TriangularMesh, a Triangle, a Polyline, a TriangleStrip, a TriangleSheet
or a Sensor's pixels shows a dot on each of its points, where they are numbers
and not a formula: pointed at, one gets the move handles, and dragged by the dot
or an arrow, that point alone moves; ⌘/ctrl-click picks several, which then move
together. Polylines, triangle strips and sheets and Triangles now resize as a
whole as well, and a flat shape's resize has no handle across its plane. The
readout shows a segment's angles in degrees (#59, #60).

</details>

<details>
<summary>Snap onto other objects, and edit points further</summary>

Hold ⇧ while dragging and what is dragged lands on what is near it, exactly: a
point on another object's corner, a face where it touches the next object, a
whole object corner to corner. A point held shows where it is in the readout, to
type over. A wire gains a point at the faint dot in a segment's middle and loses
one to Delete. Points picked with ⌘/ctrl-click, or with a box dragged with ⌥,
move with W, turn with E and scale with R, together. Esc during a drag takes it
back. Each box in the readout has its unit after it, and a triangle, a current
sheet and a strip have icons of their own (#62).

</details>

### Changed

<details>
<summary>The properties panel easier to read</summary>

The style tree lists the label, colour and opacity first, then the groups of the
object's own kind, then those every object shares, each group's `show` on top,
an open group's rows on a guide line. The rows line up in one column with a
hairline between them; a property the scene sets is marked by a bar where it was
a bold name; a bounded number's slider takes the row and steps by a tenth of its
range; and an unset colour's swatch shows the colour the object is drawn in, not
black (#63).

</details>

<details>
<summary>A drag sends only what it moves</summary>

Past its first step, a drag draws and sends only the objects it moves and the
sensors whose arrows read the field; the rest of the scene stays as the view
drew it, and is drawn whole again when the drag ends. Whether two magnets
overlap is decided once per pair while neither moves. A drag of 96 magnets in
marimo went from 18 to 24 scenes a second, and the demo with field lines from 53
to 59, its frame rate (#58).

</details>

<details>
<summary>Faster on a slow machine</summary>

A sensor dragged past magnets that stand still keeps their field, computed once
on a grid fixed in the world, and its lines are traced from where its pixels are
now; and a drag's later steps set the pose on the objects themselves rather than
building the scene's document again, unless the object is a pattern's source. A
sensor drag of the Halbach demo went from 34 to 3 ms a step in python. Without a
GPU the flow draws some twenty frames a second instead of sixty, and none while
a handle is held: a page at rest on a machine four times slower than a laptop's
went from 49 to 26 % busy. The graduated box's labels are made only while it
shows, which took a third off every redraw (#68, #70).

</details>

### Fixed

<details>
<summary>Smaller things the view drew wrong</summary>

Faces a hair apart -- a sheet's streams on it, an outline on a face -- no longer
fight: the view's clipping follows the camera rather than being set once at a
five-thousandth of the way in. A path drawn in millimetres is told from the
object on it, a path marker of size 0 is not drawn at the default size, and a
document's field lines come back when its run ends. Framing fits the objects
themselves rather than a sphere round them all, so a ring of magnets fills the
view instead of sitting small in the middle of it (#63). A faded sensor's field
lines no longer fade further at every step of a drag, nor fade every other
sensor's, and a line behind another shows through it. A dragged sensor whose
pixels read the field no longer jumps back toward where the drag began while a
slow kernel answers: each answer is drawn where the handles hold it (#65). On a
slower machine a drag no longer stops redrawing what it moves -- the field
lines, a sensor's arrows -- once two redraws pass 8 ms: they come as often as
what they cost allows, a third of the time at most, and only a scene whose
redraw freezes the drag for 100 ms stops until the release (#67). A drag of
several objects at once no longer adds a pose of each to the scene's log, and
its script, at every step; and a sensor's arrows in a weak field, a microtesla
or less, point the way it does. A run with field lines no longer draws its last
step over and over, a hundred and sixty times a second, for as long as the page
is open; and an editable view of a run opens on its last step, the one its scene
draws, its counter saying so (#70).

</details>

<details>
<summary>A triangle magnetized through it, one colour a face</summary>

A Triangle magnetized along its normal was drawn striped red and green: magpylib
draws it as two copies a hair apart, and the view drew them in one plane. It is
one triangle now, its north face one colour and its south the other (#63).

</details>

<details>
<summary>Colours as magpylib gives them, and kept through a drag</summary>

An editable view drew every object in one colour, as the one collection its
session keeps them in: each now has the colour `magpy.show` gives it, as in a
read-only view. And dragging a coil drew its loops in several colours until the
release: they keep the colour they had (#63).

</details>

<details>
<summary>The field map of a scene that moves</summary>

The field map failed for a scene whose magnets move along a path: it maps the
path's last step now, as the map over a moving sensor does, and says which
(#63).

</details>

<details>
<summary>An aim let go after a pause is its own undo step</summary>

Aiming a polarization, or resizing a patterned source, then pausing before
letting go sent nothing at the release: the drag stayed open, and the edits
after it joined its undo step (#59).

</details>

<details>
<summary>The overlap count shows in Safari</summary>

Safari 26 drew the legend's overlap header as its warning triangle alone: no
count, no line under it, no buttons.

</details>

## [0.6.0]

### Added

<details>
<summary>Magnets that overlap are found and marked as you edit</summary>

magpylib adds the magnetizations of two magnets where they overlap, so a magnet
pushed into its neighbour gives a field that looks right and is wrong. The view
now finds such pairs, while a magnet is still being dragged, and says so: an
amber outline in the 3D view, a warning on the object's row in the legend and in
the Objects tree, and above the legend the number of pairs, a click looking at
each in turn. Touching is not overlapping, so Halbach rings, stacks and a shaft
in its bore are left alone. An overlap meant as a cut-out is marked once and no
longer warned about; it stays in the scene's file. The legend says how deep an
overlap goes and, with two objects selected, how far apart they are; a run
outlines what overlaps at each of its steps. From code: `get_overlaps`,
`get_gap` and `set_overlap_intended` on the session (#47).

</details>

<details>
<summary>Fade an object from the legend, to see what is inside it</summary>

Press an object's eye in the view's legend and slide sideways: left fades it,
right brings it back, and a click still hides it. A thin bar under the row shows
how far while you slide. A click in the view goes through what is faded, so the
sensor inside a faded Halbach ring can be picked. It changes the view, not the
scene: nothing is saved or undone, and the scene's opacity stays the
Inspector's. In a notebook it is the widget's `faded`, beside `hidden` (#52).

</details>

### Changed

<details>
<summary>The view cube is the default scale</summary>

A view now says its scale with the view cube and a scale bar in its corner, in a
notebook and in the VS Code panel alike, rather than with the graduated box
round the scene. The axes button goes round the cube, the box and none, in that
order. `axes="box"` still asks for the box, and a page saved with a choice keeps
it (#49).

</details>

<details>
<summary>The engine needs magpylib 6</summary>

`pip install magpylib-studio` now brings magpylib 6, and nothing needs
installing from magpylib's git any more. What kept the engine working on 5.2 is
gone: the style shim and its copy of the style schema, the check that turned the
3D view off without the display-backend API, and the panel falling back to the
chart when it did. Nothing a scene file or a script holds changes (#49).

</details>

<details>
<summary>Dragging redraws faster</summary>

Every step of a drag rebuilds the scene, and the view used to throw away each
mesh's material with it, which had the browser compile its shaders anew on the
next step: about seven programs, 14 ms of a frame on an M4 Pro. The materials
now stay, so drawing a step costs about 2 ms instead of 15, in the notebook
widget and the VS Code view alike. The picture is unchanged (#44).

The engine also builds the next step's scene while the view draws the last one,
where it used to wait: a step a little longer than a frame cost two. The marimo
demo now gets 58 scenes a second during a drag where it got 52 (#55).

</details>

## [0.5.1]

### Changed

<details>
<summary>Dragging keeps up better where a sensor draws the field</summary>

While you drag, the arrows a sensor draws are worked out again at every step,
and a step now costs less: it makes one trip through VS Code's extension host
instead of two, and magpylib reads the arrows' field once instead of three
times. In the turning-magnet example, the engine's part of a step went from
about 12 ms to about 5 ms on an M4. Reading the field once needs magpylib's main
branch (#43).

</details>

### Fixed

<details>
<summary>Magnets coloured by name, and sensor pixels that read nothing</summary>

A magnet whose colours were given by name, such as
`style_magnetization_color_north="red"`, stopped the 3D view from drawing.
Sensor pixels that read no field are drawn grey, as magpylib draws them: they
were black when no pixel read anything, and top-of-scale yellow beside one that
did, which also lost its size under log scaling (#40).

</details>

## [0.5.0]

### Added

<details>
<summary>A view cube and a scale bar, in place of the box</summary>

The axes button in the view's tools goes round three ways to show the scale: the
graduated box, as before; a view cube in the corner with a scale bar beside it;
and none. Click a face, an edge or a corner of the cube to look from there, and
drag it to orbit. The bar is a round length in the unit that reads best — 1 mm,
not 0.001 m — exact in a parallel view and at the orbit centre in perspective,
and the picture a view saves keeps it. The box's numbers read the same way: a
scene two centimetres across is ticked in millimetres. From code, `axes="box"`,
`"cube"` or `"none"`; `True` and `False` still mean the box and none.

</details>

<details>
<summary>Several scenes at once, each in a tab of its own</summary>

A `.magpy.json` opens in its own tab, with its own undo, unsaved dot and script
tab. New Scene, Load Example and Import Script open a new tab instead of
replacing the scene that is open. In the side bar, **Objects** shows the objects
of the scene in front. When a second opens, **Open Scenes** lists them above it,
as Source Control's Repositories do, and Objects shows the ones picked there
(Cmd-click picks several); the side bar's views menu shows or hides it. The
Variables, Inspector and Undo views follow the scene in front.

</details>

<details>
<summary>Copy, cut and drag objects between scenes</summary>

Paste an object into another scene, or drag it onto that scene in the side bar,
and it arrives as a copy where it stood, with the variables it uses: a name the
scene already has comes in renamed (`radius` as `radius_2`), so the copy never
moves with the other scene's slider. Cut and Paste moves it, and one undo where
it landed puts it back. A copy taken before its scene closed still pastes.

</details>

<details>
<summary>A scene's file is watched</summary>

A change made elsewhere — git, another editor, an agent — comes into the tab as
one undo step. Renaming or moving the file in the Explorer keeps its unsaved
changes and its undo.

</details>

<details>
<summary>Unsaved work survives a crash</summary>

Unsaved changes VS Code did not bring back after a crash are offered back. If
the engine stops, every scene comes back as it was a second after its last edit.
A script -- the script tab's save, Open in Magpylib Studio -- runs in a process
of its own, so one that never returns or ends its process takes only that with
it; it is stopped after five minutes (`magpylib-studio.scriptTimeout`). When the
engine has not answered for 30 s, the studio says so and offers **Restart
Engine**, which is also in the Command Palette.

</details>

<details>
<summary>The 3D view in a notebook</summary>

`SceneWidget(objects)` from `magpylib_studio.widget`, or
`magpy.show(..., backend="widget")`, draws the studio's view in a Jupyter,
marimo, VS Code or Colab cell, with its legend, keys, animation and export to
HTML or PNG. Install with `pip install "magpylib-studio[widget]"`; it needs
magpylib's main branch.

</details>

<details>
<summary>Editing in a notebook</summary>

`SceneWidget(..., editable=True)` gives the view its editing handles, undo,
`save()` and `to_script()`, without the extension. The pencil among the view's
tools turns editing on; `editable="never"` is a view for looking only. A scene
with variables gets a sliders panel, and its `variables` trait can be read, set
or linked from a cell. `reset()` takes every edit back in one undoable step.
`SceneWidget(ring)` takes a scene function directly.

</details>

<details>
<summary>Writing a scene in code</summary>

A scene is a plain magpylib function marked `@scene`: its parameters are the
variables (bounds and kinds in `Annotated[...]`: `Length`, `Angle`, `Count`) and
its body is magpylib. Called, it is plain magpylib; `.build()` makes it a studio
scene. The studio's own steps — `derived`, `duplicate_around`,
`duplicate_along`, `mirror`, `place`, `sampled`, `grid`, `hide`, `unhide`,
`remove`, `TriangularMesh.from_file` and the like — are one step each, and an
object's id is the variable it is assigned to (`r1 = magpy.magnet.Cuboid(...)`),
else its `style_label`. A call the scene cannot take fails at its line and says
why. **Open in Magpylib Studio** on such a script opens its scene, and
`to_builder_script()` writes any scene back as a function.

</details>

<details>
<summary>Variants: named sets of values</summary>

A scene keeps named sets of values for its variables: `@scene(variants={...})`
in code, `view.save_variant(name)` in a notebook, or the Variables view's menu
(Save as Variant, Save Over, Rename, Delete). The variables panel shows a toggle
per variant, and one press sets them all as one undo step. Variants are saved in
the `.magpy.json`.

</details>

<details>
<summary>Units: lengths in mm, fields in mT</summary>

A variable can say what it measures — length, angle, field, current — and every
box reads a unit when one is typed: `20 mm`, `2 cm`, `5°`. **Units…** (the ruler
on the Variables view) shows lengths in mm, cm or µm and fields in mT or µT in
the Inspector, the steps, the field maps and the plots, and a bare number then
means that unit. The file stays in metres and tesla, so nothing saved changes.

</details>

<details>
<summary>The Variables and Object panels beside the view</summary>

Both panels dock in a column beside the view (`V`, `O`), or below it when the
view is narrow. The Object panel shows the selection's parameters, pose and
style in the scene's units; a value can be `12`, `1.5 cm` or a variable's name.
↺ puts back variables a drag took over, or resets a style. In a notebook,
`view.panel("variables")` and `view.panel("object")` place them anywhere. The
studio's Variables view and Inspector are these same panels.

</details>

<details>
<summary>A script's figures use the new view</summary>

`magpy.show(..., backend="studio")`, or any `magpy.show()` with **Draw scripts
here** on, draws the notebook widget: legend, tools and keys. `animation=True`
plays in the panel. A re-run keeps what you hid, the theme and the camera. Needs
magpylib's main branch.

</details>

<details>
<summary>Typing a new name makes a variable</summary>

Type a name the scene does not have into the Inspector or the drag readout, and
it becomes a variable at the value it replaced, in one undo step. The status bar
says what was made.

</details>

<details>
<summary>Drag a whole collection</summary>

Select a collection in the tree or the legend, or press C on something inside
it, and a drag moves and turns the whole collection as one edit.

</details>

<details>
<summary>A pattern's copies shown as a family</summary>

With a pattern's source selected, the source is outlined in full and its copies
faintly, with a dashed line through them. A style set on the source reaches the
copies at once.

</details>

<details>
<summary>The view's tools in groups, and W E R P</summary>

The tools are grouped: the camera, what is shown, the pencil, export, the
window. On a view that offers the pencil, `W`, `E`, `R` or `P` put the handles
out in that mode.

</details>

<details>
<summary>Several values in one step</summary>

`view.variables = {...}` sets everything it changes together: one rebuild
instead of one per value, checked as the combination it makes.

</details>

<details>
<summary>Imports name the variables they flattened</summary>

Importing plain magpylib now names the variables it turned into numbers, where
it used to say nothing.

</details>

<details>
<summary>Faster dragging in notebooks</summary>

A slider's or a handle's frame asks for the scene in one message instead of two:
half the wait per frame on a notebook host where every message costs, marimo
most of all.

</details>

<details>
<summary>An Agent Skill for coding agents</summary>

The package carries a skill that teaches coding agents to write scenes as
functions, read the field and sweep a variable. `uvx library-skills` links it
into a project.

</details>

### Changed

<details>
<summary>A scene is a VS Code document</summary>

Save, Save As, Revert and the question on closing a tab with unsaved changes are
VS Code's own. An example opens in a preview tab named after it, with nothing
unsaved: the next example takes its place, and the first edit keeps it. The one
scene an older version remembered opens once as a tab.

</details>

<details>
<summary>The script tab is the scene as a function, and saving applies it</summary>

**Edit Python Script** shows the scene as a `@scene` function; saving replaces
the scene with what it builds, as one undo step that keeps variables, formulas
and patterns. A script that fails, or that would change more than you edited, is
refused with the line why. If the scene changed since the tab was written, the
save asks first. Auto-save does not apply the tab. **Export as Scene Script…**
writes the function to a file.

</details>

<details>
<summary>One 3D view, the same everywhere</summary>

The studio's 3D view is the notebook widget, with the same controls and keys:
tools at the top right, editing handles with undo and redo down the right edge,
the numbers a drag changes at the bottom left (typeable), a key list, and a play
bar for paths. Chart mode and Animate sit beneath the view. Hiding objects (H,
⇧H, the legend's eye) is one undo step.

</details>

<details>
<summary>The legend says what each row is</summary>

Each row shows its kind's icon in the object's colour. A collection counts what
is drawn under it, pattern copies included, and a pattern's source shows how
many it stands for (`×10`).

</details>

<details>
<summary>A clearer selection outline</summary>

A selection is outlined in bright green along the object's own edges, its path
apart, instead of a thin blue box round everything. A selected collection
includes its pattern copies, for the outline and for `F`.

</details>

<details>
<summary>Undo starts where the scene opened</summary>

Opening a scene, a script or an example is where its history begins: the first
undo takes back the first edit, never the whole scene.

</details>

<details>
<summary>Needs VS Code 1.109 or later</summary>

Earlier versions left the old tab marked unsaved after Save As, and after an
untitled scene's first save.

</details>

<details>
<summary>Update the engine with the extension</summary>

An engine from before several scenes, or newer than the extension understands,
is refused with a message. **Install the Engine** now upgrades one already
installed.

</details>

<details>
<summary>Sensors in scenes written in code are drawn at 5 mm</summary>

A sensor or dipole with no size set used to be drawn a metre across in a scene
written in code. It is 5 mm now, and a size its style gives is kept.

</details>

<details>
<summary>An idle 3D view leaves the GPU alone</summary>

The view draws only when something in it changes, instead of every frame.

</details>

### Removed

<details>
<summary>The Copilot Chat tools</summary>

`#magpyAdd` and the rest are gone. A coding agent writes the scene as a function
instead, taught by the Agent Skill, and **Open in Magpylib Studio** opens what
it wrote.

</details>

<details>
<summary>Parsing scripts back into the scene</summary>

Saving the script tab no longer parses arbitrary code into the scene; it applies
a scene function. Plain magpylib comes in through **Open in Magpylib Studio**.

</details>

### Fixed

<details>
<summary>A scene file can only name the classes a scene holds</summary>

Opening a scene turned each object's `type` into a callable by walking
magpylib's attributes, so a crafted `.magpy.json` could name, and have the
studio call, any function reachable from magpylib. Types now come from a fixed
list of the classes a scene supports; any other is refused before anything is
called, and the rest of the scene opens (#34).

</details>

<details>
<summary>Cmd/Ctrl+Z in a text box undoes the typing</summary>

It undid the scene instead, and Shift+Cmd/Ctrl+Z redid it, in the studio's
panels and in VS Code's own boxes.

</details>

<details>
<summary>Install the Engine says when there is no Python</summary>

On a machine without Python it failed with "spawn python3 ENOENT". It now says
to install Python 3.11 or newer, or uv, which the button then uses.

</details>

<details>
<summary>A box's values are split at commas</summary>

`0, 0, gap * 2` and `radius * cos(tau * turns * t)` are read as written; they
used to be split at their spaces and refused.

</details>

<details>
<summary>A copy in a turned group stands where the object stands</summary>

A copy of any magnet of the Halbach's second ring stood where it would be had
the ring never turned.

</details>

<details>
<summary>Objects that shared an id are kept apart</summary>

Removing an object and adding another under its id left both under that id: a
copy could copy the removed one, and an edit could land on it.

</details>

<details>
<summary>Undo after Save As keeps mesh paths</summary>

After Save As into another folder, an undo brought back mesh paths meaning the
old folder, and the mesh broke.

</details>

<details>
<summary>A path stays put when its object turns or resizes</summary>

Turning or resizing an object on a path with the handles dragged the path along,
and it jumped back on release.

</details>

<details>
<summary>A sensor's reading follows a drag</summary>

A sensor that colours its pixels or draws arrows showed the field from where a
drag began until the drag ended.

</details>

<details>
<summary>A click on a handle leaves undo alone</summary>

A handle clicked and let go without moving left an undo group open, and the next
edit anywhere was folded into it.

</details>

<details>
<summary>Dragging several objects is all or nothing</summary>

When the engine refused part of a drag of several objects, the others moved
anyway, and the message said only "undefined".

</details>

<details>
<summary>↺ puts a variable's expression back</summary>

A resize, an aim or a number typed over a value written with a variable left no
way back but undo. The expression is kept now, and ↺ in the Variables panel
restores it.

</details>

<details>
<summary>The 2D arrow symbol draws</summary>

A sensor switched to the 2D `arrow` symbol failed to draw.

</details>

<details>
<summary>No white halo round the logo on dark themes</summary>

The logo on a scene's tab had a white outline on dark themes; they now get a
version drawn light.

</details>

## [0.4.1]

A maintenance release, with no changes you would notice.

## [0.4.0]

### Added

<details>
<summary>Triangular meshes: magnets shaped like the part</summary>

**Add Object… → Triangular mesh** reads an STL (built in; OBJ, PLY and others
with pyvista) or takes the convex hull of a point cloud. The import asks the
file's units and shows the size each answer gives. The scene records the file,
not its vertices, and says when the file has moved or changed. A mesh that is
open, disconnected or self-intersecting is flagged in the tree, the Inspector
and the field view; inside-out faces are turned round and counted.

</details>

<details>
<summary>The 3D view can be worked in</summary>

Click an object to select it, Cmd-click to add to the selection, and drag the
handles to move (`W`), turn (`E`), resize (`R`) or aim a polarization (`P`).
`X`/`Y`/`Z` hold a drag to an axis, `L` uses the object's own axes, `S` snaps. A
drag is one undo step.

</details>

<details>
<summary>A script's own show() draws in VS Code</summary>

`magpy.show(..., backend="studio")` opens a panel beside the editor, and with
**Draw scripts here** on (the default; it can be turned off) so does a plain
`magpy.show()`. A re-run updates the panels; a badge says when the script was
saved since it drew. **Open in Magpylib Studio** opens the script's scene for
editing.

</details>

<details>
<summary>New examples: one formula, many solids; placement tolerance</summary>

A superellipsoid magnet whose two roundness sliders make a block, cylinder,
sphere, rounded disc or octahedron, matching magpylib's exact field within 0.2%
where it has one. "Field on a plane" is now a probe under a magnet, showing what
a placement tolerance costs in field variation.

</details>

<details>
<summary>Paths play</summary>

A play button, a scrubber and `space` run the paths. Each frame is the scene
computed at that step, and a run lasts magpylib's animation time, five seconds
by default.

</details>

<details>
<summary>A box that shows the scale</summary>

A graduated box at the scene's extent, with magpylib's axis names and units,
says what scale the scene is at.

</details>

<details>
<summary>Navigation keys</summary>

`F` frames the selection and `Home` everything; `1`, `3` and `7` look down the
axes; `5` switches to a parallel projection; `Tab` walks the objects; `H` hides
one and `⇧H` shows it alone.

</details>

<details>
<summary>Sliders move the scene while you drag</summary>

Variable sliders redraw the scene during the drag, not only on release, and the
whole drag is still one undo step.

</details>

<details>
<summary>Close Scene</summary>

On the Scene view's title bar, beside undo, redo and save. Closing also shuts
the 3D and field views.

</details>

### Changed

<details>
<summary>The 3D view is a scene graph</summary>

It draws with three.js, so objects can be clicked and dragged. The Plotly chart
is one button away, read only, and Animate belongs to it.

</details>

<details>
<summary>Examples sized like real magnets</summary>

The example scenes are in millimetres, not metres, so their fields read in tens
to hundreds of millitesla, and their sensors are the size of a Hall probe.

</details>

<details>
<summary>The magnet array stacks</summary>

A third count, `nz`, stacks the array. It starts at 1, so the scene opens as
before.

</details>

<details>
<summary>Field maps fit the scene</summary>

A field map's plane and a new pixel grid are sized from the objects, instead of
a fixed 2.4 m square.

</details>

### Fixed

<details>
<summary>Inspector edits count as edits</summary>

Typing into the Inspector updated the 3D view and the tree only: the field, the
script and `scene.json` lagged behind, and the unsaved mark and the crash backup
were skipped.

</details>

<details>
<summary>A drag that ends where it began leaves no step</summary>

It left a step that undid to the same scene, and cleared redo.

</details>

<details>
<summary>Sliders redraw during the drag on any scene</summary>

On a fast scene the redraw kept being pushed back until the drag ended. A drag
now redraws once per frame, as fast as the scene allows.

</details>

<details>
<summary>The helical winding example draws</summary>

Its 3D view was empty: the gaps in its trace broke the message carrying it.

</details>

## [0.3.1]

### Fixed

<details>
<summary>Numbers sent as text are numbers</summary>

A `"10"` from a caller became a string variable, so `n * 2` gave `"1010"`. Bare
numerals are read as numbers now.

</details>

<details>
<summary>A name used in arithmetic says so</summary>

A variable holding `"z"` in a sum now says so, instead of giving `"zz"`.

</details>

<details>
<summary>Running an edited script keeps the variables</summary>

Adding a `for` loop to the generated script dropped every variable; they are
carried across now.

</details>

<details>
<summary>Chat batches take every step</summary>

`remove_variable`, `duplicate_along` and `mirror` could not be batched from
chat.

</details>

<details>
<summary>Clearing the scene says it clears the variables</summary>

It always did; now it says so.

</details>

## [0.3.0]

### Added

<details>
<summary>Rename a variable</summary>

Under `⋯` in the Variables panel. Every formula that uses it is rewritten, so
the scene is unchanged and the limits follow the name.

</details>

<details>
<summary>Scripts keep the variables' limits</summary>

Each variable's line carries its limits as a comment
(`n = 10  # 2 to 60, slider 4 to 20, whole`), read back when the script is
imported.

</details>

### Changed

<details>
<summary>A menu for a variable's settings</summary>

`⋯` on a variable opens a menu of its name, range, kind and limits, each showing
what it holds, instead of a three-step wizard.

</details>

### Fixed

<details>
<summary>Every object shows its steps</summary>

Only collections showed the steps that built them; a magnet's own history was
there but unreachable.

</details>

<details>
<summary>A deleted object's history stays</summary>

It shows under a dimmed row saying why the object is missing: deleted, rolled
back past, or no longer built.

</details>

<details>
<summary>Move Step Later stops at "created"</summary>

Moving a create step later is refused, instead of leaving the object gone and
its history broken.

</details>

<details>
<summary>Pattern and mirror steps have icons</summary>

They showed the generic dot.

</details>

## [0.2.0]

### Added

<details>
<summary>Paths and curves as formulas</summary>

Move By… and Rotate… offer an even spread (`np.linspace`), a step repeated
(`np.arange`), custom points, or a formula in `t`. A run of points — a path, a
polyline's vertices — can be a formula whose count is a variable, so a helix's
resolution is a slider. The script writes the matching numpy call.

</details>

<details>
<summary>A helical winding example</summary>

One wire as a formula: the case no pattern can make.

</details>

<details>
<summary>Polyline vertices in an editor</summary>

Add Object… takes a polyline's vertices one point per line, and catches a wrong
count before the editor closes.

</details>

### Changed

<details>
<summary>Document format version 2</summary>

Older releases refuse scenes saved by this one with a message, instead of
opening them half-empty. Older scenes open as before.

</details>

<details>
<summary>Add Object… shows the shapes</summary>

Each entry shows the icon the tree will use, says what the shape is for, and
names its magpylib class, which the filter matches.

</details>

<details>
<summary>Chat reads cost fewer tokens</summary>

A pattern's copies are counted instead of listed, and field results are rounded
to six significant figures without echoing the points sent.

</details>

### Fixed

<details>
<summary>Paths export as the call that made them</summary>

A moved path came back as hundreds of numbers; it is written as
`move(np.linspace(...))` again, and so is a run of points in a parameter.

</details>

<details>
<summary>Paths start where the object is</summary>

A path from Move By… or Rotate… left out its starting pose, and could begin on a
repeated frame. The prompt now asks **Start over** or **Continue**.

</details>

<details>
<summary>Exported scripts import their maths</summary>

An expression using `sqrt`, `cos`, `pi` or `tau` exported a script that failed
with `NameError`.

</details>

<details>
<summary>Imports say what they flattened</summary>

A script's loop of eight current loops became eight objects without a word; the
import now says so.

</details>

## [0.1.3]

### Fixed

<details>
<summary>The Inspector shows full numbers</summary>

It dropped digits (2.5 read "2."), and an edit could save the rounded values
back.

</details>

<details>
<summary>No more "currently NaN"</summary>

A pattern step's expression no longer reads as NaN; the real value shows where
the engine has one.

</details>

<details>
<summary>A restarted engine keeps the scene</summary>

It started empty, and could write the empty scene over the backup.

</details>

<details>
<summary>Installing the engine doesn't freeze VS Code</summary>

The install ran on the extension host's one thread and stopped every extension
while it ran.

</details>

<details>
<summary>Panels come back after a reload</summary>

The 3D and Field panels now return like the scene and the script tab.

</details>

<details>
<summary>The Field view is ready when it opens</summary>

It lists a sensor's grid at once, and **Sweep a Variable…** no longer races the
panel it opens.

</details>

<details>
<summary>Changing the Python path restarts the engine</summary>

Changing `magpylib-studio.pythonPath` restarts the engine on the new
interpreter, keeping the scene, instead of waiting for a reload.

</details>

### Changed

<details>
<summary>Install the Engine names the interpreter</summary>

It says which interpreter it would change, and offers a `.venv` instead.

</details>

## [0.1.2]

### Added

<details>
<summary>A variable can be a choice</summary>

`options` give a dropdown, as bounds give a slider. The Halbach example's
`tilt_axis` shows it.

</details>

### Fixed

<details>
<summary>Large patterns rebuild faster</summary>

A pattern's copies join their group in one call: a Halbach at n=500 rebuilds in
95 ms instead of 147.

</details>

<details>
<summary>Reopening restores unsaved changes quietly</summary>

Unsaved changes come back marked, as VS Code's hot exit does, instead of a
question asked on every start.

</details>

<details>
<summary>A name-valued variable shows its name</summary>

It showed an empty box.

</details>

## [0.1.1]

### Added

<details>
<summary>A getting-started walkthrough</summary>

It opens once after install, each step linking the real command.

</details>

<details>
<summary>Install the Engine</summary>

"No Python interpreter found" offers it: it uses the Python extension's
interpreter, or uv, or a `python3` found as a terminal would.

</details>

<details>
<summary>The engine is on PyPI</summary>

`pip install magpylib-studio`.

</details>

## [0.1.0]

### Added

<details>
<summary>Scenes are files</summary>

Save and open `.magpy.json` scenes, with an unsaved mark and a prompt before
anything discards work. **Export as Python Script…** writes a script.

</details>

<details>
<summary>A versioned format with a schema</summary>

A newer scene is refused, an older one migrated, and a JSON Schema helps editing
by hand.

</details>

<details>
<summary>Backups</summary>

The scene is backed up after every edit and reopened after a reload.

</details>

<details>
<summary>A history of steps</summary>

Edit a past step and the rest re-apply, or build up to any step and add from
there.

</details>

<details>
<summary>Variables and expressions</summary>

Any number can be a formula (`=gap * 2`) over variables with bounds, sliders and
sweeps.

</details>

<details>
<summary>Patterns</summary>

Circular, linear (twice makes a grid) and mirror, each one step standing for
many copies.

</details>

<details>
<summary>A script tab</summary>

The scene as runnable magpylib, read back when the tab is saved.

</details>

<details>
<summary>A field view</summary>

B, H, J or M on a sensor's pixel grid.

</details>

<details>
<summary>Six example scenes</summary>

Each leans on a different feature.

</details>

### Fixed

<details>
<summary>The Inspector rendered blank</summary>

A line break in its script stopped it from loading.

</details>

<details>
<summary>Expression help opened empty</summary>

"What can go in a value" showed an empty box.

</details>

<details>
<summary>A rotate step's axis showed NaN</summary>

`"z"` was read as a number.

</details>

<details>
<summary>Deleted pattern copies left the field</summary>

Deleting a patterned magnet left its copies, invisible but still adding to every
field.

</details>

<details>
<summary>Exported scripts after a removal</summary>

They failed to run, and copying a patterned object failed outright.

</details>

<details>
<summary>The script tab after a reload</summary>

It showed the previous window's scene.

</details>
