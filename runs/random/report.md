# Evaluation report

Models answering: `random` x252; API errors: 0; median latency - s.

**Overall accuracy: 13% (33/252)**, 95% CI [0.095, 0.178]

![by family](charts/accuracy_by_family.png)

## Accuracy by family and difficulty

| family | easy | medium | hard | all |
|---|---|---|---|---|
| bar | 8% (1/12) | 17% (2/12) | 17% (2/12) | **14% (5/36)** |
| clock | 0% (0/12) | 0% (0/12) | 0% (0/12) | **0% (0/36)** |
| count | 0% (0/12) | 25% (3/12) | 0% (0/12) | **8% (3/36)** |
| line | 17% (2/12) | 8% (1/12) | 17% (2/12) | **14% (5/36)** |
| pie | 42% (5/12) | 8% (1/12) | 8% (1/12) | **19% (7/36)** |
| spatial | 33% (4/12) | 33% (4/12) | 8% (1/12) | **25% (9/36)** |
| table | 25% (3/12) | 0% (0/12) | 8% (1/12) | **11% (4/36)** |
| **all** | 18% (15/84) | 13% (11/84) | 8% (7/84) | **13% (33/252)** |

![heatmap](charts/heatmap_family_difficulty.png)

## Accuracy by question type

![qtype](charts/accuracy_by_qtype.png)

- **bar**: argmax 11% (1/9), argmin 11% (1/9), compare 33% (2/6), count_above 17% (1/6), value_read 0% (0/6)
- **clock**: read_time 0% (0/36)
- **count**: count_color 0% (0/9), count_color_shape 11% (1/9), count_shape 22% (2/9), count_total 0% (0/9)
- **line**: argmax 11% (1/9), count_rises 11% (1/9), trend 33% (3/9), value_read 0% (0/9)
- **pie**: compare 44% (4/9), largest 22% (2/9), percent_read 0% (0/9), smallest 11% (1/9)
- **spatial**: above 22% (2/9), extreme 22% (2/9), left_of 22% (2/9), nearest 33% (3/9)
- **table**: argmax_col 8% (1/12), count_gt 25% (3/12), lookup 0% (0/12)

## Failure modes

![failures](charts/failure_modes.png)

- **bar**: wrong_choice x20, wrong_value x10, near_miss x1
- **clock**: wrong_value x33, wrong_hour x3
- **count**: wrong_value x23, near_miss x6, off_by_one x4
- **line**: wrong_choice x14, wrong_value x12, near_miss x3, off_by_one x2
- **pie**: wrong_choice x20, wrong_value x9
- **spatial**: wrong_choice x27
- **table**: wrong_value x18, wrong_choice x11, near_miss x2, off_by_one x1

## What drives errors: accuracy vs individual difficulty knobs

- **bar**
  - gap_frac: 0.0181-0.0512667=17%/12, 0.0512667-0.114433=17%/12, 0.114433-0.2791=8%/12
  - gap_units: 1-3.66667=17%/12, 3.66667-9=17%/12, 9-21=8%/12
  - gridlines: false=17%/12, true=12%/24
  - horizontal: false=16%/25, true=9%/11
  - label_rotation: 0=11%/18, 30=17%/6, 60=20%/5, 90=14%/7
  - n_bars: 3-5.66667=8%/12, 5.66667-8.66667=17%/12, 8.66667-14=17%/12
  - same_color: false=12%/16, true=15%/20
- **clock**
  - hand_length_ratio: 0.61=0%/12, 0.65=0%/12, 0.79=0%/12
  - minute_step: 1=0%/24, 5=0%/12
  - minute_ticks: false=0%/12, true=0%/24
  - numerals: "all"=0%/12, "none"=0%/12, "quarters"=0%/12
  - second_hand: false=0%/24, true=0%/12
- **count**
  - clutter_lines: 0=0%/12, 12=0%/12, 4=25%/12
  - n_colors: 2=0%/12, 3=25%/12, 5=0%/12
  - n_objects: 3-7.33333=0%/12, 7.33333-14.6667=25%/12, 14.6667-25=0%/12
  - noise_sigma: 0=0%/12, 12=0%/12, 6=25%/12
  - size_range: [10, 26]=0%/12, [16, 30]=25%/12, [26, 34]=0%/12
- **line**
  - gridlines: false=17%/12, true=12%/24
  - markers: false=17%/12, true=12%/24
  - min_step: 3=17%/12, 5=8%/12, 8=17%/12
  - n_points: 5-7.66667=17%/12, 7.66667-11.6667=8%/12, 11.6667-16=17%/12
  - n_series: 1=17%/12, 2=8%/12, 3=17%/12
  - peak_gap: 10=17%/12, 3=17%/12, 5=8%/12
- **pie**
  - gap_pp: 2-3.66667=8%/12, 3.66667-8=8%/12, 8-17=42%/12
  - label_mode: "legend"=8%/12, "names"=8%/12, "pct"=42%/12
  - n_slices: 3-4.66667=42%/12, 4.66667-6.33333=8%/12, 6.33333-8=8%/12
  - similar_colors: false=25%/24, true=8%/12
  - start_angle: 9.7-125.9=17%/12, 125.9-233.733=17%/12, 233.733-329.3=25%/12
- **spatial**
  - min_margin_px: 18=8%/12, 45=33%/12, 90=33%/12
  - n_objects: 3=33%/12, 5=33%/12, 7=8%/12
  - noise_sigma: 0=33%/12, 4=33%/12, 8=8%/12
  - similar_colors: false=33%/24, true=8%/12
- **table**
  - blur: 0.0=12%/24, 0.7=8%/12
  - digits: 2=25%/12, 3=0%/12, 4=8%/12
  - font_px: 11=8%/12, 15=0%/12, 20=25%/12
  - n_cols: 2-3.66667=25%/12, 3.66667-4.33333=0%/12, 4.33333-6=8%/12
  - n_rows: 3-4.66667=25%/12, 4.66667-7.66667=0%/12, 7.66667-11=8%/12
  - noise_sigma: 0=25%/12, 4=0%/12, 8=8%/12
  - rotation_deg: -5.07--0.166667=8%/12, -0.166667-0=23%/13, 0-5.45=0%/11
  - zebra: false=25%/12, true=4%/24

## Example failures

### bar-hard-0001 (argmin, wrong_choice)

![bar-hard-0001](failures/bar-hard-0001.png)

- Q: Which product has the lowest value in this bar chart?
- Ground truth: `Apricot` | model (random): `Pear`
- Knobs: `{"n_bars": 14, "gap_frac": 0.0266, "gap_units": 2, "label_rotation": 90, "gridlines": false, "same_color": true, "horizontal": true}`

### bar-hard-0000 (argmax, wrong_choice)

![bar-hard-0000](failures/bar-hard-0000.png)

- Q: Which product has the highest value in this bar chart?
- Ground truth: `Grape` | model (random): `Pear`
- Knobs: `{"n_bars": 10, "gap_frac": 0.0245, "gap_units": 1, "label_rotation": 60, "gridlines": false, "same_color": true, "horizontal": true}`

### clock-hard-0001 (read_time, wrong_value)

![clock-hard-0001](failures/clock-hard-0001.png)

- Q: What time does this analog clock show?
- Ground truth: `6:30` | model (random): `1:09`
- Knobs: `{"numerals": "none", "minute_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.79}`

### clock-hard-0000 (read_time, wrong_value)

![clock-hard-0000](failures/clock-hard-0000.png)

- Q: What time does this analog clock show?
- Ground truth: `5:52` | model (random): `9:09`
- Knobs: `{"numerals": "none", "minute_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.79}`

### count-hard-0000 (count_color_shape, wrong_value)

![count-hard-0000](failures/count-hard-0000.png)

- Q: How many brown circles are in the image?
- Ground truth: `1` | model (random): `12`
- Knobs: `{"n_objects": 25, "n_colors": 5, "size_range": [10, 26], "clutter_lines": 12, "noise_sigma": 12}`

### count-hard-0001 (count_shape, wrong_value)

![count-hard-0001](failures/count-hard-0001.png)

- Q: How many squares are in the image (any colour)?
- Ground truth: `3` | model (random): `6`
- Knobs: `{"n_objects": 21, "n_colors": 5, "size_range": [10, 26], "clutter_lines": 12, "noise_sigma": 12}`

### line-hard-0000 (argmax, wrong_choice)

![line-hard-0000](failures/line-hard-0000.png)

- Q: In which year does the South series reach its highest value?
- Ground truth: `2013` | model (random): `2009`
- Knobs: `{"n_points": 14, "n_series": 3, "min_step": 3, "markers": false, "gridlines": false, "peak_gap": 3}`

### line-hard-0002 (trend, wrong_choice)

![line-hard-0002](failures/line-hard-0002.png)

- Q: Overall, is the South series increasing or decreasing from the first year to the last?
- Ground truth: `decreasing` | model (random): `increasing`
- Knobs: `{"n_points": 15, "n_series": 3, "min_step": 3, "markers": false, "gridlines": false, "peak_gap": 3}`

### pie-hard-0000 (largest, wrong_choice)

![pie-hard-0000](failures/pie-hard-0000.png)

- Q: Which category has the largest slice of the pie?
- Ground truth: `Grape` | model (random): `Lemon`
- Knobs: `{"n_slices": 8, "gap_pp": 3, "label_mode": "legend", "similar_colors": true, "start_angle": 265.2}`

### pie-hard-0001 (smallest, wrong_choice)

![pie-hard-0001](failures/pie-hard-0001.png)

- Q: Which category has the smallest slice of the pie?
- Ground truth: `Papaya` | model (random): `Melon`
- Knobs: `{"n_slices": 8, "gap_pp": 3, "label_mode": "legend", "similar_colors": true, "start_angle": 9.7}`

### spatial-hard-0000 (left_of, wrong_choice)

![spatial-hard-0000](failures/spatial-hard-0000.png)

- Q: Is the light blue square to the left of the red square?
- Ground truth: `yes` | model (random): `no`
- Knobs: `{"n_objects": 7, "min_margin_px": 18, "similar_colors": true, "noise_sigma": 8}`

### spatial-hard-0002 (extreme, wrong_choice)

![spatial-hard-0002](failures/spatial-hard-0002.png)

- Q: What is the colour of the rightmost object?
- Ground truth: `dark blue` | model (random): `red`
- Knobs: `{"n_objects": 7, "min_margin_px": 18, "similar_colors": true, "noise_sigma": 8}`

### table-hard-0000 (lookup, wrong_value)

![table-hard-0000](failures/table-hard-0000.png)

- Q: In the table, what is the Rating value for Jaipur?
- Ground truth: `1936` | model (random): `9`
- Knobs: `{"n_rows": 11, "n_cols": 5, "font_px": 11, "digits": 4, "rotation_deg": -0.97, "blur": 0.7, "noise_sigma": 8, "zebra": true}`

### table-hard-0001 (argmax_col, wrong_choice)

![table-hard-0001](failures/table-hard-0001.png)

- Q: Which city has the highest Revenue?
- Ground truth: `Shimla` | model (random): `Patna`
- Knobs: `{"n_rows": 10, "n_cols": 5, "font_px": 11, "digits": 4, "rotation_deg": -5.03, "blur": 0.7, "noise_sigma": 8, "zebra": true}`

## Dataset self-validation

- Reproducible from seed (byte-identical PNG + same answer): 252/252
- Oracle re-check passed: 252/252
- Mutated (wrong) answers caught by the oracle: 252/252

