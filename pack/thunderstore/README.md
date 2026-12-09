# Lethal Shack Pack

A chaotic, kitchen-sink Lethal Company modpack for big lobbies (9+ players), by The Shack Dev.
Chaotic, but tuned so a decent crew can still make quota.

> Every layer listed below is in. Versions stay below 1.0 while players report what is wrong and it gets fixed.
> What each release was tested with, and what was not, is in the changelog. Every mod in it:
> {{REPO_URL}}/blob/main/docs/MODLIST.md

## What it adds

- **Casino and gambling** at the Company: slots, roulette, blackjack, extra tables, a gambling machine, dice with
  random effects, lottery tickets.
- **Dozens of new enemies**, and hoarding bugs that say *yippee*.
- **A much larger ship** with a second floor.
- **104 moons** and many new interiors and weather types.
- **Vehicles** beyond the Cruiser.
- **Expanded inventory**: reserved item slots and ship storage.
- **Chaos systems**: random daily events, malfunctions, outdoor hazards.

## Before you play

- Everyone in the lobby needs the **same version** of this pack. Do not update mods individually.
- **It is a heavy pack.** On the test PC (Linux, Proton) the game held about 12 GB of memory and 8 GB of video
  memory before the first take-off, and more with every landing. That PC has 62 GB and a 12 GB card; how the
  pack behaves with less has not been tried.
- Restart the game between long sittings. In testing it ran out of memory after 71 landings without a restart.
- The first start takes several minutes at the main menu while the moons are unpacked. The download is 6.3 GB.
- Linux: if the game starts without mods, set the Steam launch options to
  `WINEDLLOVERRIDES="winhttp=n,b" %command%`.

## What goes beyond the game

Every mod in the pack was checked for what it does outside the game. Nothing in it steals data or hides what it
does. What players should know:

- **Voices.** Mirage records your microphone during a round, and its enemies play clips of your voice to the
  other players. The clips are kept on your PC and deleted by default.
- **YouTube in the casino.** When a player pastes a YouTube link into the jukebox, the TV or the arcade, every
  player's game downloads that video from YouTube, using copies of yt-dlp, ffmpeg and Node.js that come with
  LethalCasinoPlus (the official builds).
- **Herobrine** looks your Steam name up on Mojang's servers to wear your Minecraft skin, and reads the Minecraft
  launcher's skin file if you have one.
- **Emergency Dice** fetches two text files from its author's website.

The full audit: {{REPO_URL}}/blob/main/docs/COMPAT.md#security-audit-of-the-mods-2026-12-08

## AI disclosure

This pack's configuration and build tooling are produced with AI assistance and tested by The Shack Dev, which is
why it carries the `AI Generated` tag. The mods themselves belong to their authors.

## Problems?

Report them at {{REPO_URL}}/issues with your `BepInEx/LogOutput.log`.
Please do not report pack problems to the individual mod authors unless you can reproduce them without the pack.
