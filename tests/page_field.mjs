// The page's side of tests/test_page_field.py (#176): what a saved page
// works out for a dragged sensor, by `magpylib_studio/static/pagefield.mjs`,
// for the python test to hold against `fieldlines.py`.
//
//   node tests/page_field.mjs <kernels folder> <cases.json> <answers.json>
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

import {
  KERNELS_API,
  fieldAt,
  frameOf,
  gridAround,
  gridIn,
  holds,
  inPlaneOf,
  insideAt,
  mapLevels,
  moveOf,
  pageEditor,
  pointsOf,
  prepared,
  regionInWorld,
  regionOf,
  reposed,
  rimmed,
  seedsAt,
  slide,
} from "../magpylib_studio/static/pagefield.mjs";

const [folder, casesPath, answersPath] = process.argv.slice(2);
const kernels = await import(pathToFileURL(`${folder}/mmr_kernels.js`).href);
await kernels.default({
  module_or_path: readFileSync(`${folder}/mmr_kernels_bg.wasm`),
});
if (kernels.api_version() !== KERNELS_API) {
  throw new Error(
    `kernels of API ${kernels.api_version()}, the page's ${KERNELS_API}`,
  );
}
const asked = JSON.parse(readFileSync(casesPath, "utf8"));
if (asked.moved) {
  // a magnet or a coil dragged on a page, through its editor as the view
  // drives it, and let go: the scene it draws then (#178)
  const { payload, edit, frames } = asked.moved;
  URL.createObjectURL = () => pathToFileURL(`${folder}/mmr_kernels.js`).href;
  const values = { payload };
  const model = {
    get: (k) => values[k],
    set: (k, v) => (values[k] = v),
    on() {},
  };
  const editor = await pageEditor(model, {
    glue: "",
    wasm: readFileSync(`${folder}/mmr_kernels_bg.wasm`).toString("base64"),
  });
  const movable = editor.movable([edit.objectId], payload);
  await editor.begin();
  const previews = [];
  let last = null;
  for (let f = 1; f <= frames; f++) {
    const at = (a, b) => a.map((v, k) => v + ((b[k] - v) * f) / frames);
    const step = { objectId: edit.objectId };
    if (edit.position)
      step.position = at(payload.anchors[edit.objectId], edit.position);
    if (edit.orientation) step.orientation = edit.orientation;
    const { ok, scene } = await editor.preview([step]);
    previews.push({ ok, partial: scene?.partial, took: editor.took[0] });
    last = { step, scene };
  }
  // the last frame's lines against the whole field, unsplit, on their grid:
  // what stands still kept from the first frame and what moves added
  const whole = prepared(
    kernels,
    payload.page_field.movable.includes(edit.objectId)
      ? reposed(payload.page_field, moveOf(payload, last.step))
      : payload.page_field,
  );
  const midDrag = (last.scene?.fieldlines ?? []).map((item) => {
    const sensor = last.scene.page_field.sensors[item.object_id];
    const axes = [0, 3, 6].map((k) => item.axes.slice(k, k + 3));
    const grid = {
      origin: item.origin,
      axes,
      step: item.step,
      shape: item.shape,
    };
    const world = fieldAt(
      whole,
      pointsOf(grid),
      sensor.kind,
      payload.page_field.rules.tolerance.drag,
    );
    const raw = Buffer.from(item.values, "base64");
    let worst = 0;
    for (let i = 0; i < world.length; i += 3) {
      for (let k = 0; k < 3; k++) {
        const along =
          axes[k][0] * world[i] +
          axes[k][1] * world[i + 1] +
          axes[k][2] * world[i + 2];
        worst = Math.max(
          worst,
          Math.abs(raw.readInt16LE(2 * (i + k)) * item.scale - along),
        );
      }
    }
    return { key: item.object_id, worst, quantum: item.scale };
  });
  const committed = await editor.commit([edit]);
  const after = values.payload;
  writeFileSync(
    answersPath,
    JSON.stringify({
      movable,
      previews,
      midDrag,
      committed,
      fieldlines: after.fieldlines,
      pixels: after.pixels ?? [],
      anchors: after.anchors,
      orientations: after.orientations,
      ranges: after.ranges,
    }),
  );
  process.exit(0);
}
if (asked.switched) {
  // a page saved with a sensor's map off, its eye clicked: the map the
  // page's editor draws for it with its own kernels
  const { payload, key } = asked.switched;
  // the editor loads its glue from a blob; node, from the glue's own file
  URL.createObjectURL = () => pathToFileURL(`${folder}/mmr_kernels.js`).href;
  const values = { payload };
  const model = {
    get: (k) => values[k],
    set: (k, v) => (values[k] = v),
    on() {},
  };
  const editor = await pageEditor(model, {
    glue: "",
    wasm: readFileSync(`${folder}/mmr_kernels_bg.wasm`).toString("base64"),
  });
  const switched = editor.switchPart(key, "map", true);
  const again = editor.switchPart(key, "map", true); // on already: nothing
  const item = values.payload.fieldlines.find((i) => i.object_id === key);
  // then nudged where its grid still holds it: the region keeps its depth
  const { position } = payload.page_field.sensors[key];
  await editor.begin();
  await editor.commit([
    { objectId: key, position: [position[0] + 2e-4, position[1], position[2]] },
  ]);
  const moved = values.payload.fieldlines.find((i) => i.object_id === key);
  writeFileSync(
    answersPath,
    JSON.stringify({
      switched,
      again,
      map: item.map,
      levels: item.map_levels,
      depth: moved.region.size[2],
    }),
  );
  process.exit(0);
}
if (asked.regions) {
  // a set region where a pose puts its sensor, the grids laid over it, and
  // what a map drawn on a plane shows
  const answers = asked.regions.map(({ region, pose, seeds, points, item }) => {
    const box = regionInWorld(region, pose);
    return {
      box,
      back: regionOf(box, pose),
      flat: gridIn(box, points, true),
      deep: gridIn(box, points, false),
      rimmed: rimmed(box, points, true),
      inPlane: inPlaneOf(box, seeds),
      levels: mapLevels(item),
    };
  });
  writeFileSync(answersPath, JSON.stringify(answers));
  process.exit(0);
}
if (asked.fields) {
  // the field alone: each scene's sources at `points`, as `kind`, at each
  // tolerance -- and which of the points are inside a body
  const answers = asked.fields.map(({ field, points, kind, tolerances }) => {
    const ready = prepared(kernels, field);
    const at = Float64Array.from(points);
    return {
      fields: tolerances.map((t) => Array.from(fieldAt(ready, at, kind, t))),
      inside: Array.from(insideAt(ready, at)),
    };
  });
  writeFileSync(answersPath, JSON.stringify(answers));
  process.exit(0);
}
const { field, key, cases } = asked;
const ready = prepared(kernels, field);
const sensor = field.sensors[key];

const answers = cases.map(({ pose, points, flat, from }) => {
  const seeds = seedsAt(sensor, pose);
  const frame = flat === false ? frameOf({}, pose) : frameOf(sensor, pose);
  const grid = gridAround(ready.centres, seeds, points, frame);
  const at = pointsOf(grid);
  const answer = {
    seeds,
    grid,
    points: Array.from(at),
    inside: Array.from(insideAt(ready, at)),
    field: Array.from(fieldAt(ready, at, sensor.kind, 0)),
    holds: holds(grid, seedsAt(sensor, from), field.rules.held_margin),
  };
  const slid = slide(grid, seeds, seedsAt(sensor, from));
  answer.slid = slid && { grid: slid[0], was: Array.from(slid[1]) };
  return answer;
});
writeFileSync(answersPath, JSON.stringify(answers));
