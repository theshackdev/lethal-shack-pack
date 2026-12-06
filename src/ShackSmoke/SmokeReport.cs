using System;
using System.Collections.Generic;
using System.IO;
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
    public bool enteredFacility;
    public bool playerDied;
    public bool backInOrbit;
}

[Serializable]
internal sealed class EnemyRecord
{
    public string name;
    public bool outside;
    public bool spawned;
    public int errors;
    public string firstError = "";
}

[Serializable]
internal sealed class SmokeReport
{
    public string plugin = Plugin.Name + " " + Plugin.Version;
    public string status = "running";      // running | passed | failed
    public string failure = "";
    public string gameVersion = "";
    public string saveFile = "";
    public bool online;
    public float totalSeconds;
    public int totalErrors;
    public List<StepRecord> steps = new List<StepRecord>();
    public CensusRecord census;
    public List<LandingRecord> landings = new List<LandingRecord>();
    public List<EnemyRecord> enemies = new List<EnemyRecord>();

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
    private readonly object gate = new object();
    private int total;
    private int sinceMark;
    private string firstSinceMark = "";
    private StepRecord step;

    public int Total { get { lock (gate) return total; } }

    public void Watch(StepRecord record)
    {
        lock (gate) step = record;
    }

    /// <summary>Start a small counting window inside a step (used per spawned enemy).</summary>
    public void Mark()
    {
        lock (gate)
        {
            sinceMark = 0;
            firstSinceMark = "";
        }
    }

    public int SinceMark(out string first)
    {
        lock (gate)
        {
            first = firstSinceMark;
            return sinceMark;
        }
    }

    public void LogEvent(object sender, LogEventArgs e)
    {
        if ((e.Level & (LogLevel.Error | LogLevel.Fatal)) == 0 || e.Source.SourceName == Plugin.Name)
        {
            return;
        }
        var text = "[" + e.Source.SourceName + "] " + (e.Data?.ToString() ?? "");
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
            sinceMark++;
            if (firstSinceMark.Length == 0)
            {
                firstSinceMark = text;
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
