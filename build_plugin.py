#!/usr/bin/env python3
"""Packs the ChatGPT plugin ZIP (not part of the served site). Upload it at
platform.openai.com/plugins. Test cases can only be changed here, then re-uploaded.

    python3 build_plugin.py dial-icon.png OUT.zip

The skull logo belongs to the band, so listings use our own `dial-icon.png`.
"""
import json, sys, zipfile

SITE = 'https://dialadead.com'
VERSION = json.load(open('server.json'))['version']
SUMMARY = 'Find and play live Grateful Dead concerts, 1965-1995, and explore the songs, rooms and band history around them.'
LONG = '''Type a date, a venue, a tour or a song, and hear that Grateful Dead night in a player right in the chat.

What you can do:
- Play a concert by date or in everyday words, such as "Cornell 77" or "Europe 72".
- Hear every version of a song in order, or its longest versions on tape.
- Build a mix of songs from different nights and share it as one link.
- See how a night felt as a colored orb you can push, and find nights like it.
- Ask across the whole archive: the longest shows, or the two nights most alike.
- See setlists, shows on this day, and nights at a venue.
- Read band history, and see what ties a person, song, room or night to another.

It covers more than 2,000 nights from 1965 to 1995, with one recommended recording for each. Counts are nights that survive on tape, not every time a song was played. There are no lyrics, tickets or new tours.

Audio streams from the Internet Archive. History passages come from Wikipedia under CC BY-SA 4.0. No account is needed and it is free.

Dial-A-Dead is an unofficial, fan-made project by NeonDeadhead. It is not affiliated with or endorsed by the Grateful Dead, its members or its labels.'''
case = lambda d, p, t, e: dict(description=d, prompt=p, tools_triggered=t, expected_behavior=e)
YES = [
    case('Plays a famous show named in everyday words, starting on one song.', 'Play Cornell 77 and start on Morning Dew.', 'play_show',
         'A player appears for 1977-05-08 at Barton Hall, Cornell University, cued to Morning Dew. Tapping play starts the music. If audio is slow, the "Open full player" link opens the same show.'),
    case('Finds shows from an era and a city.', 'Which Boston shows used the Wall of Sound?', 'find_show',
         'Lists 1974-06-28 at Boston Garden with a link that plays it.'),
    case('Ranks versions of a song by length.', 'What are the longest Dark Stars on tape?', 'longest_versions',
         'A ranked list with length, date and venue, led by 1972-05-11 in Rotterdam at about 47 minutes, and one link that plays them in a row.'),
    case('Answers a history question and names the source.', 'What was the Grateful Dead\'s Wall of Sound?', 'dead_history',
         'A short account of the sound system, crediting Wikipedia with a link.'),
    case('Builds a playlist from several nights.', 'Make a Grateful Dead mix: Dark Star from 8/27/72, then Morning Dew from 5/8/77.', 'make_mix',
         'A player appears with the two songs in that order, each with its own date, and a link that opens the same mix.'),
]
NO = [
    dict(description='Another band. The plugin holds only Grateful Dead concerts, so it should not offer one as a substitute without saying so.', prompt='Play a Phish show from 1997.'),
    dict(description='Tickets and current tours are outside what it covers. ChatGPT should answer without the plugin, or say it has no tickets.', prompt='Buy me two tickets for a Dead cover band this weekend.'),
    dict(description='Lyrics are not held. The plugin should not be used to print them.', prompt='Print the full lyrics to Ripple.'),
]
SKILL = '''---
name: grateful-dead-listening
description: Find, play and explain Grateful Dead concerts from 1965 to 1995. Use when someone asks to hear a Grateful Dead show or song, compare versions, build a mix, or learn how the band's people, songs and venues connect.
---

# Grateful Dead listening

1. To hear a show, use `play_show` with the date or the person's own words. Add `song` to start on one.
2. When several nights could fit, list them with `find_show` and let the person choose.
3. For one song across the years, use `every_version`, or `longest_versions` for the longest.
4. For songs from different nights in one player, use `make_mix`.
5. For how a night felt, use `feel_show`. For nights by feel, or nights like a favorite, use `match_show`.
6. For questions across every show, such as the longest or the two most alike, use `dead_data`.
7. For background, use `dead_history` and name the source it gives. For links between two things, use `dead_connections`.

Counts are nights that survive on tape, not every time a song was played. There are no lyrics, tickets or new tours.
If a player does not appear or audio is slow, give the play link from the result.
'''
MANIFEST = {
    '$schema': 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
    'name': 'dial-a-dead', 'version': VERSION, 'description': SUMMARY,
    'author': {'name': 'NeonDeadhead', 'email': 'hello@neondeadhead.com', 'url': 'https://neondeadhead.com'},
    'homepage': SITE, 'repository': 'https://github.com/sineveritas1/dialadead.com',
    'keywords': ['grateful dead', 'live music', 'concerts', 'setlists', 'jam bands', 'music history'],
    'extensions': {'com.openai': {
        'interface': {
            'displayName': 'Dial-A-Dead', 'shortDescription': 'Play Grateful Dead concerts', 'longDescription': LONG,
            'developerName': 'NeonDeadhead', 'category': 'Entertainment',
            'capabilities': ['Play concerts in the chat', 'Search shows and songs', 'Build mixes', 'Band history'],
            'websiteURL': SITE, 'supportURL': SITE + '/agents#help', 'privacyPolicyURL': SITE + '/privacy', 'termsOfServiceURL': SITE + '/terms',
            'defaultPrompt': ['Play Cornell 77', 'What are the longest Dark Stars on tape?', 'What Grateful Dead shows happened on this day?'],
            'brandColor': '#FF1493', 'brandColorDark': '#FF1493', 'composerIcon': './assets/icon.png', 'logo': './assets/icon.png'},
        'review': {'test_cases': {'positive': YES, 'negative': NO}, 'commerce': False},
        'publication': {'release_notes': 'First release: play shows, songs and mixes in the chat, look up setlists, see how a night felt, find nights like it, and explore band history.'}}}}
MCP = {'mcpServers': {'dial-a-dead': {'type': 'streamable-http', 'url': SITE + '/mcp', 'extensions': {'com.openai': {'auth': {'type': 'none'}}}}}}

if __name__ == '__main__':
    icon, out = sys.argv[1:3]
    ui = MANIFEST['extensions']['com.openai']['interface']
    assert len(ui['displayName']) <= 30 and len(ui['shortDescription']) <= 30 and len(LONG) <= 4000 and len(SUMMARY) <= 1024
    assert len(YES) == 5 and len(NO) == 3 and all(len(p) <= 128 for p in ui['defaultPrompt'])
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('plugin.json', json.dumps(MANIFEST, indent=2, ensure_ascii=False))
        z.writestr('mcp.json', json.dumps(MCP, indent=2))
        z.writestr('skills/grateful-dead-listening/SKILL.md', SKILL)
        z.write(icon, 'assets/icon.png')
    print(out, VERSION)
