#Parse MPD JSON slices into Parquet tables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
import pandas as pd


def parse_slices(
    input_dir: Path,
    output_dir: Path,
    max_files: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
  """Read MPD JSON slice files and write normalized playlists and tracks Parquet files."""
  output_dir.mkdir(parents=True, exist_ok=True)

  json_files = sorted(input_dir.glob("*.json"))
  if max_files is not None:
    json_files = json_files[:max_files]

  if not json_files:
    raise FileNotFoundError(f"No .json files found in '{input_dir}'.")

  playlists_rows: list[dict] = []
  tracks_rows: list[dict] = []

  for slice_path in json_files:
    with slice_path.open("r", encoding="utf-8") as file:
      payload = json.load(file)

    for playlist in payload.get("playlists", []):
      pid = playlist.get("pid")
      playlists_rows.append({
          "pid": pid,
          "name": playlist.get("name"),
          "collaborative": playlist.get("collaborative"),
          "num_tracks": playlist.get("num_tracks"),
          "num_albums": playlist.get("num_albums"),
          "num_artists": playlist.get("num_artists"),
          "duration_ms": playlist.get("duration_ms"),
          "num_edits": playlist.get("num_edits"),
          "source_file": slice_path.name,
      })

      for position, track in enumerate(playlist.get("tracks", [])):
        tracks_rows.append({
            "pid": pid,
            "pos": track.get("pos", position),
            "track_uri": track.get("track_uri"),
            "track_name": track.get("track_name"),
            "artist_uri": track.get("artist_uri"),
            "artist_name": track.get("artist_name"),
            "album_uri": track.get("album_uri"),
            "album_name": track.get("album_name"),
            "duration_ms": track.get("duration_ms"),
        })

  df_playlists = pd.DataFrame(playlists_rows)
  df_tracks = pd.DataFrame(tracks_rows)

  playlists_out = output_dir / "playlists.parquet"
  tracks_out = output_dir / "tracks.parquet"

  df_playlists.to_parquet(playlists_out, index=False)
  df_tracks.to_parquet(tracks_out, index=False)

  print(
      f"Processed {len(json_files)} slice file(s) -> "
      f"{len(df_playlists)} playlists, {len(df_tracks)} track rows."
  )
  print(f"Saved Parquet files to: {output_dir.resolve()}")
  return df_playlists, df_tracks


def build_arg_parser() -> argparse.ArgumentParser:
  """Configure command-line options for source/ingestion/ingest.py."""
  parser = argparse.ArgumentParser(
      prog="source/ingestion/ingest.py",
      description="Convert Spotify Million Playlist Dataset JSON slices into Parquet tables.",
  )
  parser.add_argument(
      "--input-dir",
      type=Path,
      required=True,
      help="Directory containing raw .json slice files (e.g., shared cloud sample folder).",
  )
  parser.add_argument(
      "--output-dir",
      type=Path,
      required=True,
      help="Directory where playlists.parquet and tracks.parquet will be written.",
  )
  parser.add_argument(
      "--max-files",
      type=int,
      default=None,
      help="Optional limit on how many .json slice files to process.",
  )
  return parser


def main() -> None:
  parser = build_arg_parser()
  args = parser.parse_args()

  start_time = time.perf_counter()
  parse_slices(
      input_dir=args.input_dir,
      output_dir=args.output_dir,
      max_files=args.max_files,
  )
  elapsed = time.perf_counter() - start_time
  print(f"Elapsed time: {elapsed:.2f}s")


if __name__ == "__main__":
  main()
