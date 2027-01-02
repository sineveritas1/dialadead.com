#!/usr/bin/env python3
"""Make Bertha's recordings with Kokoro. Runs offline once the two model files are here.

Setup:
  pip install kokoro-onnx soundfile     (ffmpeg is also required)
  Download kokoro-v1.0.onnx and voices-v1.0.bin from
  github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0

Use:
  python make_voices.py                          all lines in bertha_lines.csv
  python make_voices.py --shows shows.json       one announcement per show
  python make_voices.py --songs songs.txt        one clip per song title, one per line
Existing clips are skipped, so it is safe to stop and restart. Delete a clip to remake it.
"""
import argparse, csv, json, os, re, subprocess, tempfile
import soundfile as sf
from kokoro_onnx import Kokoro

VOICE = {"af_heart": 0.5, "af_bella": 0.5}   # Bertha: an even blend of Heart and Bella
MONTHS = "January February March April May June July August September October November December".split()
DAYS = ("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
        "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth twenty-first twenty-second "
        "twenty-third twenty-fourth twenty-fifth twenty-sixth twenty-seventh twenty-eighth twenty-ninth "
        "thirtieth thirty-first").split()
ONES = "zero one two three four five six seven eight nine".split()
TENS = {6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}
STATES = dict(p.split(":") for p in ("AL:Alabama,AK:Alaska,AZ:Arizona,AR:Arkansas,CA:California,CO:Colorado,CT:Connecticut,"
 "DC:D.C.,DE:Delaware,FL:Florida,GA:Georgia,HI:Hawaii,IA:Iowa,ID:Idaho,IL:Illinois,IN:Indiana,KS:Kansas,KY:Kentucky,"
 "LA:Louisiana,MA:Massachusetts,MD:Maryland,ME:Maine,MI:Michigan,MN:Minnesota,MO:Missouri,MS:Mississippi,MT:Montana,"
 "NC:North Carolina,ND:North Dakota,NE:Nebraska,NH:New Hampshire,NJ:New Jersey,NM:New Mexico,NV:Nevada,NY:New York,"
 "OH:Ohio,OK:Oklahoma,OR:Oregon,PA:Pennsylvania,RI:Rhode Island,SC:South Carolina,SD:South Dakota,TN:Tennessee,"
 "TX:Texas,UT:Utah,VA:Virginia,VT:Vermont,WA:Washington,WI:Wisconsin,WV:West Virginia,WY:Wyoming").split(","))

def say_date(iso):
    y, m, d = map(int, iso.split("-"))
    t, o = divmod(y % 100, 10)
    return f"{MONTHS[m-1]} {DAYS[d-1]}, nineteen {TENS[t]}" + (f"-{ONES[o]}" if o else "")

def say_show(iso, show):
    city = re.sub(r",\s*([A-Z]{2})$", lambda m: ", " + STATES.get(m[1], m[1]), show.get("city", "").strip())
    return ". ".join(x for x in (say_date(iso), show.get("venue", "").strip(), city) if x) + "."

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--speed", type=float, default=0.95)
    a.add_argument("--rate", type=int, default=8000, help="8000 for phone, 24000 for full quality")
    a.add_argument("--out", default="recordings")
    a.add_argument("--shows"); a.add_argument("--songs")
    a.add_argument("--model", default="kokoro-v1.0.onnx"); a.add_argument("--voices", default="voices-v1.0.bin")
    o = a.parse_args()
    if o.shows:
        jobs = [("show_" + k, say_show(k, v)) for k, v in sorted(json.load(open(o.shows, encoding="utf-8")).items())
                if re.fullmatch(r"19\d\d-\d\d-\d\d", k)]
    elif o.songs:
        names = [l.strip() for l in open(o.songs, encoding="utf-8") if l.strip()]
        jobs = [("song_" + re.sub(r"[^a-z0-9]+", "_", n.lower()).strip("_"), n + ".") for n in names]
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        jobs = [(r["id"], r["text"]) for r in csv.DictReader(open(os.path.join(here, "bertha_lines.csv"), encoding="utf-8"))]
    os.makedirs(o.out, exist_ok=True)
    k = Kokoro(o.model, o.voices)
    style = sum(k.get_voice_style(n) * w for n, w in VOICE.items())
    for i, (name, text) in enumerate(jobs, 1):
        dst = os.path.join(o.out, name + ".wav")
        if os.path.exists(dst): continue
        audio, sr = k.create(text, voice=style, speed=o.speed, lang="en-us")
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as t: pass
        sf.write(t.name, audio, sr)
        tmp = dst + ".part.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", t.name, "-af",
            f"aresample={o.rate},loudnorm=I=-18:TP=-3,aresample={o.rate}",
            "-ac", "1", "-c:a", "pcm_s16le", tmp], check=True)
        os.replace(tmp, dst); os.unlink(t.name)
        print(f"{i}/{len(jobs)} {name}: {text}", flush=True)

if __name__ == "__main__":
    main()
