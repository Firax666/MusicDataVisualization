import os
import sys
import zipfile
from pathlib import Path

import requests
from huggingface_hub import snapshot_download

ZENODO_RECORD = "13939205"
MERGE_FILENAME = "MERGE_Audio_Balanced.zip"
MERGE_URL = f"https://zenodo.org/records/{ZENODO_RECORD}/files/{MERGE_FILENAME}?download=1"

MERT_MODEL_ID = "m-a-p/MERT-v1-330M"


def _human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def download_merge(root: Path, force: bool = False) -> Path:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    zip_path = root / MERGE_FILENAME
    extract_dir = root / "merge_audio"

    if extract_dir.exists() and not force:
        print(f"[merge] already extracted at {extract_dir}")
        return extract_dir

    if not zip_path.exists() or force:
        print(f"[merge] downloading {MERGE_URL}")
        with requests.get(MERGE_URL, stream=True) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            done = 0
            tmp = zip_path.with_suffix(".part")
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        pct = 100 * done / total
                        sys.stdout.write(
                            f"\r[merge] {_human(done)} / {_human(total)} "
                            f"({pct:5.1f}%)"
                        )
                        sys.stdout.flush()
            tmp.replace(zip_path)
            print()
    else:
        print(f"[merge] archive already present: {zip_path}")

    print(f"[merge] extracting to {extract_dir}")
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(extract_dir)
    return extract_dir


def find_merge_layout(extract_dir: Path):
    extract_dir = Path(extract_dir)
    csvs = sorted(extract_dir.rglob("*.csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV found under {extract_dir}")

    metadata = next(
        (p for p in csvs if "metadata" in p.name.lower()), csvs[0]
    )

    audio_dirs = [
        p for p in extract_dir.rglob("*")
        if p.is_dir() and any(
            q.suffix.lower() in {".wav", ".mp3", ".flac"}
            for q in p.iterdir() if q.is_file()
        )
    ]
    if not audio_dirs:
        raise FileNotFoundError(f"No audio directory found under {extract_dir}")

    audio_dir = max(audio_dirs, key=lambda d: len(list(d.glob("*"))))
    return metadata, audio_dir

def main(
    data_root: str = "./data",
    force: bool = False,
):
    data_root = Path(data_root)

    merge_dir = download_merge(data_root / "merge", force=force)
    metadata_csv, audio_dir = find_merge_layout(merge_dir)
    print(f"[merge] metadata: {metadata_csv}")
    print(f"[merge] audio:    {audio_dir}")

    print("\nReady. Use these paths with MergeDataset / MertEncoder:")
    print(f"  metadata_csv = {metadata_csv}")
    print(f"  audio_dir    = {audio_dir}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", default="./data")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    main(data_root=args.data_root, force=args.force)