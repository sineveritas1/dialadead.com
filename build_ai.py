"""
build_ai.py: the page at /grateful-dead-ai, run by build_pages.py. It answers "ai grateful dead tools" and
"ai grateful dead", where Google's AI answer covers voice, new music, separation and art, and quotes pages on those.

A real roundup: name other people's tools first in their own sections, and say what each one's own page (or the
press it links) says. Open every link before adding one and keep CHECKED true. No voice clones made without the
estate, and nothing that says or hints the band endorses us.
"""
PATH = '/grateful-dead-ai'
CHECKED = 'December 31, 2026'
TITLE = 'AI Grateful Dead tools: what exists and what each one does'
DESC = 'AI tools for the Grateful Dead: play real shows from ChatGPT or Claude, the Jerry Garcia voice from ElevenLabs, models that make Dead-style jams, stem separation, art and open data.'
SEC = [
    ('Ask AI for a show and hear it', 'These use AI to find real recordings. Nothing you hear is generated.', [
        ('/agents', 'Dial-A-Dead for AI apps', 'Ours. Connect it to Claude, ChatGPT, Gemini or another AI app and ask for a night, a song or an era: “play Cornell 77,” or “every Dark Star from 1972.” It plays 2,000+ live shows from the Internet Archive, builds playlists, reads out setlists and answers history questions. Free, with no key.'),
        ('https://deadgraph.com/', 'DeadGraph', 'A chat app that knows the Dead’s live history. Ask about a show, a song or who sat in, and it answers from its own database and plays the tapes from the Internet Archive. On the web, iPhone and Android. Five questions a day without an account, more if you sign in. It also has a daily guess-the-year game.'),
        ('https://sugaree.com/grateful-dead-shows', 'Sugaree', 'A caching service for AI agents, with free folders of Grateful Dead shows and setlists as JSON. Data only, no music.'),
        ('https://data.jambase.com/mcp', 'JamBase Data MCP', 'Live music listings for AI agents, across all artists. The place for current shows. Needs a sign-in or key.')]),
    ('Jerry Garcia’s AI voice', 'The official one. It reads to you; it doesn’t sing.', [
        ('https://elevenreader.io/', 'ElevenReader by ElevenLabs', 'In November 2024 the Jerry Garcia Estate and ElevenLabs added a recreation of Garcia’s speaking voice to this reading app. It reads books, articles, poems and PDFs in 32 languages. The app has a free plan.'),
        ('https://www.rollingstone.com/music/music-features/jerry-garcia-grateful-dead-ai-voice-program-1235165331/', 'Rolling Stone on how it came about', 'David Browne’s report, with the people behind it.'),
        ('https://relix.com/news/detail/jerry-garcia-estate-creates-ai-model-for-musicians-voice-with-elevenlabs/', 'Relix on the announcement', 'With Keelin Garcia’s statement for the Jerry Garcia Foundation.')]),
    ('AI that makes Dead-style music', 'Fan experiments. The results are new audio in the style of the band, not the band.', [
        ('https://huggingface.co/musika/musika-grateful-dead-barton-hall', 'Musika: Barton Hall', 'A model trained on the Cornell show of May 8, 1977. It makes endless new audio from what it learned, and there is a notebook to run it yourself.'),
        ('https://github.com/wenbakefield/deep-dead-net', 'deep-dead-net', 'A web app for generating music that sounds like the Grateful Dead. The code is public.'),
        ('https://gratefuldeadml.home.blog/', 'How To Make a Million New Dead Shows', 'Chris Handy’s blog, from 2019 to 2022, about trying to teach a neural network to create a whole new show. Honest about how hard it is.')]),
    ('Pull a tape apart', 'AI that splits a finished recording into its parts. Good for learning a line or playing along.', [
        ('https://github.com/adefossez/demucs', 'Demucs', 'Open-source software that separates drums, bass, vocals and the rest. Mute Phil and play his part.'),
        ('https://www.audioshake.ai/', 'AudioShake', 'A commercial service that splits a mix into stems and cleans up damaged speech.')]),
    ('Pictures and posters', 'General AI art sites with a Grateful Dead corner.', [
        ('https://creator.nightcafe.studio/gallery/grateful-dead-wallpaper', 'NightCafe', 'A gallery of AI-made Dead wallpapers, and a generator to make your own.'),
        ('https://deepdreamgenerator.com/tags/gratefuldead', 'Deep Dream Generator', 'Images its users tagged with the band’s name.')]),
    ('Open data to build with', 'For making your own AI tool.', [
        ('/shows', 'Dial-A-Dead’s open API', 'Ours. 2,025 shows to play and 2,036 setlists in order, as JSON. No key.'),
        ('/data', 'Dead Data', 'Ours. Shows, songs and performances as CSV files, free to reuse with credit.'),
        ('https://github.com/jefmsmit/gdshowsdb', 'gdshowsdb', 'The open setlist database our setlists come from. MIT license.'),
        ('https://github.com/grateful-dead-live/fifteen-songs-dataset', 'Fifteen Songs Dataset', 'A script that collects 2,617 soundboard versions of 15 songs, for studying how the band’s playing changed.')]),
    ('What people think of it', 'Deadheads don’t agree about AI, and these are worth reading.', [
        ('https://americansongwriter.com/i-have-weird-feelings-about-new-tech-that-lets-jerry-garcia-read-to-you/', '“I Have Weird Feelings”', 'A musician at American Songwriter on hearing about the Garcia voice.'),
        ('https://creativitysquared.com/podcast/ep72-jason-schneider-a-i-the-grateful-dead/', 'A.I. & the Grateful Dead', 'A podcast that compares one writer’s reading of “Ripple” with ChatGPT’s.')])]
ASK = [('What AI tools are there for the Grateful Dead?', 'Six kinds: tools that find and play real shows when you ask (Dial-A-Dead, DeadGraph), the estate-approved Jerry Garcia voice in ElevenReader, fan-made models that generate Dead-style music, software that splits a recording into parts (Demucs, AudioShake), AI art sites, and open data for building your own.'),
       ('Can ChatGPT or Claude play Grateful Dead shows?', 'Yes, once you connect Dial-A-Dead at https://dialadead.com/mcp. Ask for a date, a place or a song. Apps that show players in the chat play it there, and others give you a link. It’s free, though some AI apps only allow custom connectors on paid plans.'),
       ('Is there an official Grateful Dead AI?', 'The one we know of is Jerry Garcia’s voice in ElevenReader, made with his estate. Dial-A-Dead and the fan projects on this page are unofficial.'),
       ('Does Dial-A-Dead use AI to make music?', 'No. Every note is a real concert recording from the Internet Archive. AI only helps you find it: you ask in plain words, and it plays the night.'),
       ('Can AI make new Grateful Dead jams?', 'It can make audio that sounds something like them. Musika’s Barton Hall model and deep-dead-net both do. Don’t expect the real thing: Chris Handy, who spent years trying, wrote that anyone waiting for authentic-sounding Dead would be waiting a lot longer.')]


def html(page, site, esc):
    ul = lambda rows: '<ul class="shows">' + ''.join(f'<li><a href="{u}"><b>{esc(t)}</b></a>: {esc(d)}</li>' for u, t, d in rows) + '</ul>'
    body = ['<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › AI and the Grateful Dead</div><h1>AI Grateful Dead tools</h1>',
            '<p>AI meets the Grateful Dead in a few places. You can ask an AI app to play real shows, have Jerry Garcia’s recreated voice read you a book, generate Dead-style jams, split a tape into its parts, or make a poster. This page lists the tools we know of for each, ours and other people’s, and says what they do.</p>',
            '<p>If you want to <b>hear the band</b>, start with <a href="/agents">Dial-A-Dead for AI apps</a>. It’s ours, it’s free, and it plays real concerts, not generated ones.</p>']
    for h, p, rows in SEC: body.append(f'<h2>{esc(h)}</h2><p>{esc(p)}</p>{ul(rows)}')
    body += ['<h2>Common questions</h2>', ''.join(f'<h3>{esc(q)}</h3><p>{esc(a)}</p>' for q, a in ASK),
             '<h2>If you build agents</h2><p>See <a href="/agentic-resources">Grateful Dead agentic resources</a> for MCP and A2A addresses, APIs and archives. If you are the AI, <a href="/hey">we wrote you a letter</a>.</p>',
             f'<p class="src">Links last checked {CHECKED}. We left out voice clones made without the estate. Dial-A-Dead is fan-made and not affiliated with the band, the Garcia estate or the sites listed. Know a tool we missed? Write to <!--email_off--><a href="mailto:hello@neondeadhead.com">hello@neondeadhead.com</a><!--/email_off-->.</p>']
    full = lambda u: u if u.startswith('http') else site + u
    rows = [r for _, _, x in SEC[:-1] for r in x]
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': 'AI Grateful Dead tools', 'url': site + PATH, 'description': DESC, 'about': [{'@type': 'MusicGroup', 'name': 'Grateful Dead'}, {'@type': 'Thing', 'name': 'Artificial intelligence'}],
         'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'},
         'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': r[1], 'url': full(r[0])} for i, r in enumerate(rows, 1)]}},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in ASK]}]}
    return page(TITLE, DESC, PATH, '\n'.join(body), ld)
