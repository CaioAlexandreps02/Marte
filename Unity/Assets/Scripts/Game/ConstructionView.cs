using System.Collections.Generic;
using Marte.Simulation;
using UnityEngine;

namespace Marte.Game
{
    // Construction being assembled by the hand laser (D41, Subnautica style): the whole piece shows as a cyan hologram
    // and the real piece grows from the bottom up with the simulated progress (Marte/Printing shader, cyan hot band at
    // the cut). When the simulation finishes it, the real materials come back and this goes away.
    public class ConstructionView : MonoBehaviour
    {
        static readonly Color Cyan = new Color(0.25f, 0.85f, 1f, 0.22f);

        SimulationHost host;
        StructureView view;
        readonly List<(Renderer r, Material[] original)> swapped = new List<(Renderer, Material[])>();
        readonly List<Material> printing = new List<Material>();
        readonly List<GameObject> ghosts = new List<GameObject>();
        Material holo;
        float bottom, top;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            var st = host != null && view != null ? host.World.GetStructure(view.Id) : null;
            var shader = Shader.Find("Marte/Printing");
            if (st == null || st.BuildLeft == 0 || shader == null) { Destroy(this); return; }

            holo = BuildMode.Hologram(Cyan);
            bool first = true;
            var b = new Bounds();
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                if (!(r is MeshRenderer) || !r.TryGetComponent<MeshFilter>(out var mf)) continue;
                if (first) { b = r.bounds; first = false; } else b.Encapsulate(r.bounds);
                var ghost = new GameObject("BuildHologram");
                ghost.transform.SetParent(r.transform, false);
                ghost.AddComponent<MeshFilter>().sharedMesh = mf.sharedMesh;
                var gr = ghost.AddComponent<MeshRenderer>();
                var gm = new Material[mf.sharedMesh.subMeshCount];
                for (int i = 0; i < gm.Length; i++) gm[i] = holo;
                gr.sharedMaterials = gm;
                gr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                ghosts.Add(ghost);

                var src = r.sharedMaterials;
                var mats = new Material[src.Length];
                for (int i = 0; i < src.Length; i++)
                {
                    var m = new Material(shader);
                    if (src[i] != null && src[i].HasProperty("_BaseColor")) m.SetColor("_BaseColor", src[i].GetColor("_BaseColor"));
                    if (src[i] != null && src[i].HasProperty("_BaseMap")) m.SetTexture("_BaseMap", src[i].GetTexture("_BaseMap"));
                    m.SetColor("_HotColor", new Color(0.6f, 2.6f, 3.4f));
                    m.SetColor("_InfillColor", new Color(0.3f, 1.3f, 1.8f));
                    m.SetFloat("_GlowHeight", 0.15f);
                    mats[i] = m;
                    printing.Add(m);
                }
                swapped.Add((r, src));
                r.sharedMaterials = mats;
            }
            bottom = b.min.y; top = b.max.y;
            Apply(st);
        }

        void Update()
        {
            var st = host.World.GetStructure(view.Id);
            if (st == null) return;
            if (st.BuildLeft == 0) { Finish(); return; }
            Apply(st);
        }

        void Apply(Structure st)
        {
            float y = Mathf.Lerp(bottom, top, (float)host.World.BuildProgress(st));
            foreach (var m in printing) m.SetFloat("_CutY", y);
        }

        void Finish()
        {
            foreach (var (r, original) in swapped) if (r != null) r.sharedMaterials = original;
            swapped.Clear();
            Destroy(this);
        }

        void OnDestroy()
        {
            foreach (var (r, original) in swapped) if (r != null) r.sharedMaterials = original;
            foreach (var g in ghosts) if (g != null) Destroy(g);
            foreach (var m in printing) Destroy(m);
            if (holo != null) Destroy(holo);
        }
    }
}
