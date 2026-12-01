# Evaluation report

Models answering: `random` x56; API errors: 0; median latency - s.

**Overall accuracy: 12% (7/56)**, 95% CI [0.062, 0.236]

![by family](charts/accuracy_by_family.png)

## Accuracy by family and difficulty

| family | extreme | all |
|---|---|---|
| bar | 0% (0/8) | **0% (0/8)** |
| clock | 0% (0/8) | **0% (0/8)** |
| count | 12% (1/8) | **12% (1/8)** |
| line | 12% (1/8) | **12% (1/8)** |
| pie | 12% (1/8) | **12% (1/8)** |
| spatial | 38% (3/8) | **38% (3/8)** |
| table | 12% (1/8) | **12% (1/8)** |
| **all** | 12% (7/56) | **12% (7/56)** |

![heatmap](charts/heatmap_family_difficulty.png)

## Accuracy by question type

![qtype](charts/accuracy_by_qtype.png)

- **bar**: argmax 0% (0/2), argmin 0% (0/2), compare 0% (0/1), count_above 0% (0/1), value_read 0% (0/2)
- **clock**: read_time 0% (0/8)
- **count**: count_color 0% (0/2), count_color_shape 0% (0/2), count_shape 50% (1/2), count_total 0% (0/2)
- **line**: argmax 0% (0/2), count_rises 0% (0/2), trend 50% (1/2), value_read 0% (0/2)
- **pie**: compare 50% (1/2), largest 0% (0/2), percent_read 0% (0/2), smallest 0% (0/2)
- **spatial**: above 50% (1/2), extreme 0% (0/2), left_of 100% (2/2), nearest 0% (0/2)
- **table**: argmax_col 33% (1/3), count_gt 0% (0/2), lookup 0% (0/3)

## Failure modes

![failures](charts/failure_modes.png)

- **bar**: wrong_choice x5, wrong_value x2, near_miss x1
- **clock**: wrong_value x7, near_miss x1
- **count**: wrong_value x6, off_by_one x1
- **line**: wrong_value x4, wrong_choice x3
- **pie**: wrong_choice x5, wrong_value x1, near_miss x1
- **spatial**: wrong_choice x5
- **table**: wrong_value x4, wrong_choice x2, near_miss x1

## What drives errors: accuracy vs individual difficulty knobs

- **bar**
  - gap_frac: 0.0086-0.00886667=0%/3, 0.00886667-0.0119333=0%/2, 0.0119333-0.014=0%/3
  - horizontal: false=0%/3, true=0%/5
  - n_bars: 21=0%/3, 22=0%/1, 23=0%/2, 24=0%/2
- **count**
  - n_objects: 30-33.6667=33%/3, 33.6667-36.6667=0%/2, 36.6667-42=0%/3
- **line**
  - n_points: 20-20.3333=0%/3, 20.3333-22.6667=50%/2, 22.6667-24=0%/3
- **pie**
  - gap_pp: 1=20%/5, 2=0%/3
  - n_slices: 10=17%/6, 9=0%/2
  - start_angle: 87.8-115.233=33%/3, 115.233-223.933=0%/2, 223.933-347.9=0%/3
- **table**
  - n_rows: 14=0%/1, 15=25%/4, 16=0%/3
  - rotation_deg: -9.73-0.646667=0%/3, 0.646667-6.12667=50%/2, 6.12667-7.92=0%/3

## Example failures

### bar-extreme-0003 (compare, wrong_choice)

![bar-extreme-0003](failures/bar-extreme-0003.png)

- Q: Which bar is taller: Banana or Mango?
- Ground truth: `Banana` | model (random): `Mango`
- Knobs: `{"n_bars": 21, "gap_frac": 0.0137, "gap_units": 1, "label_rotation": 90, "gridlines": false, "same_color": true, "horizontal": false}`

### bar-extreme-0005 (argmax, wrong_choice)

![bar-extreme-0005](failures/bar-extreme-0005.png)

- Q: Which product has the highest value in this bar chart?
- Ground truth: `Durian` | model (random): `Melon`
- Knobs: `{"n_bars": 24, "gap_frac": 0.014, "gap_units": 1, "label_rotation": 90, "gridlines": false, "same_color": true, "horizontal": true}`

### clock-extreme-0002 (read_time, wrong_value)

![clock-extreme-0002](failures/clock-extreme-0002.png)

- Q: What time does this analog clock show?
- Ground truth: `8:54` | model (random): `10:13`
- Knobs: `{"numerals": "none", "minute_ticks": false, "hour_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.87}`

### clock-extreme-0003 (read_time, wrong_value)

![clock-extreme-0003](failures/clock-extreme-0003.png)

- Q: What time does this analog clock show?
- Ground truth: `10:13` | model (random): `10:52`
- Knobs: `{"numerals": "none", "minute_ticks": false, "hour_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.87}`

### count-extreme-0000 (count_color_shape, off_by_one)

![count-extreme-0000](failures/count-extreme-0000.png)

- Q: How many green circles are in the image?
- Ground truth: `1` | model (random): `0`
- Knobs: `{"n_objects": 31, "n_colors": 6, "size_range": [8, 18], "clutter_lines": 20, "noise_sigma": 16}`

### count-extreme-0003 (count_total, wrong_value)

![count-extreme-0003](failures/count-extreme-0003.png)

- Q: How many coloured shapes are there in total? (Ignore any thin grey lines.)
- Ground truth: `35` | model (random): `9`
- Knobs: `{"n_objects": 35, "n_colors": 6, "size_range": [8, 18], "clutter_lines": 20, "noise_sigma": 16}`

### line-extreme-0001 (value_read, wrong_value)

![line-extreme-0001](failures/line-extreme-0001.png)

- Q: What is the value of the North series in 2014?
- Ground truth: `62` | model (random): `74.16575705525264`
- Knobs: `{"n_points": 23, "n_series": 4, "min_step": 2, "markers": false, "gridlines": false, "peak_gap": 2}`

### line-extreme-0003 (count_rises, wrong_value)

![line-extreme-0003](failures/line-extreme-0003.png)

- Q: In how many years did the North series go up compared with the previous year?
- Ground truth: `17` | model (random): `4`
- Knobs: `{"n_points": 22, "n_series": 4, "min_step": 2, "markers": false, "gridlines": false, "peak_gap": 2}`

### pie-extreme-0000 (largest, wrong_choice)

![pie-extreme-0000](failures/pie-extreme-0000.png)

- Q: Which category has the largest slice of the pie?
- Ground truth: `Apple` | model (random): `Lemon`
- Knobs: `{"n_slices": 10, "gap_pp": 2, "label_mode": "legend", "similar_colors": true, "start_angle": 347.9}`

### pie-extreme-0002 (percent_read, wrong_value)

![pie-extreme-0002](failures/pie-extreme-0002.png)

- Q: Approximately what percentage of the pie is Pear?
- Ground truth: `14` | model (random): `77.31002567118047`
- Knobs: `{"n_slices": 9, "gap_pp": 2, "label_mode": "legend", "similar_colors": true, "start_angle": 99.2}`

### spatial-extreme-0003 (nearest, wrong_choice)

![spatial-extreme-0003](failures/spatial-extreme-0003.png)

- Q: What is the colour of the object closest to the cyan square?
- Ground truth: `pink` | model (random): `brown`
- Knobs: `{"n_objects": 9, "min_margin_px": 8, "similar_colors": true, "noise_sigma": 10}`

### spatial-extreme-0001 (above, wrong_choice)

![spatial-extreme-0001](failures/spatial-extreme-0001.png)

- Q: Is the orange square above the pink triangle?
- Ground truth: `yes` | model (random): `no`
- Knobs: `{"n_objects": 9, "min_margin_px": 8, "similar_colors": true, "noise_sigma": 10}`

### table-extreme-0001 (argmax_col, wrong_choice)

![table-extreme-0001](failures/table-extreme-0001.png)

- Q: Which city has the highest Orders?
- Ground truth: `Delhi` | model (random): `Nagpur`
- Knobs: `{"n_rows": 14, "n_cols": 7, "font_px": 9, "digits": 5, "rotation_deg": 7.92, "blur": 0.9, "noise_sigma": 10, "zebra": true}`

### table-extreme-0005 (count_gt, wrong_value)

![table-extreme-0005](failures/table-extreme-0005.png)

- Q: How many cities have Sales greater than 37787?
- Ground truth: `13` | model (random): `3`
- Knobs: `{"n_rows": 16, "n_cols": 7, "font_px": 9, "digits": 5, "rotation_deg": 7.37, "blur": 0.9, "noise_sigma": 10, "zebra": true}`

## Dataset self-validation

- Reproducible from seed (byte-identical PNG + same answer): 56/56
- Oracle re-check passed: 56/56
- Mutated (wrong) answers caught by the oracle: 56/56

