# Evaluation report

Models answering: `gemini-3.5-flash-lite` x56; API errors: 0; median latency 1.8 s.

**Overall accuracy: 82% (46/56)**, 95% CI [0.702, 0.9]; random baseline 12% (7/56)

![by family](charts/accuracy_by_family.png)

## Accuracy by family and difficulty

| family | extreme | all | random |
|---|---|---|---|
| bar | 88% (7/8) | **88% (7/8)** | 0% (0/8) |
| clock | 75% (6/8) | **75% (6/8)** | 0% (0/8) |
| count | 50% (4/8) | **50% (4/8)** | 12% (1/8) |
| line | 75% (6/8) | **75% (6/8)** | 12% (1/8) |
| pie | 88% (7/8) | **88% (7/8)** | 12% (1/8) |
| spatial | 100% (8/8) | **100% (8/8)** | 38% (3/8) |
| table | 100% (8/8) | **100% (8/8)** | 12% (1/8) |
| **all** | 82% (46/56) | **82% (46/56)** | 12% (7/56) |

![heatmap](charts/heatmap_family_difficulty.png)

## Accuracy by question type

![qtype](charts/accuracy_by_qtype.png)

- **bar**: argmax 100% (2/2), argmin 50% (1/2), compare 100% (1/1), count_above 100% (1/1), value_read 100% (2/2)
- **clock**: read_time 75% (6/8)
- **count**: count_color 50% (1/2), count_color_shape 100% (2/2), count_shape 50% (1/2), count_total 0% (0/2)
- **line**: argmax 50% (1/2), count_rises 50% (1/2), trend 100% (2/2), value_read 100% (2/2)
- **pie**: compare 100% (2/2), largest 50% (1/2), percent_read 100% (2/2), smallest 100% (2/2)
- **spatial**: above 100% (2/2), extreme 100% (2/2), left_of 100% (2/2), nearest 100% (2/2)
- **table**: argmax_col 100% (3/3), count_gt 100% (2/2), lookup 100% (3/3)

## Failure modes

![failures](charts/failure_modes.png)

- **bar**: wrong_choice x1
- **clock**: wrong_hour x1, near_miss x1
- **count**: off_by_one x2, wrong_value x1, near_miss x1
- **line**: wrong_choice x1, off_by_one x1
- **pie**: wrong_choice x1
- **spatial**: none
- **table**: none

## What drives errors: accuracy vs individual difficulty knobs

- **bar**
  - gap_frac: 0.0086-0.00886667=67%/3, 0.00886667-0.0119333=100%/2, 0.0119333-0.014=100%/3
  - horizontal: false=100%/3, true=80%/5
  - n_bars: 21=100%/3, 22=100%/1, 23=50%/2, 24=100%/2
- **count**
  - n_objects: 30-33.6667=67%/3, 33.6667-36.6667=0%/2, 36.6667-42=67%/3
- **line**
  - n_points: 20-20.3333=100%/3, 20.3333-22.6667=50%/2, 22.6667-24=67%/3
- **pie**
  - gap_pp: 1=100%/5, 2=67%/3
  - n_slices: 10=83%/6, 9=100%/2
  - start_angle: 87.8-115.233=100%/3, 115.233-223.933=100%/2, 223.933-347.9=67%/3
- **table**
  - n_rows: 14=100%/1, 15=100%/4, 16=100%/3
  - rotation_deg: -9.73-0.646667=100%/3, 0.646667-6.12667=100%/2, 6.12667-7.92=100%/3

## Example failures

### bar-extreme-0006 (argmin, wrong_choice)

![bar-extreme-0006](failures/bar-extreme-0006.png)

- Q: Which product has the lowest value in this bar chart?
- Ground truth: `Kokum` | model (gemini-3.5-flash-lite): `Lychee`
- Knobs: `{"n_bars": 23, "gap_frac": 0.0087, "gap_units": 1, "label_rotation": 90, "gridlines": false, "same_color": true, "horizontal": true}`

### clock-extreme-0001 (read_time, wrong_hour)

![clock-extreme-0001](failures/clock-extreme-0001.png)

- Q: What time does this analog clock show?
- Ground truth: `12:28` | model (gemini-3.5-flash-lite): `1:26`
- Knobs: `{"numerals": "none", "minute_ticks": false, "hour_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.87}`

### clock-extreme-0006 (read_time, near_miss)

![clock-extreme-0006](failures/clock-extreme-0006.png)

- Q: What time does this analog clock show?
- Ground truth: `7:02` | model (gemini-3.5-flash-lite): `7:05`
- Knobs: `{"numerals": "none", "minute_ticks": false, "hour_ticks": false, "second_hand": true, "minute_step": 1, "hand_length_ratio": 0.87}`

### count-extreme-0002 (count_color, wrong_value)

![count-extreme-0002](failures/count-extreme-0002.png)

- Q: How many orange shapes are in the image?
- Ground truth: `5` | model (gemini-3.5-flash-lite): `9`
- Knobs: `{"n_objects": 30, "n_colors": 6, "size_range": [8, 18], "clutter_lines": 20, "noise_sigma": 16}`

### count-extreme-0003 (count_total, near_miss)

![count-extreme-0003](failures/count-extreme-0003.png)

- Q: How many coloured shapes are there in total? (Ignore any thin grey lines.)
- Ground truth: `35` | model (gemini-3.5-flash-lite): `32`
- Knobs: `{"n_objects": 35, "n_colors": 6, "size_range": [8, 18], "clutter_lines": 20, "noise_sigma": 16}`

### line-extreme-0004 (argmax, wrong_choice)

![line-extreme-0004](failures/line-extreme-0004.png)

- Q: In which year does the North series reach its highest value?
- Ground truth: `2010` | model (gemini-3.5-flash-lite): `2011`
- Knobs: `{"n_points": 24, "n_series": 4, "min_step": 2, "markers": false, "gridlines": false, "peak_gap": 2}`

### line-extreme-0003 (count_rises, off_by_one)

![line-extreme-0003](failures/line-extreme-0003.png)

- Q: In how many years did the North series go up compared with the previous year?
- Ground truth: `17` | model (gemini-3.5-flash-lite): `16`
- Knobs: `{"n_points": 22, "n_series": 4, "min_step": 2, "markers": false, "gridlines": false, "peak_gap": 2}`

### pie-extreme-0000 (largest, wrong_choice)

![pie-extreme-0000](failures/pie-extreme-0000.png)

- Q: Which category has the largest slice of the pie?
- Ground truth: `Apple` | model (gemini-3.5-flash-lite): `Pear`
- Knobs: `{"n_slices": 10, "gap_pp": 2, "label_mode": "legend", "similar_colors": true, "start_angle": 347.9}`

## Dataset self-validation

- Reproducible from seed (byte-identical PNG + same answer): 56/56
- Oracle re-check passed: 56/56
- Mutated (wrong) answers caught by the oracle: 56/56

