# Random Satisfying Video Generator

A GitHub Actions-powered generator that creates randomized vertical MP4 videos of colourful balls bouncing and colliding inside a dark circular arena with rotating mechanical crusher arms.

## Output
- 9:16 vertical (720 × 1280), 24 FPS, H.264 MP4
- 15–30 seconds per video
- Randomized ball count, colours, launch directions, speeds and physics seeds
- No stock footage or paid API required

## Automatic schedule
GitHub Actions runs daily at **04:00 UTC (09:30 Sri Lanka time)** and generates 5 videos.

## Generate manually
1. Open the **Actions** tab.
2. Select **Generate Random Satisfying Videos**.
3. Press **Run workflow**.
4. Choose 1–10 videos and a duration of 15–30 seconds.
5. Download the **satisfying-videos** artifact from the completed run.

## Run locally
Requires Python 3.11+, FFmpeg and dependencies from requirements.txt.

```bash
pip install -r requirements.txt
python generator.py
```

Videos are saved in `output/`. Each run uses fresh random seeds.

## Current visual style
This first release is a procedural 2D/2.5D physics-style animation, not a photorealistic Blender render. Generated MP4 files are stored as GitHub Actions artifacts for 14 days.
