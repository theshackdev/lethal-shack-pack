using System;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using UnityEngine;

namespace TheShackDev.ShackSmoke;

/// <summary>
/// Test-only plugin: plays a scripted smoke test (host, land, look around, take off, quit) and
/// writes a report. It does nothing unless its config says Enabled = true, which only
/// `tools/shackpack.py smoke-test` sets, in its own throw-away profile.
/// </summary>
[BepInPlugin(Guid, Name, Version)]
public sealed class Plugin : BaseUnityPlugin
{
    public const string Guid = "TheShackDev.ShackSmoke";
    public const string Name = "ShackSmoke";
    public const string Version = "0.2.0";

    private void Awake()
    {
        var settings = new SmokeSettings(Config);
        if (!settings.Enabled.Value)
        {
            Logger.LogInfo("Disabled in config; doing nothing.");
            return;
        }

        // The BepInEx manager object does not get Unity callbacks in this game, so the runner
        // lives on its own object.
        var host = new GameObject("ShackSmoke") { hideFlags = HideFlags.HideAndDontSave };
        DontDestroyOnLoad(host);
        host.AddComponent<SmokeRunner>().Init(settings, Logger);
        Logger.LogMessage($"Smoke test armed: moons=[{settings.Moons.Value}] online={settings.Online.Value}");
    }
}

internal sealed class SmokeSettings
{
    public readonly ConfigEntry<bool> Enabled;
    public readonly ConfigEntry<bool> Online;
    public readonly ConfigEntry<string> Moons;
    public readonly ConfigEntry<string> SkipMoons;
    public readonly ConfigEntry<string> SaveFile;
    public readonly ConfigEntry<bool> EnterFacility;
    public readonly ConfigEntry<bool> AllEntrances;
    public readonly ConfigEntry<string> SpawnEnemies;
    public readonly ConfigEntry<bool> EnemiesTogether;
    public readonly ConfigEntry<string> SkipEnemies;
    public readonly ConfigEntry<bool> Photos;
    public readonly ConfigEntry<bool> Furnish;
    public readonly ConfigEntry<float> MenuSettleSeconds;
    public readonly ConfigEntry<float> OrbitSettleSeconds;
    public readonly ConfigEntry<float> SurfaceSeconds;
    public readonly ConfigEntry<float> FacilitySeconds;
    public readonly ConfigEntry<float> EnemySeconds;
    public readonly ConfigEntry<float> StepTimeout;
    public readonly ConfigEntry<float> LandTimeout;
    public readonly ConfigEntry<bool> QuitWhenDone;
    public readonly ConfigEntry<bool> MemoryReport;

    public SmokeSettings(ConfigFile config)
    {
        Enabled = config.Bind("Run", "Enabled", false,
            "Run the smoke test on launch. Leave false anywhere but a test profile: the test hosts a lobby by itself and quits the game when done.");
        Online = config.Bind("Run", "Online", false,
            "false = LAN mode, listening on this machine only (no Steam lobby is created). true = a private Steam lobby.");
        Moons = config.Bind("Run", "Moons", "Experimentation",
            "Moons to land on, in order: comma-separated parts of their names, 'all', or 'none'.");
        SkipMoons = config.Bind("Run", "SkipMoons", "Liquidation",
            "Moons left out of 'all'. Liquidation is an unfinished moon in the base game with no scene to load.");
        SaveFile = config.Bind("Run", "SaveFile", "ShackSmokeSave",
            "Save file the test plays on. It is deleted at the start of every run. The player's own files are refused.");
        EnterFacility = config.Bind("Run", "EnterFacility", true,
            "Walk the player through the main entrance and back out on every moon that has an interior.");
        AllEntrances = config.Bind("Run", "AllEntrances", false,
            "Also go in and back out through every other entrance: fire exits, and doors that mods add.");
        SpawnEnemies = config.Bind("Run", "SpawnEnemies", "none",
            "'all' spawns every registered enemy type once, on the first moon with an interior, then kills or removes it, and records errors per enemy. 'none' skips this. Enemy names, comma-separated, try only those, in that order.");
        EnemiesTogether = config.Bind("Run", "EnemiesTogether", false,
            "Keep every spawned enemy alive until the last one has had its turn, so the ones named in SpawnEnemies meet. For a question about two or three enemies, not for 'all'.");
        SkipEnemies = config.Bind("Run", "SkipEnemies", "",
            "Enemy names, comma-separated, that the sweep of 'all' leaves out. For an enemy that is known to be broken and that nothing in the pack spawns. Names given in SpawnEnemies are tried all the same.");
        Photos = config.Bind("Run", "Photos", false,
            "After every landing, save pictures of the ship (outside, inside, and the view around it) to BepInEx/ShackSmoke.photos.");
        Furnish = config.Bind("Run", "Furnish", false,
            "Before the first landing, buy every ship unlockable (furniture, upgrades, suits) the way the terminal does, without spending credits, and record errors per item.");
        MenuSettleSeconds = config.Bind("Timing", "MenuSettleSeconds", 8f, "Wait at the main menu before hosting.");
        OrbitSettleSeconds = config.Bind("Timing", "OrbitSettleSeconds", 10f, "Wait in orbit after the lobby has loaded.");
        SurfaceSeconds = config.Bind("Timing", "SurfaceSeconds", 20f, "Stay landed this long before going inside or leaving.");
        FacilitySeconds = config.Bind("Timing", "FacilitySeconds", 10f, "Stay inside the facility this long.");
        EnemySeconds = config.Bind("Timing", "EnemySeconds", 4f, "Keep each spawned enemy alive this long before it is killed or removed.");
        StepTimeout = config.Bind("Timing", "StepTimeout", 240f, "Give up on a menu, hosting or routing step after this many seconds.");
        LandTimeout = config.Bind("Timing", "LandTimeout", 420f, "Give up on a landing or a take-off after this many seconds.");
        QuitWhenDone = config.Bind("Run", "QuitWhenDone", true, "Close the game when the run ends, whether it passed or failed.");
        MemoryReport = config.Bind("Run", "MemoryReport", false,
            "Log what Unity holds, by kind of object, and the biggest objects and asset bundles: at the main menu, in orbit, and after the last landing. Takes a few seconds each time.");
    }

    public static bool IsPlayerSave(string name)
    {
        var n = (name ?? "").Trim();
        return n.Length == 0 || n.StartsWith("LC", StringComparison.OrdinalIgnoreCase);
    }
}
