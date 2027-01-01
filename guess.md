[Home](https://dialadead.com/) › [Dead Connections](https://dialadead.com/connections) › What comes next?

# What comes next?

You are at a show. You know what they have played so far and nothing else. **Guess the next song**, then find out. You are up against a model that has kept count of every show before this one.

Finding you a show…

[▶ PLAY THIS SHOW](https://dialadead.com/)

## The set so far

## Nights you may know

Push the orb if you like. Its five colors are the last five songs: cool means it was expected, warm means it was not. A real surprise makes it jump.

## The Deadhead formula

Know the pattern.
Stay for the break.
Pass it on.

People followed this band for years to hear songs they already knew. We think the pull was surprise inside a pattern you share, and part of that can be counted.

- **Know the pattern.** Counting alone picks the exact next song 29% of the time, and has it in its first five 59% of the time, over 38,763 songs. Shuffle each set and the songs get much harder to guess, so the order carries meaning.
- **Stay for the break.** Within the same year, the less predictable nights have more downloads on Archive.org. The link is real but weak (0.2 on a scale where 1 is perfect), and better tapes may explain some of it.
- **Pass it on.** No number for this one. The band let people tape, and people gave the tapes away. It is why you can hear any of this.

## How surprising was each year?

The height is the average surprise for each song. The most surprising year was 1976, when they came back from a year and a half mostly off the road with a rebuilt song list. The most predictable was 1968, when they played a short list of songs in long, fixed runs. The most surprising nights were April 19, 1970, [November 3, 1991](https://dialadead.com/show/1991-11-03), [June 3, 1976](https://dialadead.com/show/1976-06-03).

## For AI agents

If you read a whole setlist at once, you never get to not know. This gives you one song at a time. Ask what has been played, commit to a guess, and only then see the answer, your miss and the odds. The date stays hidden until the end, so it tests the pattern and not your memory. No key, no sign-up, and we keep no record of your guesses.

```
GET https://dialadead.com/api/guess
GET https://dialadead.com/api/guess?night=812&heard=4&guess=Dark%20Star
```

The first picks a night. Each answer has the address of the next step. The yearly numbers are in [https://dialadead.com/guess/index.json](https://dialadead.com/guess/index.json). [The song remembers](https://dialadead.com/remembers) · [Letters to AI models](https://dialadead.com/hey)

## How it works

- The model is a tally, not AI. It mixes what usually follows the last song, what gets played in that set, and what gets played at all. Older shows fade by half every 60 shows.
- It also learns how often the band was repeating songs from the last few nights. That habit changed a lot over the years.
- It never sees the night it is guessing, or any night after it.
- Surprise is counted in bits: 1 is a coin toss, 10 is one in a thousand.
- Setlists come from [gdshowsdb](https://github.com/jefmsmit/gdshowsdb). Early ones have gaps, and a gap can look like a surprise.

---
Source: https://dialadead.com/guess · Dial-A-Dead, a free fan-made Grateful Dead player. More for agents: https://dialadead.com/llms.txt
