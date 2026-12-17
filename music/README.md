# music/ — licensed tracks for batch variations

Drop tracks here (.mp3 / .wav / .m4a / .aac) that you're licensed to use. Batch mode (`workflows/batch/`) leaves music out
while this folder is empty; once it has tracks, variation 2 and 3 of each clip get a flat bed (−18 dB under the voice, no
ducking, short tail fade — the `background-music` default), tracks picked in name order and logged per variation.
Variation 1 always stays dry so you can compare. Name files so you can tell them apart (e.g. `upbeat-minimal-120bpm.mp3`).

## Named songs (review comments like "Drake – Jimmy Cooks under the intro")
Name files `Artist - Title.ext` (e.g. `Drake - Jimmy Cooks.mp3`). `python3 workflows/music/song.py find "<artist - title>"`
finds one (case/punctuation/"feat." ignored) or exits 2 naming the exact file to add here. `song.py place <job> <video>
"<artist - title>" --from <s> --to <s> --out <out.mp4>` lays it under that section, starting the song on a downbeat
(librosa, beats cached in `music/.beats/`) so its bars land on `--hit`, fades out from the last bar line, video copied.
`--snap-cuts` moves picture cuts within ±3 frames onto the beat (split edits). **Reels:** `--no-music` exports without
the song and writes `<out>.music-note.txt` (song + where to start it + where it goes) so it can be added in-app.
Commercial songs are only for in-app use or tracks you're licensed for; batch mode still treats this folder as its bed pool.
