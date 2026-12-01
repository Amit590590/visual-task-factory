# Evaluation report

Models answering: `gemini-3.5-flash-lite` x252; API errors: 0; median latency 1.8 s.

**Overall accuracy: 96% (241/252)**, 95% CI [0.924, 0.975]; random baseline 13% (33/252)

![by family](charts/accuracy_by_family.png)

## Accuracy by family and difficulty

| family | easy | medium | hard | all | random |
|---|---|---|---|---|---|
| bar | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** | 14% (5/36) |
| clock | 83% (10/12) | 67% (8/12) | 83% (10/12) | **78% (28/36)** | 0% (0/36) |
| count | 100% (12/12) | 100% (12/12) | 92% (11/12) | **97% (35/36)** | 8% (3/36) |
| line | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** | 14% (5/36) |
| pie | 100% (12/12) | 100% (12/12) | 83% (10/12) | **94% (34/36)** | 19% (7/36) |
| spatial | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** | 25% (9/36) |
| table | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** | 11% (4/36) |
| **all** | 98% (82/84) | 95% (80/84) | 94% (79/84) | **96% (241/252)** | 13% (33/252) |

![heatmap](charts/heatmap_family_difficulty.png)

## Accuracy by question type

![qtype](charts/accuracy_by_qtype.png)

- **bar**: argmax 100% (9/9), argmin 100% (9/9), compare 100% (6/6), count_above 100% (6/6), value_read 100% (6/6)
- **clock**: read_time 78% (28/36)
- **count**: count_color 100% (9/9), count_color_shape 100% (9/9), count_shape 100% (9/9), count_total 89% (8/9)
- **line**: argmax 100% (9/9), count_rises 100% (9/9), trend 100% (9/9), value_read 100% (9/9)
- **pie**: compare 100% (9/9), largest 89% (8/9), percent_read 100% (9/9), smallest 89% (8/9)
- **spatial**: above 100% (9/9), extreme 100% (9/9), left_of 100% (9/9), nearest 100% (9/9)
- **table**: argmax_col 100% (12/12), count_gt 100% (12/12), lookup 100% (12/12)

## Failure modes

![failures](charts/failure_modes.png)

- **bar**: none
- **clock**: near_miss x4, wrong_hour x4
- **count**: near_miss x1
- **line**: none
- **pie**: wrong_choice x2
- **spatial**: none
- **table**: none

## What drives errors: accuracy vs individual difficulty knobs

- **bar**
  - gap_frac: 0.0181-0.0512667=100%/12, 0.0512667-0.114433=100%/12, 0.114433-0.2791=100%/12
  - gap_units: 1-3.66667=100%/12, 3.66667-9=100%/12, 9-21=100%/12
  - gridlines: false=100%/12, true=100%/24
  - horizontal: false=100%/25, true=100%/11
  - label_rotation: 0=100%/18, 30=100%/6, 60=100%/5, 90=100%/7
  - n_bars: 3-5.66667=100%/12, 5.66667-8.66667=100%/12, 8.66667-14=100%/12
  - same_color: false=100%/16, true=100%/20
- **clock**
  - hand_length_ratio: 0.61=83%/12, 0.65=67%/12, 0.79=83%/12
  - minute_step: 1=75%/24, 5=83%/12
  - minute_ticks: false=83%/12, true=75%/24
  - numerals: "all"=83%/12, "none"=83%/12, "quarters"=67%/12
  - second_hand: false=75%/24, true=83%/12
- **count**
  - clutter_lines: 0=100%/12, 12=92%/12, 4=100%/12
  - n_colors: 2=100%/12, 3=100%/12, 5=92%/12
  - n_objects: 3-7.33333=100%/12, 7.33333-14.6667=100%/12, 14.6667-25=92%/12
  - noise_sigma: 0=100%/12, 12=92%/12, 6=100%/12
  - size_range: [10, 26]=92%/12, [16, 30]=100%/12, [26, 34]=100%/12
- **line**
  - gridlines: false=100%/12, true=100%/24
  - markers: false=100%/12, true=100%/24
  - min_step: 3=100%/12, 5=100%/12, 8=100%/12
  - n_points: 5-7.66667=100%/12, 7.66667-11.6667=100%/12, 11.6667-16=100%/12
  - n_series: 1=100%/12, 2=100%/12, 3=100%/12
  - peak_gap: 10=100%/12, 3=100%/12, 5=100%/12
- **pie**
  - gap_pp: 2-3.66667=83%/12, 3.66667-8=100%/12, 8-17=100%/12
  - label_mode: "legend"=83%/12, "names"=100%/12, "pct"=100%/12
  - n_slices: 3-4.66667=100%/12, 4.66667-6.33333=100%/12, 6.33333-8=83%/12
  - similar_colors: false=100%/24, true=83%/12
  - start_angle: 9.7-125.9=92%/12, 125.9-233.733=92%/12, 233.733-329.3=100%/12
- **spatial**
  - min_margin_px: 18=100%/12, 45=100%/12, 90=100%/12
  - n_objects: 3=100%/12, 5=100%/12, 7=100%/12
  - noise_sigma: 0=100%/12, 4=100%/12, 8=100%/12
  - similar_colors: false=100%/24, true=100%/12
- **table**
  - blur: 0.0=100%/24, 0.7=100%/12
  - digits: 2=100%/12, 3=100%/12, 4=100%/12
  - font_px: 11=100%/12, 15=100%/12, 20=100%/12
  - n_cols: 2-3.66667=100%/12, 3.66667-4.33333=100%/12, 4.33333-6=100%/12
  - n_rows: 3-4.66667=100%/12, 4.66667-7.66667=100%/12, 7.66667-11=100%/12
  - noise_sigma: 0=100%/12, 4=100%/12, 8=100%/12
  - rotation_deg: -5.07--0.166667=100%/12, -0.166667-0=100%/13, 0-5.45=100%/11
  - zebra: false=100%/12, true=100%/24

## Example failures

### clock-hard-0005 (read_time, wrong_hour)

![clock-hard-0005](failures/clock-hard-0005.png)

- Q: What time does this analog clock show?
- Ground truth: `2:23` | model (gemini-3.5-flash-lite): `1:23`
- Knobs: `{"numerals": "none", "minute_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.79}`

### clock-hard-0009 (read_time, wrong_hour)

![clock-hard-0009](failures/clock-hard-0009.png)

- Q: What time does this analog clock show?
- Ground truth: `2:33` | model (gemini-3.5-flash-lite): `1:35`
- Knobs: `{"numerals": "none", "minute_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.79}`

### count-hard-0007 (count_total, near_miss)

![count-hard-0007](failures/count-hard-0007.png)

- Q: How many coloured shapes are there in total? (Ignore any thin grey lines.)
- Ground truth: `21` | model (gemini-3.5-flash-lite): `24`
- Knobs: `{"n_objects": 21, "n_colors": 5, "size_range": [10, 26], "clutter_lines": 12, "noise_sigma": 12}`

### pie-hard-0001 (smallest, wrong_choice)

![pie-hard-0001](failures/pie-hard-0001.png)

- Q: Which category has the smallest slice of the pie?
- Ground truth: `Papaya` | model (gemini-3.5-flash-lite): `Cherry`
- Knobs: `{"n_slices": 8, "gap_pp": 3, "label_mode": "legend", "similar_colors": true, "start_angle": 9.7}`

### pie-hard-0008 (largest, wrong_choice)

![pie-hard-0008](failures/pie-hard-0008.png)

- Q: Which category has the largest slice of the pie?
- Ground truth: `Lemon` | model (gemini-3.5-flash-lite): `Grape`
- Knobs: `{"n_slices": 8, "gap_pp": 2, "label_mode": "legend", "similar_colors": true, "start_angle": 168.9}`

## Dataset self-validation

- Reproducible from seed (byte-identical PNG + same answer): 252/252
- Oracle re-check passed: 252/252
- Mutated (wrong) answers caught by the oracle: 252/252

