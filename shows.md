[Home](https://dialadead.com/) › [Connections](https://dialadead.com/connections) › Shows

# Every Grateful Dead show

The Grateful Dead’s nights from 1965 to 1995, 2,388 of them. You can play 2,025 here, free, and read setlists in the order played for 2,036. AI agents get the same thing, music included, through a free MCP server and JSON API with no key.

**2,388** nights

**2,025** with music to play

**2,036** with a setlist

## PICK A YEAR

- [1965](https://dialadead.com/year/1965) 2 to play, 12 more
- [1966](https://dialadead.com/year/1966) 27 to play, 89 more
- [1967](https://dialadead.com/year/1967) 20 to play, 107 more
- [1968](https://dialadead.com/year/1968) 38 to play, 84 more
- [1969](https://dialadead.com/year/1969) 111 to play, 29 more
- [1970](https://dialadead.com/year/1970) 100 to play, 36 more
- [1971](https://dialadead.com/year/1971) 79 to play, 5 more
- [1972](https://dialadead.com/year/1972) 87 to play
- [1973](https://dialadead.com/year/1973) 74 to play
- [1974](https://dialadead.com/year/1974) 40 to play
- [1975](https://dialadead.com/year/1975) 23 to play
- [1976](https://dialadead.com/year/1976) 44 to play
- [1977](https://dialadead.com/year/1977) 62 to play
- [1978](https://dialadead.com/year/1978) 84 to play, 1 more
- [1979](https://dialadead.com/year/1979) 77 to play
- [1980](https://dialadead.com/year/1980) 88 to play
- [1981](https://dialadead.com/year/1981) 89 to play
- [1982](https://dialadead.com/year/1982) 63 to play
- [1983](https://dialadead.com/year/1983) 66 to play
- [1984](https://dialadead.com/year/1984) 64 to play
- [1985](https://dialadead.com/year/1985) 72 to play
- [1986](https://dialadead.com/year/1986) 47 to play
- [1987](https://dialadead.com/year/1987) 86 to play
- [1988](https://dialadead.com/year/1988) 82 to play
- [1989](https://dialadead.com/year/1989) 74 to play
- [1990](https://dialadead.com/year/1990) 78 to play
- [1991](https://dialadead.com/year/1991) 77 to play
- [1992](https://dialadead.com/year/1992) 56 to play
- [1993](https://dialadead.com/year/1993) 82 to play
- [1994](https://dialadead.com/year/1994) 84 to play
- [1995](https://dialadead.com/year/1995) 49 to play

“More” means nights we know of but have no recording for.

## A FEW TO START WITH

- [May 8, 1977](https://dialadead.com/show/1977-05-08) — Barton Hall, Cornell
- [August 27, 1972](https://dialadead.com/show/1972-08-27) — Veneta, Oregon
- [February 13, 1970](https://dialadead.com/show/1970-02-13) — Fillmore East
- [September 16, 1978](https://dialadead.com/show/1978-09-16) — Giza, Egypt
- [July 9, 1995](https://dialadead.com/show/1995-07-09) — Soldier Field, the last one

## FOR YOUR AI AGENT

Connect this MCP server and your agent can find a show, read its setlist and play it. It works with Claude, ChatGPT, Gemini, Cursor and other AI apps. [How to connect](https://dialadead.com/agents)

`https://dialadead.com/mcp`

In Claude Code:

```
claude mcp add --transport http dial-a-dead https://dialadead.com/mcp
```

## GRATEFUL DEAD API

Free JSON over plain web requests. No key, no sign-up.

One night, with its setlist and a stream link for each track:

```
curl "https://dialadead.com/api/setlist?date=1977-05-08"
```

A year of setlists in one file:

```
curl https://dialadead.com/setlists/1977.json
```

Shows by place, tour or era:

```
curl "https://dialadead.com/api/shows?q=Europe%2072"
```

Every night of a song:

```
curl "https://dialadead.com/api/song?name=Dark%20Star"
```

All of it is described in [OpenAPI](https://dialadead.com/openapi.json), and there are [CSV files](https://dialadead.com/data) too.

## WHERE IT COMES FROM

The music streams from [Archive.org](https://archive.org/details/GratefulDead). Setlists are from [gdshowsdb](https://github.com/jefmsmit/gdshowsdb) by Jeff Smith and contributors ([MIT license](https://dialadead.com/setlists/LICENSE.txt)). Early nights may be missing or partial, and some dates are rehearsals or studio sessions. Where a setlist and our tape plainly disagree, we show what’s on the tape. Fan-made, not affiliated with the band.

---
Source: https://dialadead.com/shows · Dial-A-Dead, a free fan-made Grateful Dead player. More for agents: https://dialadead.com/llms.txt
