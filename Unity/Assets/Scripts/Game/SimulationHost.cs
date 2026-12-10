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
            // D18: the base sector starts scanned (the robots mapped it before the player arrived).
            if (world != null)
            {
                var start = SimGrid.ToCell(world.start);
                var (sx, sy) = World.SectorOf(start.x, start.y);
                World.Apply(Command.RevealSector(sx, sy));
            }
        }

        // Data/nodes.json positions are reference-frame km (like marcos.json); the simulation works in grid cells.
        ResourceNode[] LoadNodes(string dir)
        {
            if (world == null) return Array.Empty<ResourceNode>();
            var defs = GameData.LoadNodes(dir);
            var nodes = new ResourceNode[defs.Count];
            for (int i = 0; i < defs.Count; i++)
            {
                var cell = SimGrid.ToCell(world.ReferenceToWorld(defs[i].XKm, defs[i].ZKm));
                nodes[i] = new ResourceNode { X = cell.x, Y = cell.y, Item = defs[i].Item, Grade = defs[i].Grade };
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

        public CommandResult Apply(Command command)
        {
            var result = World.Apply(command);
            if (result.Ok) StateChanged?.Invoke();
            else Debug.LogWarning($"[Marte] Command {command.Kind} rejected: {result.Reason}");
            return result;
        }
    }
}
