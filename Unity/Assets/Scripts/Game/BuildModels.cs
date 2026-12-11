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
    }
}
