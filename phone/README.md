# The Dial-A-Dead phone line

Call a number, talk to Bertha, and a Grateful Dead show plays down the phone. Everything runs on one Ubuntu machine at home.
This folder is not part of the website: `/phone/*` on dialadead.com redirects to the homepage.

## Setting it up

You need a machine with a fresh **Ubuntu Server or Desktop 24.04**, plugged in and wired to the router. Installing Ubuntu over
Windows erases the drive, so back it up first. Then open a terminal and paste these, one at a time:

```bash
sudo apt-get update && sudo apt-get install -y git
sudo git clone https://github.com/sineveritas1/dialadead.com /opt/dialadead
sudo bash /opt/dialadead/phone/install.sh
```

(Until this is merged, add `-b claude/magical-planck-bfpfy4` after `git clone`.) The last one takes 10 to 20 minutes.
It ends by printing the softphone settings: server, username and password.

**First test call.** Put a free softphone app (Linphone, for one) on a phone or computer on the home Wi-Fi, type in those settings,
choose UDP, and call `1977`. Say "May eighth, seventy-seven", then "yes". Or press `050877`.

**Is it healthy?** `curl -s http://127.0.0.1:8090/health`

**Updating later:** `cd /opt/dialadead && sudo git pull && sudo bash phone/install.sh`

**What went wrong?** `journalctl -u dialadead-player -u dialadead-service -u dialadead-voice --since today`

## Music at home

Soundboards stream from the Internet Archive during the call and are deleted as they finish. Audience tapes can be kept:

```bash
cd /opt/dialadead/phone
L="sudo -u dialadead env DAD_DATA=/var/lib/dialadead /var/lib/dialadead/py/bin/python library.py"
$L pick              # choose a tape for each night, about two minutes
$L get --count 25    # the 25 most-loved nights, about four minutes each
$L warm              # every tape's track list, so lookups work with no internet. About an hour
$L get --all         # the rest, over several nights. Stop it any time and start it again
```

1,624 of the 2,025 nights have an audience tape we may keep. When the Archive can't be reached, Bertha says so and plays that one.

## The outside line

Nothing here can place a call. To take calls from a VoIP.ms number, make a sub-account there, turn international calling and
automatic refill off, point the number at the sub-account, and add three lines with `sudo nano /etc/dialadead.env`:

```
VOIPMS_USER=123456_bertha
VOIPMS_PASS=the sub-account password
VOIPMS_SERVER=the server you chose, such as atlanta1.voip.ms
```

Then run `install.sh` again. Outside calls share 600 minutes a day (`DAD_DAILY_MINUTES`); phones in the house don't count.
At $0.009 a minute that is at most about $5.40 a day. This part has not been tried with a real account yet.

## What a caller can do

| When | Say | Press |
|---|---|---|
| Any time | a date, place, song, year or mood; "surprise me"; "the longest Dark Star"; "who was Pigpen" | six digits: 050877 |
| After an offer | "yes", "no", "why that one?", or just ask for something else | |
| During music | "Hey Bertha" | `*` |
| | "Bertha, skip" | `#` |
| | "Bertha, go back" | `1` |
| | "Bertha, what is this?" | `0` |

During music only her name plus a command counts, so singing along does nothing. Talking over her stops her.
The one thing that can't be interrupted is the 911 and 988 message.

## How it is built

| Part | What it does |
|---|---|
| `service/local.mjs` | Runs the website's own MCP server (`functions/mcp.js`) here, from the same files. Tape details from the Archive are kept on disk, so lookups work offline. |
| `service/server.mjs` | The show service, `127.0.0.1:8090`: what each call chose, the audio, `/mcp`, `/date/050877`, `/health`. |
| `service/player.mjs` | Runs each call: talk, music, keys, silence, limits. One `Call` object per caller. |
| `service/bertha.mjs` | What the caller meant, which show fits, what to say. |
| `service/known.mjs`, `writers.json` | Hand-written answers to common questions, and song credits (**generated** by `build_writers.py`). |
| `service/voice.py` | Ears and live voice for all callers: Silero and Whisper for talk, Vosk during music, Kokoro to speak. |
| `library.py` | Picks and downloads audience tapes. |
| `voice/` | Bertha's recordings. New line: add it to `bertha_lines.csv` and run `make_voices.py`. Same voice and speed always. |
| `asterisk/`, `systemd/`, `install.sh` | The phone server's settings, and the services that start at boot. |
| `test/caller.py` | A robot caller: dials, presses keys, speaks, records. `test/understand.mjs` checks 34 spoken requests. |

**Why not AVA**, which the first plan named: it sends every reply through a language model, which its own guide puts at 7 to 9 seconds
on a 16-core processor, and would need the call handed back and forth for music. Here most requests need no model, so eight people
can talk at once and each hears an answer begin in under a second (measured on a 4-core test machine, with synthetic voices).

**Why no language model by default:** the small one (Qwen2.5 1.5B) took 3 to 6 seconds and got facts wrong. Bertha answers from the
site's own data, or says she isn't sure. `install.sh --with-model` turns one on for what the data can't answer. With a graphics card
later, point `DAD_LLM_URL` and `DAD_LLM_MODEL` in `/etc/dialadead.env` at a better one.

## Rules to keep

- No `Dial`, no outbound route, and the modules that place calls stay unloaded (`asterisk/modules.conf`).
- No call recording, no transcripts, no caller numbers. The log holds time, length, shows and errors.
- Soundboards are streamed, never kept. `library.py` checks each tape's own record first and skips anything unclear.
- Passwords live in `/etc/dialadead.env`, never here: this repo is public.
- The greeting says she is an AI. She is not Jerry. Free to call, always.
- The old phone can't reach 911. Put a label on it.

## Still to do

1. Measure it on the real machine: first sound, and how many callers at once (`DAD_TALKERS`, 8 by default; past that, callers get the keypad).
2. Real voices, real cell phones and a speakerphone. Every test so far used made-up voices over a simulated line.
3. The VoIP.ms number, its failover message, then a week of steady calls before 904-TRUCKIN moves over.
