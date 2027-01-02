#!/usr/bin/env python3
"""Bertha's ears and voice. One process for every caller.

Ears: Asterisk sends each caller's side of the line here (AudioSocket, one connection a call), never the music.
  talk   a small speech detector finds where the caller starts and stops, then Whisper writes down what was said
  music  a light Vosk listener that only knows "hey Bertha" and "Bertha" plus a command, so singing along does nothing
Voice: Kokoro, the same blend as the recordings, for anything that was not recorded ahead of time.

The player connects on the second port and trades one JSON object a line:
  in   {"call":id,"mode":"talk"|"music"|"off"}   {"say":"text","req":1}
  out  {"call":id,"ev":"start"|"said"|"spot","text":"..."}   {"req":1,"file":"/path without .wav"}
Sound is worked on in memory and dropped. Nothing a caller says is written to disk or to a log.
"""
import asyncio, glob, hashlib, json, os, re, struct, sys, time, uuid, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np, onnxruntime as ort

DATA = os.environ.get('DAD_DATA', '/var/lib/dialadead'); MODELS = os.environ.get('DAD_MODELS', os.path.join(DATA, 'models'))
EARS, TALK = int(os.environ.get('DAD_EARS_PORT', 8091)), int(os.environ.get('DAD_VOICE_PORT', 8092))
SAID = os.path.join(DATA, 'voice', 'live'); os.makedirs(SAID, exist_ok=True)
CORES = os.cpu_count() or 4
# Words Whisper should expect. Short on purpose: a long list makes it imagine them.
HINT = ("A caller asks the Grateful Dead phone line for a show: Terrapin Station, Scarlet Begonias, Veneta, Cornell '77, Winterland, "
        "Morning Dew, Pigpen, Europe '72, St. Stephen, Althea, Bertha.")
COMMANDS = {'skip': 'skip', 'next': 'skip', 'next song': 'skip', 'go back': 'back', 'back': 'back', 'previous': 'back', 'what is this': 'what', "what's this": 'what', 'what song is this': 'what',
            'stop': 'hey', 'pause': 'hey', 'hang on': 'hey', 'wait': 'hey', 'goodbye': 'bye', 'hang up': 'bye'}
# "play bertha" and "bertha don't you" are here so that the song is heard as the song.
GRAMMAR = json.dumps(['hey bertha', 'bertha', 'play bertha', "bertha don't you come around here anymore", '[unk]'] + [f'{h}bertha {c}' for h in ('', 'hey ') for c in COMMANDS])

def spotted(text):
    """What a phrase from the music listener means, or None."""
    t = text.replace('[unk]', ' ').strip(); m = re.search(r'(?:(hey) )?bertha(?: (.*))?$', t)
    if not m or 'play bertha' in t: return None
    return COMMANDS.get((m[2] or '').strip()) or ('hey' if m[1] else None)

def up(pcm8):
    """8 kHz telephone sound to the 16 kHz the models want, -1..1."""
    a = np.frombuffer(pcm8, '<i2').astype('f4') / 32768; return np.interp(np.arange(len(a) * 2) / 2, np.arange(len(a)), a).astype('f4')

class Vad:
    """Silero speech detector, fed 32 ms at a time."""
    ses = None
    def __init__(self):
        if not Vad.ses:
            import faster_whisper; o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; o.log_severity_level = 4
            Vad.ses = ort.InferenceSession(glob.glob(os.path.join(os.path.dirname(faster_whisper.__file__), 'assets', 'silero_vad*.onnx'))[0], o, providers=['CPUExecutionProvider'])
        self.reset()
    def reset(self): self.h = self.c = np.zeros((1, 1, 128), 'f4'); self.ctx = np.zeros(64, 'f4')
    def __call__(self, x):
        p, self.h, self.c = Vad.ses.run(None, {'input': np.concatenate([self.ctx, x])[None], 'h': self.h, 'c': self.c}); self.ctx = x[-64:]; return float(np.ravel(p)[0])

class Models:
    """Loaded once, kept in memory, so the first caller does not wait."""
    def __init__(self):
        import vosk; from faster_whisper import WhisperModel; from kokoro_onnx import Kokoro
        vosk.SetLogLevel(-1); self.vosk = vosk; self.small = vosk.Model(os.path.join(MODELS, 'vosk-model-small-en-us-0.15'))
        # Straight from disk when it is here, so starting up never waits on the internet.
        name = os.environ.get('DAD_WHISPER', 'base.en'); here = glob.glob(os.path.join(MODELS, 'whisper', f'models--*faster-whisper-{name}', 'snapshots', '*', 'model.bin'))
        self.whisper = WhisperModel(os.path.dirname(here[0]) if here else name, device='cpu', compute_type='int8', cpu_threads=max(2, CORES // 2), num_workers=2, download_root=os.path.join(MODELS, 'whisper'))
        self.kokoro = Kokoro(os.path.join(MODELS, 'kokoro-v1.0.onnx'), os.path.join(MODELS, 'voices-v1.0.bin')); self.style = sum(self.kokoro.get_voice_style(n) * .5 for n in ('af_heart', 'af_bella'))
        self.hear(np.zeros(16000, 'f4')); Vad()
    def spotter(self): return self.vosk.KaldiRecognizer(self.small, 16000, GRAMMAR)
    def hear(self, x):
        segs, _ = self.whisper.transcribe(x, language='en', beam_size=1, initial_prompt=HINT, condition_on_previous_text=False, without_timestamps=True, max_new_tokens=60)
        # Whisper makes words up when handed noise. Its own doubts give that away.
        t = ' '.join(s.text.strip() for s in segs if s.no_speech_prob < .6 and s.avg_logprob > -1.1 and s.compression_ratio < 2.4)
        return '' if re.fullmatch(r'\W*(?:thank you|thanks for watching|you|bye|\[.*\]|\(.*\))?\W*', t, re.I) and not re.fullmatch(r'\W*(?:bye|thank you)\W*', t, re.I) else t
    def say(self, text):
        f = os.path.join(SAID, hashlib.sha1(text.encode()).hexdigest()[:20])
        if not os.path.exists(f + '.wav'):
            a, sr = self.kokoro.create(text, voice=self.style, speed=.95, lang='en-us'); n = len(a) * 8000 // sr
            a = np.convolve(a, np.ones(3) / 3, 'same'); a = np.interp(np.arange(n) * sr / 8000, np.arange(len(a)), a)     # 24 kHz to 8 kHz
            rms = np.sqrt(np.mean(a[np.abs(a) > .01] ** 2) + 1e-9); a = np.clip(a * min(.13 / rms, .7 / (np.abs(a).max() + 1e-9)), -.98, .98)      # as loud as the recordings
            tmp = f'{f}.{uuid.uuid4().hex}.part'
            with wave.open(tmp, 'wb') as w: w.setparams((1, 2, 8000, 0, 'NONE', '')); w.writeframes((a * 32767).astype('<i2').tobytes())
            os.replace(tmp, f + '.wav')
        return f

class Ear:
    """One caller."""
    PRE, MAX = 10, 400                                   # frames of 32 ms: a third of a second kept from before, 13 seconds at most
    def __init__(self, call): self.call = call; self.mode = 'off'; self.vad = Vad(); self.spot = None; self.reset()
    def reset(self): self.buf = []; self.pre = []; self.talking = False; self.hot = self.cold = 0; self.left = b''; self.vad.reset()
    def set(self, mode):
        if mode == self.mode: return
        self.mode = mode; self.reset(); self.spot = M.spotter() if mode == 'music' else None
    def feed(self, pcm):
        """Runs in a worker thread. Gives a list of things that happened."""
        if self.mode == 'off': return []
        self.left += pcm; out = []
        if self.mode == 'music':
            if len(self.left) < 3200: return []
            d, self.left = self.left, b''; x = (up(d) * 32767).astype('<i2').tobytes()
            if self.spot.AcceptWaveform(x):
                s = spotted(json.loads(self.spot.Result())['text'])
                if s: out.append(('spot', s))
            return out
        while len(self.left) >= 512:
            d, self.left = self.left[:512], self.left[512:]; x = up(d); p = self.vad(x)
            if not self.talking:
                self.pre = (self.pre + [x])[-self.PRE:]; self.hot = self.hot + 1 if p > .55 else 0
                if self.hot >= 4: self.talking = True; self.buf = self.pre[:]; self.pre = []; self.cold = 0; out.append(('start', ''))      # 130 ms of voice
            else:
                self.buf.append(x); self.cold = self.cold + 1 if p < .35 else 0
                if self.cold >= 18 or len(self.buf) >= self.MAX:                            # 580 ms of quiet
                    a = np.concatenate(self.buf); self.talking = False; self.hot = 0; self.buf = []; out.append(('end', a))
        return out

ears, player = {}, None
def tell(**o):
    if player and not player.is_closing(): player.write((json.dumps(o) + '\n').encode())
wanted = {}                                              # modes asked for before the sound arrived

async def caller(r, w):
    """AudioSocket: one type byte, two length bytes, then that much. 0x01 is the call's ID, 0x10 sound, 0x00 goodbye."""
    ear = None; loop = asyncio.get_running_loop(); jobs = set()
    async def finish(a):
        mode = ear.mode; t = time.time(); text = await loop.run_in_executor(HEAR, M.hear, a)
        if ears.get(ear.call) is ear and ear.mode == mode: tell(call=ear.call, ev='said', text=text, secs=round(time.time() - t, 2))
    try:
        while True:
            kind, n = struct.unpack('!BH', await r.readexactly(3)); d = await r.readexactly(n) if n else b''
            if kind == 1: ear = Ear(str(uuid.UUID(bytes=d))); ears[ear.call] = ear; ear.set(wanted.pop(ear.call, 'off'))
            elif kind == 0x10 and ear:
                for ev, v in (await loop.run_in_executor(LIGHT, ear.feed, d) if ear.mode != 'off' else []):
                    if ev == 'end': tell(call=ear.call, ev='end'); j = asyncio.create_task(finish(v)); jobs.add(j); j.add_done_callback(jobs.discard)
                    else: tell(call=ear.call, ev=ev, text=v)
            elif kind == 0: break
    except (asyncio.IncompleteReadError, ConnectionError): pass
    finally:
        if ear and ears.get(ear.call) is ear: del ears[ear.call]
        w.close()

async def control(r, w):
    global player; player = w; loop = asyncio.get_running_loop(); jobs = set()
    async def say(o):
        try: tell(req=o['req'], file=await loop.run_in_executor(SPEAK, M.say, o['say'][:600]))
        except Exception as e: print('say', e, file=sys.stderr, flush=True); tell(req=o['req'], file=None)
    try:
        while line := await r.readline():
            o = json.loads(line)
            if 'say' in o: j = asyncio.create_task(say(o)); jobs.add(j); j.add_done_callback(jobs.discard)
            elif e := ears.get(o.get('call')): e.set(o['mode'])
            elif o.get('mode') == 'off': wanted.pop(o.get('call'), None)
            elif 'call' in o: wanted[o['call']] = o['mode']
    except ConnectionError: pass
    finally:
        if player is w: player = None
        wanted.clear()

async def main():
    await asyncio.start_server(caller, '127.0.0.1', EARS); s = await asyncio.start_server(control, '127.0.0.1', TALK)
    print('ears and voice ready', flush=True); await s.serve_forever()

if __name__ == '__main__':
    LIGHT, HEAR, SPEAK = ThreadPoolExecutor(CORES), ThreadPoolExecutor(2), ThreadPoolExecutor(1)
    M = Models(); asyncio.run(main())
