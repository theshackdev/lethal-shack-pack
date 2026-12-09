using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using BepInEx.Logging;
using GameNetcodeStuff;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace TheShackDev.ShackSmoke;

/// <summary>
/// The scripted run. Each stage uses the same entry points a player's clicks reach (the launch
/// screen's choice, the Host button, the ship lever, the entrance door), then waits on the
/// game's own state flags with a timeout, so a stuck load ends as a failed step with a report.
/// </summary>
internal sealed class SmokeRunner : MonoBehaviour
{
    private SmokeSettings cfg;
    private ManualLogSource log;
    private readonly SmokeReport report = new SmokeReport();
    private readonly ErrorTap tap = new ErrorTap();
    private bool waitOk;
    private bool aborted;
    private Queue<EnemyType> enemyQueue;                 // enemy types still to try; null until the first sweep
    private int enemyTypesTotal;
    private readonly HashSet<string> knownErrorKinds = new HashSet<string>();

    /// <summary>The sweep stops for the day at this point (1 = midnight, when the ship leaves by itself).</summary>
    private const float SweepUntilTimeOfDay = 0.7f;

    public void Init(SmokeSettings settings, ManualLogSource logger)
    {
        cfg = settings;
        log = logger;
        report.online = cfg.Online.Value;
        report.saveFile = cfg.SaveFile.Value;
        BepInEx.Logging.Logger.Listeners.Add(tap);
        report.Save();
    }

    private void Start()
    {
        StartCoroutine(Guard(Run()));
    }

    // ------------------------------------------------------------------ plumbing

    /// <summary>
    /// Runs nested enumerators itself instead of handing them to Unity, so an exception anywhere
    /// in the script ends the run with a report rather than silently killing the coroutine.
    /// </summary>
    private IEnumerator Guard(IEnumerator root)
    {
        var stack = new Stack<IEnumerator>();
        stack.Push(root);
        while (stack.Count > 0 && !aborted)
        {
            object current = null;
            bool moved;
            try
            {
                moved = stack.Peek().MoveNext();
                if (moved)
                {
                    current = stack.Peek().Current;
                }
            }
            catch (Exception e)
            {
                Abort("the test script threw: " + e);
                break;
            }
            if (!moved)
            {
                stack.Pop();
            }
            else if (current is IEnumerator nested)
            {
                stack.Push(nested);
            }
            else
            {
                yield return current;
            }
        }
        yield return Finish();
    }

    private IEnumerator Until(Func<bool> condition, float timeout)
    {
        waitOk = false;
        var deadline = Time.realtimeSinceStartup + timeout;
        while (Time.realtimeSinceStartup < deadline)
        {
            if (condition())
            {
                waitOk = true;
                yield break;
            }
            yield return null;
        }
    }

    private static IEnumerator Pause(float seconds)
    {
        yield return new WaitForSecondsRealtime(seconds);
    }

    private StepRecord Begin(string name)
    {
        var step = new StepRecord { name = name, startedAt = Time.realtimeSinceStartup };
        report.steps.Add(step);
        tap.Watch(step);
        log.LogMessage("STEP " + name + " BEGIN");
        report.Save();
        return step;
    }

    private void End(StepRecord step, bool ok, string detail = "")
    {
        step.seconds = Mathf.Round((Time.realtimeSinceStartup - step.startedAt) * 10f) / 10f;
        step.status = ok ? "ok" : "failed";
        step.detail = detail;
        log.LogMessage($"STEP {step.name} {(ok ? "OK" : "FAILED")} {step.seconds}s {detail}");
        if (!ok && report.failure.Length == 0)
        {
            report.failure = step.name + ": " + detail;
        }
        report.Save();
    }

    /// <summary>Stop the run: the game is in a state the script cannot continue from.</summary>
    private void Abort(string why)
    {
        aborted = true;
        report.aborted = true;
        if (report.failure.Length == 0)
        {
            report.failure = why;
        }
        log.LogError("ABORT " + why);
    }

    private IEnumerator Finish()
    {
        tap.Watch(null);
        report.totalErrors = tap.Total;
        var failed = report.failure.Length > 0 || report.steps.Any(s => s.status != "ok");
        report.status = failed ? "failed" : "passed";
        report.Save();
        log.LogMessage($"RESULT {report.status} errors={report.totalErrors} {report.failure}");
        if (cfg.QuitWhenDone.Value)
        {
            yield return Pause(2f);
            Application.Quit();
        }
    }

    // ------------------------------------------------------------------ the run

    private IEnumerator Run()
    {
        yield return ChooseLaunchMode();
        if (aborted) yield break;
        yield return WaitForMainMenu();
        if (aborted) yield break;
        ReportMemory("main-menu");
        yield return HostLobby();
        if (aborted) yield break;

        var step = Begin("census");
        report.census = TakeCensus();
        End(step, true, $"{report.census.levels} levels, {report.census.enemyTypes} enemy types, {report.census.items} items, " +
                        $"{report.census.unlockables} unlockables, {report.census.buyableVehicles} vehicles, " +
                        $"{report.census.inventorySlots} inventory slots");
        ReportMemory("orbit");

        yield return DestroyPocketedItems();
        if (cfg.Furnish.Value)
        {
            yield return Furnish();
        }
        foreach (var level in PickLevels())
        {
            yield return Visit(level);
            if (aborted) yield break;
        }
        if (WantsEnemySweep && enemyQueue == null)
        {
            End(Begin("enemies"), false, "no moon with an interior was visited, so no enemy was tried");
        }
        else if (WantsEnemySweep && enemyQueue.Count > 0)
        {
            End(Begin("enemies-left"), false, $"{enemyQueue.Count} of {enemyTypesTotal} enemy types were never tried: the days ran out. " +
                                              "Land on more moons. Not tried: " + string.Join(", ", enemyQueue.Take(12).Select(t => t.enemyName)));
        }
        ReportMemory("after-landings");
        yield return LeaveLobby();
    }

    /// <summary>
    /// What Unity holds, read from inside the game: every object it knows of, summed by kind, then the biggest
    /// single objects and the biggest loaded asset bundles (a bundle loaded from an LZMA file holds the whole
    /// file unpacked). Unity's figure for each object, so it is a guide to where memory goes, not an exact total.
    /// </summary>
    private void ReportMemory(string where)
    {
        if (!cfg.MemoryReport.Value) return;
        var started = Time.realtimeSinceStartup;
        var byType = new Dictionary<string, (int count, long bytes)>();
        var biggest = new List<(long bytes, string type, string name)>();
        var all = Resources.FindObjectsOfTypeAll<Object>();
        foreach (var o in all)
        {
            if (o == null) continue;
            var size = UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(o);
            var type = o.GetType().Name;
            byType.TryGetValue(type, out var sum);
            byType[type] = (sum.count + 1, sum.bytes + size);
            if (size >= 2L << 20 && !(o is AssetBundle)) biggest.Add((size, type, o.name));
        }
        float Mb(long b) => b / 1048576f;
        log.LogInfo($"MEMORY {where}: {all.Length} objects, {Mb(byType.Values.Sum(v => v.bytes)):F0} MB summed; " +
                    $"allocated {Mb(UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong()):F0} MB, " +
                    $"reserved {Mb(UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong()):F0} MB, " +
                    $"scripts {Mb(UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong()):F0} MB, " +
                    $"graphics driver {Mb(UnityEngine.Profiling.Profiler.GetAllocatedMemoryForGraphicsDriver()):F0} MB");
        foreach (var kv in byType.OrderByDescending(kv => kv.Value.bytes).Take(12))
            log.LogInfo($"MEMORY {where} kind {kv.Key}: {kv.Value.count} objects, {Mb(kv.Value.bytes):F0} MB");
        // A release build reports little or nothing for some kinds (sounds, shaders, bundles), so the counts matter too.
        foreach (var kv in byType.OrderByDescending(kv => kv.Value.count).Take(30))
            log.LogInfo($"MEMORY {where} count {kv.Key}: {kv.Value.count} objects, {Mb(kv.Value.bytes):F0} MB");

        // Sounds: one set to Decompress On Load holds its whole length as 16-bit samples once loaded.
        var clips = all.OfType<AudioClip>().Where(c => c != null).ToList();
        long Pcm(AudioClip c) => (long)c.samples * c.channels * 2;
        foreach (var g in clips.GroupBy(c => (c.loadType, c.loadState)).OrderByDescending(g => g.Sum(Pcm)))
            log.LogInfo($"MEMORY {where} sounds {g.Key.loadType} {g.Key.loadState}: {g.Count()} clips, " +
                        $"{Mb(g.Sum(Pcm)):F0} MB as 16-bit samples, {Mb(g.Sum(c => UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(c))):F0} MB by Unity's count");
        foreach (var c in clips.Where(c => c.loadType == AudioClipLoadType.DecompressOnLoad && c.loadState == AudioDataLoadState.Loaded)
                     .OrderByDescending(Pcm).Take(30))
            log.LogInfo($"MEMORY {where} sound {Mb(Pcm(c)):F1} MB '{c.name}' {c.length:F0}s {c.channels}ch {c.frequency}Hz");

        // Prefabs: objects loaded from bundles but not placed in any scene (interior tiles, items, enemies). The
        // biggest hierarchies say which content holds the most objects.
        var roots = all.OfType<GameObject>().Where(g => g != null && g.transform.parent == null && !g.scene.IsValid()).ToList();
        var sizes = roots.Select(g => (count: g.GetComponentsInChildren<Transform>(true).Length, name: g.name)).ToList();
        log.LogInfo($"MEMORY {where} prefabs: {roots.Count} prefab roots holding {sizes.Sum(r => r.count)} objects");
        foreach (var r in sizes.OrderByDescending(r => r.count).Take(40))
            log.LogInfo($"MEMORY {where} prefab {r.count} objects '{r.name}'");

        // Shaders: every mod bundle brings its own copy of the shaders it uses.
        var shaders = all.OfType<Shader>().Where(sh => sh != null).ToList();
        log.LogInfo($"MEMORY {where} shaders: {shaders.Count} objects, {shaders.Select(sh => sh.name).Distinct().Count()} distinct names, " +
                    $"maximumChunksOverride {Shader.maximumChunksOverride}");
        foreach (var g in shaders.GroupBy(sh => sh.name).OrderByDescending(g => g.Count()).Take(15))
            log.LogInfo($"MEMORY {where} shader x{g.Count()} '{g.Key}'");
        foreach (var b in biggest.OrderByDescending(b => b.bytes).Take(80))
            log.LogInfo($"MEMORY {where} object {Mb(b.bytes):F1} MB {b.type} '{b.name}'");
        var bundles = AssetBundle.GetAllLoadedAssetBundles()
            .Select(b => (bytes: UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(b), name: b.name))
            .OrderByDescending(b => b.bytes).ToList();
        log.LogInfo($"MEMORY {where} bundles: {bundles.Count} loaded, {Mb(bundles.Sum(b => b.bytes)):F0} MB held by the bundles themselves");
        foreach (var b in bundles.Take(40))
            log.LogInfo($"MEMORY {where} bundle {Mb(b.bytes):F1} MB '{b.name}'");
        log.LogInfo($"MEMORY {where} took {Time.realtimeSinceStartup - started:F1}s");
    }

    /// <summary>Back to the main menu the way the pause menu's Quit button does it, so mods get to save.</summary>
    private IEnumerator LeaveLobby()
    {
        var step = Begin("leave");
        yield return Until(() => StartOfRound.Instance.inShipPhase && !StartOfRound.Instance.shipIsLeaving, cfg.StepTimeout.Value);
        GameNetworkManager.Instance.Disconnect();
        yield return Until(() => StartOfRound.Instance == null && SceneManager.GetActiveScene().name == "MainMenu"
                                 && Object.FindObjectOfType<MenuManager>() != null, cfg.StepTimeout.Value);
        if (!waitOk)
        {
            End(step, false, "never got back to the main menu (scene: " + SceneManager.GetActiveScene().name + ")");
            yield break;
        }
        yield return Pause(3f);
        // Ship furniture belongs to the lobby. A piece still alive here was not cleaned up by its mod:
        // it throws on every frame at the menu and turns up again in the next lobby.
        // (Searched this way because the usual search skips objects flagged "hidden, don't save", and
        // those are exactly the ones the game's own clean-up misses. Prefabs are never active, so
        // "active and enabled" leaves only live objects.)
        var leftBehind = Resources.FindObjectsOfTypeAll<AutoParentToShip>()
            .Where(o => o != null && o.isActiveAndEnabled)
            .Select(o => (o.transform.root != o.transform ? o.transform.root.name + "/" : "") + o.name
                         + (o.unlockableID >= 0 ? $" (unlockable {o.unlockableID})" : "")
                         + (o.hideFlags != HideFlags.None ? $" [{o.hideFlags}]" : ""))
            .ToList();
        End(step, leftBehind.Count == 0, leftBehind.Count == 0
            ? "back at the main menu"
            : $"back at the main menu, but {leftBehind.Count} ship object(s) outlived the lobby: " + string.Join(", ", leftBehind.Take(10)));
    }

    private IEnumerator ChooseLaunchMode()
    {
        var step = Begin("launch-mode");
        yield return Until(() => Object.FindObjectOfType<PreInitSceneScript>() != null || Object.FindObjectOfType<MenuManager>() != null,
            cfg.StepTimeout.Value);
        if (!waitOk)
        {
            End(step, false, "neither the launch screen nor the main menu appeared");
            Abort(report.failure);
            yield break;
        }
        var launch = Object.FindObjectOfType<PreInitSceneScript>();
        if (launch == null)
        {
            End(step, true, "already past the launch screen");
            yield break;
        }
        yield return Pause(1.5f);
        launch.ChooseLaunchOption(cfg.Online.Value);
        End(step, true, cfg.Online.Value ? "chose Online" : "chose LAN");
    }

    private IEnumerator WaitForMainMenu()
    {
        var step = Begin("main-menu");
        // LethalLevelLoader holds the MainMenu scene back until it has processed every content
        // bundle, so with a big pack this is the long wait.
        yield return Until(() => SceneManager.GetActiveScene().name == "MainMenu"
                                 && Object.FindObjectOfType<MenuManager>() != null
                                 && GameNetworkManager.Instance != null
                                 && NetworkManager.Singleton != null,
            cfg.StepTimeout.Value * 3f);
        if (!waitOk)
        {
            End(step, false, "the main menu never opened (scene: " + SceneManager.GetActiveScene().name + ")");
            Abort(report.failure);
            yield break;
        }
        yield return Pause(cfg.MenuSettleSeconds.Value);
        // LethalLevelLoader adds 9950 to the version number so modded lobbies only match each other.
        var version = GameNetworkManager.Instance.gameVersionNum;
        report.gameVersion = version > 9950 ? $"v{version - 9950} (modded lobby version {version})" : "v" + version;
        End(step, true, report.gameVersion + (GameNetworkManager.Instance.disableSteam ? ", LAN" : ", online"));
    }

    private IEnumerator HostLobby()
    {
        var step = Begin("host");
        var network = GameNetworkManager.Instance;
        var menu = Object.FindObjectOfType<MenuManager>();
        var save = cfg.SaveFile.Value.Trim();

        if (SmokeSettings.IsPlayerSave(save))
        {
            End(step, false, $"refusing to play on '{save}': that could be one of the player's own save files");
            Abort(report.failure);
            yield break;
        }
        if (!cfg.Online.Value && !network.disableSteam)
        {
            End(step, false, "LAN mode was asked for but the game is in online mode; not creating a Steam lobby");
            Abort(report.failure);
            yield break;
        }

        // Same route as the Host button, minus the text fields (ConfirmHostButton would also write
        // the lobby name into the player's general save).
        menu.ClickHostButton();
        network.currentSaveFileName = save;
        if (ES3.FileExists(save))
        {
            ES3.DeleteFile(save);
        }
        network.lobbyHostSettings = new HostSettings("ShackSmoke", false);
        menu.HostSettingsScreen.SetActive(false);
        network.StartHost();

        yield return Until(() => StartOfRound.Instance != null
                                 && network.localPlayerController != null
                                 && StartOfRound.Instance.localClientHasControl
                                 && Object.FindObjectOfType<StartMatchLever>() != null
                                 && Object.FindObjectOfType<Terminal>() != null,
            cfg.StepTimeout.Value);
        if (!waitOk)
        {
            End(step, false, "the lobby never finished loading (scene: " + SceneManager.GetActiveScene().name + ")");
            Abort(report.failure);
            yield break;
        }
        yield return Pause(cfg.OrbitSettleSeconds.Value);
        if (network.currentSaveFileName != save)
        {
            End(step, false, $"the save file changed to '{network.currentSaveFileName}' while hosting");
            Abort(report.failure);
            yield break;
        }
        End(step, true, $"in orbit at {StartOfRound.Instance.currentLevel.PlanetName}, save '{save}'");
    }

    // ------------------------------------------------------------------ census

    private static CensusRecord TakeCensus()
    {
        var round = StartOfRound.Instance;
        var terminal = Object.FindObjectOfType<Terminal>();
        var census = new CensusRecord();
        var enemies = new SortedSet<string>(StringComparer.OrdinalIgnoreCase);

        foreach (var level in round.levels)
        {
            if (level == null) continue;
            var record = new LevelRecord
            {
                id = level.levelID,
                name = level.PlanetName,
                scene = level.sceneName,
                risk = level.riskLevel,
                hasInterior = level.spawnEnemiesAndScrap,
                interiors = level.dungeonFlowTypes?.Length ?? 0,
                insideEnemies = level.Enemies.Count,
                outsideEnemies = level.OutsideEnemies.Count,
                daytimeEnemies = level.DaytimeEnemies.Count,
                scrapTypes = level.spawnableScrap.Count,
            };
            census.levelList.Add(record);
            foreach (var enemy in level.Enemies.Concat(level.OutsideEnemies).Concat(level.DaytimeEnemies))
            {
                if (enemy?.enemyType != null) enemies.Add(enemy.enemyType.enemyName);
            }
        }
        census.levels = census.levelList.Count;
        census.enemyNames = enemies.ToList();
        census.enemyTypes = enemies.Count;
        census.items = round.allItemsList.itemsList.Count;
        census.scrapItems = round.allItemsList.itemsList.Count(i => i != null && i.isScrap);
        census.unlockables = round.unlockablesList.unlockables.Count;
        census.vanillaInteriors = RoundManager.Instance.dungeonFlowTypes?.Length ?? 0;
        var player = GameNetworkManager.Instance.localPlayerController;
        census.inventorySlots = player != null && player.ItemSlots != null ? player.ItemSlots.Length : 0;
        census.hudSlotFrames = HUDManager.Instance != null && HUDManager.Instance.itemSlotIconFrames != null
            ? HUDManager.Instance.itemSlotIconFrames.Length : 0;
        census.shipObjects = Object.FindObjectsOfType<PlaceableShipObject>().Length;
        census.networkPrefabs = NetworkManager.Singleton.NetworkConfig.Prefabs.Prefabs.Count;
        // A plugin that BepInEx lists but never started. Mods that walk the list of plugins and expect each to
        // be running (LethalModDataLib does, for its saved values) stop at the first such entry.
        census.pluginsWithoutInstance = BepInEx.Bootstrap.Chainloader.PluginInfos
            .Where(p => p.Value == null || (object)p.Value.Instance == null)
            .Select(p => p.Value?.Metadata != null ? $"{p.Value.Metadata.Name} ({p.Key})" : p.Key).ToList();
        census.prefabsWithoutNetworkId = PrefabsWithoutNetworkId();
        census.prefabsWithNestedNetworkObjects = NetworkManager.Singleton.NetworkConfig.Prefabs.Prefabs
            .Where(p => p != null && p.Prefab != null)
            .Select(p => new { p.Prefab, inner = p.Prefab.GetComponentsInChildren<NetworkObject>(true).Where(n => n.gameObject != p.Prefab).ToList() })
            .Where(x => x.inner.Count > 0)
            .Select(x => x.Prefab.name + " (inside it: " + string.Join(", ", Tally(x.inner.Select(n => n.gameObject.name))) + ")")
            .Distinct().OrderBy(s => s, StringComparer.Ordinal).ToList();
        if (terminal != null)
        {
            census.terminalKeywords = terminal.terminalNodes?.allKeywords?.Length ?? 0;
            census.moonsInCatalogue = terminal.moonsCatalogueList?.Length ?? 0;
            census.buyableItems = terminal.buyableItemsList?.Length ?? 0;
            census.buyableVehicles = terminal.buyableVehicles?.Length ?? 0;
            census.bestiaryEntries = terminal.enemyFiles?.Count ?? 0;
        }
        return census;
    }

    /// <summary>
    /// Network prefabs whose id was never set. Unity's networking knows a prefab by that number alone, so all of
    /// them share the one slot "0": the first to be registered holds it and the others are refused, with an error
    /// in the log. When the host spawns one of the others, the other players are shown the one that holds the slot.
    /// </summary>
    private static List<string> PrefabsWithoutNetworkId()
    {
        var registered = new HashSet<GameObject>(NetworkManager.Singleton.NetworkConfig.Prefabs.Prefabs
            .Where(p => p != null && p.Prefab != null).Select(p => p.Prefab));
        var spawnedByTiles = new HashSet<GameObject>(Resources.FindObjectsOfTypeAll<SpawnSyncedObject>()
            .Where(s => s != null && s.spawnPrefab != null).Select(s => s.spawnPrefab));
        return Resources.FindObjectsOfTypeAll<NetworkObject>()
            .Where(n => n != null && n.GlobalObjectIdHash == 0 && !n.gameObject.scene.IsValid() && n.transform.parent == null)
            .Select(n => n.gameObject.name
                         + (registered.Contains(n.gameObject) ? " (holds the slot)" : "")
                         + (spawnedByTiles.Contains(n.gameObject) ? " (a dungeon tile spawns it for every player)" : "")
                         + " [" + string.Join(", ", n.GetComponents<Component>()
                             .Where(c => c != null && !(c is Transform) && !(c is NetworkObject))
                             .Select(c => c.GetType().Name).Distinct().Take(4)) + "]")
            .OrderBy(s => s, StringComparer.Ordinal).ToList();
    }

    // ------------------------------------------------------------------ items in the pockets

    /// <summary>
    /// Has the game destroy an item that sits in a pocket: once with empty hands, once while another item is
    /// held. The game does this when a shell is loaded into the shotgun, and mods do it when they take an item
    /// from a player. Several mods rewrite the routine (DawnLib, DestroyItemInSlotFix); a rewrite that is left
    /// half applied throws here, or takes the wrong item's weight off the player.
    /// </summary>
    private IEnumerator DestroyPocketedItems()
    {
        var step = Begin("pocket-item");
        var player = GameNetworkManager.Instance.localPlayerController;
        var kinds = StartOfRound.Instance.allItemsList.itemsList
            .Where(i => i != null && i.isScrap && !i.twoHanded && i.weight > 1.03f && i.spawnPrefab != null
                        && i.spawnPrefab.GetComponent<NetworkObject>() != null
                        && i.spawnPrefab.GetComponent<GrabbableObject>() != null)
            .ToList();
        var light = kinds.FirstOrDefault(i => i.itemName == "Red soda") ?? kinds.OrderBy(i => i.weight).FirstOrDefault();
        var heavy = kinds.FirstOrDefault(i => i.itemName == "Yield sign") ?? kinds.OrderByDescending(i => i.weight).FirstOrDefault();
        if (player == null || light == null || heavy == null || light == heavy || player.ItemSlots == null || player.ItemSlots.Length < 2)
        {
            End(step, false, "no player or no two one-handed scrap items to try it with");
            yield break;
        }
        if (player.ItemSlots[0] != null || player.ItemSlots[1] != null || player.currentlyHeldObjectServer != null)
        {
            End(step, false, "the player already carries something in the first two slots");
            yield break;
        }
        var weightAtStart = player.carryWeight;
        var slotAtStart = player.currentItemSlot;
        var problems = new List<string>();

        // 1. Empty hands, the item in the second slot.
        player.currentItemSlot = 0;
        var pocketed = SpawnItem(light, player.transform.position);
        yield return null;
        GiveItem(player, pocketed, 1, inHand: false);
        yield return null;
        var thrown = DestroySlot(player, 1);
        yield return Pause(0.3f);
        if (thrown != null) problems.Add($"with empty hands the routine threw {thrown}");
        if (player.ItemSlots[1] != null || pocketed != null) problems.Add("with empty hands the item was not destroyed");
        else if (Mathf.Abs(player.carryWeight - weightAtStart) > 0.001f)
        {
            problems.Add($"with empty hands the carried weight ended at {player.carryWeight:0.00}, not {weightAtStart:0.00}");
        }
        player.ItemSlots[1] = null;
        HUDManager.Instance.itemSlotIcons[1].enabled = false;
        Discard(pocketed);
        player.carryWeight = weightAtStart;
        yield return null;

        // 2. A heavier item in the hand, the lighter one in the second slot again.
        var held = SpawnItem(heavy, player.transform.position);
        pocketed = SpawnItem(light, player.transform.position);
        yield return null;
        GiveItem(player, held, 0, inHand: true);
        GiveItem(player, pocketed, 1, inHand: false);
        var expected = Mathf.Clamp(weightAtStart + Mathf.Clamp(heavy.weight - 1f, 0f, 10f), 1f, 10f);
        yield return null;
        thrown = DestroySlot(player, 1);
        yield return Pause(0.3f);
        if (thrown != null) problems.Add($"while holding {heavy.itemName} the routine threw {thrown}");
        if (player.ItemSlots[1] != null || pocketed != null) problems.Add($"while holding {heavy.itemName} the item was not destroyed");
        else if (Mathf.Abs(player.carryWeight - expected) > 0.001f)
        {
            problems.Add($"while holding {heavy.itemName} ({heavy.weight:0.00}) the carried weight ended at " +
                         $"{player.carryWeight:0.00}, not {expected:0.00}: the wrong item's weight was taken off");
        }

        // Put the player back as found; the held item is taken away without going through the routine under test.
        player.ItemSlots[0] = null;
        player.ItemSlots[1] = null;
        player.currentlyHeldObjectServer = null;
        player.isHoldingObject = false;
        player.twoHanded = false;
        player.currentItemSlot = slotAtStart;
        player.carryWeight = weightAtStart;
        HUDManager.Instance.itemSlotIcons[0].enabled = false;
        HUDManager.Instance.itemSlotIcons[1].enabled = false;
        Discard(held);
        Discard(pocketed);
        yield return null;
        End(step, problems.Count == 0, problems.Count == 0
            ? $"a pocketed {light.itemName} was destroyed with empty hands and while holding {heavy.itemName}; the weight came out right"
            : string.Join("; ", problems));
    }

    private static GrabbableObject SpawnItem(Item kind, Vector3 at)
    {
        var made = Object.Instantiate(kind.spawnPrefab, at, Quaternion.identity, StartOfRound.Instance.propsContainer);
        made.GetComponent<NetworkObject>().Spawn();
        return made.GetComponent<GrabbableObject>();
    }

    /// <summary>The state a grab leaves behind, without the animation and the wait that a real grab needs.</summary>
    private static void GiveItem(PlayerControllerB player, GrabbableObject item, int slot, bool inHand)
    {
        item.playerHeldBy = player;
        item.isHeld = true;
        item.heldByPlayerOnServer = true;
        item.isPocketed = !inHand;
        item.hasHitGround = false;
        item.parentObject = player.localItemHolder;
        item.EnablePhysics(false);
        item.EnableItemMeshes(inHand);
        player.ItemSlots[slot] = item;
        player.carryWeight = Mathf.Clamp(player.carryWeight + Mathf.Clamp(item.itemProperties.weight - 1f, 0f, 10f), 1f, 10f);
        var icon = HUDManager.Instance.itemSlotIcons[slot];
        icon.sprite = item.itemProperties.itemIcon;
        icon.enabled = true;
        if (inHand)
        {
            player.currentItemSlot = slot;
            player.currentlyHeldObjectServer = item;
            player.isHoldingObject = true;
            player.twoHanded = false;
        }
    }

    /// <summary>Null when the game's routine ran through; otherwise what it threw and where.</summary>
    private static string DestroySlot(PlayerControllerB player, int slot)
    {
        try
        {
            player.DestroyItemInSlotAndSync(slot);
            return null;
        }
        catch (Exception e)
        {
            return Describe(e);
        }
    }

    private static void Discard(GrabbableObject item)
    {
        if (item != null && item.NetworkObject != null && item.NetworkObject.IsSpawned)
        {
            item.NetworkObject.Despawn();
        }
    }

    private List<SelectableLevel> PickLevels()
    {
        var wanted = cfg.Moons.Value.Split(',').Select(s => s.Trim()).Where(s => s.Length > 0).ToList();
        var levels = StartOfRound.Instance.levels.Where(l => l != null).ToList();
        if (wanted.Count == 0 || wanted.Any(w => w.Equals("none", StringComparison.OrdinalIgnoreCase)))
        {
            return new List<SelectableLevel>();
        }
        if (wanted.Any(w => w.Equals("all", StringComparison.OrdinalIgnoreCase)))
        {
            var skip = cfg.SkipMoons.Value.Split(',').Select(s => s.Trim()).Where(s => s.Length > 0).ToList();
            return levels.Where(l => !skip.Any(s => l.PlanetName.IndexOf(s, StringComparison.OrdinalIgnoreCase) >= 0)).ToList();
        }
        var picked = new List<SelectableLevel>();
        foreach (var name in wanted)
        {
            var match = levels.FirstOrDefault(l => l.PlanetName.IndexOf(name, StringComparison.OrdinalIgnoreCase) >= 0);
            if (match == null)
            {
                End(Begin("find:" + name), false, "no moon with that name is registered");
            }
            else if (!picked.Contains(match))
            {
                picked.Add(match);
            }
        }
        return picked;
    }

    // ------------------------------------------------------------------ one moon

    private IEnumerator Visit(SelectableLevel level)
    {
        var round = StartOfRound.Instance;
        var lever = Object.FindObjectOfType<StartMatchLever>();
        var terminal = Object.FindObjectOfType<Terminal>();
        var player = GameNetworkManager.Instance.localPlayerController;
        var landing = new LandingRecord { moon = level.PlanetName, levelId = level.levelID, scene = level.sceneName };
        report.landings.Add(landing);

        // ---- route
        var step = Begin("route:" + level.PlanetName);
        yield return Until(() => round.inShipPhase && !round.travellingToNewLevel && !round.shipIsLeaving
                                 && !round.firingPlayersCutsceneRunning, cfg.StepTimeout.Value);
        if (!waitOk)
        {
            End(step, false, "the ship was not ready in orbit");
            Abort(report.failure);
            yield break;
        }
        if (round.currentLevel != level)
        {
            // What the terminal's "route" command sends, with the credits left as they are.
            round.ChangeLevelServerRpc(level.levelID, terminal.groupCredits);
            yield return Pause(1f);
            yield return Until(() => round.currentLevel == level && !round.travellingToNewLevel, cfg.StepTimeout.Value);
            if (!waitOk)
            {
                End(step, false, "the ship never arrived (still at " + round.currentLevel.PlanetName + ")");
                yield break;       // the next moon can still be tried
            }
        }
        // LethalLevelLoader keeps the lever locked until the moon's scene bundle is loaded.
        yield return Until(() => lever.triggerScript.interactable, cfg.StepTimeout.Value);
        if (!waitOk)
        {
            End(step, false, "the lever stayed locked: " + lever.triggerScript.disabledHoverTip);
            yield break;
        }
        // Pulling the lever for a moon whose scene cannot be loaded leaves the ship stuck mid-landing for good.
        if (!Application.CanStreamedLevelBeLoaded(level.sceneName))
        {
            End(step, false, $"its scene '{level.sceneName}' is not available, so the lever was not pulled");
            yield break;
        }
        End(step, true);

        // ---- land
        step = Begin("land:" + level.PlanetName);
        KeepDeadlineAway();
        var inOrbit = SpawnedIds();
        landing.objectsBefore = inOrbit.Count;
        landing.usedBeforeMb = UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576f;
        arrivals.Clear();
        var startedAt = Time.realtimeSinceStartup;
        lever.leverHasBeenPulled = true;
        lever.StartGame();
        yield return Until(() => round.beganLoadingNewLevel || !round.inShipPhase, 20f);
        if (!waitOk)
        {
            log.LogWarning("The lever did not start the landing; asking the server directly.");
            round.StartGameServerRpc();
            yield return Until(() => round.beganLoadingNewLevel || !round.inShipPhase, 20f);
            if (!waitOk)
            {
                End(step, false, "the landing never started");
                Abort(report.failure);
                yield break;
            }
        }
        yield return Until(() => round.shipHasLanded, cfg.LandTimeout.Value);
        landing.secondsToLand = Mathf.Round(Time.realtimeSinceStartup - startedAt);
        if (!waitOk)
        {
            End(step, false, $"the ship did not land within {cfg.LandTimeout.Value:0}s (stuck loading?)");
            Abort(report.failure);
            yield break;
        }
        landing.landed = true;
        DescribeLanding(landing, level);
        DescribeArrivals(landing, inOrbit);
        var broken = level.spawnEnemiesAndScrap && (landing.entrances == 0 || landing.insideAiNodes == 0);
        End(step, !broken, $"{landing.secondsToLand:0}s, interior '{landing.interior}', {landing.entrances} entrances, " +
                           $"{landing.insideAiNodes} inside nodes, {landing.scrapOnMap} scrap, weather {landing.weather}" +
                           (broken ? " - the interior looks missing" : "") +
                           (landing.itemsArrivedInShip.Count > 0 ? "; items that appeared inside the ship: " + string.Join(", ", landing.itemsArrivedInShip) : "") +
                           (landing.reachIntoShip.Count > 0 ? "; inside the ship's bounds: " + string.Join(", ", landing.reachIntoShip) : "") +
                           (landing.nearestToShip.Length > 0 ? "; nearest thing a mod spawned: " + landing.nearestToShip : ""));

        // ---- stay a while
        step = Begin("surface:" + level.PlanetName);
        yield return Pause(cfg.SurfaceSeconds.Value);
        var alive = RoundManager.Instance.SpawnedEnemies.Where(e => e != null).ToList();
        landing.enemiesAlive = alive.Count;
        landing.enemies = Tally(alive.Select(e => e.enemyType != null ? e.enemyType.enemyName : Plain(e.name)));
        var lights = RoundManager.Instance.allPoweredLightsAnimators;
        if (lights != null)
        {
            var breaker = Object.FindObjectOfType<BreakerBox>();
            landing.powerOn = !RoundManager.Instance.powerOffPermanently && (breaker == null || breaker.isPowerOn);
            landing.poweredLights = lights.Count;
            landing.poweredLightsGone = lights.Count(a => a == null);
            landing.poweredLightsOff = lights.Count(a => a != null && a.isActiveAndEnabled && a.parameters.Any(p => p.name == "on") && !a.GetBool("on"));
        }
        End(step, true, $"{landing.enemiesAlive} enemies alive" + (alive.Count > 0 ? ": " + string.Join(", ", landing.enemies) : ""));

        if (cfg.Photos.Value)
        {
            yield return TakePhotos(level);
        }
        if (cfg.EnterFacility.Value && level.spawnEnemiesAndScrap && landing.entrances > 0)
        {
            yield return EnterFacility(landing);
        }
        if (WantsEnemySweep && (enemyQueue == null || enemyQueue.Count > 0)
            && level.spawnEnemiesAndScrap && landing.insideAiNodes > 0 && !player.isPlayerDead)
        {
            yield return SweepEnemies(level);
        }

        // ---- leave
        step = Begin("takeoff:" + level.PlanetName);
        landing.playerDied = player.isPlayerDead;
        if (!player.isPlayerDead)
        {
            player.isInsideFactory = false;
            round.ForcePlayerIntoShip();
        }
        yield return Pause(1f);
        if (!round.shipIsLeaving && !round.shipLeftAutomatically)
        {
            lever.EndGame();
        }
        yield return Until(() => round.inShipPhase && !round.shipIsLeaving && !round.firingPlayersCutsceneRunning
                                 && SceneManager.sceneCount == 1, cfg.LandTimeout.Value);
        if (!waitOk)
        {
            End(step, false, "the ship never got back to orbit");
            Abort(report.failure);
            yield break;
        }
        landing.backInOrbit = true;
        yield return Pause(3f);
        // Whatever the landing brought (a moon's props, a casino, enemies) should be gone again in orbit.
        // A manager object that a mod creates once, on the first landing, is expected here; it has no shape.
        var remaining = SpawnedSince(inOrbit);
        landing.objectsAfter = SpawnedIds().Count;
        landing.usedAfterMb = UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576f;
        landing.reservedAfterMb = UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong() / 1048576f;
        landing.scriptsAfterMb = UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong() / 1048576f;
        landing.leftBehind = Tally(remaining.Select(o => Plain(o.name) + Whereabouts(o)), 60);
        arrivals.Clear();
        closeCalls.Clear();
        var notes = new List<string>();
        if (landing.playerDied) notes.Add("the player died down there");
        if (remaining.Count > 0) notes.Add($"{remaining.Count} object(s) from this landing are still there: " + string.Join(", ", landing.leftBehind));
        End(step, true, string.Join("; ", notes));
    }

    // ------------------------------------------------------------------ what a landing adds

    /// <summary>Networked objects that are neither items nor enemies and arrived with the current landing.</summary>
    private readonly List<NetworkObject> arrivals = new List<NetworkObject>();

    private static HashSet<ulong> SpawnedIds()
    {
        var manager = NetworkManager.Singleton;
        return manager != null && manager.SpawnManager != null
            ? new HashSet<ulong>(manager.SpawnManager.SpawnedObjects.Keys)
            : new HashSet<ulong>();
    }

    private static List<NetworkObject> SpawnedSince(HashSet<ulong> before)
    {
        var manager = NetworkManager.Singleton;
        if (manager == null || manager.SpawnManager == null) return new List<NetworkObject>();
        return manager.SpawnManager.SpawnedObjects
            .Where(pair => !before.Contains(pair.Key) && pair.Value != null && pair.Value.IsSpawned)
            .Select(pair => pair.Value).ToList();
    }

    private static string Plain(string name) => name.Replace("(Clone)", "").Trim();

    /// <summary>A few words on something that is still there in orbit: an item kept in the ship, a thing with no shape, or neither.</summary>
    private static string Whereabouts(NetworkObject thing)
    {
        if (thing.GetComponent<GrabbableObject>() is GrabbableObject item)
        {
            return item.isInShipRoom ? " (item, kept in the ship)" : item.isHeld ? " (item, held)" : " (item, not in the ship)";
        }
        return thing.GetComponentInChildren<Renderer>() == null && thing.GetComponentInChildren<Collider>() == null ? " (no shape)" : "";
    }

    private static List<string> Tally(IEnumerable<string> names, int most = 16)
    {
        var groups = names.GroupBy(n => n).OrderByDescending(g => g.Count()).ThenBy(g => g.Key).ToList();
        var list = groups.Take(most).Select(g => g.Count() > 1 ? $"{g.Key} x{g.Count()}" : g.Key).ToList();
        if (groups.Count > most) list.Add($"{groups.Count - most} more kinds");
        return list;
    }

    /// <summary>The box around everything of an object that is drawn as a mesh, if anything is.</summary>
    private static bool TryShape(GameObject thing, out Bounds shape)
    {
        shape = default;
        var found = false;
        foreach (var renderer in thing.GetComponentsInChildren<Renderer>())
        {
            if (!renderer.enabled || !(renderer is MeshRenderer || renderer is SkinnedMeshRenderer)) continue;
            if (found) shape.Encapsulate(renderer.bounds);
            else shape = renderer.bounds;
            found = true;
        }
        return found;
    }

    /// <summary>
    /// What the landing put into the world besides scrap, enemies and the moon's own scene: the
    /// things code spawned for this place (the casino at the Company). Two mods that each claim
    /// the same ground (a wider ship, a building beside the landing pad) only show up as one
    /// standing in the other, so this measures how near the nearest of them comes to the ship's
    /// bounds and names any with a solid part inside them. The bounds are a box around hull and
    /// catwalk, so a small overlap can still be air.
    /// </summary>
    private void DescribeArrivals(LandingRecord landing, HashSet<ulong> inOrbit)
    {
        var added = SpawnedSince(inOrbit);
        landing.arrivedObjects = added.Count;
        arrivals.AddRange(added.Where(o => o.IsSceneObject != true
                                           && o.GetComponent<GrabbableObject>() == null && o.GetComponent<EnemyAI>() == null));
        landing.arrived = Tally(arrivals.Select(o => Plain(o.name)));
        closeCalls.Clear();
        var round = StartOfRound.Instance;
        // Scrap belongs in the facility or out on the moon. An item the landing put inside the ship
        // counts as collected and is kept at take-off.
        if (round.shipInnerRoomBounds != null)
        {
            var room = round.shipInnerRoomBounds.bounds;
            landing.itemsArrivedInShip = Tally(added.Where(o => o.GetComponent<GrabbableObject>() is GrabbableObject item
                                                               && (item.isInShipRoom || room.Contains(item.transform.position)))
                .Select(o => Plain(o.name)));
        }
        if (round.shipBounds == null || arrivals.Count == 0) return;
        var hull = round.shipBounds.bounds;
        var owners = new HashSet<NetworkObject>(arrivals);

        // Solid parts inside the box.
        var inside = new Dictionary<NetworkObject, Collider>();
        foreach (var part in Physics.OverlapBox(hull.center, hull.extents, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore))
        {
            var owner = part.GetComponentInParent<NetworkObject>();
            if (owner != null && owners.Contains(owner) && !inside.ContainsKey(owner)) inside[owner] = part;
        }

        // How near each one comes: rays outwards from a line three metres inside the box, all the
        // way round at three heights, so the answer is negative for something that reaches in.
        const float inset = 3f, range = 10f;
        var floor = round.elevatorTransform != null ? round.elevatorTransform.position.y : hull.min.y;
        var gaps = new Dictionary<NetworkObject, KeyValuePair<float, Vector3>>();
        void Probe(Vector3 from, Vector3 outwards)
        {
            foreach (var hit in Physics.RaycastAll(from, outwards, inset + range, ~0, QueryTriggerInteraction.Ignore))
            {
                var owner = hit.collider.GetComponentInParent<NetworkObject>();
                if (owner == null || !owners.Contains(owner)) continue;
                var gap = hit.distance - inset;
                if (!gaps.TryGetValue(owner, out var best) || gap < best.Key) gaps[owner] = new KeyValuePair<float, Vector3>(gap, hit.point);
            }
        }
        foreach (var height in new[] { 0.5f, 1.5f, 3f })
        {
            var y = floor + height;
            for (var x = hull.min.x + inset; x <= hull.max.x - inset; x += 1f)
            {
                Probe(new Vector3(x, y, hull.min.z + inset), Vector3.back);
                Probe(new Vector3(x, y, hull.max.z - inset), Vector3.forward);
            }
            for (var z = hull.min.z + inset; z <= hull.max.z - inset; z += 1f)
            {
                Probe(new Vector3(hull.min.x + inset, y, z), Vector3.left);
                Probe(new Vector3(hull.max.x - inset, y, z), Vector3.right);
            }
        }

        foreach (var pair in inside)
        {
            var seen = gaps.TryGetValue(pair.Key, out var gap) && gap.Key < 0f;
            landing.reachIntoShip.Add(Plain(pair.Key.name) + (seen ? $" (by {-gap.Key:0.0} m)" : ""));
            closeCalls.Add(new KeyValuePair<string, Vector3>(Plain(pair.Key.name), seen ? gap.Value : pair.Value.bounds.ClosestPoint(hull.center)));
        }
        var nearest = gaps.Where(g => !inside.ContainsKey(g.Key)).OrderBy(g => g.Value.Key).Take(1).ToList();
        if (nearest.Count > 0)
        {
            var name = Plain(nearest[0].Key.name);
            var gap = nearest[0].Value.Key;
            landing.nearestToShip = gap < 0f ? $"{name}, {-gap:0.0} m inside the ship's bounds" : $"{name}, {gap:0.0} m from the ship's bounds";
            if (gap < 0f) landing.reachIntoShip.Add($"{name} (by {-gap:0.0} m)");
            if (gap < 3f) closeCalls.Add(new KeyValuePair<string, Vector3>(name, nearest[0].Value.Value));
        }
    }

    /// <summary>Where something that arrived with the landing reaches into the ship's bounds or comes within three metres: its name and the spot.</summary>
    private readonly List<KeyValuePair<string, Vector3>> closeCalls = new List<KeyValuePair<string, Vector3>>();

    /// <summary>
    /// Arrivals the size of a building that a mod spawned (not part of the moon's own scene, not
    /// down in the facility), biggest first, two at most.
    /// </summary>
    private List<KeyValuePair<string, Bounds>> Landmarks(Bounds hull)
    {
        var found = new List<KeyValuePair<string, Bounds>>();
        foreach (var thing in arrivals)
        {
            if (thing == null || thing.IsSceneObject == true || !TryShape(thing.gameObject, out var shape)) continue;
            if (shape.size.x < 6f || shape.size.z < 6f || shape.size.y < 2.5f || shape.center.y < hull.min.y - 40f) continue;
            found.Add(new KeyValuePair<string, Bounds>(Plain(thing.name), shape));
        }
        return found.OrderByDescending(f => f.Value.size.x * f.Value.size.z).Take(2).ToList();
    }

    /// <summary>
    /// A long run would otherwise hit the quota deadline and play the "you're fired" sequence,
    /// which resets the ship. That is not what is being tested, so the clock is wound back.
    /// </summary>
    private void KeepDeadlineAway()
    {
        var time = TimeOfDay.Instance;
        if (time == null || StartOfRound.Instance.isChallengeFile || time.timeUntilDeadline > time.totalTime * 1.5f)
        {
            return;
        }
        time.timeUntilDeadline = time.totalTime * 3f;
        time.UpdateProfitQuotaCurrentTime();
        log.LogInfo("Deadline pushed back to three days so the run is not cut short.");
    }

    private static void DescribeLanding(LandingRecord landing, SelectableLevel level)
    {
        var manager = RoundManager.Instance;
        landing.weather = level.currentWeather.ToString();
        landing.entrances = Object.FindObjectsOfType<EntranceTeleport>().Length;
        landing.insideAiNodes = manager.insideAINodes?.Length ?? 0;
        landing.outsideAiNodes = manager.outsideAINodes?.Length ?? 0;
        landing.vents = manager.allEnemyVents?.Length ?? 0;
        landing.scrapOnMap = Object.FindObjectsOfType<GrabbableObject>()
            .Count(o => o != null && o.itemProperties != null && o.itemProperties.isScrap && !o.isInShipRoom);
        if (level.spawnEnemiesAndScrap && manager.dungeonGenerator != null && manager.dungeonGenerator.Generator != null
            && manager.dungeonGenerator.Generator.DungeonFlow != null)
        {
            landing.interior = manager.dungeonGenerator.Generator.DungeonFlow.name;
        }
    }

    /// <summary>
    /// Through the main entrance and back out, the way pressing E on the door does it. With
    /// AllEntrances every other way in is tried too (fire exits, and doors mods add), each with
    /// the way back out that belongs to it.
    /// </summary>
    private IEnumerator EnterFacility(LandingRecord landing)
    {
        var step = Begin("facility:" + landing.moon);
        var player = GameNetworkManager.Instance.localPlayerController;
        var doors = Object.FindObjectsOfType<EntranceTeleport>().Where(e => e.isEntranceToBuilding)
            .OrderBy(e => e.entranceId).ThenBy(e => e.name, StringComparer.Ordinal).ToList();
        var main = doors.FirstOrDefault(e => e.entranceId == 0);
        if (main == null)
        {
            End(step, false, "no main entrance on the surface");
            yield break;
        }
        if (player.isPlayerDead)
        {
            End(step, true, "skipped: the player is dead");
            yield break;
        }
        if (!cfg.AllEntrances.Value)
        {
            doors = new List<EntranceTeleport> { main };
        }

        var problems = new List<string>();
        var worked = 0;
        foreach (var door in doors)
        {
            if (player.isPlayerDead) break;
            var label = door == main ? "the main entrance" : $"'{door.name}' (entrance {door.entranceId})";
            door.TeleportPlayer();
            yield return Pause(2f);
            if (player.isPlayerDead) break;        // killed at the door: that says nothing about the door
            if (!player.isInsideFactory)
            {
                problems.Add(label + " did not let the player in");
                continue;
            }
            if (door == main)
            {
                landing.enteredFacility = true;
                yield return Pause(cfg.FacilitySeconds.Value);
            }
            var exit = Object.FindObjectsOfType<EntranceTeleport>().FirstOrDefault(e => !e.isEntranceToBuilding && e.entranceId == door.entranceId);
            if (exit != null && !player.isPlayerDead)
            {
                exit.TeleportPlayer();
                yield return Pause(1.5f);
            }
            if (player.isPlayerDead) break;
            if (player.isInsideFactory)
            {
                problems.Add(label + (exit == null ? " has no way back out" : " did not let the player back out"));
                var mainExit = Object.FindObjectsOfType<EntranceTeleport>().FirstOrDefault(e => !e.isEntranceToBuilding && e.entranceId == 0);
                if (mainExit != null)
                {
                    mainExit.TeleportPlayer();
                    yield return Pause(1.5f);
                }
                continue;
            }
            worked++;
        }
        var summary = doors.Count == 1
            ? (problems.Count == 0 ? "went in and came back out" : problems[0])
            : $"{worked} of {doors.Count} entrances lead in and back out" + (problems.Count > 0 ? ": " + string.Join("; ", problems) : "");
        if (problems.Count > 0)
        {
            summary += $" (interior '{landing.interior}')";     // a dead door is the interior's doing: an accepted fault names it
        }
        End(step, problems.Count == 0, player.isPlayerDead ? summary + "; the player died inside" : summary);
    }

    // ------------------------------------------------------------------ ship unlockables

    /// <summary>
    /// Buys every ship unlockable that is not there yet, one at a time, by sending what the
    /// terminal sends when a player buys it, with the crew's credits left as they are. Each one
    /// then spawns at the spot its mod gave it, which is what a crew would see after buying it.
    /// Errors are charged the same way as in the enemy sweep. The step fails when a purchase
    /// throws or does not take.
    /// </summary>
    private IEnumerator Furnish()
    {
        var step = Begin("furnish");
        var round = StartOfRound.Instance;
        var terminal = Object.FindObjectOfType<Terminal>();
        var items = round.unlockablesList.unlockables;

        tap.OpenWindow();
        yield return Pause(1f);
        foreach (var kind in tap.CloseWindow(out _))
        {
            knownErrorKinds.Add(kind.key);
        }

        var suits = 0;
        var objects = 0;
        var failures = 0;
        var withNewErrors = new List<string>();
        for (var i = 0; i < items.Count; i++)
        {
            var item = items[i];
            if (item == null || item.alreadyUnlocked || item.hasBeenUnlockedByPlayer)
            {
                continue;
            }
            var record = new UnlockableRecord { id = i, name = item.unlockableName, kind = item.unlockableType == 0 ? "suit" : "object" };
            report.unlockables.Add(record);
            tap.OpenWindow();
            try
            {
                round.BuyShipUnlockableServerRpc(i, terminal.groupCredits);
            }
            catch (Exception e)
            {
                record.failure = "buying threw: " + e.Message;
            }
            yield return Pause(0.25f);
            record.bought = item.hasBeenUnlockedByPlayer;
            foreach (var kind in tap.CloseWindow(out record.errors))
            {
                if (knownErrorKinds.Add(kind.key) && record.newErrors.Count < 5)
                {
                    record.newErrors.Add(kind.text);
                }
            }
            if (record.bought && record.failure.Length == 0)
            {
                if (item.unlockableType == 0) suits++; else objects++;
            }
            else
            {
                failures++;
                log.LogWarning($"UNLOCKABLE {record.name}: bought={record.bought} {record.failure}");
            }
            if (record.newErrors.Count > 0)
            {
                withNewErrors.Add(record.name);
                log.LogWarning($"UNLOCKABLE {record.name}: new error: {record.newErrors[0]}");
            }
        }
        yield return Pause(2f);
        End(step, failures == 0, $"{suits} suits and {objects} objects bought, {failures} could not be bought" +
                                 (withNewErrors.Count > 0 ? "; new errors with: " + string.Join(", ", withNewErrors.Take(12)) : ""));
    }

    // ------------------------------------------------------------------ photos

    private const int PhotoWidth = 1280;
    private const int PhotoHeight = 720;

    /// <summary>
    /// Pictures of the landed ship from fixed viewpoints, for what only eyes can judge: stairs
    /// that lead nowhere, a window in the wrong wall, furniture inside a bulkhead. They are taken
    /// with the game's own spectator camera into a texture of its own, so the player does not
    /// move and what is on screen does not change. The viewpoints follow the ship's bounds, so a
    /// ship some mod has enlarged is framed the same way as the original.
    /// </summary>
    private IEnumerator TakePhotos(SelectableLevel level)
    {
        var step = Begin("photos:" + level.PlanetName);
        var round = StartOfRound.Instance;
        var camera = round.spectateCamera;
        if (camera == null || round.shipBounds == null || round.elevatorTransform == null)
        {
            End(step, false, "no spectator camera or ship bounds to work with");
            yield break;
        }
        var outer = round.shipBounds.bounds;
        var room = round.shipInnerRoomBounds != null ? round.shipInnerRoomBounds.bounds : outer;
        var forward = Vector3.ProjectOnPlane(round.elevatorTransform.forward, Vector3.up).normalized;
        if (forward.sqrMagnitude < 0.5f) forward = Vector3.forward;

        var shots = new List<KeyValuePair<string, Pose>>();
        void Shot(string name, Vector3 from, Vector3 direction, Vector3 up)
        {
            shots.Add(new KeyValuePair<string, Pose>(name, new Pose(from, Quaternion.LookRotation(direction, up))));
        }
        // The hull from its four diagonals, a little above the roof line, and from straight above.
        var reach = Mathf.Max(outer.extents.x, outer.extents.z) + 7f;
        for (var i = 0; i < 4; i++)
        {
            var side = Quaternion.AngleAxis(45f + 90f * i, Vector3.up) * forward;
            var from = outer.center + side * reach + Vector3.up * (outer.extents.y + 2f);
            Shot("outside-" + (i + 1), from, outer.center - from, Vector3.up);
        }
        Shot("outside-above", outer.center + Vector3.up * (outer.extents.y + 22f), Vector3.down, forward);
        // Each floor of the room, looking across it from its far corners.
        var floors = FindFloorViews(room, round.collidersAndRoomMaskAndDefault, forward);
        for (var floor = 0; floor < floors.Count; floor++)
        {
            for (var i = 0; i < floors[floor].Count; i++)
            {
                shots.Add(new KeyValuePair<string, Pose>($"inside-floor{floor + 1}-{i + 1}", floors[floor][i]));
            }
        }
        // What stands around the ship, seen from just above its roof.
        for (var i = 0; i < 4; i++)
        {
            var away = Quaternion.AngleAxis(90f * i, Vector3.up) * forward;
            Shot("around-" + (i + 1), outer.center + Vector3.up * (outer.extents.y + 3f), away * 10f + Vector3.down * 2f, Vector3.up);
        }

        // A building some mod put down for this landing gets the same treatment as the ship.
        var landmarks = Landmarks(outer);
        foreach (var landmark in landmarks)
        {
            var tag = new string(landmark.Key.Where(char.IsLetterOrDigit).ToArray()).ToLowerInvariant();
            var box = landmark.Value;
            var far = Mathf.Max(box.extents.x, box.extents.z) + 7f;
            for (var i = 0; i < 4; i++)
            {
                var side = Quaternion.AngleAxis(45f + 90f * i, Vector3.up) * forward;
                var from = box.center + side * far + Vector3.up * (box.extents.y + 2f);
                Shot($"{tag}-outside-{i + 1}", from, box.center - from, Vector3.up);
            }
            var storeys = FindFloorViews(box, round.collidersAndRoomMaskAndDefault, forward, false);
            for (var floor = 0; floor < storeys.Count; floor++)
            {
                for (var i = 0; i < storeys[floor].Count; i++)
                {
                    shots.Add(new KeyValuePair<string, Pose>($"{tag}-inside-floor{floor + 1}-{i + 1}", storeys[floor][i]));
                }
            }
        }

        // Where something that arrived reaches into the ship's bounds or comes close: that spot from above and from the side.
        foreach (var call in closeCalls.Take(2))
        {
            var tag = new string(call.Key.Where(char.IsLetterOrDigit).ToArray()).ToLowerInvariant();
            var outwards = Vector3.ProjectOnPlane(call.Value - outer.center, Vector3.up);
            outwards = outwards.sqrMagnitude < 0.01f ? forward : outwards.normalized;
            var along = Vector3.Cross(Vector3.up, outwards);
            Shot($"near-{tag}-above", call.Value + Vector3.up * 13f, Vector3.down, outwards);
            Shot($"near-{tag}-side-1", call.Value + along * 8f + Vector3.up * 3.5f, -along * 8f + Vector3.down * 2.5f, Vector3.up);
            Shot($"near-{tag}-side-2", call.Value - along * 8f + Vector3.up * 3.5f, along * 8f + Vector3.down * 2.5f, Vector3.up);
        }

        var folder = Path.Combine(BepInEx.Paths.BepInExRootPath, "ShackSmoke.photos");
        var prefix = new string(level.PlanetName.Where(char.IsLetterOrDigit).ToArray());
        var texture = new RenderTexture(PhotoWidth, PhotoHeight, 24, RenderTextureFormat.ARGB32);
        var picture = new Texture2D(PhotoWidth, PhotoHeight, TextureFormat.RGB24, false);
        var wasEnabled = camera.enabled;
        var oldTarget = camera.targetTexture;
        var oldFieldOfView = camera.fieldOfView;
        var oldPosition = camera.transform.localPosition;
        var oldRotation = camera.transform.localRotation;
        var saved = 0;
        var problem = "";
        try
        {
            Directory.CreateDirectory(folder);
            camera.targetTexture = texture;
            camera.fieldOfView = 75f;
            camera.enabled = true;
        }
        catch (Exception e)
        {
            problem = e.Message;
        }
        foreach (var shot in shots)
        {
            if (problem.Length > 0) break;
            // A few frames each, so the picture is not the first frame after a jump.
            for (var frame = 0; frame < 4; frame++)
            {
                camera.transform.SetPositionAndRotation(shot.Value.position, shot.Value.rotation);
                yield return new WaitForEndOfFrame();
            }
            try
            {
                var before = RenderTexture.active;
                RenderTexture.active = texture;
                picture.ReadPixels(new Rect(0, 0, PhotoWidth, PhotoHeight), 0, 0);
                picture.Apply();
                RenderTexture.active = before;
                File.WriteAllBytes(Path.Combine(folder, $"{prefix}-{saved + 1:00}-{shot.Key}.png"), picture.EncodeToPNG());
                saved++;
            }
            catch (Exception e)
            {
                problem = e.Message;
            }
        }
        camera.enabled = wasEnabled;
        camera.targetTexture = oldTarget;
        camera.fieldOfView = oldFieldOfView;
        camera.transform.localPosition = oldPosition;
        camera.transform.localRotation = oldRotation;
        texture.Release();
        Destroy(texture);
        Destroy(picture);

        var sizes = $"ship bounds {outer.size.x:0.0} x {outer.size.z:0.0} m and {outer.size.y:0.0} m tall, " +
                    $"room bounds {room.size.x:0.0} x {room.size.z:0.0} m and {room.size.y:0.0} m tall, " +
                    $"{floors.Count} floor(s) found at " +
                    string.Join(", ", floors.Select(f => $"{f[0].position.y - EyeHeight - room.min.y:+0.0;-0.0} m")) +
                    (landmarks.Count == 0 ? "" : "; also pictured: " + string.Join(", ",
                        landmarks.Select(l => $"{l.Key} ({l.Value.size.x:0.0} x {l.Value.size.z:0.0} m)")));
        End(step, problem.Length == 0 && saved == shots.Count,
            problem.Length == 0 ? $"{saved} pictures; {sizes}" : $"{saved} of {shots.Count} pictures, then: {problem}; {sizes}");
    }

    private const float EyeHeight = 1.7f;

    /// <summary>
    /// Where to stand and where to look inside the ship: for each floor (three at most), up to
    /// four views from its far corners towards its middle. Rays dropped through a grid over the
    /// room find every surface that can be stood on with headroom and a ceiling somewhere above;
    /// surfaces at about the same height make a floor if there are enough of them (a cupboard top
    /// is not a floor). On each floor the room is cut into four quarters around its middle, and
    /// the farthest standing place in each quarter with a clear look inwards gets a picture.
    /// If no floor is found, the answer is four looks outwards from the middle of the room, or
    /// nothing when orMiddle is off (a building with no room inside it needs no inside pictures).
    /// </summary>
    private static List<List<Pose>> FindFloorViews(Bounds room, int mask, Vector3 forward, bool orMiddle = true)
    {
        const int grid = 10;
        var spots = new List<Vector3>();
        for (var ix = 1; ix < grid; ix++)
        {
            for (var iz = 1; iz < grid; iz++)
            {
                var top = new Vector3(Mathf.Lerp(room.min.x, room.max.x, ix / (float)grid), room.max.y,
                    Mathf.Lerp(room.min.z, room.max.z, iz / (float)grid));
                foreach (var hit in Physics.RaycastAll(top, Vector3.down, room.size.y + 1f, mask, QueryTriggerInteraction.Ignore))
                {
                    var feet = hit.point + Vector3.up * 0.2f;
                    if (hit.normal.y > 0.7f
                        && !Physics.Raycast(feet, Vector3.up, 2f, mask, QueryTriggerInteraction.Ignore)
                        && Physics.Raycast(feet, Vector3.up, 40f, mask, QueryTriggerInteraction.Ignore))
                    {
                        spots.Add(hit.point + Vector3.up * EyeHeight);
                    }
                }
            }
        }
        var floors = new List<List<Pose>>();
        var level = new List<Vector3>();
        foreach (var spot in spots.OrderBy(v => v.y).Concat(new[] { new Vector3(0f, float.MaxValue, 0f) }))
        {
            if (level.Count > 0 && spot.y - level[level.Count - 1].y > 0.75f)
            {
                if (level.Count >= 6 && floors.Count < 3)
                {
                    var views = ViewsAcross(level, mask, forward);
                    if (views.Count > 0) floors.Add(views);
                }
                level.Clear();
            }
            level.Add(spot);
        }
        if (floors.Count == 0 && orMiddle)
        {
            var middle = new Vector3(room.center.x, room.min.y + EyeHeight, room.center.z);
            floors.Add(Enumerable.Range(0, 4)
                .Select(i => new Pose(middle, Quaternion.LookRotation(Quaternion.AngleAxis(90f * i, Vector3.up) * forward))).ToList());
        }
        return floors;
    }

    private static List<Pose> ViewsAcross(List<Vector3> level, int mask, Vector3 forward)
    {
        var middle = level.Aggregate(Vector3.zero, (sum, v) => sum + v) / level.Count;
        var views = new List<Pose>();
        for (var quarter = 0; quarter < 4; quarter++)
        {
            var best = Vector3.zero;
            var bestDistance = 0f;
            foreach (var spot in level)
            {
                var offset = Vector3.ProjectOnPlane(spot - middle, Vector3.up);
                var distance = offset.magnitude;
                if (distance <= bestDistance || distance < 1.5f
                    || Mathf.FloorToInt(Mathf.Repeat(Vector3.SignedAngle(forward, offset, Vector3.up), 360f) / 90f) % 4 != quarter
                    || Physics.Raycast(spot, -offset.normalized, Mathf.Min(4f, distance), mask, QueryTriggerInteraction.Ignore))
                {
                    continue;
                }
                best = spot;
                bestDistance = distance;
            }
            if (bestDistance > 0f)
            {
                var inwards = Vector3.ProjectOnPlane(middle - best, Vector3.up).normalized;
                views.Add(new Pose(best, Quaternion.LookRotation(inwards + Vector3.down * 0.12f)));
            }
        }
        return views;
    }

    // ------------------------------------------------------------------ enemies

    private bool WantsEnemySweep => cfg.SpawnEnemies.Value.Trim().Length > 0
                                    && !cfg.SpawnEnemies.Value.Trim().Equals("none", StringComparison.OrdinalIgnoreCase);

    /// <summary>
    /// Spawns every enemy type once, one at a time, far from the ship, lets it live a few seconds
    /// and then ends it. Errors logged meanwhile are recorded against it, but a kind of error
    /// already seen earlier in the sweep is not: an exception some mod throws every frame from
    /// then on belongs to the enemy it started with, not to every enemy after it.
    /// Logged errors do not fail this step; the log scan judges those, with its allowlist. The
    /// step fails when an enemy cannot be spawned or removed, or when the round ends under it.
    /// A day is not long enough for a very large roster, so what is left carries over to the
    /// next moon with an interior.
    /// With names in SpawnEnemies only those are tried, in the order given, and with
    /// EnemiesTogether each one stays until the last has had its turn: that is how two enemies
    /// are made to meet when the question is what one does to the other.
    /// </summary>
    private IEnumerator SweepEnemies(SelectableLevel level)
    {
        var step = Begin("enemies:" + level.PlanetName);
        var round = StartOfRound.Instance;
        var manager = RoundManager.Instance;
        var unknownNames = new List<string>();
        if (enemyQueue == null)
        {
            var types = new Dictionary<string, EnemyType>(StringComparer.OrdinalIgnoreCase);
            foreach (var l in round.levels.Where(l => l != null))
            {
                foreach (var entry in l.Enemies.Concat(l.OutsideEnemies).Concat(l.DaytimeEnemies))
                {
                    if (entry?.enemyType != null && !types.ContainsKey(entry.enemyType.enemyName))
                    {
                        types[entry.enemyType.enemyName] = entry.enemyType;
                    }
                }
            }
            if (cfg.SpawnEnemies.Value.Trim().Equals("all", StringComparison.OrdinalIgnoreCase))
            {
                var leftOut = new HashSet<string>(cfg.SkipEnemies.Value.Split(',').Select(n => n.Trim()).Where(n => n.Length > 0),
                                                  StringComparer.OrdinalIgnoreCase);
                report.enemiesLeftOut = types.Keys.Where(leftOut.Contains).OrderBy(n => n, StringComparer.OrdinalIgnoreCase).ToList();
                enemyQueue = new Queue<EnemyType>(types.Values.Where(t => !leftOut.Contains(t.enemyName))
                                                      .OrderBy(t => t.enemyName, StringComparer.OrdinalIgnoreCase));
            }
            else
            {
                enemyQueue = new Queue<EnemyType>();
                foreach (var wanted in cfg.SpawnEnemies.Value.Split(',').Select(n => n.Trim()).Where(n => n.Length > 0))
                {
                    if (types.TryGetValue(wanted, out var named)) enemyQueue.Enqueue(named);
                    else unknownNames.Add(wanted);
                }
            }
            enemyTypesTotal = enemyQueue.Count;
        }

        // The tester must outlive the sweep: a dead lone player ends the round. This is the
        // switch the game's own debug menu uses; it is put back afterwards and is never saved.
        var playerCouldDie = round.allowLocalPlayerDeath;
        round.allowLocalPlayerDeath = false;

        // Whatever is already being logged before anything is spawned is nobody's fault here.
        tap.OpenWindow();
        yield return Pause(2f);
        foreach (var kind in tap.CloseWindow(out _))
        {
            knownErrorKinds.Add(kind.key);
        }

        var shipPosition = round.middleOfShipNode.position;
        var tried = 0;
        var failures = 0;
        var withNewErrors = new List<string>();
        var roundEnded = false;
        foreach (var unknown in unknownNames)
        {
            report.enemies.Add(new EnemyRecord { name = unknown, failure = "no enemy type of this name is on any moon's list" });
            failures++;
            log.LogWarning($"ENEMY {unknown}: no enemy type of this name is on any moon's list");
        }
        var kept = new List<(EnemyAI enemy, NetworkObject spawned, EnemyRecord record)>();
        while (enemyQueue.Count > 0)
        {
            if (!round.shipHasLanded || round.shipIsLeaving || round.inShipPhase)
            {
                roundEnded = true;
                break;
            }
            if (TimeOfDay.Instance.normalizedTimeOfDay > SweepUntilTimeOfDay)
            {
                break;
            }
            var type = enemyQueue.Dequeue();
            tried++;
            var outside = type.isOutsideEnemy || type.isDaytimeEnemy;
            var record = new EnemyRecord { name = type.enemyName, outside = outside, canDie = type.canDie, canBeDestroyed = type.canBeDestroyed };
            report.enemies.Add(record);
            var nodes = outside ? manager.outsideAINodes : manager.insideAINodes;
            if (type.enemyPrefab == null || nodes == null || nodes.Length == 0)
            {
                record.failure = type.enemyPrefab == null ? "no prefab" : "nowhere to spawn it";
                failures++;
                log.LogWarning($"ENEMY {record.name}: {record.failure}");
                continue;
            }
            // As far from the ship as the map allows, so nothing wanders in and bothers the tester.
            var spot = nodes.Where(n => n != null)
                .OrderByDescending(n => (n.transform.position - shipPosition).sqrMagnitude).First().transform.position;
            var alreadyThere = new HashSet<EnemyAI>(manager.SpawnedEnemies.Where(e => e != null));

            tap.OpenWindow();
            NetworkObject spawned = null;
            EnemyAI enemy = null;
            try
            {
                manager.SpawnEnemyGameObject(spot, 0f, -1, type).TryGet(out spawned);
                if (spawned != null)
                {
                    enemy = spawned.GetComponentInParent<EnemyAI>();
                    if (enemy == null) enemy = spawned.GetComponentInChildren<EnemyAI>();
                }
                record.spawned = spawned != null;
            }
            catch (Exception e)
            {
                record.failure = "spawn threw: " + e.Message;
            }
            yield return Pause(cfg.EnemySeconds.Value);

            try
            {
                if (enemy != null)
                {
                    record.threatFaults = ThreatFaults(enemy);
                    if (enemy is GiantKiwiAI bird)
                    {
                        record.eyelessInReach = EyelessThreatsInReach(bird);
                    }
                }
            }
            catch (Exception e)
            {
                log.LogWarning($"ENEMY {record.name}: asking it as a threat threw: {e.Message}");
            }

            // With EnemiesTogether it stays where it is until the last one has had its turn.
            var stays = cfg.EnemiesTogether.Value && enemyQueue.Count > 0 && enemy != null;
            try
            {
                if (stays)
                {
                    kept.Add((enemy, spawned, record));
                }
                else if (enemy != null)
                {
                    record.removal = Remove(enemy, spawned);
                }
                else if (spawned != null && spawned.IsSpawned)
                {
                    manager.DespawnEnemyOnServer(spawned);
                    record.removal = "despawned";
                }
            }
            catch (Exception e)
            {
                if (record.failure.Length == 0) record.failure = "removal threw " + Describe(e);
            }
            yield return Pause(1.5f);        // death code, drops and whatever a dying enemy spawns

            try
            {
                // A body that stays is still a threat to look at: ask again what it hands over now.
                if (enemy != null && enemy.isEnemyDead)
                {
                    foreach (var fault in ThreatFaults(enemy).Where(f => !record.threatFaults.Contains(f)).ToList())
                    {
                        record.threatFaults.Add(fault + " once it is dead");
                    }
                }
                // A kill the enemy shrugged off: it still has to leave the map before the next one.
                if (!stays && enemy != null && !enemy.isEnemyDead && spawned != null && spawned.IsSpawned)
                {
                    manager.DespawnEnemyOnServer(spawned);
                    record.removal += ", then despawned";
                }
                foreach (var other in manager.SpawnedEnemies.Where(e => e != null && e != enemy && !alreadyThere.Contains(e)).ToList())
                {
                    record.alsoAppeared.Add(other.enemyType != null ? other.enemyType.enemyName : other.name);
                    if (!other.isEnemyDead)
                    {
                        Remove(other, other.thisNetworkObject);
                    }
                }
            }
            catch (Exception e)
            {
                if (record.failure.Length == 0) record.failure = "clearing up threw: " + e.Message;
            }
            yield return Pause(0.5f);

            var kinds = tap.CloseWindow(out record.errors);
            foreach (var kind in kinds)
            {
                if (knownErrorKinds.Add(kind.key) && record.newErrors.Count < 5)
                {
                    record.newErrors.Add(kind.text);
                }
            }
            if (!record.spawned || record.failure.Length > 0)
            {
                failures++;
                log.LogWarning($"ENEMY {record.name}: spawned={record.spawned} {record.failure}");
            }
            if (record.newErrors.Count > 0)
            {
                withNewErrors.Add(record.name);
                log.LogWarning($"ENEMY {record.name}: new error: {record.newErrors[0]}");
            }
            report.Save();
        }
        foreach (var (keptEnemy, keptObject, keptRecord) in kept)
        {
            try
            {
                keptRecord.removal = keptEnemy != null ? Remove(keptEnemy, keptObject) + ", after the others" : "gone by itself";
            }
            catch (Exception e)
            {
                if (keptRecord.failure.Length == 0)
                {
                    keptRecord.failure = "removal threw: " + e.Message;
                    failures++;
                }
            }
        }
        if (kept.Count > 0)
        {
            yield return Pause(1.5f);
            report.Save();
        }
        round.allowLocalPlayerDeath = playerCouldDie;

        var detail = $"{tried} tried here ({enemyTypesTotal - enemyQueue.Count} of {enemyTypesTotal} so far), " +
                     $"{failures} could not be spawned or removed";
        if (withNewErrors.Count > 0)
        {
            detail += "; new errors with: " + string.Join(", ", withNewErrors);
        }
        if (roundEnded)
        {
            detail += "; the round ended during the sweep";
        }
        else if (enemyQueue.Count > 0)
        {
            detail += "; the day is getting late, the rest are for the next moon";
        }
        End(step, failures == 0 && !roundEnded, detail);
    }

    /// <summary>
    /// What an enemy fails to hand over when another creature looks at it as a threat. The game's
    /// Giant Sapsucker draws a line to the look transform of every threat in its reach and does not
    /// expect that to be missing: one enemy without it stops the sapsucker's thinking, with an
    /// exception on every frame, for as long as it stays in reach. An enemy gets such a component
    /// from its own mod or from another one, so each is asked here what it would hand over.
    /// </summary>
    private static List<string> ThreatFaults(EnemyAI enemy)
    {
        var faults = new List<string>();
        foreach (var threat in enemy.GetComponentsInChildren<IVisibleThreat>(true))
        {
            var from = threat.GetType().FullName;
            try
            {
                if (threat.GetThreatLookTransform() == null) faults.Add(from + " has no look transform");
                if (threat.GetThreatTransform() == null) faults.Add(from + " has no transform");
            }
            catch (Exception e)
            {
                faults.Add(from + " threw " + e.GetType().Name);
            }
        }
        return faults;
    }

    /// <summary>
    /// The threats in a Giant Sapsucker's reach that have no look transform: the same search it
    /// makes itself, so an exception from its line-of-sight check can be laid at the right door.
    /// </summary>
    private static List<string> EyelessThreatsInReach(GiantKiwiAI bird)
    {
        var found = new List<string>();
        if (bird.eye == null)
        {
            return found;
        }
        var seen = new HashSet<Transform>();
        foreach (var hit in Physics.OverlapSphere(bird.eye.position + bird.eye.up * 8f, 40f, bird.visibleThreatsMask, QueryTriggerInteraction.Collide))
        {
            if (hit == null || !seen.Add(hit.transform) || !hit.transform.TryGetComponent<IVisibleThreat>(out var threat))
            {
                continue;
            }
            try
            {
                if (threat.GetThreatLookTransform() != null) continue;
            }
            catch (Exception)
            {
                continue;       // ThreatFaults reports that one against its own enemy
            }
            var owner = hit.GetComponentInParent<EnemyAI>();
            var name = owner != null && owner.enemyType != null ? owner.enemyType.enemyName : Plain(hit.transform.name);
            var dead = owner != null && owner.isEnemyDead ? ", dead" : "";
            found.Add($"{name} ({Vector3.Distance(bird.transform.position, hit.transform.position):0} m away{dead})");
        }
        return found;
    }

    /// <summary>
    /// Ends an enemy the way the game itself would. One that can die is killed and its body left
    /// where it fell, as after a fight. One that cannot die but can be destroyed goes the way of
    /// an enemy that falls out of the world or is eaten by a sandworm. Only an enemy the game
    /// never removes mid-round is plainly despawned, which is a test-only act: mods that keep
    /// track of such an enemy need not expect it.
    /// </summary>
    // Enemies that come out of a player and hand the body back when they die: the game's Cadaver Bloom and the copy
    // of it in Wesley's moons. One that the sweep spawned has no such player and its kill routine throws on the
    // first line that uses it, so the sweep despawns these instead. Named by class: the second is not ours to reference.
    private static readonly HashSet<string> BornFromAPlayer = new HashSet<string> { "CadaverBloomAI", "AssimilatedEmployee" };

    private static string Remove(EnemyAI enemy, NetworkObject networkObject)
    {
        var type = enemy.enemyType;
        var killable = !BornFromAPlayer.Contains(enemy.GetType().Name);
        if (killable && type != null && type.canDie)
        {
            enemy.KillEnemyOnOwnerClient();
            return "killed";
        }
        if (killable && type != null && type.canBeDestroyed)
        {
            enemy.KillEnemyOnOwnerClient(overrideDestroy: true);
            return "destroyed";
        }
        if (networkObject != null && networkObject.IsSpawned)
        {
            RoundManager.Instance.DespawnEnemyOnServer(networkObject);
        }
        return killable ? "despawned" : "despawned (its kill needs the player it came out of)";
    }

    /// <summary>The kind of exception and the first line of its stack: enough to see whose code threw.</summary>
    private static string Describe(Exception e)
    {
        var where = (e.StackTrace ?? "").Split('\n').Select(l => l.Trim()).FirstOrDefault(l => l.Length > 0) ?? "";
        return e.GetType().Name + (where.Length > 0 ? " (" + where + ")" : "");
    }
}
