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

### bar-easy-0001 (argmin, wrong_choice)

![bar-easy-0001](failures/bar-easy-0001.png)

- Q: Which product has the lowest value in this bar chart?
- Ground truth: `Apple` | model (random): `Plum`
- Knobs: `{"n_bars": 4, "gap_frac": 0.1736, "gap_units": 16, "label_rotation": 0, "gridlines": true, "same_color": false, "horizontal": false}`

### bar-easy-0004 (count_above, wrong_value)

![bar-easy-0004](failures/bar-easy-0004.png)

- Q: How many bars have a value greater than 54?
- Ground truth: `2` | model (random): `11.0`
- Knobs: `{"n_bars": 5, "gap_frac": 0.1611, "gap_units": 11, "label_rotation": 0, "gridlines": true, "same_color": false, "horizontal": false}`

### clock-easy-0001 (read_time, wrong_value)

![clock-easy-0001](failures/clock-easy-0001.png)

- Q: What time does this analog clock show?
- Ground truth: `12:30` | model (random): `10:15`
- Knobs: `{"numerals": "all", "minute_ticks": true, "second_hand": false, "minute_step": 5, "hand_length_ratio": 0.61}`

### count-easy-0000 (count_color_shape, off_by_one)

![count-easy-0000](failures/count-easy-0000.png)

- Q: How many pink stars are in the image?
- Ground truth: `3` | model (random): `4.0`
- Knobs: `{"n_objects": 3, "n_colors": 2, "size_range": [26, 34], "clutter_lines": 0, "noise_sigma": 0}`

### count-easy-0001 (count_shape, near_miss)

![count-easy-0001](failures/count-easy-0001.png)

- Q: How many stars are in the image (any colour)?
- Ground truth: `1` | model (random): `3.0`
- Knobs: `{"n_objects": 4, "n_colors": 2, "size_range": [26, 34], "clutter_lines": 0, "noise_sigma": 0}`

### line-easy-0002 (trend, wrong_choice)

![line-easy-0002](failures/line-easy-0002.png)

- Q: Overall, is the line increasing or decreasing from the first year to the last?
- Ground truth: `decreasing` | model (random): `increasing`
- Knobs: `{"n_points": 5, "n_series": 1, "min_step": 8, "markers": true, "gridlines": true, "peak_gap": 10}`

### line-easy-0001 (value_read, near_miss)

![line-easy-0001](failures/line-easy-0001.png)

- Q: What is the value of the line in 1998?
- Ground truth: `73` | model (random): `65.6831911103396`
- Knobs: `{"n_points": 5, "n_series": 1, "min_step": 8, "markers": true, "gridlines": true, "peak_gap": 10}`

### pie-easy-0002 (percent_read, wrong_value)

![pie-easy-0002](failures/pie-easy-0002.png)

- Q: Approximately what percentage of the pie is Plum?
- Ground truth: `50` | model (random): `93.06715254717164`
- Knobs: `{"n_slices": 4, "gap_pp": 14, "label_mode": "pct", "similar_colors": false, "start_angle": 27.9}`

### pie-easy-0001 (smallest, wrong_choice)

![pie-easy-0001](failures/pie-easy-0001.png)

- Q: Which category has the smallest slice of the pie?
- Ground truth: `Plum` | model (random): `Apricot`
- Knobs: `{"n_slices": 3, "gap_pp": 10, "label_mode": "pct", "similar_colors": false, "start_angle": 329.3}`

### spatial-easy-0000 (left_of, wrong_choice)

![spatial-easy-0000](failures/spatial-easy-0000.png)

- Q: Is the blue square to the left of the black square?
- Ground truth: `no` | model (random): `yes`
- Knobs: `{"n_objects": 3, "min_margin_px": 90, "similar_colors": false, "noise_sigma": 0}`

### spatial-easy-0002 (extreme, wrong_choice)

![spatial-easy-0002](failures/spatial-easy-0002.png)

- Q: What is the colour of the rightmost object?
- Ground truth: `black` | model (random): `red`
- Knobs: `{"n_objects": 3, "min_margin_px": 90, "similar_colors": false, "noise_sigma": 0}`

### table-easy-0000 (lookup, wrong_value)

![table-easy-0000](failures/table-easy-0000.png)

- Q: In the table, what is the Visitors value for Jaipur?
- Ground truth: `30` | model (random): `11.0`
- Knobs: `{"n_rows": 4, "n_cols": 2, "font_px": 20, "digits": 2, "rotation_deg": 0.0, "blur": 0.0, "noise_sigma": 0, "zebra": false}`

### table-easy-0001 (argmax_col, wrong_choice)

![table-easy-0001](failures/table-easy-0001.png)

- Q: Which city has the highest Orders?
- Ground truth: `Delhi` | model (random): `Shimla`
- Knobs: `{"n_rows": 3, "n_cols": 3, "font_px": 20, "digits": 2, "rotation_deg": 0.0, "blur": 0.0, "noise_sigma": 0, "zebra": false}`

## Dataset self-validation

- Reproducible from seed (byte-identical PNG + same answer): 252/252
- Oracle re-check passed: 252/252
- Mutated (wrong) answers caught by the oracle: 252/252

