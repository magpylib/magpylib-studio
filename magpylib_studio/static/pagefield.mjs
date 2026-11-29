/**
 * A sensor dragged on a saved page, or a magnet or a coil (#178), its field
 * lines drawn again by the page itself (#176): no python behind it, material-response's compiled kernels
 * instead -- a magnet's B, a solved sheet's H -- loaded from the page.
 *
 * What python sends a view, the page works out here, by the same rules
 * (`fieldlines.py`, `MagpylibStudioSession._field_lines`), which the scene
 * hands over with its sources (`page_field`): only the sensor moves, so the
 * grid the lines were drawn on is kept while its pixels stay on it, and the
 * lines are only traced again from where they are now. A pixel off it takes
 * a coarser grid round the sensor, its field computed at the drag's
 * tolerance; at the release the grid at rest is kept, slid by whole steps,
 * or laid again, at the finer tolerance. The grid rules below are python's,
 * a second copy that `tests/test_page_field.py` holds to it.
 */

// --- small vector algebra; quaternions as scipy has them, (x, y, z, w) -----

/** `v` turned by `q`, or by its inverse. */
function turn(q, v, inverse = false) {
  const s = inverse ? -1 : 1;
  const [qx, qy, qz, w] = [s * q[0], s * q[1], s * q[2], q[3]];
  const tx = 2 * (qy * v[2] - qz * v[1]);
  const ty = 2 * (qz * v[0] - qx * v[2]);
  const tz = 2 * (qx * v[1] - qy * v[0]);
  return [
    v[0] + w * tx + (qy * tz - qz * ty),
    v[1] + w * ty + (qz * tx - qx * tz),
    v[2] + w * tz + (qx * ty - qy * tx),
  ];
}

/** The quaternion of rotation vector `r` in degrees, as the view writes an
 *  orientation (`quaternionOf` in scene3d.mjs, and edits). */
export function quaternionOf(r) {
  const degrees = Math.hypot(r[0], r[1], r[2]);
  if (degrees < 1e-12) return [0, 0, 0, 1];
  const half = (degrees * Math.PI) / 360;
  const s = Math.sin(half) / degrees;
  return [r[0] * s, r[1] * s, r[2] * s, Math.cos(half)];
}

/** The rotation vector of quaternion `q`, in degrees, as the view reads one. */
export function rotvecOf(q) {
  const [x, y, z, w] = q[3] < 0 ? q.map((c) => -c) : q;
  const sine = Math.hypot(x, y, z);
  if (sine < 1e-300) return [0, 0, 0];
  const degrees = (360 / Math.PI) * Math.atan2(sine, w);
  return [(x * degrees) / sine, (y * degrees) / sine, (z * degrees) / sine];
}

/** `a` after `b`: the quaternion that turns by `b`, then by `a`. */
function product(a, b) {
  return [
    a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
    a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
    a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
  ];
}

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];

/** Little-endian float64s from base64, as `fieldlines._float64` writes them. */
function float64s(text) {
  const raw = atob(text);
  const bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return new Float64Array(bytes.buffer);
}

// --- the grid, as `fieldlines.py` lays it -----------------------------------

/** Where a sensor's pixels are, at `pose`: `seeds_of`. */
export function seedsAt(sensor, pose) {
  return sensor.pixels.map((p) => {
    const v = turn(pose.orientation, p);
    return [
      v[0] + pose.position[0],
      v[1] + pose.position[1],
      v[2] + pose.position[2],
    ];
  });
}

/** The axes the grid is laid along, as rows, and whether the seeds lie in a
 *  plane: `frame_of`, from the plane's normal in the sensor's own frame,
 *  which a rigid move only turns. */
export function frameOf(sensor, pose) {
  if (!sensor.normal) return [IDENTITY, false];
  const normal = normalOf(turn(pose.orientation, sensor.normal));
  const leaning = normal.map(Math.abs);
  const nearest = leaning.indexOf(Math.min(...leaning));
  const world = IDENTITY[nearest];
  const along = dot(world, normal);
  let across = world.map((w, k) => w - along * normal[k]);
  const size = Math.hypot(...across);
  across = across.map((a) => a / size);
  return [[across, cross(normal, across), normal], true];
}
/** `normal` the way `frame_of` points it: its largest component positive
 *  (the first of equals, as numpy's argmax). */
function normalOf(normal) {
  let largest = 0;
  for (let k = 1; k < 3; k++) {
    if (Math.abs(normal[k]) > Math.abs(normal[largest])) largest = k;
  }
  return normal[largest] < 0 ? normal.map((v) => -v) : normal;
}
const IDENTITY = [
  [1, 0, 0],
  [0, 1, 0],
  [0, 0, 1],
];

/** The mean of rows `points`. */
function middle(points) {
  const c = [0, 0, 0];
  for (const p of points) for (let k = 0; k < 3; k++) c[k] += p[k];
  return c.map((v) => v / points.length);
}

/** `grid_around`: the grid for `seeds` round them and the sources near
 *  them, about `points` points, in their plane where `planar`. */
/** `_steps`: the whole steps a span of `ratio` steps needs, a ratio within
 *  `WHOLE_STEPS` of a whole number taken as it -- a square span is exactly
 *  `sqrt(points)` steps, its last bit python's BLAS's or the page's. */
const WHOLE_STEPS = 1e-9;
const stepsOf = (ratio) => Math.ceil(ratio - WHOLE_STEPS);

export function gridAround(centres, seeds, points, [axes, planar]) {
  const centre = middle(seeds);
  let far = 0;
  for (const s of seeds)
    far = Math.max(far, Math.hypot(...s.map((v, k) => v - centre[k])));
  const reach = 3 * Math.max(far, 0.005);
  const near = centres.filter(
    (c) => Math.hypot(...c.map((v, k) => v - centre[k])) <= reach,
  );
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  for (const p of [...near, ...seeds]) {
    const d = p.map((v, k) => v - centre[k]);
    for (let k = 0; k < 3; k++) {
      const local = dot(axes[k], d);
      low[k] = Math.min(low[k], local);
      high[k] = Math.max(high[k], local);
    }
  }
  const pad = 0.25 * Math.max(...high.map((h, k) => h - low[k])) || 0.01;
  for (let k = 0; k < 3; k++) {
    low[k] -= pad;
    high[k] += pad;
  }
  let step, shape;
  const depth = high[2] - low[2]; // across the plane, as a box would have it
  if (planar) {
    low[2] = high[2] = 0;
    const span = [high[0] - low[0], high[1] - low[1]];
    step = Math.sqrt((span[0] * span[1]) / points);
    shape = [...span.map((s) => Math.max(stepsOf(s / step) + 1, 2)), 1];
  } else {
    const span = high.map((h, k) => h - low[k]);
    step = Math.cbrt((span[0] * span[1] * span[2]) / points);
    shape = span.map((s) => Math.max(stepsOf(s / step) + 1, 2));
  }
  const origin = centre.map(
    (c, k) =>
      c + low[0] * axes[0][k] + low[1] * axes[1][k] + low[2] * axes[2][k],
  );
  return planar
    ? { origin, axes, step, shape, depth }
    : { origin, axes, step, shape };
}

const isFlat = (grid) => grid.shape[2] === 1;

/** `points_of`: the grid's points in the world, flat, the last axis fastest. */
export function pointsOf(grid) {
  const [nx, ny, nz] = grid.shape;
  const out = new Float64Array(nx * ny * nz * 3);
  const { origin: o, axes: a, step: h } = grid;
  let at = 0;
  for (let i = 0; i < nx; i++) {
    for (let j = 0; j < ny; j++) {
      for (let k = 0; k < nz; k++) {
        const [u, v, w] = [h * i, h * j, h * k];
        for (let c = 0; c < 3; c++) {
          out[at++] = o[c] + u * a[0][c] + v * a[1][c] + w * a[2][c];
        }
      }
    }
  }
  return out;
}

/** `holds`: whether `grid` still serves `seeds`, kept `margin` of its
 *  largest side from its edges, and in its plane, a flat one's. */
export function holds(grid, seeds, margin) {
  const sides = grid.shape.map((n) => grid.step * (n - 1));
  const room = margin * Math.max(...sides);
  const flat = isFlat(grid);
  for (const s of seeds) {
    const d = s.map((v, k) => v - grid.origin[k]);
    for (let k = 0; k < 3; k++) {
      const local = dot(grid.axes[k], d);
      if (flat && k === 2) {
        if (Math.abs(local) > 1e-3 * grid.step) return false;
      } else if (!(local >= room && local <= sides[k] - room)) return false;
    }
  }
  return true;
}

/** `slide`: `kept` moved by whole steps with seeds from `then` to `now`;
 *  `[grid, was]`, `was` the index among `kept`'s points of each of the new
 *  grid's, or -1. Null where the seeds have left a flat grid's plane. */
export function slide(kept, then, now) {
  const axes = kept.axes;
  const from = middle(then);
  const to = middle(now);
  const moved = axes.map((a) =>
    dot(
      a,
      to.map((v, k) => v - from[k]),
    ),
  );
  if (isFlat(kept)) {
    for (const s of now) {
      const local = dot(
        axes[2],
        s.map((v, k) => v - kept.origin[k]),
      );
      if (Math.abs(local) > 1e-3 * kept.step) return null;
    }
    moved[2] = 0;
  }
  // numpy's rint: halves to even
  const shift = moved.map((m) => {
    const x = m / kept.step;
    const r = Math.round(x);
    return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
  });
  const [nx, ny, nz] = kept.shape;
  const was = new Int32Array(nx * ny * nz);
  let at = 0;
  for (let i = 0; i < nx; i++) {
    for (let j = 0; j < ny; j++) {
      for (let k = 0; k < nz; k++) {
        const [a, b, c] = [i + shift[0], j + shift[1], k + shift[2]];
        const inside = a >= 0 && a < nx && b >= 0 && b < ny && c >= 0 && c < nz;
        was[at++] = inside ? (a * ny + b) * nz + c : -1;
      }
    }
  }
  const origin = kept.origin.map(
    (o, k) =>
      o +
      kept.step *
        (shift[0] * axes[0][k] + shift[1] * axes[1][k] + shift[2] * axes[2][k]),
  );
  return [{ ...kept, origin }, was];
}

/** `keeps_to`: whether the field `along` a flat grid's axes stays in its
 *  plane, outside the magnets, within `across` of all of it. */
export function keepsTo(along, within, across) {
  let total = 0;
  let off = 0;
  for (let n = 0; n < within.length; n++) {
    if (within[n]) continue;
    const [x, y, z] = [along[3 * n], along[3 * n + 1], along[3 * n + 2]];
    total += Math.hypot(x, y, z);
    off += Math.abs(z);
  }
  return total === 0 || off <= across * total;
}

// --- the field, and what is inside a body ------------------------------------

/** The sources of `field` (a scene's `page_field`) made ready to compute:
 *  each sheet built into the kernels' `ChargeSheet`, the sheets' triangles
 *  in the world for the inside test, and the centres `gridAround` reads.
 *  A sheet already built for another scene -- the same sheet, carried by a
 *  drag's next payload, or a variant's -- is taken from `built`, a
 *  WeakMap from sheet to `ChargeSheet`, where given. */
export function prepared(kernels, field, built = null) {
  // a sheet moved on the page (`reposed`) is the one it was moved from, in
  // its own frame: its ChargeSheet is that one's
  const make = (s) => {
    const own = s.from ?? s;
    let sheet = built?.get(own);
    if (!sheet) {
      sheet = new kernels.ChargeSheet(
        float64s(s.triangles),
        float64s(s.charge_densities),
      );
      built?.set(own, sheet);
    }
    return sheet;
  };
  const sheets = field.sheets.map((s) => ({ ...s, built: make(s) }));
  /** `s`'s triangles in the world, flat. */
  const inWorld = (s) => {
    const local = float64s(s.triangles);
    const out = new Float64Array(local.length);
    for (let i = 0; i < local.length; i += 3) {
      const v = turn(s.orientation, [local[i], local[i + 1], local[i + 2]]);
      for (let k = 0; k < 3; k++) out[i + k] = v[k] + s.position[k];
    }
    return out;
  };
  // `_inside_sheets`: every sheet's triangles in the world, as one body --
  // parts solved together leave out the faces they share
  const body = new Float64Array(
    field.sheets.flatMap((s) => Array.from(inWorld(s))),
  );
  // a magnet of triangles: a sheet of its face charge, and its own body
  const meshes = (field.meshes ?? []).map((m) => ({
    ...m,
    built: make(m),
    body: m.closed && m.polarization.some((v) => v !== 0) ? inWorld(m) : null,
    // J in the world, which B inside it adds to mu0 H
    J: turn(m.orientation, m.polarization),
  }));
  return {
    field,
    kernels,
    sheets,
    meshes,
    body,
    centres: [
      ...field.cuboids,
      ...(field.cylinders ?? []),
      ...(field.wires ?? []),
      ...(field.rings ?? []),
      ...(field.balls ?? []),
      ...(field.dipoles ?? []),
      ...(field.meshes ?? []),
      ...field.sheets,
    ].map((s) => s.position),
  };
}

// --- a magnet or a coil moved (#178) -----------------------------------------

/** The lists of sources a `page_field` holds. */
const SOURCE_LISTS = [
  "cuboids",
  "cylinders",
  "sheets",
  "wires",
  "rings",
  "balls",
  "dipoles",
  "meshes",
];

/** `field` with only the sources `keep` keeps. */
function picked(field, keep) {
  const out = { ...field };
  for (const name of SOURCE_LISTS) out[name] = (field[name] ?? []).filter(keep);
  return out;
}

/** Whether `source` moves with the object `key`: drawn under it, or held in
 *  it (`keys`, its own id first, then the groups holding it). */
const movesWith = (key) => (source) => Boolean(source.keys?.includes(key));

/** The rigid move an `edit` of object `key` makes, against its pose in
 *  `payload` -- `anchors` and `orientations`, as the view computed the edit
 *  from them (`scene3d.mjs`): `turned`, the turn it adds, and `place`, where
 *  it puts a point. */
export function moveOf(payload, edit) {
  const key = edit.objectId;
  const anchor = payload.anchors?.[key] ?? [0, 0, 0];
  const was = quaternionOf(payload.orientations?.[key] ?? [0, 0, 0]);
  const to = edit.position ?? anchor;
  const turned = edit.orientation
    ? product(quaternionOf(edit.orientation), [
        -was[0],
        -was[1],
        -was[2],
        was[3],
      ])
    : [0, 0, 0, 1];
  const place = (p) => {
    const v = turn(turned, [
      p[0] - anchor[0],
      p[1] - anchor[1],
      p[2] - anchor[2],
    ]);
    return [v[0] + to[0], v[1] + to[1], v[2] + to[2]];
  };
  return { key, turned, place };
}

/** `field` with the sources moving with `move.key` moved by it, each kept
 *  in its own frame: a sheet's `from` is the one it was moved from, out of
 *  sight of a copy or JSON. */
export function reposed(field, move) {
  const moves = movesWith(move.key);
  const out = { ...field };
  for (const name of SOURCE_LISTS) {
    out[name] = (field[name] ?? []).map((s) => {
      if (!moves(s)) return s;
      const moved = {
        ...s,
        position: move.place(s.position),
        orientation: product(move.turned, s.orientation),
      };
      Object.defineProperty(moved, "from", { value: s.from ?? s });
      return moved;
    });
  }
  return out;
}

/** `points` (flat, the world's) in `source`'s own frame. */
function intoFrame(source, points) {
  const out = new Float64Array(points.length);
  const p = source.position;
  for (let i = 0; i < points.length; i += 3) {
    const v = turn(
      source.orientation,
      [points[i] - p[0], points[i + 1] - p[1], points[i + 2] - p[2]],
      true,
    );
    out[i] = v[0];
    out[i + 1] = v[1];
    out[i + 2] = v[2];
  }
  return out;
}

/** `local`, a source's field in its own frame, turned into the world's and
 *  added to `sum`, times `scale`; NaN as nothing, as `fieldlines.field`. */
function addTurned(source, local, sum, scale) {
  for (let i = 0; i < local.length; i += 3) {
    const v = turn(source.orientation, [local[i], local[i + 1], local[i + 2]]);
    for (let k = 0; k < 3; k++) {
      const value = scale * v[k];
      if (Number.isFinite(value)) sum[i + k] += value;
    }
  }
}

/** B, or H, of the scene's sources at `points` (flat, the world's): the
 *  magnets' from the kernels' cuboid and sphere, the wires' from their
 *  straight segments, the rings', the dipoles', the sheets' H times mu0
 *  for B. */
export function fieldAt(ready, points, kind, tolerance) {
  if (ready.split) {
    // a source dragged: what stands still, and what moves (`splitSources`)
    const sum = fieldAt(ready.split.still, points, kind, tolerance);
    const more = fieldAt(ready.split.moving, points, kind, tolerance);
    for (let i = 0; i < sum.length; i++) sum[i] += more[i];
    return sum;
  }
  const { kernels, field } = ready;
  const sum = new Float64Array(points.length);
  for (const c of field.cuboids) {
    const local = kernels.cuboid_field(
      kind,
      intoFrame(c, points),
      Float64Array.from(c.dimension),
      Float64Array.from(c.polarization),
    );
    addTurned(c, local, sum, 1);
  }
  // a cylinder round its own z axis
  for (const c of field.cylinders ?? []) {
    const local = kernels.cylinder_field(
      kind,
      intoFrame(c, points),
      Float64Array.from(c.dimension),
      Float64Array.from(c.polarization),
    );
    addTurned(c, local, sum, 1);
  }
  // a wire: a straight segment between each two vertices, in its frame
  for (const w of field.wires ?? []) {
    const local = intoFrame(w, points);
    const wire = new Float64Array(points.length);
    const current = Float64Array.of(w.current);
    for (let i = 1; i < w.vertices.length; i++) {
      const part = kernels.polyline_field(
        kind,
        local,
        Float64Array.from(w.vertices[i - 1]),
        Float64Array.from(w.vertices[i]),
        current,
      );
      for (let k = 0; k < part.length; k++) wire[k] += part[k];
    }
    addTurned(w, wire, sum, 1);
  }
  // a ring: a loop in its own z = 0 plane, round its own origin
  for (const r of field.rings ?? []) {
    const local = kernels.circle_field(
      kind,
      intoFrame(r, points),
      Float64Array.of(r.diameter),
      Float64Array.of(r.current),
    );
    addTurned(r, local, sum, 1);
  }
  for (const b of field.balls ?? []) {
    const local = kernels.sphere_field(
      kind,
      intoFrame(b, points),
      Float64Array.of(b.diameter),
      Float64Array.from(b.polarization),
    );
    addTurned(b, local, sum, 1);
  }
  // infinite at a dipole itself, which `addTurned` leaves out, as
  // `fieldlines.field` takes it for nothing
  for (const d of field.dipoles ?? []) {
    const local = kernels.dipole_field(
      kind,
      intoFrame(d, points),
      Float64Array.from(d.moment),
    );
    addTurned(d, local, sum, 1);
  }
  for (const s of ready.sheets) {
    const h = s.built.h(intoFrame(s, points), tolerance);
    addTurned(s, h, sum, kind === "H" ? 1 : field.mu0);
  }
  // a magnet of triangles: its face charge's H, which B is mu0 times
  // outside it and J more inside, as magpylib gives it
  for (const m of ready.meshes) {
    const h = m.built.h(intoFrame(m, points), tolerance);
    addTurned(m, h, sum, kind === "H" ? 1 : field.mu0);
    if (kind !== "B" || !m.body) continue;
    const within = new Uint8Array(points.length / 3);
    insideMesh(points, m.body, within);
    for (let i = 0; i < within.length; i++) {
      if (!within[i]) continue;
      for (let k = 0; k < 3; k++) sum[3 * i + k] += m.J[k];
    }
  }
  return sum;
}

/** Which `points` are inside a magnet or a solved body: `fieldlines.inside`
 *  -- a cuboid as `_inside_cuboids` tests it, the sheets as one closed body
 *  by the crossings of a ray, magpylib's `_mask_inside_trimesh`. */
export function insideAt(ready, points) {
  if (ready.split) {
    const within = insideAt(ready.split.still, points);
    const more = insideAt(ready.split.moving, points);
    for (let i = 0; i < within.length; i++) within[i] |= more[i];
    return within;
  }
  const n = points.length / 3;
  const within = new Uint8Array(n);
  const surface = ready.field.rules.surface;
  for (const c of ready.field.cuboids) {
    if (!c.polarization.some((v) => v !== 0)) continue;
    const half = c.dimension.map((d) => Math.abs(d) / 2);
    const local = intoFrame(c, points);
    for (let i = 0; i < n; i++) {
      if (within[i]) continue;
      let hit = true;
      for (let k = 0; k < 3; k++) {
        if (!(Math.abs(local[3 * i + k]) - half[k] < surface * half[k]))
          hit = false;
      }
      if (hit) within[i] = 1;
    }
  }
  // a cylinder as magpylib's has it: within its hull and between its bases,
  // in units of its radius
  for (const c of ready.field.cylinders ?? []) {
    if (!c.polarization.some((v) => v !== 0)) continue;
    const radius = c.dimension[0] / 2;
    const half = c.dimension[1] / 2 / radius;
    const local = intoFrame(c, points);
    for (let i = 0; i < n; i++) {
      const [x, y, z] = [local[3 * i], local[3 * i + 1], local[3 * i + 2]];
      if (
        Math.sqrt(x * x + y * y) / radius <= 1 &&
        Math.abs(z / radius) <= half
      )
        within[i] = 1;
    }
  }
  // a ball as magpylib's sphere has it: within half its diameter
  for (const b of ready.field.balls ?? []) {
    if (!b.polarization.some((v) => v !== 0)) continue;
    const radius = Math.abs(b.diameter) / 2;
    const local = intoFrame(b, points);
    for (let i = 0; i < n; i++) {
      const [x, y, z] = [local[3 * i], local[3 * i + 1], local[3 * i + 2]];
      if (Math.sqrt(x * x + y * y + z * z) <= radius) within[i] = 1;
    }
  }
  if (ready.body.length) insideMesh(points, ready.body, within);
  // each magnet of triangles on its own: a closed one has an inside
  for (const m of ready.meshes) if (m.body) insideMesh(points, m.body, within);
  return within;
}

/** magpylib's `_mask_inside_trimesh` on `faces` (flat, nine numbers a
 *  triangle), into `within`: points in the enclosing box are tested by a
 *  line from a point outside it, which crosses the faces an odd number of
 *  times or ends on one. The same constants, so the same answers. */
function insideMesh(points, faces, within) {
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < faces.length; i += 3) {
    for (let k = 0; k < 3; k++) {
      low[k] = Math.min(low[k], faces[i + k]);
      high[k] = Math.max(high[k], faces[i + k]);
    }
  }
  const start = [low[0] - 12.0012345, low[1] - 5.9923456, low[2] - 6.9932109];
  const m = faces.length / 9;
  // per face: its corners and its normal, once
  const normal = new Float64Array(3 * m);
  for (let f = 0; f < m; f++) {
    const o = 9 * f;
    const a = [
      faces[o] - faces[o + 6],
      faces[o + 1] - faces[o + 7],
      faces[o + 2] - faces[o + 8],
    ];
    const b = [
      faces[o + 3] - faces[o + 6],
      faces[o + 4] - faces[o + 7],
      faces[o + 5] - faces[o + 8],
    ];
    normal.set(cross(a, b), 3 * f);
  }
  const norm2 = (x, y, z) => x * x + y * y + z * z;
  const tripleProduct = (a, b, c) =>
    (a[1] * b[2] - a[2] * b[1]) * c[0] +
    (a[2] * b[0] - a[0] * b[2]) * c[1] +
    (a[0] * b[1] - a[1] * b[0]) * c[2];
  const n = points.length / 3;
  for (let i = 0; i < n; i++) {
    const p = [points[3 * i], points[3 * i + 1], points[3 * i + 2]];
    let boxed = true;
    for (let k = 0; k < 3; k++) {
      if (!(p[k] < high[k] + 1e-12 && p[k] > low[k] - 1e-12)) boxed = false;
    }
    if (!boxed || within[i]) continue;
    const d = [p[0] - start[0], p[1] - start[1], p[2] - start[2]];
    let crossings = 0;
    let touch = false;
    for (let f = 0; f < m; f++) {
      const o = 9 * f;
      const nx = normal[3 * f];
      const ny = normal[3 * f + 1];
      const nz = normal[3 * f + 2];
      // the corner the planes are measured from: the third, or the second
      // where the point is on the third
      let r = 6;
      if (
        norm2(p[0] - faces[o + 6], p[1] - faces[o + 7], p[2] - faces[o + 8]) <
        1e-16
      )
        r = 3;
      const ref = [faces[o + r], faces[o + r + 1], faces[o + r + 2]];
      const s0 = [start[0] - ref[0], start[1] - ref[1], start[2] - ref[2]];
      const s1 = [p[0] - ref[0], p[1] - ref[1], p[2] - ref[2]];
      const nn = norm2(nx, ny, nz);
      const proj0 =
        (s0[0] * nx + s0[1] * ny + s0[2] * nz) / Math.sqrt(norm2(...s0) * nn);
      const proj1 =
        (s1[0] * nx + s1[1] * ny + s1[2] * nz) / Math.sqrt(norm2(...s1) * nn);
      const planeTouch = Math.abs(proj1) < 1e-7;
      const planeCross = Math.sign(proj0) !== Math.sign(proj1);
      if (!planeTouch && !planeCross) continue;
      const a = [
        faces[o] - start[0],
        faces[o + 1] - start[1],
        faces[o + 2] - start[2],
      ];
      const b = [
        faces[o + 3] - start[0],
        faces[o + 4] - start[1],
        faces[o + 5] - start[2],
      ];
      const c = [
        faces[o + 6] - start[0],
        faces[o + 7] - start[1],
        faces[o + 8] - start[2],
      ];
      const area1 = tripleProduct(a, b, d);
      const area2 = tripleProduct(b, c, d);
      const area3 = tripleProduct(c, a, d);
      const boundary =
        Math.abs(area1) < 1e-12 ||
        Math.abs(area2) < 1e-12 ||
        Math.abs(area3) < 1e-12;
      const through =
        boundary ||
        (Math.sign(area1) === Math.sign(area2) &&
          Math.sign(area2) === Math.sign(area3));
      if (!through) continue;
      if (planeCross) crossings += 1;
      if (planeTouch) touch = true;
    }
    if (crossings % 2 !== 0 || touch) within[i] = 1;
  }
}

// --- the item a view draws ---------------------------------------------------

/** The field `along` a grid's axes as `fieldlines.encoded_field` sends it:
 *  16 bits a component against the peak, the inside packed a bit a point. */
function encoded(grid, along, within) {
  let peak = 0;
  for (let i = 0; i < along.length; i++)
    peak = Math.max(peak, Math.abs(along[i]));
  peak = peak || 1;
  const quanta = new Int16Array(along.length);
  for (let i = 0; i < along.length; i++)
    quanta[i] = Math.round((along[i] / peak) * 32767);
  const bits = new Uint8Array(Math.ceil(within.length / 8));
  for (let n = 0; n < within.length; n++)
    if (within[n]) bits[n >> 3] |= 1 << (n & 7);
  const base64 = (bytes) => {
    let text = "";
    for (let i = 0; i < bytes.length; i += 0x8000) {
      text += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    }
    return btoa(text);
  };
  return {
    origin: grid.origin,
    axes: grid.axes.flat(),
    step: grid.step,
    shape: grid.shape,
    values: base64(new Uint8Array(quanta.buffer)),
    scale: peak / 32767,
    inside: base64(bits),
  };
}

/** The ``fieldlines`` item, as `fieldlines.item` makes it: `saved`'s name
 *  and colours, the grid's field, and the seeds nearest the middle first --
 *  and the region the lines run in: `box`, a region set on the sensor,
 *  whose pixels outside it start none, else the grid's own. */
function itemOf(
  saved,
  sensor,
  rules,
  grid,
  along,
  within,
  allSeeds,
  box = null,
) {
  const seeds = box
    ? allSeeds.filter((_, i) => withinBox(box, [allSeeds[i]], isFlat(grid))[0])
    : allSeeds;
  const centre = seeds.length ? middle(seeds) : [0, 0, 0];
  // as `fieldlines.item` orders them: to a picometre, equals in order
  const away = (s) =>
    Math.round(Math.hypot(...s.map((v, k) => v - centre[k])) * 1e12);
  const order = seeds
    .map((s, i) => [away(s), i])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1])
    .slice(0, rules.max_seeds);
  const finest = isFlat(grid)
    ? (Math.max(grid.shape[0], grid.shape[1]) * grid.step) / 30
    : Infinity;
  // what the engine laid for where the sensor stood -- a set region, a box
  // grid's map plane, the map's span -- is not the page's to move with it:
  // the page lays the rule's grid
  const kept = { ...saved };
  for (const key of ["region", "map_field", "map_levels"]) delete kept[key];
  return {
    ...kept,
    ...encoded(grid, along, within),
    region: regionPayload(box ?? boxOf(grid), Boolean(box)),
    seeds: order.flatMap(([, i]) =>
      seeds[i].map((v) => Math.round(v * 1e9) / 1e9),
    ),
    spacing: Math.min(sensor.apart ?? 4 * grid.step, finest),
  };
}

/** The field along a grid's axes, from the world's. */
function alongAxes(grid, world) {
  const out = new Float64Array(world.length);
  for (let i = 0; i < world.length; i += 3) {
    const v = [world[i], world[i + 1], world[i + 2]];
    for (let k = 0; k < 3; k++) out[i + k] = dot(grid.axes[k], v);
  }
  return out;
}

/** A saved item's grid, field along its axes and inside, decoded. */
function decodedItem(item) {
  const axes = [
    item.axes.slice(0, 3),
    item.axes.slice(3, 6),
    item.axes.slice(6, 9),
  ];
  const grid = {
    origin: item.origin,
    axes,
    step: item.step,
    shape: item.shape,
  };
  // a flat grid's depth across its plane, which the item keeps as its
  // region's: lost, a drag kept the grid and drew the region flat
  if (isFlat(grid) && item.region && !item.region.set) {
    grid.depth = item.region.size[2];
  }
  const raw = atob(item.values);
  const along = new Float64Array(raw.length / 2);
  for (let i = 0; i < along.length; i++) {
    const quantum = raw.charCodeAt(2 * i) | (raw.charCodeAt(2 * i + 1) << 8);
    along[i] = ((quantum << 16) >> 16) * item.scale;
  }
  const bits = atob(item.inside);
  const within = new Uint8Array(along.length / 3);
  for (let n = 0; n < within.length; n++) {
    within[n] = (bits.charCodeAt(n >> 3) >> (n & 7)) & 1;
  }
  return { grid, along, within };
}

// --- a sensor's field region (docs/decisions.md#0059-a-sensors-field-region-and-map)
// As `fieldlines.py` lays it: a box {centre, axes (rows), size}, kept in the
// sensor's own frame and drawn where the sensor is. Held to python by
// `tests/test_page_field.py`.

const minus = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const round12 = (v) => Math.round(v * 1e12) / 1e12;

/** `region_in_world`: `region`, in a sensor's own frame, as a box in the
 *  world where `pose` puts the sensor. */
export function regionInWorld(region, pose) {
  const at = turn(pose.orientation, region.centre);
  return {
    centre: at.map((v, k) => v + pose.position[k]),
    axes: region.axes.map((row) => turn(pose.orientation, row)),
    size: region.size.map(Math.abs),
  };
}

/** `region_of`: a box in the world as a region in the own frame of a
 *  sensor at `pose`, its axes made a right-handed orthonormal set. */
export function regionOf(box, pose) {
  const [a, b] = box.axes;
  const norm = (v) => {
    const n = Math.hypot(...v);
    return v.map((c) => c / n);
  };
  const u = norm(a);
  const v = norm(
    minus(
      b,
      u.map((c) => c * dot(u, b)),
    ),
  );
  const w = [
    u[1] * v[2] - u[2] * v[1],
    u[2] * v[0] - u[0] * v[2],
    u[0] * v[1] - u[1] * v[0],
  ];
  const back = (x) => turn(pose.orientation, x, true).map(round12);
  return {
    centre: back(minus(box.centre, pose.position)),
    axes: [u, v, w].map(back),
    size: box.size.map((s) => round12(Math.abs(s))),
  };
}

/** `in_plane_of`: whether `seeds` lie in the plane of `box`'s first two
 *  axes, through its centre. */
export function inPlaneOf(box, seeds) {
  let across = 0;
  for (const s of seeds)
    across = Math.max(across, Math.abs(dot(minus(s, box.centre), box.axes[2])));
  return across <= 1e-6 * Math.max(Math.max(...box.size), 1e-9);
}

/** `grid_in`: a grid over `box` of about `points` points, one step on
 *  every axis, centred on it -- in the plane of its first two axes if
 *  `flat`; a box with no depth is given a quarter of its largest side. */
export function gridIn(box, points, flat) {
  const largest = Math.max(Math.max(...box.size), 1e-9);
  const size = box.size.map((s) => Math.max(s, 1e-3 * largest));
  let step, shape;
  if (flat) {
    step = Math.sqrt((size[0] * size[1]) / points);
    shape = [...[0, 1].map((k) => Math.max(stepsOf(size[k] / step) + 1, 2)), 1];
  } else {
    if (size[2] <= 1e-3 * largest * (1 + 1e-9)) size[2] = 0.25 * largest;
    step = ((size[0] * size[1] * size[2]) / points) ** (1 / 3);
    shape = size.map((s) => Math.max(stepsOf(s / step) + 1, 2));
  }
  const covered = shape.map((n) => step * (n - 1));
  const origin = box.centre.map(
    (c, k) =>
      c -
      (covered[0] * box.axes[0][k] +
        covered[1] * box.axes[1][k] +
        covered[2] * box.axes[2][k]) /
        2,
  );
  return { origin, axes: box.axes.map((row) => [...row]), step, shape };
}

/** `rimmed`: `gridIn`'s grid with a step's room past `box` on every side
 *  it spans. */
export function rimmed(box, points, flat) {
  const { step } = gridIn(box, points, flat);
  const size = box.size.map((s, k) => (flat && k === 2 ? s : s + 2 * step));
  return gridIn({ ...box, size }, points, flat);
}

/** `within_box`: which of `points` lie in `box` -- in its rectangle, for a
 *  flat one. */
export function withinBox(box, points, flat) {
  const half = box.size.map((s) => (s / 2) * (1 + 1e-9) + 1e-12);
  return points.map((p) => {
    const d = minus(p, box.centre);
    return box.axes.every(
      (axis, k) => (flat && k === 2) || Math.abs(dot(d, axis)) <= half[k],
    );
  });
}

/** `box_of`: the region a grid covers, as a box in the world; a flat
 *  grid's as deep as `gridAround` padded it across its plane. */
export function boxOf(grid) {
  const sides = grid.shape.map((n) => grid.step * (n - 1));
  if (isFlat(grid)) sides[2] = grid.depth ?? 0;
  const centre = grid.origin.map(
    (c, k) =>
      c +
      (grid.step * (grid.shape[0] - 1) * grid.axes[0][k] +
        grid.step * (grid.shape[1] - 1) * grid.axes[1][k] +
        grid.step * (grid.shape[2] - 1) * grid.axes[2][k]) /
        2,
  );
  return { centre, axes: grid.axes, size: sides };
}

/** `region_payload`: a region as an item carries it. */
function regionPayload(box, set) {
  return {
    centre: box.centre.map(round12),
    axes: box.axes.flat().map(round12),
    size: box.size.map(round12),
    set,
  };
}

/** `MAP_SPAN`, `map_levels`: the |field| a map shows, its 1st to 99th
 *  percentile where it is drawn -- outside the magnets, inside a set
 *  region -- on the plane it is drawn on; null where it shows nothing. */
export function mapLevels(item) {
  const plane = isFlat(item) ? item : item.map_field;
  if (!plane) return null;
  const { grid, along, within } = decodedItem(plane);
  const region = item.region?.set
    ? {
        centre: item.region.centre,
        axes: [0, 3, 6].map((k) => item.region.axes.slice(k, k + 3)),
        size: item.region.size,
      }
    : null;
  const points = region ? pointsOf(grid) : null;
  const kept = [];
  for (let n = 0; n < within.length; n++) {
    const size = Math.hypot(along[3 * n], along[3 * n + 1], along[3 * n + 2]);
    if (within[n] || !(size > 0) || !Number.isFinite(size)) continue;
    if (
      region &&
      !withinBox(
        region,
        [Array.from(points.subarray(3 * n, 3 * n + 3))],
        true,
      )[0]
    )
      continue;
    kept.push(size);
  }
  if (!kept.length) return null;
  kept.sort((a, b) => a - b);
  // numpy's percentile: linear between the two nearest ranks
  const at = (p) => {
    const rank = (p / 100) * (kept.length - 1);
    const below = Math.floor(rank);
    const above = Math.min(below + 1, kept.length - 1);
    return kept[below] + (kept[above] - kept[below]) * (rank - below);
  };
  const low = at(1);
  return [low, Math.max(at(99), low * (1 + 1e-9) + 1e-30)];
}

// --- a dragged sensor's pixels ----------------------------------------------

/** A ``pixels`` item (`threejs._pixels_payload`) of a sensor moved to
 *  `pose`: its pixels carried there (`carry`, turned by `turned`), each
 *  turned along the field it now reads -- the sensor's components of it,
 *  as `fieldlines.readings` reads them -- and coloured by its |field| from
 *  the sensor's colour table, as the view colours a cut of it
 *  (`tableColour` in scene3d.mjs). Sizes stay: a page drags only sensors
 *  whose pixels are one size whatever they read (`_redrawn_in_page`). */
function pixelsAt(item, sensor, pose, carry, turned, sources, tolerance) {
  const n = item.origins.length / 3;
  const origins = new Array(3 * n);
  for (let i = 0; i < n; i++) {
    const p = carry(item.origins.slice(3 * i, 3 * i + 3));
    origins[3 * i] = p[0];
    origins[3 * i + 1] = p[1];
    origins[3 * i + 2] = p[2];
  }
  const world = fieldAt(
    sources,
    Float64Array.from(origins),
    sensor.kind,
    tolerance,
  );
  const kept = [0, 1, 2].map((k) => sensor.components.includes("xyz"[k]));
  const norms = new Array(n);
  const vectors = new Array(3 * n);
  for (let i = 0; i < n; i++) {
    let v = [world[3 * i], world[3 * i + 1], world[3 * i + 2]];
    if (!kept.every(Boolean)) {
      const own = turn(pose.orientation, v, true).map((c, k) =>
        kept[k] ? c : 0,
      );
      v = turn(pose.orientation, own);
    }
    const size = Math.hypot(v[0], v[1], v[2]);
    norms[i] = size;
    for (let k = 0; k < 3; k++) vectors[3 * i + k] = size > 0 ? v[k] / size : 0;
  }
  const moved = { ...item, origins };
  if (item.turn) moved.turn = product(turned, item.turn);
  if (item.glyph?.anchor)
    moved.glyph = { ...item.glyph, anchor: carry(item.glyph.anchor) };
  if (item.vectors) moved.vectors = vectors;
  if (item.scale) {
    const { lut, levels } = item.scale;
    const [low, high] = levels;
    const own = (i) =>
      Array.isArray(item.colors) ? item.colors[i] : item.colors;
    moved.norms = norms;
    moved.colors = norms.map((norm, i) => {
      if (!(norm > 0)) return own(i);
      const t = high > low ? (norm - low) / (high - low) : 0.5;
      return lut[Math.round(Math.min(Math.max(t, 0), 1) * (lut.length - 1))];
    });
  }
  return moved;
}

/** A drawn item `i` carried rigidly by `carry`, a point to where it goes:
 *  its coordinates in the world -- the trace, a current's flow lines, a
 *  dipole's arrow -- a null among them a pen lift, kept, and its glyph's
 *  anchor. Normals the view works out from the trace. */
function carried(i, carry) {
  const moved = { ...i };
  for (const name of ["position", "streams", "origins"]) {
    const run = i[name];
    if (
      !Array.isArray(run) ||
      run.length % 3 !== 0 ||
      !run.some((c) => typeof c === "number")
    )
      continue;
    const p = new Array(run.length);
    for (let n = 0; n < p.length; n += 3) {
      const at = [run[n], run[n + 1], run[n + 2]];
      if (at.some((c) => typeof c !== "number")) {
        p[n] = p[n + 1] = p[n + 2] = null;
        continue;
      }
      const v = carry(at);
      p[n] = v[0];
      p[n + 1] = v[1];
      p[n + 2] = v[2];
    }
    moved[name] = p;
  }
  if (i.glyph?.anchor)
    moved.glyph = { ...i.glyph, anchor: carry(i.glyph.anchor) };
  return moved;
}

/** `ranges`, the scene's box as magpylib framed it ([[low, high]] an axis),
 *  grown to hold `items` where a drag carried them: the box and the view
 *  cube frame what moved, as the live view's do. Grown only -- magpylib's
 *  own would shrink too where something left an edge. */
function widened(ranges, items) {
  if (!Array.isArray(ranges) || ranges.length !== 3) return ranges;
  const out = ranges.map((r) => [...r]);
  for (const i of items) {
    for (const name of ["position", "streams", "origins"]) {
      const run = i?.[name];
      if (!Array.isArray(run) || run.length % 3 !== 0) continue;
      for (let n = 0; n < run.length; n++) {
        const v = run[n];
        if (typeof v !== "number" || !Number.isFinite(v)) continue;
        const k = n % 3;
        if (v < out[k][0]) out[k][0] = v;
        if (v > out[k][1]) out[k][1] = v;
      }
    }
  }
  return out;
}

// --- the editor --------------------------------------------------------------

/** The version of material-response's kernel API this page is written
 *  against (`api_version()` in its `wasm.rs`): kernels of another are not
 *  used, and the page's lines stay as they were saved. */
export const KERNELS_API = 1;

/** What a page drags its sensors, magnets and coils with, for the view
 *  (`widget.mjs`), as a python session's editor answers it: `begin`,
 *  `preview`, `commit`, `cancel`, `scene`, `undo`, `redo` -- and `movable`,
 *  what of the scene shown it can move, alone: a sensor with no path, or
 *  what python listed (`page_field.movable`, #178). `kernels` are what the
 *  page carries: the glue module's text and the WebAssembly, in base64. */
export async function pageEditor(model, { glue, wasm }) {
  const url = URL.createObjectURL(
    new Blob([glue], { type: "text/javascript" }),
  );
  const kernels = await import(url);
  const bytes = Uint8Array.from(atob(wasm), (c) => c.charCodeAt(0));
  await kernels.default({ module_or_path: bytes });
  if (kernels.api_version?.() !== KERNELS_API) {
    throw new Error(
      `the field kernels speak API ${kernels.api_version?.()}, the page ${KERNELS_API}`,
    );
  }

  // Each drag's payload carries a new `page_field` -- its sensor moved --
  // round the same sheets: built once, not once a drag (`prepared`).
  const built = new WeakMap(); // sheet -> its ChargeSheet
  const readied = new WeakMap(); // page_field -> its sources made ready
  const rests = new WeakMap(); // payload -> { key: { grid, along, within, seeds } }
  const ready = (field) => {
    if (!readied.has(field)) {
      readied.set(field, prepared(kernels, field, built));
    }
    return readied.get(field);
  };
  const undone = [];
  const redone = [];
  let gesture = null; // { before, key, held }
  // A scene the page did not draw itself -- a variant clicked -- is not one
  // its drags can be taken back into.
  let mine = null;
  // the scene as the page drew it before any drag: as saved, or as the
  // variant last clicked -- what reset goes back to
  let origin = model.get("payload");
  model.on("change:payload", (payload) => {
    if (payload === mine) return;
    origin = payload;
    undone.length = 0;
    redone.length = 0;
  });
  /** Draw `payload`, the page's own. */
  const show = (payload) => {
    mine = payload;
    model.set("payload", payload);
  };

  /** The sensor the edits move, the pose they put it at, and its region
   *  -- set in its own frame, or null for the rule's -- which a grip's edit
   *  (`field_region`, a box in the world, or null) sets, `regioned`. */
  function posed(payload, edits) {
    const field = payload?.page_field;
    const edit = edits.length === 1 ? edits[0] : null;
    const sensor = edit && field?.sensors?.[edit.objectId];
    if (!sensor || edit.shape || edit.polarization) return null;
    if ("field_region" in edit) {
      const pose = {
        position: sensor.position,
        orientation: sensor.orientation,
      };
      const box = edit.field_region;
      const region = box ? regionOf(box, pose) : null;
      return {
        key: edit.objectId,
        sensor,
        pose,
        field,
        region,
        regioned: true,
      };
    }
    const region = sensor.region ?? null;
    const pose = {
      position: edit.position ?? sensor.position,
      orientation: edit.orientation
        ? quaternionOf(edit.orientation)
        : sensor.orientation,
    };
    return { key: edit.objectId, sensor, pose, field, region };
  }

  /** The one edit of `edits` that moves a magnet, a coil or a group of
   *  them the page may move (`page_field.movable`), else null: a move or a
   *  turn alone, no resize, aim or region. */
  function sourceEdit(payload, edits) {
    const edit = edits.length === 1 ? edits[0] : null;
    const movable = payload?.page_field?.movable ?? [];
    if (!edit || !movable.includes(edit.objectId)) return null;
    if (edit.shape || edit.polarization || "field_region" in edit) return null;
    return edit;
  }

  /** The grid, field and inside at rest of sensor `key` in `payload`: the
   *  page's own once it has drawn them, else the payload's item. */
  function restOf(payload, key, sensor) {
    let kept = rests.get(payload);
    if (!kept) rests.set(payload, (kept = {}));
    if (!kept[key]) {
      const item = (payload.fieldlines || []).find((i) => i.object_id === key);
      if (!item) return null;
      kept[key] = { ...decodedItem(item), seeds: seedsAt(sensor, sensor) };
    }
    return kept[key];
  }

  /** The field and inside on `grid`, at `tolerance`. In a source's drag
   *  (`splitSources`), what stands still is computed once a grid and kept,
   *  and only what moves every frame, as `_field_lines` does. */
  function computed(sources, grid, kind, tolerance) {
    const points = pointsOf(grid);
    const split = sources.split;
    if (!split) {
      return {
        grid,
        along: alongAxes(grid, fieldAt(sources, points, kind, tolerance)),
        within: insideAt(sources, points),
      };
    }
    const id = JSON.stringify([grid.origin, grid.axes, grid.step, grid.shape]);
    const asked = `${id} ${kind} ${tolerance}`;
    let still = split.cache.get(asked);
    if (!still) {
      still = {
        world: fieldAt(split.still, points, kind, tolerance),
        within: insideAt(split.still, points),
      };
      split.cache.set(asked, still);
    }
    const world = fieldAt(split.moving, points, kind, tolerance);
    for (let i = 0; i < world.length; i++) world[i] += still.world[i];
    const within = insideAt(split.moving, points);
    for (let n = 0; n < within.length; n++) within[n] |= still.within[n];
    return { grid, along: alongAxes(grid, world), within };
  }

  /** The scene's sources with `move` made, split for a drag into what
   *  stands still and what moves -- the still part, its centres and the
   *  field it gives on each grid kept in `held` for the gesture -- or
   *  whole, `held` null, as at rest. */
  function splitSources(field, move, held) {
    const moved = reposed(field, move);
    if (!held) return { moved, sources: ready(moved) };
    if (held.key !== move.key) {
      Object.assign(held, {
        key: move.key,
        still: prepared(
          kernels,
          picked(field, (s) => !movesWith(move.key)(s)),
          built,
        ),
        // the grids are laid round the sources where they stood, and kept
        centres: ready(field).centres,
        cache: new Map(),
        grids: {},
      });
    }
    const moving = prepared(kernels, picked(moved, movesWith(move.key)), built);
    return {
      moved,
      sources: {
        field: moved,
        kernels,
        centres: held.centres,
        split: { still: held.still, moving, cache: held.cache },
      },
    };
  }

  /** A new grid round `seeds`, of about `points`, in their plane where the
   *  field keeps to it -- probed first where `probe`, as at rest -- else a
   *  box: `_field_lines`'s order. */
  function laid(sources, sensor, pose, seeds, points, tolerance, probe) {
    const { rules } = sources.field;
    const frame = frameOf(sensor, pose);
    const box = () =>
      computed(
        sources,
        gridAround(sources.centres, seeds, points, [IDENTITY, false]),
        sensor.kind,
        tolerance,
      );
    if (frame[1] && probe) {
      const looked = computed(
        sources,
        gridAround(sources.centres, seeds, rules.probe_points, frame),
        sensor.kind,
        tolerance,
      );
      if (!keepsTo(looked.along, looked.within, rules.across)) return box();
    }
    const got = computed(
      sources,
      gridAround(sources.centres, seeds, points, frame),
      sensor.kind,
      tolerance,
    );
    if (isFlat(got.grid) && !keepsTo(got.along, got.within, rules.across))
      return box();
    return got;
  }

  /** The grid over a set region `box` and the field on it: in its plane
   *  where the pixels lie in it and the field keeps to it, from a coarse
   *  look first; else through the box -- `_region_grid`'s order. At rest,
   *  with a step's room round it (`rimmed`). */
  function regionLaid(sources, sensor, box, seeds, points, tolerance, rest) {
    const { rules } = sources.field;
    const lay = rest ? rimmed : gridIn;
    let flat = false;
    if (inPlaneOf(box, seeds)) {
      const looked = computed(
        sources,
        gridIn(box, rules.probe_points, true),
        sensor.kind,
        tolerance,
      );
      flat = keepsTo(looked.along, looked.within, rules.across);
    }
    let got = computed(sources, lay(box, points, flat), sensor.kind, tolerance);
    if (flat && !keepsTo(got.along, got.within, rules.across)) {
      got = computed(sources, lay(box, points, false), sensor.kind, tolerance);
    }
    return got;
  }

  /** The field on the plane a map is drawn on where the lines do not lie
   *  in one, or are not drawn: a set region's own, else the flat grid the
   *  rule lays round pixels in a plane; null for pixels in none
   *  (`_map_plane`). */
  function planeOf(sources, sensor, pose, seeds, box, points, tolerance, rest) {
    if (box) {
      const grid = (rest ? rimmed : gridIn)(box, points, true);
      return computed(sources, grid, sensor.kind, tolerance);
    }
    const frame = frameOf(sensor, pose);
    if (!frame[1]) return null;
    return computed(
      sources,
      gridAround(sources.centres, seeds, points, frame),
      sensor.kind,
      tolerance,
    );
  }

  /** Sensor `key`'s item where its region is set or its lines are off --
   *  laid afresh, as the session lays it, at `points` -- or null where the
   *  rule's grid and its lines are drawn, which the drag keeps. */
  function freshly(
    saved,
    sources,
    sensor,
    pose,
    seeds,
    region,
    points,
    tolerance,
    rest,
  ) {
    if (!region && saved.lines !== false) return null;
    const box = region ? regionInWorld(region, pose) : null;
    let got = null;
    if (saved.lines === false) {
      // the map alone: its plane is all there is to compute
      got = planeOf(sources, sensor, pose, seeds, box, points, tolerance, rest);
    }
    if (!got) {
      got = box
        ? regionLaid(sources, sensor, box, seeds, points, tolerance, rest)
        : laid(sources, sensor, pose, seeds, points, tolerance, true);
    }
    return { got, box };
  }

  /** The item drawn from `got`, its map's plane computed where the map is
   *  on and the grid is a box, and what the map shows for the bar. */
  function drawnItem(
    saved,
    sources,
    sensor,
    pose,
    seeds,
    got,
    box,
    points,
    tolerance,
    rest,
  ) {
    const { rules } = sources.field;
    const item = itemOf(
      saved,
      sensor,
      rules,
      got.grid,
      got.along,
      got.within,
      seeds,
      box,
    );
    if (!saved.map) return item;
    if (!isFlat(got.grid)) {
      const plane = planeOf(
        sources,
        sensor,
        pose,
        seeds,
        box,
        points,
        tolerance,
        rest,
      );
      if (plane)
        item.map_field = encoded(plane.grid, plane.along, plane.within);
    }
    const shows = mapLevels(item);
    if (shows) item.map_levels = shows;
    return item;
  }

  /** `payload` with sensor `key` moved from its pose there to `pose`, and
   *  its lines `item`: each of its drawings carried rigidly, its pixels
   *  reading the field where they now are (`pixelsAt`, from `sources` at
   *  `tolerance`), its pose said. */
  function movedPayload(
    payload,
    key,
    sensor,
    pose,
    item,
    sources,
    tolerance,
    region = sensor.region ?? null,
  ) {
    const from = sensor;
    const turned = product(pose.orientation, [
      -from.orientation[0],
      -from.orientation[1],
      -from.orientation[2],
      from.orientation[3],
    ]);
    const carry = (p) => {
      const v = turn(turned, [
        p[0] - from.position[0],
        p[1] - from.position[1],
        p[2] - from.position[2],
      ]);
      return [
        v[0] + pose.position[0],
        v[1] + pose.position[1],
        v[2] + pose.position[2],
      ];
    };
    const out = { ...payload };
    for (const [name, value] of Object.entries(payload)) {
      if (!Array.isArray(value) || !value.some((i) => i?.object_id === key))
        continue;
      out[name] = value.map((i) => {
        if (i?.object_id !== key) return i;
        if (name === "fieldlines") return item;
        if (name === "pixels") {
          return pixelsAt(i, sensor, pose, carry, turned, sources, tolerance);
        }
        return carried(i, carry);
      });
    }
    for (const name of ["anchors", "centroids"]) {
      if (payload[name]?.[key])
        out[name] = { ...payload[name], [key]: carry(payload[name][key]) };
    }
    out.ranges = widened(
      payload.ranges,
      ["meshes", "scatters", "pixels"].flatMap((name) =>
        (out[name] ?? []).filter((i) => i?.object_id === key),
      ),
    );
    if (payload.orientations?.[key]) {
      out.orientations = {
        ...payload.orientations,
        [key]: rotvecOf(pose.orientation),
      };
    }
    const sensors = {
      ...payload.page_field.sensors,
      [key]: { ...sensor, ...pose, region },
    };
    out.page_field = { ...payload.page_field, sensors };
    return out;
  }

  const savedItem = (payload, key) =>
    (payload.fieldlines || []).find((i) => i.object_id === key);

  /** Sensor `key`'s lines in `sources`, where it stands in `field`: at a
   *  drag's coarser grid, laid at its first frame and held in `grids` --
   *  a flat one the field leaves taken through the box, as python's -- or
   *  laid again at rest as the session lays them once a source has moved:
   *  `[item, got]`, `got` the grid's field where it is the rule's. */
  function linesAmong(saved, key, field, sources, grids) {
    const sensor = field.sensors[key];
    const { rules } = field;
    const pose = { position: sensor.position, orientation: sensor.orientation };
    const seeds = seedsAt(sensor, pose);
    const region = sensor.region ?? null;
    const rest = !grids;
    const points = rest ? rules.rest_points : rules.drag_points;
    const tolerance = rest ? rules.tolerance.rest : rules.tolerance.drag;
    let got, box;
    const held = grids?.[key];
    if (!held) {
      const fresh = freshly(
        saved,
        sources,
        sensor,
        pose,
        seeds,
        region,
        points,
        tolerance,
        rest,
      );
      ({ got, box } = fresh ?? {
        got: laid(sources, sensor, pose, seeds, points, tolerance, true),
        box: null,
      });
      if (grids) grids[key] = { grid: got.grid, box };
    } else {
      box = held.box;
      got = computed(sources, held.grid, sensor.kind, tolerance);
      if (
        saved.lines !== false &&
        isFlat(got.grid) &&
        !keepsTo(got.along, got.within, rules.across)
      ) {
        const deep = box
          ? gridIn(box, points, false)
          : gridAround(sources.centres, seeds, points, [IDENTITY, false]);
        got = computed(sources, deep, sensor.kind, tolerance);
        held.grid = deep;
      }
    }
    const item = drawnItem(
      saved,
      sources,
      sensor,
      pose,
      seeds,
      got,
      box,
      points,
      tolerance,
      rest,
    );
    return [item, !box && saved.lines !== false ? { ...got, seeds } : null];
  }

  /** `payload` with object `move.key` moved -- a magnet, a coil, a group
   *  of them -- to `field`, its sources there: what it draws carried, its
   *  and its parts' poses said, and every sensor's lines and pixels drawn
   *  again from `sources`. And the sensors' grids at rest, for `rests`. */
  function sourcesMovedPayload(payload, move, field, sources, grids) {
    const ids = new Set([move.key, ...(payload.collections?.[move.key] ?? [])]);
    const rest = !grids;
    const tolerance = rest
      ? field.rules.tolerance.rest
      : field.rules.tolerance.drag;
    const kept = {};
    const out = { ...payload, page_field: field };
    out.fieldlines = (payload.fieldlines || []).map((saved) => {
      const key = saved.object_id;
      if (!field.sensors[key]) return saved;
      const [item, got] = linesAmong(saved, key, field, sources, grids);
      if (got) kept[key] = got;
      return item;
    });
    const still = (p) => p;
    for (const [name, value] of Object.entries(payload)) {
      if (name === "fieldlines" || !Array.isArray(value)) continue;
      const touched = (i) =>
        ids.has(i?.object_id) ||
        (name === "pixels" && field.sensors[i?.object_id]);
      if (!value.some(touched)) continue;
      out[name] = value.map((i) => {
        if (ids.has(i?.object_id)) return carried(i, move.place);
        if (name !== "pixels" || !field.sensors[i?.object_id]) return i;
        const sensor = field.sensors[i.object_id];
        return pixelsAt(
          i,
          sensor,
          sensor,
          still,
          [0, 0, 0, 1],
          sources,
          tolerance,
        );
      });
    }
    out.ranges = widened(
      payload.ranges,
      ["meshes", "scatters"].flatMap((name) =>
        (out[name] ?? []).filter((i) => ids.has(i?.object_id)),
      ),
    );
    for (const name of ["anchors", "centroids"]) {
      if (!payload[name]) continue;
      out[name] = { ...payload[name] };
      for (const id of ids) {
        if (payload[name][id]) out[name][id] = move.place(payload[name][id]);
      }
    }
    if (payload.orientations) {
      out.orientations = { ...payload.orientations };
      for (const id of ids) {
        const r = payload.orientations[id];
        if (r)
          out.orientations[id] = rotvecOf(
            product(move.turned, quaternionOf(r)),
          );
      }
    }
    return [out, kept, ids];
  }

  return {
    /** Sensor `key`'s lines as drawn now: the item, as python's. */
    lines: (key) => savedItem(model.get("payload"), key),
    /** Sensor `key`'s pixels as drawn now, the ``pixels`` item. */
    pixels: (key) =>
      (model.get("payload").pixels || []).find((i) => i.object_id === key),
    /** How long each preview took to work out, in ms, the last first. */
    took: [],
    /** Whether the page can move what `selected` names in `payload`: a
     *  sensor whose lines it draws, or a magnet, a coil or a group of them
     *  python said it may (`page_field.movable`). */
    movable(selected, payload) {
      if (selected.length !== 1) return false;
      const field = payload?.page_field;
      if ((field?.movable ?? []).includes(selected[0])) return true;
      return (
        Boolean(field?.sensors?.[selected[0]]) &&
        Boolean(savedItem(payload, selected[0]))
      );
    },
    begin() {
      gesture = { before: model.get("payload"), held: null };
      return Promise.resolve({ ok: true });
    },
    preview(edits) {
      const started = performance.now();
      const answer = this.answer(edits);
      this.took.unshift(performance.now() - started);
      this.took.length = Math.min(this.took.length, 200);
      return Promise.resolve(answer);
    },
    /** `preview`'s answer to `edits`. */
    answer(edits) {
      const payload = gesture?.before ?? model.get("payload");
      const edit = sourceEdit(payload, edits);
      if (edit) {
        // what stands still kept for the gesture, its grids too
        const held = gesture ? (gesture.split ??= {}) : {};
        const move = moveOf(payload, edit);
        const { moved, sources } = splitSources(payload.page_field, move, held);
        const [scene, , ids] = sourcesMovedPayload(
          payload,
          move,
          moved,
          sources,
          held.grids,
        );
        const partial = [...ids, ...Object.keys(moved.sensors)];
        return { ok: true, scene: { ...scene, partial } };
      }
      const moved = posed(payload, edits);
      if (!moved) return { ok: false };
      const { key, sensor, pose, field, region } = moved;
      const sources = ready(field);
      const seeds = seedsAt(sensor, pose);
      const { rules } = field;
      const saved = savedItem(payload, key);
      const tolerance = rules.tolerance.drag;
      const fresh = freshly(
        saved,
        sources,
        sensor,
        pose,
        seeds,
        region,
        rules.drag_points,
        tolerance,
        false,
      );
      if (fresh || moved.regioned) {
        const { got, box } = fresh ?? {
          got: laid(
            sources,
            sensor,
            pose,
            seeds,
            rules.drag_points,
            tolerance,
            true,
          ),
          box: null,
        };
        const item = drawnItem(
          saved,
          sources,
          sensor,
          pose,
          seeds,
          got,
          box,
          rules.drag_points,
          tolerance,
          false,
        );
        const scene = {
          ...movedPayload(
            payload,
            key,
            sensor,
            pose,
            item,
            sources,
            tolerance,
            region,
          ),
          partial: [key],
        };
        return { ok: true, scene };
      }
      // the grid the drag holds: at first the one at rest, while it serves
      let held = gesture?.held;
      if (!held) {
        const rest = restOf(payload, key, sensor);
        held = rest && holds(rest.grid, seeds, rules.held_margin) ? rest : null;
      }
      if (!held || !holds(held.grid, seeds, rules.held_margin)) {
        held = laid(
          sources,
          sensor,
          pose,
          seeds,
          rules.drag_points,
          rules.tolerance.drag,
          true,
        );
      }
      if (gesture) gesture.held = held;
      const item = drawnItem(
        saved,
        sources,
        sensor,
        pose,
        seeds,
        held,
        null,
        rules.drag_points,
        tolerance,
        false,
      );
      const scene = {
        ...movedPayload(
          payload,
          key,
          sensor,
          pose,
          item,
          sources,
          rules.tolerance.drag,
        ),
        partial: [key],
      };
      return { ok: true, scene };
    },
    /** Switch sensor `key`'s `part` -- its "lines" or its "map" -- on or
     *  off where it stands: a part the page was saved without is drawn
     *  afresh, as the session draws it with its switch turned on. False
     *  where the page has no such sensor or lines. */
    switchPart(key, part, on) {
      const payload = model.get("payload");
      const field = payload?.page_field;
      const sensor = field?.sensors?.[key];
      const was = savedItem(payload, key);
      if (!sensor || !was || (was[part] !== false) === on) return false;
      const saved = { ...was, [part]: on };
      const sources = ready(field);
      const pose = {
        position: sensor.position,
        orientation: sensor.orientation,
      };
      const seeds = seedsAt(sensor, pose);
      const { rules } = field;
      const tolerance = rules.tolerance.rest;
      const fresh = freshly(
        saved,
        sources,
        sensor,
        pose,
        seeds,
        sensor.region ?? null,
        rules.rest_points,
        tolerance,
        true,
      );
      const { got, box } = fresh ?? {
        // the rule's grid: the lines' own where they were drawn, else laid
        got:
          was.lines !== false
            ? restOf(payload, key, sensor)
            : laid(
                sources,
                sensor,
                pose,
                seeds,
                rules.rest_points,
                tolerance,
                true,
              ),
        box: null,
      };
      const item = drawnItem(
        saved,
        sources,
        sensor,
        pose,
        seeds,
        got,
        box,
        rules.rest_points,
        tolerance,
        true,
      );
      const fieldlines = payload.fieldlines.map((i) =>
        i.object_id === key ? item : i,
      );
      undone.push(payload);
      redone.length = 0;
      show({ ...payload, fieldlines });
      return true;
    },
    commit(edits) {
      const payload = gesture?.before ?? model.get("payload");
      gesture = null;
      const edit = sourceEdit(payload, edits);
      if (edit) {
        // every sensor's lines laid again at rest, as python lays them
        const move = moveOf(payload, edit);
        const { moved, sources } = splitSources(payload.page_field, move, null);
        const [next, kept] = sourcesMovedPayload(
          payload,
          move,
          moved,
          sources,
          null,
        );
        rests.set(next, kept);
        undone.push(payload);
        redone.length = 0;
        show(next);
        return Promise.resolve({ ok: true });
      }
      const moved = posed(payload, edits);
      if (!moved)
        return Promise.resolve({
          ok: false,
          error: "a saved page moves its sensors, magnets and coils only",
        });
      const { key, sensor, pose, field, region } = moved;
      const sources = ready(field);
      const seeds = seedsAt(sensor, pose);
      const { rules } = field;
      const saved = savedItem(payload, key);
      const tolerance = rules.tolerance.rest;
      const fresh =
        saved &&
        freshly(
          saved,
          sources,
          sensor,
          pose,
          seeds,
          region,
          rules.rest_points,
          tolerance,
          true,
        );
      if (fresh || (saved && moved.regioned)) {
        const { got, box } = fresh ?? {
          got: laid(
            sources,
            sensor,
            pose,
            seeds,
            rules.rest_points,
            tolerance,
            true,
          ),
          box: null,
        };
        const item = drawnItem(
          saved,
          sources,
          sensor,
          pose,
          seeds,
          got,
          box,
          rules.rest_points,
          tolerance,
          true,
        );
        const next = movedPayload(
          payload,
          key,
          sensor,
          pose,
          item,
          sources,
          tolerance,
          region,
        );
        if (!box && saved.lines !== false)
          rests.set(next, { [key]: { ...got, seeds } });
        undone.push(payload);
        redone.length = 0;
        show(next);
        return Promise.resolve({ ok: true });
      }
      const rest = restOf(payload, key, sensor);
      if (!rest) {
        // no lines of its own to draw again: the page's `movable` says so
        // before a drag, a scene changed under one may not
        return Promise.resolve({
          ok: false,
          error: "this sensor has no field lines to draw again",
        });
      }
      let got;
      if (holds(rest.grid, seeds, rules.rest_margin)) {
        got = rest;
      } else {
        const slid = slide(rest.grid, rest.seeds, seeds);
        if (slid) {
          const [grid, was] = slid;
          const points = pointsOf(grid);
          const n = was.length;
          const fresh = [];
          for (let i = 0; i < n; i++) if (was[i] < 0) fresh.push(i);
          const along = new Float64Array(3 * n);
          const within = new Uint8Array(n);
          for (let i = 0; i < n; i++) {
            if (was[i] < 0) continue;
            along.set(rest.along.subarray(3 * was[i], 3 * was[i] + 3), 3 * i);
            within[i] = rest.within[was[i]];
          }
          if (fresh.length) {
            const asked = new Float64Array(3 * fresh.length);
            fresh.forEach((i, at) =>
              asked.set(points.subarray(3 * i, 3 * i + 3), 3 * at),
            );
            const world = fieldAt(
              sources,
              asked,
              sensor.kind,
              rules.tolerance.rest,
            );
            const values = alongAxes(grid, world);
            const inside = insideAt(sources, asked);
            fresh.forEach((i, at) => {
              along.set(values.subarray(3 * at, 3 * at + 3), 3 * i);
              within[i] = inside[at];
            });
          }
          got = { grid, along, within };
          if (isFlat(grid) && !keepsTo(along, within, rules.across)) {
            got = computed(
              sources,
              gridAround(sources.centres, seeds, rules.rest_points, [
                IDENTITY,
                false,
              ]),
              sensor.kind,
              rules.tolerance.rest,
            );
          }
        } else {
          got = laid(
            sources,
            sensor,
            pose,
            seeds,
            rules.rest_points,
            rules.tolerance.rest,
            true,
          );
        }
      }
      const item = drawnItem(
        saved,
        sources,
        sensor,
        pose,
        seeds,
        got,
        null,
        rules.rest_points,
        tolerance,
        true,
      );
      const next = movedPayload(
        payload,
        key,
        sensor,
        pose,
        item,
        sources,
        rules.tolerance.rest,
      );
      rests.set(next, { [key]: { ...got, seeds } });
      undone.push(payload);
      redone.length = 0;
      show(next);
      return Promise.resolve({ ok: true });
    },
    cancel() {
      const before = gesture?.before;
      gesture = null;
      if (before) show(before);
      return Promise.resolve({ ok: true });
    },
    scene: () => Promise.resolve(model.get("payload")),
    /** Back to the scene before any drag, in one step undo takes back. */
    reset() {
      const now = model.get("payload");
      if (now === origin) return Promise.resolve({ ok: true });
      undone.push(now);
      redone.length = 0;
      show(origin);
      return Promise.resolve({ ok: true });
    },
    undo() {
      if (!undone.length)
        return Promise.resolve({ ok: false, error: "Nothing to undo" });
      redone.push(model.get("payload"));
      show(undone.pop());
      return Promise.resolve({ ok: true });
    },
    redo() {
      if (!redone.length)
        return Promise.resolve({ ok: false, error: "Nothing to redo" });
      undone.push(model.get("payload"));
      show(redone.pop());
      return Promise.resolve({ ok: true });
    },
  };
}
