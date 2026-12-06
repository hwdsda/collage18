# collage18

Create a photo collage celebrating an 18th birthday. The collage arranges 25
photos to form the number **18**.

## Download the repository

Download and extract the repository ZIP from its hosting page, then open a
terminal in the extracted `collage18` folder. Alternatively, clone it with Git:

```powershell
git clone https://github.com/hwdsda/collage18
cd collage18
```

Run the commands below from the repository root.

## Set up the environment

Python 3.11 or newer and [uv](https://docs.astral.sh/uv/) are required. From
the repository root, `uv sync` creates `.venv` and installs the project and its
locked dependencies. Then activate the environment:

```powershell
uv sync
.\.venv\Scripts\Activate.ps1
```

## Generate the mask (optional)

The collage builder uses `photos\mask.png`. Generate it from the template once:

```powershell
python src\collage18\make_mask.py
```

This reads `photos\template.png` and writes `photos\mask.png`.

## Generate sample photos

To try the collage builder without providing your own images, generate 25
synthetic sample photos:

```powershell
python src\collage18\make_sample_photos.py
```

The photos are saved in `photos\sample_photos`.

## Build the collage

Build a collage from the sample photos:

```powershell
python src\collage18\build_collage.py photos\sample_photos `
  --title "Happy 18th Birthday" `
  --date "Your date" `
  --output photos\collage_18.png
```

The output is a 4000 x 5000 PNG by default. To use your own images, pass the
path to a folder containing at least 25 photos instead of
`photos\sample_photos`. Supported formats include JPEG, PNG, BMP, TIFF, and
WebP. Run the builder with `--help` to see additional options.