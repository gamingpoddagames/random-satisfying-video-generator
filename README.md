# Random Satisfying Video Generator

Generates randomized vertical videos inspired by the supplied marble-crusher reference: a dark background, a white circular arena, hundreds of glossy coloured marbles, and two opposing steel paddles driven by visible side gears.

## Output
- 720 × 1280 (9:16), 24 FPS, H.264 MP4 + AAC mechanical sound effects
- 8–30 seconds per video
- 590–660 packed marbles per video
- Random seeds, marble colour regions, initial movement and paddle phase
- Procedural physics: marble-to-marble contacts, circular wall and moving paddle collisions

## GitHub Actions
- Scheduled daily at 04:00 UTC (09:30 Sri Lanka time), generating 3 videos.
- Manual runs: Actions → Generate Random Satisfying Videos → Run workflow.
- Choose 1–10 videos and 8–30 seconds.
- Download the generated MP4s from the workflow run's Artifacts section (kept 14 days).

## Local run
Requires Python 3.11+, FFmpeg, and:
```bash
pip install -r requirements.txt
python generator.py
```
Outputs are written to `output/`.

This is a custom procedural 2D/2.5D physics simulation, not a photorealistic 3D render. Each output is newly randomized and is not a copy of the reference clip.
