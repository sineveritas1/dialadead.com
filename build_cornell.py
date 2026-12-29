"""
build_cornell.py — our own article on May 8, 1977, at Barton Hall, for the show's 50th anniversary. Run by build_pages.py.

Written from SOURCES: every fact must stay in one of them, or come from our own data (the counts in html()).
Where they disagree (ticket price, when the tapes got around, whether it's the best show) the page says so.
Before May 2027, check the EVENTS links still work and add new ones.
"""
import json
from html import escape
from build_hotline import entry, md

ID = 'cornell-77'
DAY = '1977-05-08'
TITLE = 'Cornell ’77'
HEAD = 'Cornell ’77: the night, the tapes and the argument'
LOC = 'https://www.loc.gov/static/programs/national-recording-preservation-board/documents/GratefulDead.pdf'
WIKI = 'https://en.wikipedia.org/wiki/Cornell_5/8/77'
BETTY = 'https://en.wikipedia.org/wiki/Betty_Cantor-Jackson'
CHRON = 'https://news.cornell.edu/node/287638'
EZRA = 'https://ezramagazine.cornell.edu/Update/Feb16/EU.Grateful.Dead.77.html'
B2023 = 'https://news.cornell.edu/stories/2023/05/phenomenal-dead-co-concert-awes-grateful-crowd'
SHRED = 'https://www.jambase.com/article/grateful-shred-cornell-77-caverns-2027'
TAPES = 'https://archive.org/search?query=collection%3AGratefulDead+AND+date%3A1977-05-08'
SOURCES = [('Barton Hall Concert, an essay by Scott W. Allen', 'Library of Congress', LOC), ('Cornell 5/8/77', 'Wikipedia', WIKI), ('Betty Cantor-Jackson', 'Wikipedia', BETTY),
           ('Campus, community celebrate ‘Cornell ’77’', 'Cornell Chronicle, 2017', CHRON), ('Grateful Dead ’77', 'Ezra, Cornell’s magazine', EZRA),
           ('Dead & Co. concert awes a grateful crowd', 'Cornell Chronicle, 2023', B2023), ('Grateful Shred at The Caverns', 'JamBase, December 2026', SHRED), ('Every recording of the night', 'Archive.org', TAPES)]
TEXT = [('', ['On Sunday, May 8, 1977, the Grateful Dead played a college gym in Ithaca, New York. It was Mother’s Day. Half a century later, people still argue about whether it was the best night the band ever had.',
              'You don’t have to take a side to enjoy it. The whole show is free to hear, and it takes about three hours.']),
        ('Sun, sleet, then snow', ['The afternoon was [sunny and about 60 degrees](%s), with students throwing Frisbees in shorts. By showtime it had dropped to the low 40s, with rain and sleet. The doors opened late, and at first only one of them. When everyone came out again, there was half a foot of snow on the ground.' % LOC,
                                   'Barton Hall was meant to hold about 5,000. By the second set [as many as 6,000](%s) were inside. Even Jerry Garcia, who hardly ever spoke on stage, asked the crowd to move back because the people in front were “getting horribly smashed.”' % LOC,
                                   'The student concert commission that booked the show was [roughly $100,000 in debt](%s). What a ticket cost depends on who you ask: [$7.50](%s) or [$6.50](%s).' % (EZRA, WIKI, CHRON)]),
        ('What they played', ['The first set ran just under 90 minutes. Bob Weir sang “Mama Tried” for the mothers, and Phil Lesh said, [“Thanks, Mom.”](%s) The second set was only six songs long. There was no drum solo, because Bill Kreutzmann’s wrist was hurting.' % LOC]),
        ('Two famous tapes', ['The first was made in the crowd. Jerry Moore’s audience recording became [the version most people traded](%s). Weir gave [a taper in the crowd](%s) the credit for making the show famous: the sound was good, the spot was excellent, and whoever made it worked hard to get it heard.' % (LOC, WIKI),
                              'The second came from the soundboard, recorded by the band’s engineer, Betty Cantor-Jackson. She often used her own tape and kept the reels. When she fell behind on storage fees, her lockers were [auctioned in 1986](%s). More than 1,000 tapes went to strangers, and the Dead didn’t bid. Fans call them the Betty Boards.' % BETTY,
                              'Accounts differ on when the good copies got around. One historian says [soon after the show](%s). Cornell’s own account says [about ten years later](%s).' % (LOC, CHRON),
                              'The Library of Congress put the recording on its [National Recording Registry](%s), on the list for 2011. The official album came out on May 5, 2017.' % WIKI]),
        ('Was it really the best?', ['Entertainment Weekly called it [“simply their greatest concert ever.”](%s) The critic Robert Christgau thought it had an “inflated rep.” Weir said in 2017 that he didn’t remember it standing out from the rest of the tour.' % WIKI,
                                     'Some Deadheads say it [wasn’t even the best show of that weekend](%s). Dick Latvala, who looked after the band’s tape vault, preferred a night in Florida two weeks later. “May 22 tears apart Ithaca,” he wrote.' % LOC,
                                     'The fair way to settle it is to listen.']),
        ('Fifty years on', ['The band came back to Barton Hall in [1980 and 1981](%s). On May 8, 2023, Dead & Company played there to raise money for [Cornell’s climate work and MusiCares](%s).' % (EZRA, B2023),
                            'The 50th anniversary is Saturday, May 8, 2027. Grateful Shred will play the whole Cornell set that day [in a cave in Tennessee](%s). Know of another event? [Tell us](mailto:hello@neondeadhead.com?subject=Cornell%%2050th) and we’ll add it.' % SHRED])]
# (set, [(song on our song pages, track in the recording we play)])
SETS = [('First set', [('New Minglewood Blues', 1), ('Loser', 2), ('El Paso', 3), ('They Love Each Other', 4), ('Jack Straw', 5), ('Deal', 6), ('Lazy Lightnin’ > Supplication', 7), ('Brown-Eyed Women', 8), ('Mama Tried', 9), ('Row Jimmy', 10), ('Dancing in the Street', 11)]),
        ('Second set', [('Scarlet Begonias > Fire on the Mountain', 13), ('Estimated Prophet', 14), ('St. Stephen >', 16), ('Not Fade Away >', 17), ('St. Stephen >', 18), ('Morning Dew', 19)]),
        ('Encore', [('One More Saturday Night', 20)])]
RIVALS = [('1977-05-07', 'the night before'), (DAY, 'the famous one'), ('1977-05-09', 'the night after'), ('1977-05-22', 'Dick Latvala’s pick')]

def add():
    entry(ID, TITLE, TEXT, ' '.join(h for h, _ in TEXT) + ' cornell 77 barton hall may 8 1977 5/8/77 best show ever', 'cornell university ithaca barton hall snow mothers day betty boards jerry moore tape taper soundboard 50th anniversary fifty 2027 library of congress greatest best concert debate latvala may 22')

def html(page, chips, site, songs, shows):
    nth = lambda n: (lambda k: f'{k}{"th" if 10 < k % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")}')(sorted(songs[n]).index(DAY) + 1)
    link = lambda t, u: f'<!--email_off--><a href="{escape(u)}">{t}</a><!--/email_off-->' if u[:4] == 'mail' else f'<a href="{escape(u)}">{t}</a>'
    after = {
        'What they played': ''.join(f'<h3>{h}</h3><ul class="shows">' + ''.join(f'<li><a href="/?date={DAY}&amp;track={n}">▶ {escape(t)}</a></li>' for t, n in ts) + '</ul>' for h, ts in SETS)
            + f'<p>Two of the songs people love most here were still new. On the tapes we have, this was only the {nth("Fire on the Mountain")} “<a href="/song/fire-on-the-mountain">Fire on the Mountain</a>” and the {nth("Estimated Prophet")} “<a href="/song/estimated-prophet">Estimated Prophet</a>.”</p>',
        'Two famous tapes': f'<p>Archive.org has <a href="{escape(TAPES)}">more than 20 recordings of the night</a>. The one we play has been downloaded over 1.4 million times. To compare, pick another from the RECORDING menu in the player.</p>',
        'Was it really the best?': '<ul class="shows" style="margin-top:12px">' + ''.join(f'<li><a href="/?date={d}">▶ {int(d[8:])} May 1977</a> <span class="v">— {escape(shows[d]["venue"])}, {escape(shows[d]["city"])} · {w}</span></li>'.replace(f'{int(d[8:])} May 1977', f'May {int(d[8:])}, 1977') for d, w in RIVALS) + '</ul>'}
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Cornell ’77</div><h1>{HEAD}</h1>']
    for h, ps in TEXT:
        body.append((f'<h2>{h.upper()}</h2>' if h else '') + f'<div class="{"story" if h else "lead story"}">' + ''.join('<p>' + md(p, link) + '</p>' for p in ps) + after.get(h, '') + '</div>')
        if not h: body.append(f'<a class="play" href="/?date={DAY}">▶ PLAY CORNELL ’77</a>')
    body.append('<h2>WRITING ABOUT IT?</h2><p>Quote this page with a link to dialadead.com/connections/cornell-77. The dates and counts are in <a href="/data">Dead Data</a>, free to use. Questions, corrections or a memory of being there: '
                + link('hello@neondeadhead.com', 'mailto:hello@neondeadhead.com?subject=Cornell%2077') + '.</p>')
    body.append('<h2>WHERE THIS COMES FROM</h2><ul class="shows">' + ''.join(f'<li><a href="{escape(u)}">{escape(t)}</a> <span class="v">— {w}</span></li>' for t, w, u in SOURCES) + '</ul>')
    body.append(chips)
    org = {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': HEAD, 'url': f'{site}/connections/{ID}', 'citation': [u for _, _, u in SOURCES], 'author': org, 'publisher': org,
          'about': {'@type': 'MusicEvent', 'name': 'Grateful Dead at Barton Hall, Cornell University', 'startDate': DAY, 'url': f'{site}/show/{DAY}', 'location': {'@type': 'Place', 'name': 'Barton Hall, Cornell University', 'address': 'Ithaca, NY'}, 'performer': {'@type': 'MusicGroup', 'name': 'Grateful Dead'}}}
    return page('Cornell ’77: the Grateful Dead at Barton Hall, May 8, 1977 | DIAL·A·DEAD', 'The snow, the two famous tapes, the setlist you can play song by song, and the argument over whether May 8, 1977 was the Grateful Dead’s best night.', f'/connections/{ID}', '\n'.join(body), ld)
