# Vertical video editing reel

A 15-second, rights-clean public portfolio piece by Ezequiel GH. It uses seven declared Pexels clips, original procedural music/sound design, custom motion typography and a reproducible FFmpeg/Pillow render script.

The reel deliberately contains no contest-holder assets and no generative-AI footage.

## Rebuild

```bash
python3 render_reel.py
```

The script downloads any missing declared stock files into the ignored `stock/` directory. Set `REEL_STOCK_DIR` to reuse an existing local stock directory.

## Validation

The published MP4 is expected to be 15.000 seconds, 1080 × 1920, 30 fps, H.264/AAC. Hashes and measured audio/video properties are recorded in `manifest.json` after validation.
