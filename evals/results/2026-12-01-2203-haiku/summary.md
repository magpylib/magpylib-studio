# Agent evaluation, 2026-12-01-2203

Model `haiku`, 1 run(s) per task and condition, checkout `40fca39`. Tokens are
input + output, cache reads included; time is the median run's, in seconds; cost
is what Claude Code reported.

| task               | condition | passed | turns | tokens | time s | cost $ | refusals | skill read |
| ------------------ | --------- | ------ | ----- | ------ | ------ | ------ | -------- | ---------- |
| checkerboard       | magpylib  | 1/1    | 5     | 82882  | 11     | 0.005  | 0        | 1/1        |
| checkerboard       | plain     | 0/1    | 4     | 48452  | 16     | 0.003  | 0        | 0/1        |
| coil_target        | magpylib  | 1/1    | 9     | 168446 | 29     | 0.008  | 0        | 1/1        |
| coil_target        | plain     | 1/1    | 4     | 70400  | 18     | 0.005  | 0        | 0/1        |
| field_above_magnet | magpylib  | 1/1    | 6     | 102337 | 9      | 0.005  | 0        | 1/1        |
| field_above_magnet | plain     | 1/1    | 11    | 159748 | 42     | 0.008  | 0        | 0/1        |
| halbach_stack      | magpylib  | 1/1    | 21    | 621393 | 137    | 0.026  | 0        | 1/1        |
| halbach_stack      | plain     | 1/1    | 17    | 400777 | 152    | 0.027  | 0        | 0/1        |
| halbach_twelve     | magpylib  | 1/1    | 4     | 49053  | 7      | 0.003  | 0        | 0/1        |
| halbach_twelve     | plain     | 1/1    | 4     | 48618  | 8      | 0.003  | 0        | 0/1        |
| halbach_uniformity | magpylib  | 1/1    | 6     | 90388  | 16     | 0.005  | 0        | 0/1        |
| halbach_uniformity | plain     | 0/1    | 5     | 82660  | 12     | 0.004  | 0        | 0/1        |
| sensor_at_field    | magpylib  | 1/1    | 6     | 82079  | 12     | 0.005  | 0        | 1/1        |
| sensor_at_field    | plain     | 1/1    | 3     | 62457  | 17     | 0.007  | 0        | 0/1        |
| sweep_gap          | magpylib  | 1/1    | 5     | 81442  | 12     | 0.004  | 0        | 0/1        |
| sweep_gap          | plain     | 1/1    | 5     | 65672  | 11     | 0.004  | 0        | 0/1        |

| condition | passed | cost $ |
| --------- | ------ | ------ |
| magpylib  | 8/8    | 0.06   |
| plain     | 6/8    | 0.06   |
