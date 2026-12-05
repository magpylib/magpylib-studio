# Roadmap — what studio becomes, and in what order

**Status:** written 2026-10-05, amended 2026-10-06 and 2026-10-07, restructured
2026-10-08, R9 taken up 2026-10-11 and built 2026-10-12, brought up to date
2026-10-24, R5's and R7's order decided that day. This is the one list of what
is next: each step says what it is, why, and when it is done. What is built is
in the [changelog](../vscode-extension/CHANGELOG.md) and
[architecture.md](architecture.md); why the project is shaped this way is in
[direction.md](direction.md); each decision taken on the way is a record in
[decisions.md](decisions.md).

The positioning the order serves (direction.md §1): studio is the verifiable
magnetics design loop. Humans, code and agents edit one parametric document;
every candidate gets an exact field in milliseconds; FEM validation is one step
away; the log replays.

**Where it stands, 2026-10-24.** R1, R2, R3's step 1 and R9 are built. Releases
0.5 to 0.7 went to the notebook widget and the 3D view: the panels inside the
widget, the view cube and the scale, overlaps, field lines, the colour bar,
drags on a slow machine (decisions 0018–0036, and the changelog). None of that
is a step below. R3's step 2, R4's next round and R5 have not moved since
2026-10-08; R7's order changed on 2026-10-24 (0037).

---

## 1. The steps, in order

### R1 — The script tab shows builder code, and its save applies ✅

Done 2026-10-06:
[decision 0007](decisions.md#0007-the-script-tab-is-builder-code).

### R2 — Units ✅

Done 2026-10-06 and 07: [decision 0008](decisions.md#0008-units-are-metadata).
The emitters' side of the boundary waits for R7.

### R3 — The agent interface: scene functions, on its own copy first, then on the open scene

**Decided 2026-10-07**:
[decision 0009](decisions.md#0009-agents-write-builder-code-through-a-skill).
The code is the interface, and how it reaches the engine comes second.

**What.** One way in: the agent's Python, a scene function. In scope for that
code:

| In scope              | What it is                                                                                             |
| --------------------- | ------------------------------------------------------------------------------------------------------ |
| a scene function      | `fn.build()` on its own copy; on the open scene (step 2), one undo step per run, refused whole (R1)    |
| reads                 | the scene as a function (`to_builder_script`), and the variables                                       |
| the field             | `get_field`, `sweep`, `goal_seek` on the scene's session; other helpers, if R4 shows them worth having |
| `validate` (after R7) | the FEM job API, refusal-first, per `plans/fem.md` §12–13                                              |

**Step 1 — on its own copy: the skill ✅** (2026-10-07). An Agent Skill inside
the package, `magpylib_studio/.agents/skills/magpylib-studio/`, in the
library-skills layout, so it ships with the version it describes and
`uvx library-skills` links it into a project. The agent writes a scene function,
runs it with plain Python, reads the field through the scene's session, and the
person opens the result in the studio. Its API reference is generated from the
code with a test that the two agree, and the tests run every example in it.

**Step 2 — on the open scene: a way in.** The person sees the agent's edits
arrive in the panel, each one an undo away. Today only the extension reaches the
engine, through the stdio of the process it started. The engine also listens on
a local connection only the person's account can use (with a token, as Jupyter's
kernels and marimo's server have one), and a small command runs a scene script
against the open scene — `magpylib-studio run script.py`, the counterpart of
marimo pair's `execute-code`. The engine then has to tell the panel that its
scene changed, which the panel today learns only from its own calls; FEM's jobs
need the same server-initiated messages (V3), and so does the notebook view.
**Every run names its scene**: a file or a session; with neither, the scene in
front, which the extension tells the engine; with no scene in front, refused
(plans/several-scenes.md §3). Every message the engine sends names its session.
In VS Code an agent's save of a scene file already reaches its open tab, as one
undo step (the plan's §4), so this step is for hosts with no file.

**In a marimo notebook the way in exists already.** Through marimo pair an agent
runs code in the kernel that holds an editable `SceneWidget`'s session, reads
`widget.selected` and assigns it; once R5 moves the selection into the session,
`widget.selected` becomes the widget's view of it. Missing there: the view
follows edits made through its own calls only, so a scene built against its
session from outside leaves it stale until the next. A change hook on the
session closes that — step 2's message, in the kernel.

**MCP when a host needs it.** Only a host with no terminal — Claude Desktop,
ChatGPT — needs an MCP server, and there running Python is new power. So it
comes with R5's view in the chat, which is MCP anyway, as an adapter over step
2's entry point, each run approved in the chat.

**Done when.** A run against the open scene lands as one undo step, refused
whole with its line when it fails, and the panel shows it without being asked.

### R4 — Evaluate with agents, before adding more

**What.** About twenty magnetics tasks with checkable targets: a Halbach ring
with B ≥ 0.1 T uniform to 2 % across a bore in at most N magnets; a coil giving
1 mT on axis 5 cm away with at most 100 turns; a sweep with the field reported
at a probe; a scene whose edit was refused, to repair; after R5, "this magnet".
Run first by an agent with plain magpylib and by the same agent with the skill,
headless; then through R3's step 2 and marimo pair once they exist. Record
success, tokens, turns and refusals. Keep the set in the repo and re-run it when
the interface changes.

**Why.** direction.md §9.4 names agent reliability the thinnest evidence and
asks for it to be counted. marimo pair's write-up gives no numbers, and
marimo-lens's paper says its effects "remain to be established".

**Started 2026-10-07:** [evals/](../evals/README.md), the runner and the first
ten tasks. First pass 2026-10-08, one run each, sonnet: plain 8/8, studio 10/10,
studio at 1.9× the cost on the shared tasks, most of it on the open design,
where the agent searched one guess per turn. A Haiku pass the same day
([notes](../evals/results/2026-10-08-haiku-agent-fixes/notes.md)) found two
misreadings, of `spin` and of how to open a saved scene, both fixed in the skill
and the error messages; studio still cost about twice plain on a one-off sweep.
Its reading: for a one-off calculation an agent with plain magpylib is cheaper;
studio's case is the design a person goes on working on. **2026-12-01, Haiku,
three conditions** (the multi-variable search in the skill by then; a `magpylib`
condition added, plain with magpylib's own skill): on the eight shared tasks no
skill passed 6/8, failing on units; magpylib's skill 8/8 at $0.060; studio 8/8
at $0.103, about 1.7× — the October reading holds against a skill too. **Next:**
three runs each for a spread; the other ten tasks.

### R5 — Pointing at the scene, then the view in the chat

**Amended 2026-10-06** after marimo-lens: attention first, the chat second.
**Order decided 2026-10-24:** pointing first.

**What, first: the person points, and the agent points back.** Mark a magnet, a
collection or a region of the 3D view and leave a note; the agent receives the
object ids, the steps that made them (the log's events, and the lines of the
scene function that write them), the variables they depend on, and an image. The
other way, the agent outlines objects, frames them, and walks the person through
a design, one object and one sentence at a time. Lens's rule holds here too:
pointing edits nothing; the agent edits, through R3. Two routes, sharing that
provenance:

- **in marimo**, the widget as a source of Lens targets: its legend rows carry
  `data-marimo-lens-target`, the object's label, and a `render-source` naming
  the line of the scene function that creates the object, so Lens points at
  magnets with nothing of studio's own in between. Check first that Lens finds
  them inside the widget's own DOM, and what its image capture makes of the
  WebGL canvas.
- **in VS Code**, the same channel natively: the tree's and the view's
  selection, and a note, handed to the agent through R3's way in. The selection
  and the note go into the session, not the extension (today each host keeps its
  own), so an agent in a plain terminal reads them the same way
  ([direction.md §8](direction.md#8-what-agents-actually-need--the-evidence-is-split)).

**Then: the view in the chat, as an MCP App.** The agent builds, and the person
sees the scene and drags its variables in the same conversation, the sliders
calling back. `to_html` already makes the view one self-contained HTML file;
what is missing is the host bridge for the sliders. Check the current MCP Apps
spec before building.

**Why the order.** Pointing serves the places the work already happens and costs
little, since `selected` is synced both ways already. The chat view serves one
more place, at the price of a host bridge.

### R6 — A skill for magpylib-studio

**Folded into R3** and started as its step 1. What it says: magpylib's
conventions (SI units, diameter not radius, polarization in the object's own
frame), the scene function's rules, what each refusal means and how to fix it,
and, once R5 exists, how to point and be pointed at. Present tense and current
capability only (`plans/fem.md` §13.1): authoring and the field now, the open
scene when step 2 exists, FEM when FEM exists.

### R7 — FEM, through material-response, Maxwell after

**Decided 2026-10-24**:
[decision 0037](decisions.md#0037-fem-is-material-responses-extra-and-studio-calls-it).
magpylib-material-response took FEM on as an optional `[fem]` extra on NGSolve,
scoped to verification
([material-response#82](https://github.com/magpylib/magpylib-material-response/issues/82)):
what `plans/fem.md` put in a `magpylib-fem` package of its own (M1 to M4) is
built there. Studio builds no solver. In this order:

1. units (R2) ✅;
2. material-response's first milestone: magnets and soft parts in a uniform
   field, `study_fem` and `compare` (its work, not studio's);
3. studio calls it (M7): a scene's objects to `study_fem`, a comparison across a
   variable through `sweep()`, the solve as a job off the engine's loop (V3),
   refusals before results (V4, `plans/fem.md` §12–13); `susceptibility` carried
   in the document (M1 below);
4. the pyAEDT emitter (M6) after, for people who check a design in Ansys (R8),
   with the signature conformance (§8.4) and golden text (§8.3) in CI, written
   one scene to one design, so a folder of scenes can later become one AEDT
   project of several designs (R9), a scene's variants a parametric table so one
   Maxwell run solves each; its tier 0 checked against magpylib and the open
   solver both.

**Why this order.** CI can run the open route, and material-response is building
it anyway; a Maxwell check is a manual run on a licensed seat (`plans/fem.md`
§8.6). Why an emitter and not an LLM translating: `plans/fem.md` §15.

### R8 — Values and results back from Ansys

**What.** Two flows back, no geometry: **design variable values** after an
Optimetrics run, arriving as a variant named after the run
([0026](decisions.md#0026-variants-are-named-value-sets-inside-a-scene)) over
the studio's variables of the same names (with R2's unit conversion), to compare
and use; and **Maxwell's field at the sensor points**, into the comparison view
(`plans/fem.md` §12).

**Why not geometry.** An AEDT project holds far more than magpylib can:
booleans, iron, nonlinear B-H, windings, boundaries, mesh settings. Mapping that
back is lossy and wrong without saying so.

### R9 — Several scenes: a project is a folder, a scene is a file ✅

Done 2026-10-12 ([#35](https://github.com/magpylib/magpylib-studio/pull/35)) and
released in 0.5.0, as [plans/several-scenes.md](plans/several-scenes.md) planned
it: no container format; a tab per `.magpy.json`, the studio as a VS Code custom
editor; the side bar holding every open scene; one engine, a session per open
scene; objects copied, cut and dragged across scenes with their variables;
unsaved work offered back after a crash; scripts run outside the engine.
Variants came in this step
([0026](decisions.md#0026-variants-are-named-value-sets-inside-a-scene), #32).

### R10 and later

- **Structure kept in sync as a layer** (decision 0006's level 2) — designed,
  not started; it is an override layer, and `plans/instancing.md` warns where
  those go wrong.
- **Instancing** (`plans/instancing.md`, F2; the GUI as its parameter binder,
  F3) — unchanged; a placed instance is one more call in a scene function when
  it exists.
- **The Inspector into the widget** ✅ (decision 0023): the object panel,
  compact, beside the sliders; the sidebar mounts the same module in full. The
  sidebar's dialog for a name the scene lacks (`ensureVariablesDefined`) can go
  now that the engine makes the name itself. The history stays the extension's.
  Slots for a host's own layout, and a widget per panel for hosts that place
  outputs apart, when a host asks.
- **A scene as a page anyone can open** — `to_html` with the views for listed
  variable values computed ahead, as marimo-studio's prepared exports do; and
  the widget inside a marimo-studio view. A scene's variants ✅ (decision 0050,
  [#118](https://github.com/magpylib/magpylib-studio/issues/118)). Editing in
  the page itself, with Pyodide loaded on demand, was probed and parked
  ([#69](https://github.com/magpylib/magpylib-studio/issues/69)): about 43 MB
  and 11 s before the first edit, paid again on each open.
- **More from variants**: the field per variant (`sweep` over variants,
  recording nothing), and two variants side by side, a view of one scene at
  another variant's values.
- **A Merge of two variables** — a rename onto an existing one, its uses
  repointed — when someone asks; a pasted copy's `radius_2` is the case.

## 2. Also tracked

Work that is not a step above but gates one, named as the old task list named it
so that older notes still read:

- **M1 — `susceptibility` / μr as a documented magpylib property.** The
  `physical`-mode input (`plans/fem.md` §3.2). Without a shared convention the
  exporter invents its own home for μr and it differs from
  `magpylib-material-response`'s, and tier 1's three-way comparison silently
  compares magnets that are not the same magnet. **Settled by 0037:**
  material-response's documented `obj.susceptibility`, a scalar or one value per
  axis, is the convention. Left: studio's document carries it, which it does not
  yet.
- **M2 — Public constructor-parameter introspection in magpylib.** Studio
  hardcodes `_PARAM_ATTRS`; the physics layer needs the identical table, so a
  new magnet class in core would fall silently through both copies. Done when
  `get_params` reads it instead of the literal tuple.
- **V3 — Jobs in the RPC protocol.** A worker subprocess, server-initiated
  notifications, a job id space, cancellation. `serve()` is a strictly serial
  blocking loop, so a solve through it freezes the whole UI; mesh reorientation
  already blocks it for 16 s. Shared with R3 step 2's "the scene changed"
  message. Scripts already run outside the engine (R9).
- **V4 — Refusal-first job API.** Errors, not warnings, on a residual without
  convergence metadata, a solve past budget, a comparison mixing `ideal` and
  `physical` (`plans/fem.md` §13.5). Decide the shape early even if the work
  lands late: the cost rises the longer callers depend on permissive behaviour.
- **V5 — Source/probe hash partition.** A content hash over field-affecting
  events only, excluding sensors and pixel grids. Solve once, probe forever;
  undo back to a solved state is a cache hit.
- **F4 — Grow `expressions.py` toward Starlark.** Deliberately not scheduled
  (direction.md §5.4): the right answer and the expensive one. Nothing forces
  the choice yet.

**Not scheduled, and why:** the skill's FEM part (a skill may only describe an
API that exists).

## 3. Decisions waiting on Alex

The scene-as-a-function plan is built (decision 0017); what is left of it is
proposing the hook upstream, `magpylib.record`, which needs a magpylib
maintainer's yes.

Ask each one as a plain question with a recommended answer; the R3 four went
unanswered for two days because nobody asked them.

- **A plot of the studio's own beside the view**
  ([#158](https://github.com/magpylib/magpylib-studio/issues/158)): magpylib's
  subplots in the widget backend, a plot against a variable with goal seek on
  it, a probe line's profile, or none. Recommended: magpylib's subplots, scoped
  by its own `show()` spec; it supersedes 0055's rejection of subplots.
- **One copy of the grid rules** (after #178): `pagefield.mjs` keeps a second
  copy of `_field_lines`' grid rules -- where a grid goes, flat or a box, a set
  region's, the slide at release -- which every page feature makes larger.
  Recommended: the view lays grids itself and asks python only for the field and
  inside at points, as the page asks the kernels, and python's copy goes;
  against it, a round trip a grid, and run frames asking the same.

Decided 2026-10-24, on Alex's go-ahead: R7's open solver is material-response's
`[fem]` extra, before the Maxwell emitter (0037); R5's pointing comes before the
view in the chat.
