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
            Data = GameData.Load(Path.Combine(Application.streamingAssetsPath, "Data"));
            World = new Simulation.World(Data, Array.Empty<ResourceNode>());
            LocalPlayerId = World.Apply(Command.AddPlayer()).EntityId;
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

        // ponytail: 1 cell = 1 m of true map position until the construction grid on the real terrain is designed
        // (ROADMAP Fase 2, "célula da simulação ↔ posição no mundo"); change only here.
        public const float CellSize = 1f;

        /// <summary>Tells the simulation the local player's cell (x = east, y = north). Only sends a command when the cell changed.</summary>
        public void SyncPlayerCell(Vector3 trueWorldPosition)
        {
            int x = Mathf.FloorToInt(trueWorldPosition.x / CellSize), y = Mathf.FloorToInt(trueWorldPosition.z / CellSize);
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
