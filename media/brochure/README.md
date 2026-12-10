# Maker Faire brochure / 中英双语三折页

Current printable artifact: [retro bilingual PDF](CoreWeave_MakerFaire_Retro_Bilingual.pdf).

A4 landscape, two pages, no page numbers. Outside panel widths 97/100/100 mm; inside 100/100/97 mm. Print at 100% and confirm duplex orientation with one test sheet before a batch.

Page 1 left → right: ASCII / history and sensing principles / cover.<br>
Page 2 left → right: quick start / Fibonacci / instruction reference.

奶油纸色、墨绿、赭橙；封面右下角SZDIY二维码，底部“指南 / GUIDE”。含ASCII二进制、DO NOT/PANIC、流水灯/闪烁/倒计时与斐波那契详解。

## Rebuild

```sh
python3 -m pip install -r requirements.txt
python3 build_brochure_retro_bilingual.py
```

Run from this folder, or pass the script path from any directory; output is written beside the script.

The generator uses ReportLab and embedded fonts. Defaults are Linux paths for DroidSansFallbackFull.ttf and DejaVu Sans/Mono. On other machines, set COREWEAVE_CJK_FONT, COREWEAVE_LATIN_FONT and COREWEAVE_MONO_FONT to installed, ReportLab-compatible TTF files. Do not substitute a font without Chinese glyphs. After regeneration, render both pages (e.g. with pdftoppm) and inspect line wrapping and panel boundaries.

The included PDF is the latest approved layout; rebuilding may change PDF metadata even with unchanged content.
