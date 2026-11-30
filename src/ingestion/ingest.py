# Task 1: Ingestion pipeline
"""Task 1 starter: Parse MPD JSON slice files into playlists and tracks Parquet tables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
import pandas as pd


def parse_slices(input_dir: Path, output_dir: Path, max_files: int | None = None) -> None:
  output_dir.mkdir(parents=True, exist_ok=True)
  json_files = sorted(input_dir.glob("*.json"))
  if max_files is not None:
    json_files = json_files[:max_files]

  if not json_files:
    raise FileNotFoundError(f"No .json files found in {input_dir}")

  playlists_rows: list[dict] = []
  tracks_rows: list[dict] = []

  for path in json_files:
    with path.open("r", encoding="utf-8") as f:
      payload = json.load(f)

    for pl in payload.get("playlists", []):
      pid = pl.get("pid")
      playlists_rows.append({
          "pid": pid,
          "name": pl.get("name"),
          "collaborative": pl.get("collaborative"),
          "num_tracks": pl.get("num_tracks"),
          "num_albums": pl.get("num_albums"),
          "num_artists": pl.get("num_artists"),
          "duration_ms": pl.get("duration_ms"),
          "num_edits": pl.get("num_edits"),
          "source_file": path.name,
      })

      for idx, tr in enumerate(pl.get("tracks", [])):
        tracks_rows.append({
            "pid": pid,
            "pos": tr.get("pos", idx),
            "track_uri": tr.get("track_uri"),
            "track_name": tr.get("track_name"),
            "artist_uri": tr.get("artist_uri"),
            "artist_name": tr.get("artist_name"),
            "album_uri": tr.get("album_uri"),
            "album_name": tr.get("album_name"),
            "duration_ms": tr.get("duration_ms"),
        })

  df_playlists = pd.DataFrame(playlists_rows)
  df_tracks = pd.DataFrame(tracks_rows)

  df_playlists.to_parquet(output_dir / "playlists.parquet", index=False)
  df_tracks.to_parquet(output_dir / "tracks.parquet", index=False)

  print(f"Processed {len(json_files)} file(s): {len(df_playlists)} playlists, {len(df_tracks)} track rows.")


def main() -> None:
  parser = argparse.ArgumentParser(desourceiption="Ingest MPD JSON slices to Parquet.")
  parser.add_argument("--input-dir", type=Path, required=True, help="Folder with .json slice files")
  parser.add_argument("--output-dir", type=Path, required=True, help="Folder to write .parquet files")
  parser.add_argument("--max-files", type=int, default=None, help="Optional limit on number of slice files")
  args = parser.parse_args()

  start = time.perf_counter()
  parse_slices(args.input_dir, args.output_dir, args.max_files)
  elapsed = time.perf_counter() - start
  print(f"Elapsed time: {elapsed:.2f}s")


if __name__ == "__main__":
  main()
