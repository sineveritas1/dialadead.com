"""
build_hotline.py — our own article: the telephone line Deadheads called before the web. Run by build_pages.py.

The one story here that isn't from Wikipedia. We wrote it from the sources in SOURCES, so every fact below
must stay in one of them. We have found no source that calls the line "Dial-a-Dead": don't claim one until
somebody turns one up. The owner heard or read the name somewhere, and the page says just that. It goes into history/ beside the Wikipedia articles, so search, /connections and the
AI tools all find it, and it leads /connections as the feature.
"""
import json, os
from html import escape

ID = 'grateful-dead-hotline'
TITLE = 'The Grateful Dead Hotline'
HEAD = 'Before the web, you dialed the Dead'
SHORT = 'From the 1970s, Deadheads picked up a phone to hear where the band was playing next. Meet the hotline, the numbers and the voice.'
UCSC = 'https://guides.library.ucsc.edu/c.php?g=743149&p=7248746'
FANS = 'https://groups.google.com/g/rec.music.gdead/c/5aYLyS4tYtc'
FAQ = 'https://www.cs.cmu.edu/~mleone/gdead/faq/hotline.html'
FAQ2 = 'https://groups.google.com/g/rec.music.gdead/c/hH9L8mB6KBM'
NEWS = 'https://hake.com/gordon/latest.html'
LAST = 'https://tomorrowsverse.com/story/grateful-dead-hotline-message-8995-7823.html'
OAC = 'https://oac.cdlib.org/findaid/ark:/13030/c8gf0rxj/'
SOURCES = [('An interview with Eileen Law', 'UC Santa Cruz, Grateful Dead Archive', UCSC), ('Remember the GD hotline?', 'fans on rec.music.gdead, 2009', FANS),
           ('The official hotline numbers', 'Dead FAQ, Carnegie Mellon', FAQ), ('rec.music.gdead FAQ', 'updated 2003', FAQ2),
           ('News from August 1995', 'collected fan and press posts', NEWS), ('The hotline message of August 9, 1995', 'Tomorrow’s Verse', LAST),
           ('Grateful Dead business records', 'Online Archive of California', OAC)]
# (heading, [paragraphs]); [words](url) is a link
TEXT = [('', ['Long before you could look up a tour, you called one. The Grateful Dead ran telephone hotlines with recorded news: where the band was playing and how to order tickets. The lines were [open 24 hours a day](%s).' % UCSC,
              'The voice was usually Eileen Law, who looked after the Dead Heads mailing list and later saved the papers that became the Grateful Dead Archive. She places the start of the hotlines [in the middle of the 1970s](%s).' % UCSC]),
        ('The numbers', ['West Coast: 415-457-6388. East Coast: 201-744-7700, which was also printed as [201-SHIPS00](%s). Mail order had its own line, 415-457-TIKS.' % FAQ,
                         'These are history, not a way to reach anyone. We don’t know who has the numbers today, so please don’t call them.',
                         'Fans also remember [1-900-USA-DEAD](%s), a pay line advertised in the back of a fan magazine.' % FANS]),
        ('What calling was like', ['In 1978 a fan could ring up and [speak directly with Eileen Law](%s). Later you mostly got the recording.' % FANS,
                                   'Another fan only called the West Coast line [after 11 PM](%s), when long distance got cheaper. When word of a new tour got out, a busy signal was how you knew it was true.' % FANS,
                                   'By the 1990s the message usually came about [four days before](%s) the mail-order date. You listened, wrote it all down and got your envelope in the post. Many fans decorated theirs, and those envelopes are now in the archive too.' % FAQ2,
                                   'Somebody had to look after the machines. Law remembered cleaning them, [“especially after a New Year’s run.”](%s)' % UCSC]),
        ('August 1995', ['Jerry Garcia died on August 9, 1995. Fans called the hotline, and the [message from that day](%s) was recorded and is still passed around. One fan remembered hearing the news and then getting [the busy signal that confirmed it](%s).' % (LAST, FANS),
                         'The papers told Deadheads to [call back after August 21](%s) to learn what came next. That update explained how to get refunds for the fall tour, and how to keep the tickets as souvenirs.' % NEWS]),
        ('What’s left of it', ['The East Coast line was [gone by the early 2000s](%s). The band’s [business records](%s) at UC Santa Cruz keep the rest: a register of calls, typed scripts of the messages, and tapes of the recordings.' % (FAQ2, OAC)]),
        ('Why we’re called Dial-A-Dead', ['We didn’t make the name up. We heard it or read it somewhere along the way, and it stuck. We’re still looking for where it started: nothing we’ve found in print uses it. If you remember a “Dial-a-Dead,” or saved a flyer, [tell us](mailto:hello@neondeadhead.com?subject=The%20Dead%20hotline).',
                                         'You still dial. Now it’s a date instead of a phone number, and the band picks up.'])]

def md(s, link=lambda t, u: f'<a href="{escape(u)}">{t}</a>'):
    import re
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: link(m[1], m[2]), s)

def entry(i, title, text, h, b):
    """Put one of our own articles in history/ (build_history.py empties that folder). h, b: extra search words."""
    from build_history import words
    text = '\n'.join(x for hd, ps in text for x in ([f'== {hd} =='] if hd else []) + [md(p, lambda t, u: t) for p in ps])
    art = {'id': i, 'title': title, 'source': 'NeonDeadhead', 'license': 'Written by NeonDeadhead. Quote it with a link.', 'url': f'https://dialadead.com/connections/{i}', 'kind': 'culture',
           'aka': [], 'text': text, 'links': {}, 'own': True}
    with open(f'history/{i}.json', 'w', encoding='utf-8') as f: json.dump(art, f, ensure_ascii=False)
    ix = [e for e in json.load(open('history/index.json', encoding='utf-8')) if e['id'] != i]
    ix.append({'id': i, 'title': title, 'chars': len(text), 't': words(title), 'len': 3, 'h': words(h), 'i': words(text[:300]), 'b': words(b), 'own': 1})
    ix.sort(key=lambda e: e['title'].lower())
    with open('history/index.json', 'w', encoding='utf-8') as f: json.dump(ix, f, ensure_ascii=False, separators=(',', ':'))

def add():
    entry(ID, TITLE, TEXT, ' '.join(h for h, _ in TEXT) + ' dial a dead', 'phone line hot line hotline telephone phone number call calling dial dialed dialadead eileen law recorded message tour dates tickets mail order busy signal origin name voice answering machine')

def card():
    return (f'<a class="feature" href="/connections/{ID}"><small>THE STORY BEHIND THE NAME</small><b>{HEAD}</b><span>{SHORT}</span><i>415-457-6388</i></a>')

def html(page, chips, site):
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › The hotline</div><h1>{HEAD}</h1>']
    for h, ps in TEXT:
        body.append((f'<h2>{h.upper()}</h2>' if h else '') + f'<div class="{"story" if h else "lead story"}">' + ''.join('<p>' + md(p, lambda t, u: f'<!--email_off--><a href="{escape(u)}">{t}</a><!--/email_off-->' if u[:4] == 'mail' else f'<a href="{escape(u)}">{t}</a>') + '</p>' for p in ps) + '</div>')
    body.append('<a class="play" href="/">▶ DIAL A DATE</a>')
    body.append('<h2>WHERE THIS COMES FROM</h2><ul class="shows">' + ''.join(f'<li><a href="{escape(u)}">{t}</a> <span class="v">— {w}</span></li>' for t, w, u in SOURCES) + '</ul>')
    body.append(chips)
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': HEAD, 'about': TITLE, 'url': f'{site}/connections/{ID}', 'citation': [u for _, _, u in SOURCES],
          'author': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}, 'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}}
    return page('The Grateful Dead hotline: before the web, you dialed the Dead | DIAL·A·DEAD', 'The phone numbers Deadheads called for tour dates and tickets, the voice who answered, and the story behind the name Dial-A-Dead.', f'/connections/{ID}', '\n'.join(body), ld)
