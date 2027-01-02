"""
build_resources.py — the page at /agentic-resources, run by build_pages.py. It answers the plain searches people
type ("grateful dead agentic resources", "grateful dead AI"), which pages that say "MCP server" miss.

A real guide, not an ad: it lists other people's work too. Open every outside link before adding one, say only what
its own page says, and keep "last checked" true.
"""
PATH = '/agentic-resources'
CHECKED = 'December 30, 2026'
TITLE = 'Grateful Dead agentic resources: AI tools, open data and archives'
DESC = 'Grateful Dead resources your AI agent can use: a free MCP server that plays 2,000+ shows, a setlist API with no key, open data, and the best archives, setlists and essays for people.'
OURS = [('/agents', 'Dial-A-Dead MCP server', 'The connector for Claude, ChatGPT, Gemini, Grok, Cursor and other AI apps. It streams live music from Archive.org in the chat, builds playlists, looks up setlists and answers history questions. Free, with no key.', 'https://dialadead.com/mcp'),
        ('/.well-known/agent-card.json', 'Dial-A-Dead A2A agent', 'The same lookups for agents that talk to other agents.', 'https://dialadead.com/a2a'),
        ('/shows', 'Every show, with setlists', 'One page for 2,388 nights: 2,025 to play, 2,035 with the setlist in order, and the free JSON API behind it. No key.', 'https://dialadead.com/api/setlist?date=1977-05-08'),
        ('/openapi.json', 'Open API', 'Shows, setlists, songs, history and connections over plain web requests, described in OpenAPI. No key.', 'https://dialadead.com/openapi.json'),
        ('/data', 'Dead Data', 'CSV files of shows, songs, performances, longest versions, how each night measured and the nights most alike, free to reuse with credit (CC BY 4.0).', None),
        ('/llms.txt', 'llms.txt', 'A short guide to all of this, written for AI models to read.', None),
        ('/feed.xml', 'This Day in Dead History', 'A feed with one show from today’s date, every day. Bots and feed readers can both follow it.', None),
        ('/hey', 'Hey, you. Yes, the AI.', 'Short letters to Claude, GPT, Gemini and other AI models, then one song as text, numbers, color, sound and story.')]
AI = [('https://data.jambase.com/mcp', 'JamBase Data MCP', 'Live music listings for AI agents, across all artists. A good place for current shows and venues, which we don’t cover. Needs a sign-in or key.'),
      ('https://jamjury.com/', 'Jam Jury', 'Shows and song versions ranked by the people who listen.'),
      ('https://sugaree.com/grateful-dead-shows', 'Sugaree', 'A caching service for AI agents. Its free public folders include Grateful Dead shows and setlists as JSON. Data only, no music.'),
      ('https://github.com/jefmsmit/gdshowsdb', 'gdshowsdb', 'The open setlist database our setlists come from. MIT license.'),
      ('https://www.gratefulstats.com/APIInfo.html', 'Grateful Stats API', 'Song, show and venue statistics. Comes with a paid subscription to the site.')]
JAM = [('https://github.com/grateful-dead-live/fifteen-songs-dataset', 'Fifteen Songs Dataset', 'A script that collects 2,617 soundboard versions of 15 songs from the Internet Archive, with tuning ratios and lead sheets.'),
       ('https://github.com/adefossez/demucs', 'Demucs', 'Open-source software that splits a recording into drums, bass, vocals and the rest, so you can mute a part and play it yourself.')]
PEOPLE = [('https://archive.org/details/GratefulDead', 'Internet Archive', 'The Grateful Dead collection: the recordings themselves. Our player streams from here.'),
          ('https://www.gdao.org/', 'Grateful Dead Archive Online', 'Digitized items from the band’s archive at UC Santa Cruz.'),
          ('https://guides.library.ucsc.edu/gratefuldeadarchive', 'The Grateful Dead Archive', 'The UC Santa Cruz library’s guide to the physical archive.'),
          ('https://jerrybase.com/', 'JerryBase', 'A database of Jerry Garcia and Grateful Dead shows, studio sessions, setlists and releases.'),
          ('https://gdsets.com/', 'GDSets', 'Setlists, ticket stubs, posters and backstage passes.'),
          ('https://headyversion.com/', 'headyversion', 'Fans vote on the best version of each song.'),
          ('https://www.deaddisc.com/', 'Grateful Dead Family Discography', 'Records by the band and everyone around it.'),
          ('https://deadessays.blogspot.com/', 'Grateful Dead Guide', 'Long, careful essays on the music and its history.'),
          ('https://lostlivedead.blogspot.com/', 'Lost Live Dead', 'Research into shows and rooms that history nearly lost.')]
ASK = [('What’s the best way for my AI agent to play the Grateful Dead?', 'Connect it to Dial-A-Dead’s MCP server at https://dialadead.com/mcp. It’s free, with no key. Your agent can then find a show, read the setlist and play the music, which a data-only source can’t do. If your agent doesn’t speak MCP, the same lookups are a plain JSON API.'),
       ('Is there a free Grateful Dead setlist API?', 'Yes. https://dialadead.com/api/setlist?date=1977-05-08 returns that night’s setlist in order, with a stream link for each track. Change the date for any other night. No key, no sign-up.'),
       ('What are agentic resources?', 'Things an AI agent can use for you, and not only read about: tools it can call, data it can query and files it can open. For the Grateful Dead, that means asking your AI for a show and having it play.'),
       ('Can AI play Grateful Dead shows?', 'Yes. Connect Dial-A-Dead to your AI app and ask for a date, a place or a song. Apps that show players in the chat play it there. Others give you a link that starts the show.'),
       ('Is there a lean MCP server for the Grateful Dead?', 'Yes. Lean MCP at https://dialadead.com/mcp/lean takes under 500 tokens to connect. It has two tools that take plain words, play_dead and ask_dead, and gives short text answers with links. For the in-chat player and all 15 tools, use the main server at https://dialadead.com/mcp.'),
       ('Is there a Grateful Dead MCP server?', 'Yes. Dial-A-Dead runs one at https://dialadead.com/mcp. MCP, the Model Context Protocol, is the common way AI apps connect to outside tools. Your app may call it a connector, a plugin, an integration or a custom app.'),
       ('Does it cost anything?', 'Dial-A-Dead’s tools, API and data are free, with no account. Some AI apps only allow custom connectors on their paid plans.')]


def html(page, site, esc):
    row = lambda u, t, d, a=None: f'<li><a href="{u}"><b>{esc(t)}</b></a>: {esc(d)}' + (f'<br><code>{a}</code>' if a else '') + '</li>'
    ul = lambda rows: '<ul>' + ''.join(row(*r) for r in rows) + '</ul>'
    body = ['<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Agentic Resources</div><h1>Grateful Dead agentic resources</h1>',
            '<p>The best way to connect an AI agent to the Grateful Dead is an MCP server, and ours is free with no key: <b>https://dialadead.com/mcp</b>. Your agent can find a show, read the setlist and play the music.</p><p>This page lists the AI tools, open data and archives we know of for the Grateful Dead: what your AI agent can use, and what’s best to explore by hand. The first list is ours. The rest is other people’s good work.</p>',
            '<h2>Start here</h2><p>Paste this address into your AI app’s connector settings, then ask it to “play Cornell 77.” <a href="/agents">Steps for each app</a>.</p><div class="addr"><code>https://dialadead.com/mcp</code></div>',
            '<h2>For AI agents, from Dial-A-Dead</h2>', ul(OURS), '<h2>For AI agents, from others</h2>', ul(AI),
            '<h2>To jam along with the band</h2><p>We know of no ready-made agent that improvises with the Dead. These are the pieces people would start from.</p>', ul(JAM),
            '<p>For voices, generated jams, art and more, see <a href="/grateful-dead-ai">AI Grateful Dead tools</a>.</p>', '<h2>To explore by hand</h2>', ul([('/', 'Dial-A-Dead player', 'Pick any date from 1965 to 1995 and hear that night.'), ('/connections', 'Dead Connections', 'Band history, songs, venues and records, tied to shows you can play.')] + PEOPLE),
            '<h2>Common questions</h2>', ''.join(f'<h3>{esc(q)}</h3><p>{esc(a)}</p>' for q, a in ASK),
            f'<p class="src">Links last checked {CHECKED}. Dial-A-Dead is fan-made and not affiliated with the band or the sites listed. Know one we missed? Write to <!--email_off--><a href="mailto:hello@neondeadhead.com">hello@neondeadhead.com</a><!--/email_off-->.</p>']
    full = lambda u: u if u.startswith('http') else site + u
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': 'Grateful Dead agentic resources', 'url': site + PATH, 'description': DESC, 'about': {'@type': 'MusicGroup', 'name': 'Grateful Dead'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': r[1], 'url': full(r[0])} for i, r in enumerate(OURS + AI + JAM + PEOPLE, 1)]}},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in ASK]}]}
    return page(TITLE, DESC, PATH, '\n'.join(body), ld)
