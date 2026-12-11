using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // Piles of items on the ground (simulation ItemDrop, one per cell: dismantled machines, discarded slots — D36).
    // Shown as a small crate at the cell centre on the terrain; aim + E picks it up (BuildMode → PickUpDrop).
    // Lives on the StructureViews root (local position = true map position). Added by StructureViews at runtime.
    // ponytail: one crate per pile at the cell centre (cell = 4 m); real item models / exact spot when piles matter more.
    public class DropViews : MonoBehaviour
    {
        SimulationHost host;
        readonly Dictionary<int, GameObject> views = new Dictionary<int, GameObject>();
        Material material;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            if (host == null) { enabled = false; return; }
            material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            material.SetColor("_BaseColor", new Color(1f, 0.62f, 0.2f));   // orange = "pick me up" (D22 accent)
            host.StateChanged += Sync;
            Sync();
        }

        void OnDestroy()
        {
            if (host != null) host.StateChanged -= Sync;
        }

        void Sync()
        {
            var alive = new HashSet<int>();
            foreach (var d in host.World.Drops)
            {
                alive.Add(d.Id);
                if (!views.TryGetValue(d.Id, out var go)) views[d.Id] = go = Make(d);
                go.GetComponent<DropView>().Summary = Summary(d);
            }
            foreach (var id in views.Keys.Where(id => !alive.Contains(id)).ToList())
            {
                Destroy(views[id]);
                views.Remove(id);
            }
        }

        GameObject Make(ItemDrop d)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "Pile_" + d.Id;
            go.transform.SetParent(transform, false);
            go.transform.localScale = new Vector3(0.6f, 0.4f, 0.6f);
            go.GetComponent<Renderer>().sharedMaterial = material;
            Vector3 c = SimGrid.CellCenter(d.X, d.Y);
            // Terrain height under the cell centre: ray down in world space (FloatingOrigin shifts the root).
            Vector3 top = transform.TransformPoint(c + Vector3.up * 2000f);
            float y = Physics.Raycast(top, Vector3.down, out var hit, 4000f, ~0, QueryTriggerInteraction.Ignore)
                ? transform.InverseTransformPoint(hit.point).y : 0f;
            go.transform.localPosition = new Vector3(c.x, y + 0.2f, c.z);
            go.AddComponent<DropView>().Id = d.Id;
            return go;
        }

        string Summary(ItemDrop d)
        {
            var parts = new List<string>();
            for (int i = 0; i < d.Items.Length; i++) if (d.Items[i] > 0) parts.Add($"{d.Items[i]} {host.Data.Items[i].Name}");
            return string.Join(", ", parts);
        }
    }

    public class DropView : MonoBehaviour
    {
        public int Id;
        public string Summary = "";
    }
}
