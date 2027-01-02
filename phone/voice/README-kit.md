# Bertha recordings kit

- `recordings/`: 114 voice clips and 5 thinking sounds, 8 kHz mono WAV, ready for Asterisk. Voice: af_heart and af_bella, half each, speed 0.95.
- `bertha_lines.csv`: every line. Edit the text or add rows.
- `make_sounds.py`: makes the tape rummage, click and winding sounds (snd_ files).
- `make_voices.py`: makes the clips. Setup steps are at the top of the file.

Notes for Claude Code:
1. The voice is final. The owner picked it from an audition.
2. Run `--shows shows.json` to record the date, venue and city of every show. Download the file from dialadead.com/shows.json.
3. Names with the same prefix (greet_1, greet_2) are variations. Pick one at random and never repeat the last one used.
4. Build sentences from clips: offer_3 + show_1977-05-08 + want_2.
5. Spot check odd venue and song names by ear. Respell them in the text if they sound wrong.
6. Live speech must use the same voice blend and speed, or Bertha will seem to change people mid-call.
7. crisis_1 plays in full, and no music starts after it.
8. "Bertha" is also a Grateful Dead song. "Play Bertha" means the song. During music, only "hey Bertha" or "Bertha, skip" style phrases count as commands.
9. Filling the gap, timed from when the caller stops talking:
   - 0.5 sec: a think_ clip for chat, or a search_ clip for a music request
   - then loop snd_rummage_ quietly, never the same one twice in a row
   - 6 sec: still_ or chatwait_
   - 12 sec: another one
   - 20 sec: giveup_, then listen again
   Stop the loop the moment the real answer is ready. If the caller talks, stop at once and listen.
   If the answer is ready within 0.5 sec, play no filler at all.
