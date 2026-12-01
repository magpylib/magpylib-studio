# Agent evaluation, 2026-12-01-2140

**Plain superseded:** its environment still had magpylib 5.2.3 and no skill; see
`2026-12-01-2203-haiku` for plain and magpylib (with its own skill) on 6.3.0.
The studio rows stand.

Model `haiku`, 1 run(s) per task and condition, checkout `40fca39`. Tokens are
input + output, cache reads included; time is the median run's, in seconds; cost
is what Claude Code reported.

| task               | condition | passed | turns | tokens  | time s | cost $ | refusals | skill read |
| ------------------ | --------- | ------ | ----- | ------- | ------ | ------ | -------- | ---------- |
| checkerboard       | plain     | 0/1    | 4     | 48893   | 19     | 0.005  | 0        | 0/1        |
| checkerboard       | studio    | 1/1    | 6     | 90451   | 23     | 0.006  | 0        | 1/1        |
| coil_target        | plain     | 1/1    | 5     | 75513   | 33     | 0.006  | 0        | 0/1        |
| coil_target        | studio    | 1/1    | 16    | 323936  | 41     | 0.011  | 1        | 1/1        |
| field_above_magnet | plain     | 1/1    | 10    | 191400  | 53     | 0.008  | 0        | 0/1        |
| field_above_magnet | studio    | 1/1    | 8     | 94915   | 29     | 0.006  | 0        | 0/1        |
| halbach_stack      | plain     | 0/1    | 26    | 1202613 | 265    | 0.050  | 0        | 0/1        |
| halbach_stack      | studio    | 1/1    | 35    | 1328742 | 210    | 0.043  | 0        | 1/1        |
| halbach_twelve     | plain     | 1/1    | 4     | 49044   | 17     | 0.003  | 0        | 0/1        |
| halbach_twelve     | studio    | 1/1    | 9     | 184594  | 27     | 0.009  | 0        | 1/1        |
| halbach_uniformity | plain     | 1/1    | 5     | 49957   | 18     | 0.003  | 0        | 0/1        |
| halbach_uniformity | studio    | 1/1    | 9     | 159369  | 20     | 0.008  | 0        | 1/1        |
| make_parametric    | studio    | 1/1    | 9     | 137181  | 17     | 0.006  | 0        | 1/1        |
| repair_refused     | studio    | 1/1    | 9     | 114926  | 15     | 0.006  | 0        | 1/1        |
| sensor_at_field    | plain     | 1/1    | 10    | 110697  | 43     | 0.006  | 0        | 0/1        |
| sensor_at_field    | studio    | 1/1    | 9     | 120582  | 71     | 0.013  | 0        | 0/1        |
| sweep_gap          | plain     | 1/1    | 6     | 65102   | 18     | 0.004  | 0        | 0/1        |
| sweep_gap          | studio    | 1/1    | 10    | 142403  | 16     | 0.007  | 0        | 1/1        |

| condition | passed | cost $ |
| --------- | ------ | ------ |
| plain     | 6/8    | 0.09   |
| studio    | 10/10  | 0.11   |
