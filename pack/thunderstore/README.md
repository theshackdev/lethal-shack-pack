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
- **It needs a PC with 16 GB of memory and about 17 GB of free disk.** On the test PC (Linux, Proton) the game
  holds at most 10.5 GB on its first start, 8.6 GB at the main menu on later starts and 9.8 GB after the first
  landing, with about 4 GB of video memory. Windows has not been tried.
- **The first start after installing or updating takes a few minutes.** A console window lists the mods' files
  while they are converted (about 3 minutes on the test PC). Do not close it: the game opens when it is done.
  At the main menu the pack then prepares lighter copies of the mods' sounds in the background, which the game
  uses from the next start. The download is 6.3 GB.
- Restart the game between long sittings: memory still grows a little with every landing.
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
