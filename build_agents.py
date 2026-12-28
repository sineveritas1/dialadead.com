"""
build_agents.py — writes the small files that let AI agents and directories find the MCP server.
Run by build_pages.py; `python3 build_agents.py` alone is fine too. No network.

    mcp/server-card, .well-known/mcp/server-card.json    MCP Server Card (experimental)
    .well-known/ai-catalog.json                          points at the card
    .well-known/agent-skills/index.json                  lists our SKILL.md with its hash

server.json is the one place for the name, description and version.
"""
import hashlib, json, os, re
SITE = 'https://dialadead.com'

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
    p = '.well-known/agent-skills/grateful-dead/SKILL.md'; raw = open(p, 'rb').read()
    head = dict(l.split(': ', 1) for l in raw.decode().split('---')[1].strip().split('\n'))
    # ARD (agenticresourcediscovery.org): registries index an entry by its representativeQueries, so word them as people ask.
    put('.well-known/ai-catalog.json', {'specVersion': '1.0', 'entries': [
        {'identifier': 'urn:air:dialadead.com:mcp:player', 'displayName': s['title'], 'type': 'application/mcp-server-card+json', 'url': SITE + '/mcp/server-card', 'description': s['description'], 'version': s['version'],
         'tags': ['music', 'live concerts', 'grateful dead', 'free'],
         'representativeQueries': ['Play the Grateful Dead show from Cornell 1977', 'Play every version of Dark Star in order', 'What did the Grateful Dead play on this day?', 'How many times did they play Dark Star at Winterland?', 'How did the Wall of Sound work?']},
        {'identifier': 'urn:air:dialadead.com:skill:grateful-dead', 'displayName': 'Grateful Dead shows and connections', 'type': 'application/agent-skills+md', 'url': f'{SITE}/{p}', 'description': head['description'],
         'representativeQueries': ['Find a Grateful Dead concert by date or venue', 'What connects Pigpen and the Fillmore East?', 'Link me to a Grateful Dead show I can stream']}]})
    put('.well-known/agent-skills/index.json', {'$schema': 'https://schemas.agentskills.io/discovery/0.2.0/schema.json',
        'skills': [{'name': head['name'], 'type': 'skill-md', 'description': head['description'], 'url': '/' + p, 'digest': 'sha256:' + hashlib.sha256(raw).hexdigest()}]})

if __name__ == '__main__': main()
