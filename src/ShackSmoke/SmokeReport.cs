using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using BepInEx;
using BepInEx.Logging;
using UnityEngine;

namespace TheShackDev.ShackSmoke;

// Plain serialisable records: the report is written with Unity's JsonUtility after every step,
// so a crash or a hang still leaves everything up to that point on disk.

[Serializable]
internal sealed class StepRecord
{
    public string name;
    public string status = "running";      // running | ok | failed
    public float seconds;
    public string detail = "";
    public int errors;                     // Error/Fatal log lines while this step ran
    public List<string> firstErrors = new List<string>();
    [NonSerialized] public float startedAt;
}

[Serializable]
internal sealed class LevelRecord
{
    public int id;
    public string name;
    public string scene;
    public string risk;
    public bool hasInterior;
    public int interiors;
    public int insideEnemies;
    public int outsideEnemies;
    public int daytimeEnemies;
    public int scrapTypes;
}

[Serializable]
internal sealed class CensusRecord
{
    public int levels;
    public int moonsInCatalogue;
    public int items;
    public int scrapItems;
    public int buyableItems;
    public int buyableVehicles;
    public int unlockables;
    public int enemyTypes;
    public int bestiaryEntries;
    public int vanillaInteriors;
    public int inventorySlots;         // the player's item slots (4 in the unmodded game)
    public int hudSlotFrames;
    public int terminalKeywords;       // words the terminal understands; mods that add commands raise this
    public int shipObjects;            // furniture and fixtures that can be placed in the ship
    public int networkPrefabs;
    public List<string> pluginsWithoutInstance = new List<string>();   // listed by BepInEx, but nothing was started for them
    public List<string> prefabsWithoutNetworkId = new List<string>();  // network prefabs whose id is 0: they all share one slot
    public List<string> prefabsWithNestedNetworkObjects = new List<string>();  // a networked object inside another: only the outer one reaches the other players
    public List<string> enemyNames = new List<string>();
    public List<LevelRecord> levelList = new List<LevelRecord>();
}

[Serializable]
internal sealed class LandingRecord
{
    public string moon;
    public int levelId;
    public string scene;
    public bool landed;
    public float secondsToLand;
    public string weather = "";
    public string interior = "";
    public int entrances;
    public int insideAiNodes;
    public int outsideAiNodes;
    public int vents;
    public int scrapOnMap;
    public int enemiesAlive;
    public List<string> enemies = new List<string>();            // their names at the end of the stay, as "Name x3"
    public bool enteredFacility;
    public bool playerDied;
    public bool backInOrbit;
    public int objectsBefore;                                    // networked objects alive in orbit before the lever was pulled
    public int objectsAfter;                                     // and back in orbit afterwards; a number that keeps growing is a leak
    public int arrivedObjects;                                   // networked objects the landing added, scrap and enemies included
    public List<string> arrived = new List<string>();            // those that code spawned and are neither items nor enemies, as "Name x3"
    public List<string> itemsArrivedInShip = new List<string>(); // items the landing put inside the ship
    public List<string> reachIntoShip = new List<string>();      // of those, the ones with a solid part inside the ship's bounds
    public string nearestToShip = "";                            // and the nearest of the rest, with its distance
    public List<string> leftBehind = new List<string>();         // anything added since the lever was pulled that outlived take-off
    // Unity's own counters, in MB, read in orbit before the lever was pulled and again after take-off. "Used" is what
    // its objects occupy; "reserved" is what it has taken from the system for them, of which it hands little back.
    // Seen from outside the game the two cannot be told apart, and only "used" that keeps growing is a leak.
    // The facility's powered lights, five seconds or so after landing: how many the game listed, how many of
    // those no longer exist, and how many exist but were never switched on although the power is on. The game
    // switches them on by walking its list, and stops for good at an entry that has been destroyed.
    public int poweredLights;
    public int poweredLightsGone;
    public int poweredLightsOff;
    public bool powerOn = true;
    public float usedBeforeMb;
    public float usedAfterMb;
    public float reservedAfterMb;
    public float scriptsAfterMb;                                 // the scripts' heap in use after take-off
}

[Serializable]
internal sealed class EnemyRecord
{
    public string name;
    public bool outside;
    public bool canDie;
    public bool canBeDestroyed;
    public bool spawned;
    public string removal = "";            // killed | destroyed | despawned (see SmokeRunner.Remove)
    public string failure = "";            // the spawn or the removal itself threw, or nothing could be spawned
    public int errors;                     // Error/Fatal log lines while this enemy was the one being tried
    public List<string> newErrors = new List<string>();     // kinds of error first seen with this enemy
    public List<string> alsoAppeared = new List<string>();  // other enemies that turned up meanwhile (spawned by it, or by the round)
    public List<string> threatFaults = new List<string>();  // what it fails to hand to a creature that looks at it (see SmokeRunner.ThreatFaults)
    public List<string> eyelessInReach = new List<string>(); // Giant Sapsucker only: threats in its reach that have no look transform
}

[Serializable]
internal sealed class UnlockableRecord
{
    public int id;
    public string name;
    public string kind;                    // suit | object
    public bool bought;
    public string failure = "";
    public int errors;
    public List<string> newErrors = new List<string>();     // kinds of error first seen while this one was bought
}

/// <summary>One kind of logged error: the same source, message and top of the stack, however often it repeats.</summary>
internal sealed class ErrorKind
{
    public string key;
    public string text;
    public int count;
}

[Serializable]
internal sealed class SmokeReport
{
    public string plugin = Plugin.Name + " " + Plugin.Version;
    public string status = "running";      // running | passed | failed
    public string failure = "";
    public bool aborted;                   // the run was stopped early; the steps after that point were never tried
    public string gameVersion = "";
    public string saveFile = "";
    public bool online;
    public float totalSeconds;
    public int totalErrors;
    public List<StepRecord> steps = new List<StepRecord>();
    public CensusRecord census;
    public List<LandingRecord> landings = new List<LandingRecord>();
    public List<EnemyRecord> enemies = new List<EnemyRecord>();
    public List<string> enemiesLeftOut = new List<string>();    // types the sweep was told not to spawn (SkipEnemies)
    public List<UnlockableRecord> unlockables = new List<UnlockableRecord>();

    [NonSerialized] public string path = Path.Combine(Paths.BepInExRootPath, "ShackSmoke.report.json");

    public void Save()
    {
        totalSeconds = Time.realtimeSinceStartup;
        try
        {
            File.WriteAllText(path, JsonUtility.ToJson(this, true));
        }
        catch (Exception e)
        {
            Debug.LogWarning("[ShackSmoke] could not write the report: " + e.Message);
        }
    }
}

/// <summary>
/// Counts Error and Fatal lines from every log source (plugins and the game itself) and files
/// them under whatever step is running. Log events can arrive on another thread.
/// </summary>
internal sealed class ErrorTap : ILogListener
{
    private static readonly Regex Digits = new Regex("[0-9]+", RegexOptions.Compiled);
    private static readonly Regex BuildAddress = new Regex(@" \(at <[0-9a-f]+>:IL_[0-9A-Fa-f]+\)", RegexOptions.Compiled);

    private readonly object gate = new object();
    private int total;
    private int windowCount;
    private Dictionary<string, ErrorKind> window;      // null unless a window is open
    private StepRecord step;

    public int Total { get { lock (gate) return total; } }

    public void Watch(StepRecord record)
    {
        lock (gate) step = record;
    }

    /// <summary>Start collecting the kinds of error logged from now on (used per spawned enemy).</summary>
    public void OpenWindow()
    {
        lock (gate)
        {
            window = new Dictionary<string, ErrorKind>();
            windowCount = 0;
        }
    }

    /// <summary>Close the window: every kind of error logged while it was open, in order of first appearance.</summary>
    public List<ErrorKind> CloseWindow(out int count)
    {
        lock (gate)
        {
            var kinds = window != null ? new List<ErrorKind>(window.Values) : new List<ErrorKind>();
            count = windowCount;
            window = null;
            return kinds;
        }
    }

    /// <summary>
    /// "[source] message | top stack frames", without the per-build addresses. An exception that
    /// repeats every frame gives the same text every time, so it can be recognised as one problem.
    /// </summary>
    private static string Describe(string source, string data)
    {
        var lines = data.Split('\n');
        var text = "[" + source + "] " + lines[0].Trim();
        var frames = 0;
        for (var i = 1; i < lines.Length && frames < 3; i++)
        {
            var line = BuildAddress.Replace(lines[i], "").Trim();
            if (line.Length == 0 || line == "Stack trace:")
            {
                continue;
            }
            text += (frames == 0 ? " | " : " < ") + line;
            frames++;
        }
        return text.Length > 500 ? text.Substring(0, 500) : text;
    }

    public void LogEvent(object sender, LogEventArgs e)
    {
        if ((e.Level & (LogLevel.Error | LogLevel.Fatal)) == 0 || e.Source.SourceName == Plugin.Name)
        {
            return;
        }
        var data = e.Data?.ToString() ?? "";
        var text = "[" + e.Source.SourceName + "] " + data;
        var newline = text.IndexOf('\n');
        if (newline > 0)
        {
            text = text.Substring(0, newline);
        }
        if (text.Length > 300)
        {
            text = text.Substring(0, 300);
        }
        lock (gate)
        {
            total++;
            if (window != null)
            {
                windowCount++;
                var described = Describe(e.Source.SourceName, data);
                var key = Digits.Replace(described, "#");
                if (!window.TryGetValue(key, out var kind))
                {
                    kind = new ErrorKind { key = key, text = described };
                    window[key] = kind;
                }
                kind.count++;
            }
            if (step != null)
            {
                step.errors++;
                if (step.firstErrors.Count < 5)
                {
                    step.firstErrors.Add(text);
                }
            }
        }
    }

    public void Dispose()
    {
    }
}
