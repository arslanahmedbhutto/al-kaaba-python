# Al-Kaaba · Makkah (3D Pure Python Visualization)

A 3D architectural visualization and phased wireframe-to-shaded animation of **Al-Kaaba Al-Musharrafah** and **Al-Masjid Al-Haram** built from scratch in pure Python using `tkinter` and custom 3D perspective projection math—with zero external libraries or 3D engines.

## Output Preview

![Al-Kaaba 3D Pure Python Output](assets/kaaba_preview.png)

## Features
- **3D Perspective & Backface Culling**: Custom 3D-to-2D projection (`to_camera`, `project`) with depth sorting.
- **Authentic Kaaba Details**: Charcoal-black Kiswah with vertical silk panels, golden **Hizam** calligraphy belt, **Samadiyah** & **Qanadil** medallions, **Bab al-Kaaba & Sitara**, **Hajar al-Aswad** (Black Stone) in its silver bezel, **Mizab al-Rahmah**, and sloped marble **Shadharwan** base.
- **Surrounding Landmarks**: Semicircular **Hijr Ismail (Al-Hatim)** marble wall with glowing lanterns, **Maqam Ibrahim**, **Mataf** marble courtyard with concentric rings, and counter-clockwise **Tawaf** pilgrims.
- **Masjid al-Haram Backdrop**: Multi-tier arched colonnade ring and four 3-balcony minarets against a twinkling Makkah night sky.

## Requirements
- Python 3.8+ (tested on Python 3.14)
- `tkinter` (included with standard Python on Windows and macOS; on Ubuntu/Debian run `sudo apt install python3-tk`)

No third-party packages are needed (`requirements.txt` is standard-library-only).

## Run
```bash
python kabah.py
```

## Controls
- **Drag Mouse (Left Click)**: Orbit camera horizontally and vertically
- **`R`**: Replay build animation
- **`Space`**: Pause / Resume animation
