# 34 · Getting a reproducible colour change in JPEG and MOV

[Русский](34-Z50-COLOR.ru.md)

## What the camera actually recorded

[CAM] The photos and frames below predate the final ZC3 correction. They document the experiment under one monitor, exposure and white balance setup. Compare within each pair. The targets are creative SDR looks, without a film scan or infrared reference.

<img src="../images/XZ/141.png" width="390" alt="DSC_0141 · AEROCHROME"> <img src="../images/XZ/142.png" width="390" alt="DSC_0142 · LOMO PURPLE"> 

[CAM] DSC_0141 · AEROCHROME / DSC_0142 · LOMO PURPLE

<img src="../images/XZ/151.png" width="390" alt="DSC_0151 · OFF"> <img src="../images/XZ/162.png" width="390" alt="DSC_0162 · SEA GLASS"> 

[CAM] DSC_0151 · OFF / DSC_0162 · SEA GLASS

<img src="../images/XZ/v31.png" width="390" alt="DSC_0172 · SILVER MONO · 31 s"> <img src="../images/XZ/v43.png" width="390" alt="DSC_0172 · CINESTILL 800T · 43 s"> 

[CAM] DSC_0172 · SILVER MONO · 31 s / DSC_0172 · CINESTILL 800T · 43 s

## From shutter failure to one continuous movie

[CAM] [Early comparison of 0118–0121](../builds/sd-menu-xz/report/compare.json) found 0120 and 0121 close to 0119, with differences of 4.06 and 3.77 levels across 128 patches. OFF on 0118 was unconfirmed. The pictures alone cannot identify the selected profile. Subsequent tests logged the file and profile together.

1. [CAM] [DIAG 2](../builds/sd-menu-xz/report/sd-mf-20261216-173601/LUTTEST.TXT) stopped without a JPEG. Two photos in an earlier attempt were taken by hand. DIAG 3 fell back to manual shutter release. [0129–0146](../builds/sd-menu-xz/cal/LUT00001.TXT) provided OFF plus 17 looks. The first series included ISO changes. LOG 10, LOG 12, CINE and WARM were NKC curves.
2. [CAM] [VID00001](../builds/sd-menu-xz/report/video/v1-card/VID00001.TXT) stopped at ISP SOURCES NOT READY. The live P25 source used alternate entries. [V2](../builds/sd-menu-xz/cal/VID00002.TXT) reached 18 steps in DSC_0150. Changes in table identifiers alone did not establish the colours of the recorded frames.
3. [CAM] The first fitted profiles used separate CP and CV files. [JPEG 0151–0168](../builds/sd-menu-xz/cal2/LUT00002.TXT) at ISO 140 completed, but [DSC_0171](../builds/sd-menu-xz/cal2/VID00003.TXT) stopped applying changes on SEA GLASS at 33.276 s. The original profile was restored.
4. [CAM] [V4 / DSC_0172](../builds/sd-menu-xz/cal3/VID00004.TXT) ran at 3840×2160, 25 fps, 2,940 frames. SEA GLASS was requested at 33.010 s. All 18 steps completed and OFF returned. Five segments still showed a neutral shift consistent with the preceding look. The repeated RGB readback 3247448073 is also the all-zero pattern.
5. [UNI] V5 retries only the resident RGB tables up to ten times in the first 1.05 s. The [fault test](../builds/sd-menu-xz/cal3/drops.json) skipped four ordinary writes for each suspect profile and one SEA GLASS dispatch. The 18 register hashes matched the [control](../builds/sd-menu-xz/cal3/video.json). The exact final files still need a new physical recording.

## How to read the numbers

[CAM] For each step the measurement is the median of 144 chart patches sampled 1.05–2.70 s after the command. The target is the digital Z3D transform of the same OFF frame. MAE is the mean absolute RGB channel difference on a 0–255 scale. Neutral shifts of 3.5 levels or more relative to the JPEG shift excluded five segments. The 12 accepted segments of 0172 averaged **4.13**. Three gaps used 0171. SEA GLASS and AEROCHROME have only photo and model support for the final video adjustment.

[HYP] The last column predicts a joint change across available sources, using four held-out groups of patches. The mean moved from 4.22 to 3.81. NORDIC PORTRAIT stayed unchanged because the benefit was below 0.05. Adjustments to AEROCHROME and LOMO PURPLE preserve the neutral ramp. Their saturated colours are the least predictable. No claim of film accuracy or measured post-update improvement follows from this test.

| ZC | Look | Start in 0172, s | Video evidence | 0172 MAE before update | Model before → after |
|---|---|---:|---|---:|---:|
| ZC01 | SUNSET | 3.02 | 0172 | 2.85 | 2.96 → 2.47 |
| ZC02 | ARCTIC | 6.02 | 0171 | — | 3.07 → 2.66 |
| ZC03 | FLAT 10 SDR | 9.00 | 0171 | — | 3.18 → 2.88 |
| ZC04 | FLAT 12 SDR | 12.00 | 0172 | 4.01 | 3.71 → 3.28 |
| ZC05 | CINE SDR | 15.00 | 0172 | 1.85 | 1.82 → 1.67 |
| ZC06 | WARM SDR | 18.01 | 0172 | 1.71 | 1.93 → 1.76 |
| ZC07 | INFRARED VIBES | 21.00 | 0171 | — | 5.41 → 5.24 |
| ZC08 | NORDIC PORTRAIT | 24.02 | 0172 | 1.52 | kept |
| ZC09 | AMBER DUSK | 27.00 | 0172 | 2.91 | 2.90 → 2.74 |
| ZC10 | SILVER MONO | 30.02 | 0172 | 6.50 | 6.68 → 5.53 |
| ZC11 | SEA GLASS | 33.01 | JPEG + model | — | 2.12 → 1.86 |
| ZC12 | AEROCHROME | 36.00 | JPEG + model | — | 8.02 → 7.81 |
| ZC13 | LOMO PURPLE | 39.01 | 0172 | 9.18 | 9.39 → 9.09 |
| ZC14 | CINESTILL 800T | 42.00 | 0172 | 4.57 | 4.61 → 4.06 |
| ZC15 | PORTRA 400 | 45.02 | 0172 | 5.02 | 4.83 → 4.08 |
| ZC16 | KODAK 2383 | 48.01 | 0172 | 4.62 | 4.77 → 3.93 |
| ZC17 | ALEXA 709 | 51.01 | 0172 | 4.89 | 4.84 → 4.19 |

[Patch readings](../builds/sd-menu-xz/cal3/samples.csv) · [Fit results](../builds/sd-menu-xz/cal3/results.json) · [Fit code](../builds/sd-menu-xz/cal3_fit.py) · [Operation and test procedure](35-Z50-XZ.md)


## Six additional looks [STATIC]

The [generator](../tools/lut-xv/make.py) produces the original XV pairs and [33³ cubes](https://github.com/n510z/z50-open-gate/tree/main/collection/releases/luts-and-sd-addons/XZ-20261216/cube-sources). Use calibrated ZC12–17 on XZ.

| Look | Intent and limits |
|---|---|
| AEROCHROME | Raspberry foliage. No IR data is captured, so green objects can change too. |
| LOMO PURPLE | Green becomes purple and yellow turns pink. Check the green to teal boundary. |
| CINESTILL 800T | Cool shadows and warm lights. No synthetic halation or grain. |
| PORTRA 400 | Lifted shadows and softer skin tones. Warm white balance can accentuate yellow. |
| KODAK 2383 | Dense blacks and contrast for SDR input. Watch for loss of shadow detail. |
| ALEXA 709 | Restrained saturation and soft highlights for Standard SDR. No LogC conversion. |

## Bit depth and reproducibility

[CAM] [Nine MOVs](../tools/lut-xv/report/video-depth.json) 0094–0096 and 0098–0103 decode as H.264, 8 bits per component, 4:2:0. These measurements establish the output format. Internal ISP precision cannot be inferred from them.

[UNI] The [original six XV looks](../tools/lut-xv/report/metrics.json) gave a mean error of 0.046–0.231 levels between the cube and register model over 286,715 input RGB samples. On 65,536 synthetic samples, 10.14% and 8.99% went out of range for AEROCHROME and LOMO PURPLE. These are model results. In a working copy of z50-sd-mods, enter tools/lut-xv and run `py -3.12 -B make.py`, `py -3.12 -B metrics.py` and `py -3.12 -B chart.py`. The chart is produced locally. Captured patch values and logs are supplied separately.
