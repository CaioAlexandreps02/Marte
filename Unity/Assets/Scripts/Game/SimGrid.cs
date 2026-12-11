using UnityEngine;

namespace Marte.Game
{
    // Simulation cells <-> true map positions (origin at the map center, x east, z north; y from the terrain).
    // Cell size comes from the simulation (deposits under an extractor, piles on the ground, D36).
    public static class SimGrid
    {
        public const float CellSize = Marte.Simulation.World.CellMm / 1000f;

        public static Vector2Int ToCell(Vector3 truePosition) =>
            new Vector2Int(Mathf.FloorToInt(truePosition.x / CellSize), Mathf.FloorToInt(truePosition.z / CellSize));

        public static Vector3 CellCenter(int x, int y) => new Vector3((x + 0.5f) * CellSize, 0f, (y + 0.5f) * CellSize);
    }
}
