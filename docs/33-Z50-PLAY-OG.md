# 33 · The bottom band and the wrong frame size

[Русский](33-Z50-PLAY-OG.ru.md)

## Five plays of DSC_0068 [CAM]

On XM the 3840×2560 movie was decoded correctly on a PC. PLAY 4 counted 260 display calls over five plays. It retained four early samples and one final sample. The ten test points at the bottom matched the I-frame. None matched P-frames 3, 7 or 11. The same slot held clean frame 1 and damaged frame 11. The repeated area was already present before LCD scaling.

<img src="../images/XZ/play4.png" width="820" alt="XM player sample">

Left to right, the player input, LCD layer and an empty USB preview. The empty panel tells us nothing about the recorded image. [Samples](../builds/sd-menu-xm-play4/report/check-20261216-101900-741220/results.json) · [reference model](../builds/sd-menu-xm-play4/report/check-20261216-101900-741220/reference-trial.json)

[HYP] Simulating wraparound of the reference luma plane every 2²³ samples in groups of four rows brought the last-frame mean error from 95.558 to 0.874 levels. Peak error still reached 40. This does not identify a particular register.

## What each attempt changed

| Build | Observation and consequence |
|---|---|
| XM | [CAM] [DSC_0071](../builds/sd-menu-xm/report/play-20261216-091727/xm-og30/verified.json) ran 65.065 s via USB, 1,950 frames at 3216×2160 and 30000/1001, zero damaged frames. USB controlled start and stop. |
| XN / XP | [CAM] XN tried a precomputed all-intra proxy. [Sampled signatures](../builds/sd-menu-xp/report/physical.json) still matched the original. XP is a PLAYDBG application for viewing prepared previews and testing split preparation. There is no XP firmware image. |
| XQ | [CAM] DSC_0075 and 0076 were 1920×1080 despite OG30. [USB state](../builds/sd-menu-xq/report/handoff-usb.json) showed Full HD buffers with the old map marker. [UNI] [Changing just that marker](../builds/sd-menu-xq/report/handoff-map.json) restored the second request in the replay. The state was sampled after REC. |
| XR / XS | [CAM] [0077 and 0078](../builds/sd-menu-xt/report/usb-clips-20261216-123738.json) distinguish Full HD from a 171-frame OG30 take. [UNI] XS shortened the wait, separated the badge from transient busy flags and dropped the proxy after a freeze. |
| XT / XU | [STATIC] XT showed 3168×2112. XU restored full width for 3840×2560 playback, showing the top 3840×2160. The lower 400 rows remain in the file. Repainting the badge reduces gaps in the model. Continuous LCD visibility on hardware remains open. |
| XV | [CAM] [14 clips, 2,313 frames](../builds/sd-menu-xv/report/card-clips.json) included five 3840×2160 headers with 3216×2160 pictures. [UNI] Rapidly merged requests reproduced a mismatch. XV waits for Full HD and UHD confirmations, rejects early REC and supersedes obsolete choices. [Trace](../builds/sd-menu-xv/report/switch.json) covers 415 events, 37 valid configurations and 98 rejected starts. |

## Why the 4096 entries disappeared

<img src="../images/XZ/xy.png" width="380" alt="Earlier XY list"> <img src="../images/XZ/og.png" width="380" alt="XZ recording list">

[UNI] Historical XY selection on the left. The XZ list on the right has only two recording profiles. [CAM] With XX, DSC_0105 and 0106 both encoded 4096×2304. Display widths were 4096 and 3456. The frames correlated at 0.9985 before aspect correction, versus 0.8346 with a simulated crop. XW’s tag and crop did not reliably separate framing. [XX measurements](../builds/sd-menu-xy/report/physical-XX.json)

[STATIC] XY moved cropping into the input descriptor and distinguished IDs 5 and 6. Both 4096 options enlarged a useful width of 3988 by 2.71%. Both rows were removed in MOD01. This leaves the underlying experimental paths in the image. [UNI] [16 switches](../builds/sd-menu-xz/report/two-switch.json) exercise the remaining two modes with simulated sensor and REC events. [QEMU] The [movie list](../builds/sd-menu-xz/report/two-EG1630XZ-saved.json) is absent in [photo mode](../builds/sd-menu-xz/report/two-EG1630XZ-photo.json).

[CAM] The [saved sample](https://github.com/n510z/z50-open-gate/blob/main/tools/og-coverage/bottom.json) shows jumps around rows 1992 and 2159 of DSC_0095. The archived analysis covers one frame of the 126. That is a separate recording issue. See [coverage and the row close-up](https://github.com/n510z/z50-open-gate/blob/main/GUIDE.md). Long autonomous XZ takes and the final LCD behaviour remain unverified.
