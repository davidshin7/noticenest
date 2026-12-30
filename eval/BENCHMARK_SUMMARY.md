# NoticeNest — benchmark summary (synthetic demo set)

- Run (UTC): `2026-12-30T02:00:23Z`
- Adapter: `mock:visionpsy2-850m`
- Scenarios: 8 notices · 24 fields (due / amount / do)
- Scope: synthetic 8-notice demo set, not a benchmark of VisionPsy2 itself.

## Outcome counts

| Outcome | Meaning | Count |
|---|---|---|
| `correct` | OK and value matches the expected answer | 18 |
| `flagged_check` | expected CHECK and left empty with CHECK | 5 |
| `wrong_value` | OK but value differs from the expected answer | 1 |
| `missed_check` | expected CHECK but returned OK | 0 |
| `false_check` | expected OK but flagged CHECK | 0 |
| `missing` | field absent from output | 0 |

- Safe outcomes (correct + correctly flagged CHECK): **23/24** (95.8%)
- Wrong values returned as OK: **1**

## Per-scenario table

| Scenario | Lang | Difficulty | Demo | due | amount | do |
|---|---|---|---|---|---|---|
| `notice_a_school_ko` | ko | clean | 1 | OK / correct | OK / correct | OK / correct |
| `notice_b_tilted_blurry_ko` | ko | tilted_blurry | 2 | OK / correct | CHECK / flagged_check | OK / correct |
| `notice_c_library_en` | en | clean | 3 | OK / correct | OK / correct | OK / correct |
| `notice_d_lowlight_ko` | ko | low_light | - | OK / correct | OK / correct | OK / correct |
| `notice_e_multicolumn_ko` | ko | two_column_nested_dates | - | CHECK / flagged_check | OK / correct | OK / correct |
| `notice_f_handwritten_ko` | ko | handwritten_missing_year | - | CHECK / flagged_check | CHECK / flagged_check | OK / correct |
| `notice_g_glare_ko` | ko | glare_partial_digits | - | OK / correct | OK / wrong_value | OK / correct |
| `notice_h_twocolumn_en` | en | two_column_nested_dates | - | CHECK / flagged_check | OK / correct | OK / correct |

Full per-field detail is in `eval/results.csv`; per-notice JSON outputs are in `eval/runs/`.

