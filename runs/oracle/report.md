# Evaluation report

Models answering: `oracle` x252; API errors: 0; median latency - s.

**Overall accuracy: 100% (252/252)**, 95% CI [0.985, 1.0]

![by family](charts/accuracy_by_family.png)

## Accuracy by family and difficulty

| family | easy | medium | hard | all |
|---|---|---|---|---|
| bar | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| clock | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| count | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| line | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| pie | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| spatial | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| table | 100% (12/12) | 100% (12/12) | 100% (12/12) | **100% (36/36)** |
| **all** | 100% (84/84) | 100% (84/84) | 100% (84/84) | **100% (252/252)** |

![heatmap](charts/heatmap_family_difficulty.png)

## Accuracy by question type

![qtype](charts/accuracy_by_qtype.png)

- **bar**: argmax 100% (9/9), argmin 100% (9/9), compare 100% (6/6), count_above 100% (6/6), value_read 100% (6/6)
- **clock**: read_time 100% (36/36)
- **count**: count_color 100% (9/9), count_color_shape 100% (9/9), count_shape 100% (9/9), count_total 100% (9/9)
- **line**: argmax 100% (9/9), count_rises 100% (9/9), trend 100% (9/9), value_read 100% (9/9)
- **pie**: compare 100% (9/9), largest 100% (9/9), percent_read 100% (9/9), smallest 100% (9/9)
- **spatial**: above 100% (9/9), extreme 100% (9/9), left_of 100% (9/9), nearest 100% (9/9)
- **table**: argmax_col 100% (12/12), count_gt 100% (12/12), lookup 100% (12/12)

## Failure modes

![failures](charts/failure_modes.png)

- **bar**: none
- **clock**: none
- **count**: none
- **line**: none
- **pie**: none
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
  - hand_length_ratio: 0.61=100%/12, 0.65=100%/12, 0.79=100%/12
  - minute_step: 1=100%/24, 5=100%/12
  - minute_ticks: false=100%/12, true=100%/24
  - numerals: "all"=100%/12, "none"=100%/12, "quarters"=100%/12
  - second_hand: false=100%/24, true=100%/12
- **count**
  - clutter_lines: 0=100%/12, 12=100%/12, 4=100%/12
  - n_colors: 2=100%/12, 3=100%/12, 5=100%/12
  - n_objects: 3-7.33333=100%/12, 7.33333-14.6667=100%/12, 14.6667-25=100%/12
  - noise_sigma: 0=100%/12, 12=100%/12, 6=100%/12
  - size_range: [10, 26]=100%/12, [16, 30]=100%/12, [26, 34]=100%/12
- **line**
  - gridlines: false=100%/12, true=100%/24
  - markers: false=100%/12, true=100%/24
  - min_step: 3=100%/12, 5=100%/12, 8=100%/12
  - n_points: 5-7.66667=100%/12, 7.66667-11.6667=100%/12, 11.6667-16=100%/12
  - n_series: 1=100%/12, 2=100%/12, 3=100%/12
  - peak_gap: 10=100%/12, 3=100%/12, 5=100%/12
- **pie**
  - gap_pp: 2-3.66667=100%/12, 3.66667-8=100%/12, 8-17=100%/12
  - label_mode: "legend"=100%/12, "names"=100%/12, "pct"=100%/12
  - n_slices: 3-4.66667=100%/12, 4.66667-6.33333=100%/12, 6.33333-8=100%/12
  - similar_colors: false=100%/24, true=100%/12
  - start_angle: 9.7-125.9=100%/12, 125.9-233.733=100%/12, 233.733-329.3=100%/12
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

## Dataset self-validation

- Reproducible from seed (byte-identical PNG + same answer): 252/252
- Oracle re-check passed: 252/252
- Mutated (wrong) answers caught by the oracle: 252/252

