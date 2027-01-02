#!/usr/bin/env python3
"""A robot caller for testing. Rings the phone line on this machine, presses keys, speaks clips and records what it hears.

  python3 test/caller.py --pass SOFTPHONE_PASS --out heard.wav "wait 9" "keys 050877" "wait 20" "keys #" "say hello.wav" "wait 5"

"until 2 20" waits for the first sound after a pause: up to 20 s, loud for 2 frames. Prints how long it took.
"""
import argparse, hashlib, random, re, socket, struct, threading, time, wave

def _dec(b):
    b = ~b & 255; t = ((b & 15) << 3) + 132 << ((b & 112) >> 4); return 132 - t if b & 128 else t - 132
DEC = [_dec(b) for b in range(256)]
def _enc(s):
    sign = 128 if s < 0 else 0; s = min(abs(s), 32635) + 132; e = s.bit_length() - 8; return ~(sign | e << 4 | (s >> e + 3) & 15) & 255
def lin(u): return struct.pack(f'<{len(u)}h', *(DEC[b] for b in u))
def ulaw(p): return bytes(_enc(s) for s in struct.unpack(f'<{len(p)//2}h', p))
def level(u): return (sum(DEC[b] ** 2 for b in u) / max(1, len(u))) ** .5

class Call:
    def __init__(self, host, user, pw, number, port=5060):
        self.srv, self.user, self.pw, self.num, self.host = (host, port), user, pw, number, host
        self.sip = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.sip.bind((host, 0)); self.sip.settimeout(10)
        self.rtp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.rtp.bind((host, 0)); self.rtp.settimeout(.5)
        self.me = f'{host}:{self.sip.getsockname()[1]}'; self.cid = f'{random.random()}'; self.tag = str(random.randrange(10**8)); self.seq = 1; self.totag = ''
        self.heard = []; self.sent = []; self.queue = []; self.up = False; self.ended = False; self.marks = []
    def req(self, m, extra='', body='', seq=None):
        uri = f'sip:{self.num}@{self.srv[0]}'; to = f'<{uri}>' + (f';tag={self.totag}' if self.totag else '')
        s = (f'{m} {uri} SIP/2.0\r\nVia: SIP/2.0/UDP {self.me};branch=z9hG4bK{random.randrange(10**9)};rport\r\nMax-Forwards: 70\r\nFrom: <sip:{self.user}@{self.srv[0]}>;tag={self.tag}\r\n'
             f'To: {to}\r\nCall-ID: {self.cid}\r\nCSeq: {seq or self.seq} {m}\r\nContact: <sip:{self.user}@{self.me}>\r\n{extra}'
             + ('Content-Type: application/sdp\r\n' if body else '') + f'Content-Length: {len(body)}\r\n\r\n{body}')
        self.sip.sendto(s.encode(), self.srv)
    def final(self):
        while True:
            r = self.sip.recv(65535).decode(errors='replace'); c = int(r.split()[1]) if r.startswith('SIP/2.0') else 0
            if c >= 200: return c, r
    def start(self):
        sdp = (f'v=0\r\no=- 1 1 IN IP4 {self.host}\r\ns=-\r\nc=IN IP4 {self.host}\r\nt=0 0\r\nm=audio {self.rtp.getsockname()[1]} RTP/AVP 0 101\r\n'
               'a=rtpmap:0 PCMU/8000\r\na=rtpmap:101 telephone-event/8000\r\na=fmtp:101 0-15\r\na=ptime:20\r\n')
        self.req('INVITE', body=sdp); c, r = self.final()
        if c == 401:
            self.req('ACK'); realm, nonce = (re.search(k + r'="([^"]+)"', r)[1] for k in ('realm', 'nonce')); op = re.search(r'opaque="([^"]+)"', r)
            h = lambda x: hashlib.md5(x.encode()).hexdigest(); uri = f'sip:{self.num}@{self.srv[0]}'; nc, cn = '00000001', 'abcdef'
            resp = h(f'{h(f"{self.user}:{realm}:{self.pw}")}:{nonce}:{nc}:{cn}:auth:{h("INVITE:" + uri)}'); self.seq += 1
            self.req('INVITE', f'Authorization: Digest username="{self.user}", realm="{realm}", nonce="{nonce}", uri="{uri}", response="{resp}", algorithm=MD5, qop=auth, nc={nc}, cnonce="{cn}"' + (f', opaque="{op[1]}"' if op else '') + '\r\n', sdp)
            c, r = self.final()
        if c != 200: raise SystemExit(f'call refused: {c}')
        self.totag = re.search(r'^To:.*?tag=([^\s;]+)', r, re.M | re.I)[1]; self.dst = (re.search(r'c=IN IP4 (\S+)', r)[1], int(re.search(r'm=audio (\d+)', r)[1])); self.req('ACK')
        self.up = True; self.t0 = time.time(); [threading.Thread(target=f, daemon=True).start() for f in (self.tx, self.rx, self.watch)]
    def watch(self):
        self.sip.settimeout(.5)
        while self.up:
            try: r = self.sip.recv(65535).decode(errors='replace')
            except OSError: continue
            if r.startswith('BYE'):
                hd = '\r\n'.join(l for l in r.split('\r\n') if re.match(r'(Via|From|To|Call-ID|CSeq):', l, re.I)); self.sip.sendto(f'SIP/2.0 200 OK\r\n{hd}\r\nContent-Length: 0\r\n\r\n'.encode(), self.srv); self.ended = True; self.up = False
    def tx(self):
        seq, ts, ssrc, n = random.randrange(30000), 0, 7, 0; nxt = time.time(); hum = [bytes(random.choice((254, 255, 126, 127)) for _ in range(160)) for _ in range(9)]
        while self.up:
            x = self.queue.pop(0) if self.queue else None
            if isinstance(x, tuple):                       # a key: ten packets, one event
                ev, i = x; p = struct.pack('!BBHII', 128, 101 | (128 if i == 0 else 0), seq & 65535, self.ev if i else ts, ssrc) + struct.pack('!BBH', ev, 10 | (128 if i >= 7 else 0), min(i + 1, 8) * 160)
                if i == 0: self.ev = ts
            else: p = struct.pack('!BBHII', 128, 0, seq & 65535, ts, ssrc) + (x or hum[n % 9])
            if isinstance(x, bytes): self.sent.append((time.time() - self.t0, x))
            self.rtp.sendto(p, self.dst); seq += 1; ts += 160; n += 1; nxt += .02; time.sleep(max(0, nxt - time.time()))
    def rx(self):
        while self.up:
            try: d = self.rtp.recv(2048)
            except OSError: continue
            if d[1] & 127 == 0: self.heard.append((time.time() - self.t0, d[12:]))
    def keys(self, ks, gap=.25):
        for k in ks: self.queue += [('0123456789*#'.index(k), i) for i in range(10)] + [None] * int(gap / .02)
        self.drain()
    def drain(self):
        while self.queue and self.up: time.sleep(.01)
    def say(self, path):
        with wave.open(path) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (8000, 1, 2), 'needs an 8 kHz mono WAV'; u = ulaw(w.readframes(w.getnframes()))
        self.queue += [u[i:i + 160].ljust(160, b'\xff') for i in range(0, len(u), 160)]; self.drain()
    def sound(self, limit, frames=3, loud=250):
        """Seconds until something is heard."""
        t = time.time() - self.t0
        while time.time() - self.t0 - t < limit and self.up:
            run = 0
            for at, b in self.heard[-400:]:
                if at < t: continue
                run = run + 1 if level(b) > loud else 0
                if run >= frames: return at - t
            time.sleep(.02)
        return None
    def hangup(self):
        if self.up: self.seq += 1; self.req('BYE'); time.sleep(.3); self.up = False
    def save(self, path):
        """What was heard, with silence where nothing came. Both sides of the call go to NAME-both.wav."""
        def side(got):
            buf = bytearray()
            for at, b in got:
                i = int(at * 8000)
                if i > len(buf) + 800: buf += b'\xff' * (i - len(buf))
                buf += b
            return [DEC[x] for x in buf]
        a, b = side(self.heard), side(self.sent); b += [0] * (len(a) - len(b))
        for name, x in ((path, a), (path[:-4] + '-both.wav', [max(-32767, min(32767, p + q)) for p, q in zip(a, b)])):
            with wave.open(name, 'wb') as w: w.setparams((1, 2, 8000, 0, 'NONE', '')); w.writeframes(struct.pack(f'<{len(x)}h', *x))

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('steps', nargs='+'); a.add_argument('--host', default='127.0.0.1'); a.add_argument('--user', default='softphone'); a.add_argument('--pass', dest='pw', required=True)
    a.add_argument('--number', default='1977'); a.add_argument('--out', default='heard.wav'); o = a.parse_args()
    c = Call(o.host, o.user, o.pw, o.number); c.start()
    for s in o.steps:
        if c.ended: print(f'{time.time()-c.t0:6.1f}  they hung up'); break
        do, _, arg = s.partition(' '); print(f'{time.time()-c.t0:6.1f}  {s}', flush=True)
        if do == 'wait':
            t = time.time() + float(arg)
            while time.time() < t and c.up: time.sleep(.05)
        elif do == 'keys': c.keys(arg)
        elif do == 'say': c.say(arg)
        elif do == 'until': f, l = arg.split(); print('        heard after', c.sound(float(l), int(f)))
    print(f'{time.time()-c.t0:6.1f}  done', '(they hung up)' if c.ended else ''); c.hangup(); c.save(o.out)
