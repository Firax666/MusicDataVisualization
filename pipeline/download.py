import os
import sys
import zipfile
import pandas as pd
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
        # Try the API endpoint first — it's more reliable for programmatic access
        api_url = (
            f"https://zenodo.org/api/records/{ZENODO_RECORD}"
            f"/files/{MERGE_FILENAME}/content"
        )
        record_page = f"https://zenodo.org/records/{ZENODO_RECORD}"

        headers = {
            # A descriptive, identifiable UA — Zenodo rejects generic ones
            "User-Agent": "merge-audio-fetcher/1.0 (Colab; https://zenodo.org)",
            "Referer": record_page,
            "Accept": "*/*",
        }

        # Use a Session so headers persist across any redirects
        session = requests.Session()
        session.headers.update(headers)

        last_err = None
        for url in (api_url, MERGE_URL):
            print(f"[merge] downloading {url}")
            try:
                with session.get(url, stream=True, timeout=60) as r:
                    if r.status_code == 403:
                        last_err = f"403 from {url}"
                        print(f"  -> {last_err}, trying next URL...")
                        continue
                    r.raise_for_status()

                    total = int(r.headers.get("content-length", 0))
                    done = 0
                    tmp = zip_path.with_suffix(".part")
                    with open(tmp, "wb") as f:
                        for chunk in r.iter_content(chunk_size=1 << 20):
                            if not chunk:
                                continue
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
                    last_err = None
                    break
            except requests.HTTPError as e:
                last_err = str(e)
                print(f"  -> {last_err}, trying next URL...")
                continue

        if last_err is not None:
            raise RuntimeError(
                f"Download failed from all endpoints. Last error: {last_err}\n"
                "If 403 persists, your Colab IP may be blocked by Zenodo — "
                "email support@zenodo.org with your public IP."
            )
    else:
        print(f"[merge] archive already present: {zip_path}")

    print(f"[merge] extracting to {extract_dir}")
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(extract_dir)
    return extract_dir


def find_merge_layout(extract_dir: Path):
    extract_dir = Path(extract_dir)

    metadata_csv = av_values_csv = None
    for p in extract_dir.rglob("*.csv"):
        try:
            cols = pd.read_csv(p, nrows=0).columns.tolist()
        except Exception:
            continue
        if metadata_csv is None and "Song" in cols and "Quadrant" in cols:
            metadata_csv = p
        elif (
            av_values_csv is None
            and "Song" in cols and "Arousal" in cols and "Valence" in cols
        ):
            av_values_csv = p
        if metadata_csv and av_values_csv:
            break
    if metadata_csv is None:
        raise FileNotFoundError(f"No MERGE metadata CSV under {extract_dir}")

    songs = set(
        pd.read_csv(metadata_csv, usecols=["Song"])["Song"].astype(str)
    )

    q_dirs = [
        d for d in extract_dir.rglob("Q*")
        if d.is_dir() and d.name in {"Q1", "Q2", "Q3", "Q4"}
    ]
    if q_dirs:
        parents = {d.parent for d in q_dirs}
        if len(parents) == 1:
            root = parents.pop()
            sample = next(
                (p for q in q_dirs for p in q.iterdir()
                 if p.is_file() and p.stem in songs),
                None,
            )
            if sample is not None:
                template = f"{{Quadrant}}/{{Song}}{sample.suffix}"
                return metadata_csv, root, av_values_csv, template

    best_dir, best_hits, best_ext = None, 0, ".wav"
    for d in {p.parent for p in extract_dir.rglob("*") if p.is_file()}:
        files = [p for p in d.iterdir() if p.is_file()]
        hits = sum(1 for p in files if p.stem in songs)
        if hits > best_hits:
            best_dir, best_hits = d, hits
            if hits:
                sample = next(p for p in files if p.stem in songs)
                best_ext = sample.suffix

    if best_dir is None:
        raise FileNotFoundError(
            f"No directory with audio matching Song IDs under {extract_dir}"
        )
    return metadata_csv, best_dir, av_values_csv, "{Song}" + best_ext

def main(
    data_root: str = "./data",
    force: bool = False,
):
    data_root = Path(data_root)

    merge_dir = download_merge(data_root / "merge", force=force)
    metadata_csv, audio_dir, av_values_csv, audio_tmpl = find_merge_layout(merge_dir)
    print(f"[merge] metadata:       {metadata_csv}")
    print(f"[merge] audio:          {audio_dir}")
    print(f"[merge] av_values:      {av_values_csv}")
    print(f"[merge] audio template: {audio_tmpl}")

    print("\nReady. Use these with MergeDataset / MertEncoder:")
    print(f"  metadata_csv    = {metadata_csv}")
    print(f"  audio_dir       = {audio_dir}")
    print(f"  av_values_csv   = {av_values_csv}")
    print(f"  audio_filename  = {audio_tmpl}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", default="./data")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    main(data_root=args.data_root, force=args.force)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", default="./data")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    main(data_root=args.data_root, force=args.force)