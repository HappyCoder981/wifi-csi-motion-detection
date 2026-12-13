# Real-Time Human Motion Detection Using Wi-Fi Channel State Information (CSI) Without Additional Hardware

I walked across the room three times. The detector raised two alerts. Looking at the trace, I could see three clear rises in the signal. The surprise was in the gap between the first two walks.

This is a small experiment with an Intel AX201 laptop and a home router. I used the laptop's built-in radio to measure changes in the Wi-Fi channel, then checked why a live detector sometimes kept reporting motion after I stopped.

[Read the two-page paper (PDF)](paper/wifi-csi-motion-detection.pdf) · [Inspect the measurements](data/frame_changes.csv) · [Run the analysis](#reproducing-the-results)

![Run B. The live threshold leaves the first two walks connected. A replay using the threshold from Run A separates them.](figures/walk-stop.png)

*Figure 1. The shaded intervals mark the on-screen walking cues. Each step is a one-second score. The bars show consecutive high scores that qualified for an alert. The dots mark when the third high second ended.*

## What happened at the first stop?

At 35 seconds the screen told me to stop. The change score fell from 15.41 in the first second of that pause to 2.47 two seconds later. Even the lowest score during the entire pause, 1.6681, was above the live threshold of 1.5004. The detector had no reason to reset. Its first alert spanned two walks.

That observation led to a simple question. How much did the result depend on the twenty seconds used to estimate the baseline?

## Two runs in the same room

I used a TP-Link Archer VR300 and a laptop running a live Ubuntu 22.04.5 session with kernel `6.8.0-40-generic`. The [FeitCSI driver](https://github.com/KuskoSoft/FeitCSI-iwlwifi/tree/729678ca0bbcd0234a68d8e3859dfa6ac98e1a38) exposed CSI from the Intel Wi-Fi 6 AX201. I kept the laptop stationary and filtered the measurements to the connected access point. Five pings per second to the local gateway provided traffic. The filter also allowed other traffic from that access point.

Each recording lasted 85 seconds. I stayed still for the first 25 seconds, then followed three pairs of ten-second walk and stop cues. I started the first walk late in Run A. In Run B I followed all three cues. These labels describe the schedule, with timing checked by self-report. There was no independent motion sensor.

| Run | CSI frames | Usable frame pairs | Baseline median | Median absolute deviation | Threshold |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 476 | 455 | 4.3159 | 1.5810 | 11.3479 |
| B | 487 | 464 | 1.1557 | 0.0775 | 1.5004 |

Run A recorded scores. Run B also displayed live alerts. Both used the same scoring and calibration rules. The much quieter calibration in B produced a lower threshold. The experiment did not isolate the cause of that difference.

## From a Wi-Fi frame to an alert

A single signal-strength reading had shown little variation in an earlier check. CSI let me follow how the relative amplitudes changed across the channel.

1. **Reduce each frame.** The selected frame format reported two receive paths, two transmit paths and 242 subcarriers. For each of the four paths I took the magnitude of each complex value, divided by the path mean and averaged the result in 24 contiguous groups. This left 96 values per frame. Group boundaries were `floor(j × 242 / 24)` for `j = 0 … 24`.
2. **Compare nearby frames.** I measured 100 times the root mean square difference between two 96-value vectors. Pairs had to be 40–450 ms apart. A frame arriving too soon left the reference unchanged. After a longer gap, the new frame became the reference without yielding a distance.
3. **Score one second.** I assigned each distance to the second of its later frame and took the median. A valid bin needed at least three frames and two distances. All 170 bins qualified.
4. **Calibrate once per run.** I discarded the first five seconds and used the next twenty. The threshold was the median score plus `3 × 1.4826 × MAD`, where MAD is the median absolute deviation from that median. Scores and thresholds were rounded to four decimals.
5. **Wait for persistence.** After calibration, three consecutive scores strictly above the threshold triggered an alert at the end of the third second. A missing score or a score at or below the threshold reset the streak. Walking cues played no part in this decision.

## Replaying the same minute

I kept the Run B scores fixed and substituted the threshold from Run A. The table includes every second of the six cues, including transitions.

| Evaluation | Above threshold during walk cues | Above threshold during stop cues | Alert trigger times |
| --- | ---: | ---: | --- |
| Run B, live | 28 / 30 s | 21 / 30 s | 30 s, 68 s |
| Run B, replay with A's threshold | 26 / 30 s | 4 / 30 s | 30 s, 49 s, 69 s |

The higher threshold removed 17 above-threshold seconds during the stops at a cost of two during the walks. All four remaining high scores during stop cues fell within two seconds of a transition. When I excluded the first two seconds of each cue, as the original console summary did, the replay gave 24/24 walking and 0/24 stopped seconds above threshold. That cleaner result hides all four disagreements with the cue schedule.

Choosing this comparison after inspecting the trace makes it exploratory. One person, one room and two short runs cannot establish accuracy in another room. A still person and an empty room were never compared. The next experiment would fix the decision rules in advance, timestamp actual movements independently and reserve a separate day for testing.

## Reproducing the results

Use Python 3.9 or later. The analysis runs offline with the standard library on Windows, macOS or Linux. It reads the supplied measurements and makes no changes to the wireless adapter.

```sh
python analysis.py
python -m unittest -v
```

The [CSV](data/frame_changes.csv) contains one row per accepted CSI frame. `run` identifies the recording, `elapsed_s` is time relative to its start, and `change` is the pairwise distance defined above. An empty field means no pair qualified. The public analysis begins with those distances. It reproduces the scores, thresholds, cue counts and alert times. Raw radio samples, network identifiers and the Linux capture driver are excluded.

## References

1. Miroslav Hutar, Peter Brida and Juraj Machaj. [FeitCSI, the 802.11 CSI tool](https://feitcsi.kuskosoft.com/), 2023. Capture software.
2. Koichi Tokunaga et al. [Pre-processing of CSI signal for Wi-Fi sensing-based motion detection](https://doi.org/10.1587/nolta.16.506). *Nonlinear Theory and Its Applications, IEICE*, 16(3), 506–518, 2025. Related work on amplitude bias and temporal noise.
