#!/bin/bash
# join.sh film.mp4 sound.wav part part part ...
# Joins parts drawn with "--enc final" and adds the sound. Nothing is squeezed again, and every frame lands exactly on 1/60 s.
out=$1; snd=$2; shift 2; tmp=$(mktemp -d ./join-XXXXXX) || exit 1; trap 'rm -rf "$tmp"' EXIT; n=0; h=""
for f in "$@"; do
  n=$((n + 1)); p="$tmp/$(printf %03d $n).mkv"
  # the same labels on every part, or players stumble where one part meets the next
  ffmpeg -y -loglevel error -i "$f" -map 0:v -c copy -bsf:v h264_metadata=sample_aspect_ratio=1/1:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 "$p" || exit 1
  x=$(ffprobe -v error -select_streams v -show_entries stream=extradata_hash,width,height,pix_fmt -show_data_hash sha256 -of csv=p=0 "$p"); [ -z "$h" ] && h=$x
  [ "$x" = "$h" ] || { echo "this part was drawn with other settings: $f"; exit 1; }
  echo "file '$(basename "$p")'" >> "$tmp/list.txt"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$tmp/list.txt" -i "$snd" -map 0:v -map 1:a -c:v copy \
  -bsf:v "setts=time_base=1/60000:prescale=1:pts=round(PTS/1000)*1000:dts=round(DTS/1000)*1000:duration=1000" -video_track_timescale 60000 \
  -af volume=-0.9dB -c:a aac -b:a 320k -movflags +faststart -metadata title="Make me a video that makes me feel the singularity" "$out" && echo "joined $n parts into $out"
