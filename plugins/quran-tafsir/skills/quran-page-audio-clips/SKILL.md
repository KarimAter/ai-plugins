---
name: "quran-page-audio-clips"
description: "Download a surah in Al-Minshawi's Mujawwad recitation and cut it into Madani-mushaf page clips (e.g. every 2 pages) into Documents/قرآن/سورة X/تقطيع on Reem's Mac."
---

# مقاطع صفحات المصحف — المنشاوي المجوَّد

Reply to Reem in simple Modern Standard Arabic.

## Input
- Surah (name or number) and which pages to cut. Default: clips of 2 pages each, starting from the surah's first page ("أول صفحتين" = pages 1-2 of the surah, "تاني صفحتين" = pages 3-4, ...).

## Sources (do NOT use SoundCloud or SoundCloud-to-MP3 converters — the SoundCloud uploader disabled downloads)
- Full surah MP3 (same recording as Reem's SoundCloud set, verified by duration): `https://cdn.mp3quran.net/audio/muhammad-minshawi/r2/SSS.mp3` (SSS = 3-digit surah number).
- Per-ayah files of the same recitation (for timing only, read metadata, do not download): `https://everyayah.com/data/Minshawy_Mujawwad_192kbps/SSSAAA.mp3`.
- Page of each ayah (Madani mushaf): `https://api.quran.com/api/v4/verses/by_chapter/S?per_page=300&fields=page_number` (use WebFetch).
- mp3quran's Timing API has Minshawi only for Murattal (r1), not Mujawwad — don't rely on it.

## Environment facts
- The cloud shell cannot reach mp3quran / everyayah / SoundCloud. Use the built-in browser (`mcp__remote-devices__Claude_Browser__browser_repl`) for anything on those sites.
- Reem's Mac has `~/Downloads` and `~/Documents` connected; `device_bash` has ffmpeg/ffprobe. Do the audio work there (staging a 70 MB file to the cloud times out).
- Folder layout: `~/Documents/قرآن/سورة <name>/` holds the full file; clips go in `.../تقطيع/`.

## Steps
1. **Page map**: WebFetch quran.com API → first/last ayah of each page of the surah. Decide the ayah range for each clip.
2. **Download full surah** in the browser (open `https://mp3quran.net/ar/minsh_mjwd`, then in `page.evaluate`: `fetch(cdnUrl)` → blob → `<a download="minshawi_mujawwad_SSS_<name>.mp3">` click). It lands in `~/Downloads`.
3. **Folders**: `device_bash`: `mkdir -p "$HOME/mnt/Documents/قرآن/سورة <name>/تقطيع"` and `cp` the file there from `$HOME/mnt/Downloads` (keep the Downloads copy; deletion is off).
4. **Ayah durations**: in the browser, on an everyayah.com tab, `page.evaluate` loops `new Audio(url)` with `preload='metadata'` and reads `duration` for ayat 1..(last ayah needed + 1).
5. **Pauses**: `device_bash`: `ffmpeg -i full.mp3 -af silencedetect=noise=-38dB:d=0.8 -f null -` → list of (start,end).
6. **Align**: cumulative sum of ayah durations + offset t0. Scan t0 in 0–60 s (step 0.1); choose t0 that minimises the median distance from each predicted ayah end to the nearest pause midpoint. (For An-Naml t0 ≈ 6.1 s = isti'adha before ayah 1; median error ≈ 0.3 s.) A few ayat may be off by several seconds — that's fine; the cut ayah must match a pause within ~1 s. If the ayah you cut at is off by >1.5 s, check neighbours / lower `d` to 0.6 and re-run.
7. **Cut points** = midpoint of the matched pause after the last ayah of each clip. First clip starts at 0 (keeps isti'adha + basmala).
8. **Cut** on the Mac: `ffmpeg -y -ss START -i full.mp3 -t LEN -c copy "تقطيع/<surah> - صفحة P1-P2 (الآيات A-B).mp3"`.
9. **Check**: ffprobe durations; `volumedetect` on the first 0.5 s of each clip after the first should be near silence (< -60 dB).
10. **Report**: folder path, clip names, ayah ranges, cut times (mm:ss). Keep it short.

## Reference: An-Naml (27), done 2026-11-29
- Pages: 377 (1–13), 378 (14–22), 379 (23–35), 380 (36–44), 381 (45–…).
- Cuts: end of 22 → 729.0 s; end of 44 → 1458.4 s.