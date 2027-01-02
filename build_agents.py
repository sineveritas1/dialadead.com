"""
build_agents.py — writes the small files that let AI agents and directories find the MCP server.
Run by build_pages.py; `python3 build_agents.py` alone is fine too. No network.

    mcp/server-card, .well-known/mcp/server-card.json    MCP Server Card (experimental)
    mcp/lean/server-card                                 the same for Lean MCP (functions/mcp/lean.js)
    .well-known/ai-catalog.json                          points at the card
    .well-known/agent-card.json, .well-known/agent.json  A2A Agent Card for /a2a, and a copy at the address used before A2A 0.3
    .well-known/agent-skills/index.json                  lists our SKILL.md with its hash

server.json is the one place for the name, description and version.
"""
import hashlib, json, os, re
SITE = 'https://dialadead.com'
# What the A2A agent can do. Examples are real requests: functions/_ask.js must route every one of them.
SKILLS = [('play', 'Play a show, a song or a mix', 'Finds a Grateful Dead concert or song version and returns a link that plays it, with the track list and MP3 stream links.', ['music', 'playback', 'live concerts', 'streaming'],
           ["Play Cornell '77", "Play a Dark Star from Europe '72", 'Play every Sugar Magnolia Brent played on']),
          ('find-shows', 'Find shows and setlists', 'Looks up 2,000+ concerts by date, venue, city, year, tour or era in everyday wording, and gives the setlist of a night.', ['search', 'concerts', 'setlists', 'venues'],
           ['Any Wall of Sound shows in Boston?', 'Setlist for August 27, 1972', 'What did the Dead play on August 27?']),
          ('follow-songs', 'Follow a song through the years', 'Every performance of a song on tape, by year, era or venue, and the longest versions.', ['songs', 'music', 'statistics'],
           ['Find every Dark Star from 1972', 'Every Dark Star at Winterland', 'Longest Playing in the Band']),
          ('feel', 'How a night felt, and nights like it', 'Five measured numbers for a concert (length, minutes a song, how much ran together, the biggest comeback, Jerry or Bobby), and the nights that match a feel or another night.', ['music', 'recommendation', 'statistics'],
           ['How did 5/8/77 feel?', 'Nights like 5/8/77', 'A long Jerry night with a big comeback']),
          ('data', 'Questions across every show', 'Reads the open data tables: the two nights most alike, the longest shows, and every show, song and performance, with download links.', ['data', 'statistics', 'research'],
           ['Which two shows were most alike?', 'What were the longest shows?', 'What datasets do you have?']),
          ('history', 'Grateful Dead history', 'Answers questions about the band, crew, songs, records, gear and culture with passages from sourced articles, and links to essays.', ['history', 'music history', 'reference', 'grateful dead'],
           ['Who was Pigpen?', 'How did the Wall of Sound work?', 'What was the Grateful Dead hotline?']),
          ('connections', 'Connect people, songs, rooms and nights', 'Shows what ties to a person, song, venue, record or night, and what two of them share.', ['history', 'relationships', 'research'],
           ['What connects Pigpen and the Fillmore East?', 'What is Owsley connected to?'])]

def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')

def main():
    s = json.load(open('server.json', encoding='utf-8'))
    live = re.search(r"version:'([\d.]+)'", open('functions/mcp.js', encoding='utf-8').read())[1]
    assert live == s['version'], f'functions/mcp.js says {live}, server.json says {s["version"]}'
    assert len(s['description']) <= 100, 'the registry allows 100 characters'
    card = {'$schema': 'https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json', **{k: s[k] for k in ('name', 'title', 'description', 'version', 'websiteUrl')},
            'icons': [{'src': SITE + '/Skull.png', 'mimeType': 'image/png'}],
            'remotes': [{'type': 'streamable-http', 'url': SITE + '/mcp', 'supportedProtocolVersions': ['2026-07-28', '2025-11-25', '2025-06-18', '2025-03-26']}]}
    put('mcp/server-card', card); put('.well-known/mcp/server-card.json', card)
    # Lean MCP is an extra, found through these files and /agents#lean. server.json and every listing stay on /mcp, the main server.
    lean = {**card, 'name': s['name'] + '-lean', 'title': 'Dial-A-Dead Lean', 'description': 'Lean MCP: Grateful Dead shows, setlists and history in two tools. Under 500 tokens to connect.',
            'websiteUrl': SITE + '/agents#lean', 'remotes': [{**card['remotes'][0], 'url': SITE + '/mcp/lean'}]}
    assert len(lean['description']) <= 100; put('mcp/lean/server-card', lean)
    modes = ['text/plain', 'application/json']
    agent = {'name': 'Dial-A-Dead', 'version': s['version'],
             'description': 'Grateful Dead music and history specialist. Finds and plays live concerts from 1965-1995, follows songs through the years, and answers questions about the band with sources. Free, no key. '
                            'Matches requests by pattern, not with a language model: send one clear request at a time. No tickets, new tours or lyrics.',
             'supportedInterfaces': [{'url': SITE + '/a2a', 'protocolBinding': 'JSONRPC', 'protocolVersion': '1.0'}, {'url': SITE + '/a2a', 'protocolBinding': 'JSONRPC', 'protocolVersion': '0.3'}],
             # The next three are how A2A 0.3 says the same thing. Newer readers ignore them.
             'url': SITE + '/a2a', 'preferredTransport': 'JSONRPC', 'protocolVersion': '0.3.0',
             'provider': {'organization': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}, 'iconUrl': SITE + '/Skull.png', 'documentationUrl': SITE + '/agents',
             'capabilities': {'streaming': False, 'pushNotifications': False}, 'defaultInputModes': modes, 'defaultOutputModes': modes,
             'skills': [{'id': i, 'name': n, 'description': d, 'tags': t, 'examples': x} for i, n, d, t, x in SKILLS]}
    put('.well-known/agent-card.json', agent); put('.well-known/agent.json', agent)
    p = '.well-known/agent-skills/grateful-dead/SKILL.md'; raw = open(p, 'rb').read()
    head = dict(l.split(': ', 1) for l in raw.decode().split('---')[1].strip().split('\n'))
    # ARD (agenticresourcediscovery.org): registries index an entry by its representativeQueries, so word them as people ask.
    put('.well-known/ai-catalog.json', {'specVersion': '1.0', 'entries': [
        {'identifier': 'urn:air:dialadead.com:mcp:player', 'displayName': s['title'], 'type': 'application/mcp-server-card+json', 'url': SITE + '/mcp/server-card', 'description': s['description'], 'version': s['version'],
         'tags': ['music', 'live concerts', 'grateful dead', 'free'],
         'representativeQueries': ['Play the Grateful Dead show from Cornell 1977', 'Play every version of Dark Star in order', 'What did the Grateful Dead play on this day?', 'How many times did they play Dark Star at Winterland?', 'How did the Wall of Sound work?', 'Find Grateful Dead shows that feel like Cornell 77']},
        {'identifier': 'urn:air:dialadead.com:mcp:lean', 'displayName': lean['title'], 'type': 'application/mcp-server-card+json', 'url': SITE + '/mcp/lean/server-card', 'description': lean['description'], 'version': s['version'],
         'tags': ['lean mcp', 'low token', 'music', 'grateful dead', 'free'], 'representativeQueries': ['Lean MCP server for the Grateful Dead', 'Grateful Dead lookups with a small context cost', 'Setlist for 5/8/77 in a few tokens']},
        {'identifier': 'urn:air:dialadead.com:agent:dial-a-dead', 'displayName': 'Dial-A-Dead agent', 'type': 'application/a2a-agent-card+json', 'url': SITE + '/.well-known/agent-card.json', 'description': agent['description'], 'version': s['version'],
         'tags': ['music', 'history', 'grateful dead', 'free'], 'representativeQueries': ['Play a Dark Star from Europe 72', 'Any Wall of Sound shows in Boston?', 'Who was Pigpen?', 'What connects Pigpen and the Fillmore East?']},
        {'identifier': 'urn:air:dialadead.com:skill:grateful-dead', 'displayName': 'Grateful Dead shows and connections', 'type': 'application/agent-skills+md', 'url': f'{SITE}/{p}', 'description': head['description'],
         'representativeQueries': ['Find a Grateful Dead concert by date or venue', 'What connects Pigpen and the Fillmore East?', 'Link me to a Grateful Dead show I can stream']}]})
    put('.well-known/agent-skills/index.json', {'$schema': 'https://schemas.agentskills.io/discovery/0.2.0/schema.json',
        'skills': [{'name': head['name'], 'type': 'skill-md', 'description': head['description'], 'url': '/' + p, 'digest': 'sha256:' + hashlib.sha256(raw).hexdigest()}]})

if __name__ == '__main__': main()
