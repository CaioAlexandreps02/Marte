using System;
using System.IO;
using UnityEngine;

namespace Marte.Game
{
    // usings inside the namespace so Marte.Simulation.World/Player win over the Marte.World/Marte.Player namespaces.
    using Marte.Simulation;

    // Runs the game simulation (../Simulation, copied in as Plugins/Marte/Simulation.dll by `dotnet build`) at a fixed
    // 20 ticks/s. Unity only reads the state and sends commands (D5). Single-player = host with one local player.
    public class SimulationHost : MonoBehaviour
    {
        const int MaxTicksPerFrame = 5;

        [SerializeField] Marte.World.JezeroWorldInfo world;

        public GameData Data { get; private set; }
        public Simulation.World World { get; private set; }
        public int LocalPlayerId { get; private set; }
        public Simulation.Player LocalPlayer => World.GetPlayer(LocalPlayerId);

        /// <summary>After any successful command (inventory, buildings...) — UI refreshes on this.</summary>
        public event Action StateChanged;
        public event Action Ticked;

        float accumulator;

        void Awake()
        {
            string dir = Path.Combine(Application.streamingAssetsPath, "Data");
            Data = GameData.Load(dir);
            World = new Simulation.World(Data, LoadNodes(dir));
            LocalPlayerId = World.Apply(Command.AddPlayer()).EntityId;
            // The base sector and its neighbours start scanned (Data/satellite.json: baseSector, initialRadius).
            SpawnStartingBase();
        }

        // D19: what the robots built before the player arrived (Data/start.json → structures), around the landing pad,
        // on the terrain. The landing cargo (baseBox) goes to the player's inventory until the base box exists.
        void SpawnStartingBase()
        {
            if (world == null) return;
            foreach (var s in Data.Start.Structures)
            {
                Vector3 p = world.start + new Vector3((float)s.EastM, 0f, (float)s.NorthM);
                p.y = world.SampleHeight(p);
                World.Apply(Command.SpawnStructure(s.Id, Mathf.RoundToInt(p.x * 1000f), Mathf.RoundToInt(p.y * 1000f),
                    Mathf.RoundToInt(p.z * 1000f), Mathf.RoundToInt((float)s.YawDeg * 10f)));
            }
            foreach (var c in Data.Start.BaseBox)
                World.Apply(Command.GiveItems(LocalPlayerId, Data.ItemIndex(c.Item), c.Count));
        }

        // Data/nodes.json positions are reference-frame km (like marcos.json); the simulation works in grid cells.
        // Iron deposits are hidden until the satellite scans their sector; Martian soil patches are always visible
        // (decision of 27/09: easy to find, no satellite).
        ResourceNode[] LoadNodes(string dir)
        {
            if (world == null) return Array.Empty<ResourceNode>();
            var defs = GameData.LoadNodes(dir);
            var nodes = new ResourceNode[defs.Count];
            for (int i = 0; i < defs.Count; i++)
            {
                var cell = SimGrid.ToCell(world.ReferenceToWorld(defs[i].XKm, defs[i].ZKm));
                int sector = defs[i].Item == "martian_soil" ? -1 : Data.Satellite.SectorAt(defs[i].XKm, defs[i].ZKm);
                nodes[i] = new ResourceNode { X = cell.x, Y = cell.y, Item = defs[i].Item, Grade = defs[i].Grade, Sector = sector };
            }
            return nodes;
        }

        void Update()
        {
            accumulator += Time.deltaTime;
            const float step = 1f / Simulation.World.TicksPerSecond;
            int ticks = 0;
            while (accumulator >= step && ticks < MaxTicksPerFrame)
            {
                World.Tick();
                accumulator -= step;
                ticks++;
            }
            if (ticks == MaxTicksPerFrame) accumulator = 0f;   // don't spiral after a long hitch
            if (ticks > 0) Ticked?.Invoke();
        }

        /// <summary>Tells the simulation the local player's cell (SimGrid, x = east, y = north). Only sends a command when the cell changed.</summary>
        public void SyncPlayerCell(Vector3 trueWorldPosition)
        {
            var cell = SimGrid.ToCell(trueWorldPosition);
            int x = cell.x, y = cell.y;
            var p = LocalPlayer;
            if (!p.HasCell || p.X != x || p.Y != y) Apply(Command.SetPlayerCell(LocalPlayerId, x, y));
        }

        public CommandResult Apply(Command command)
        {
            var result = World.Apply(command);
            if (result.Ok) StateChanged?.Invoke();
            else Debug.LogWarning($"[Marte] Command {command.Kind} rejected: {result.Reason}");
            return result;
        }
    }
}
