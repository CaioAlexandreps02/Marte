using System;
using System.Collections.Generic;
using UnityEngine;

namespace Marte.Game
{
    // Catalog model path (Data/buildings.json → "model", e.g. "Base/domo_pequeno") → imported FBX under Assets/Art.
    // Filled by Marte/Build/Setup Build Models (editor), so the models can be instantiated at runtime.
    [CreateAssetMenu(menuName = "Marte/Build Models")]
    public class BuildModels : ScriptableObject
    {
        [Serializable]
        public class Entry
        {
            public string model;
            public GameObject prefab;
        }

        public List<Entry> entries = new List<Entry>();

        Dictionary<string, GameObject> byModel;

        public GameObject Get(string model)
        {
            if (byModel == null)
            {
                byModel = new Dictionary<string, GameObject>();
                foreach (var e in entries) if (e.prefab != null) byModel[e.model] = e.prefab;
            }
            return model != null && byModel.TryGetValue(model, out var p) ? p : null;
        }

        /// <summary>Connection points of the modular pieces (D21): children named Socket_A..D or Socket_N/S/E/W.</summary>
        public static bool IsConnector(string name) =>
            name.Length == 8 && name.StartsWith("Socket_") && "ABCDNSEW".IndexOf(name[7]) >= 0;

        /// <summary>Tube ports of the factory machines (D35/D36): In_N (blue, entry) and Out_N (orange, exit).</summary>
        public static bool IsPort(string name) =>
            (name.StartsWith("In_") && name.Length == 4 || name.StartsWith("Out_") && name.Length == 5) && char.IsDigit(name[name.Length - 1]);

        /// <summary>The socket axis that points away from the piece (robust to the FBX axis conversion; data-made ports
        /// have no rotation of their own, so this picks the piece axis closest to "away from the origin").</summary>
        public static Vector3 Outward(Transform socket, Transform piece)
        {
            Vector3 away = socket.position - piece.position;
            Vector3 best = socket.up;
            float bestDot = float.MinValue;
            foreach (var v in new[] { socket.right, -socket.right, socket.up, -socket.up, socket.forward, -socket.forward })
            {
                float d = Vector3.Dot(v, away);
                if (d > bestDot) { bestDot = d; best = v; }
            }
            return best;
        }

        /// <summary>Makes the model's ports match Data/buildings.json "ports" (the simulation links tubes by the data, D36):
        /// a missing port becomes an empty child; one in a different place is moved there with a warning (model and data
        /// disagree — fix one of them). `holder` = the object with position + yaw, model inside it.</summary>
        public static void SyncPorts(GameObject holder, Marte.Simulation.BuildingDef def)
        {
            if (def.Ports.Count == 0) return;
            var children = holder.GetComponentsInChildren<Transform>(true);
            foreach (var p in def.Ports)
            {
                Transform t = null;
                foreach (var c in children) if (c.name == p.Name) { t = c; break; }
                if (t == null)
                {
                    t = new GameObject(p.Name).transform;
                    t.SetParent(holder.transform, false);
                }
                // Data is in the holder's space at scale 1 (sim ignores the model scale).
                Vector3 want = holder.transform.TransformPoint(new Vector3(p.X, p.Y, p.Z) / 1000f / Mathf.Max(holder.transform.localScale.x, 1e-4f));
                if (Vector3.Distance(t.position, want) > 0.05f && t.parent != holder.transform)
                    Debug.LogWarning($"[Marte] {def.Id}: port {p.Name} of the model is {Vector3.Distance(t.position, want):0.00} m away from Data/buildings.json — using the data.");
                t.position = want;
            }
        }
    }
}
