using UnityEngine;

namespace Marte.Game
{
    using Marte.Simulation;

    // A working machine seen from outside (D36, D22, D4): the StatusLight shows the machine state — green working,
    // amber (pulsing) waiting for input / output full / partial power, red without power — and a rate hologram floats
    // above it ("30/min Lingote de ferro"), at the model's RatePanel when it has one. Added by StructureViews.
    public class MachineView : MonoBehaviour
    {
        static readonly Color Green = new Color(0.25f, 1f, 0.45f), Amber = new Color(1f, 0.76f, 0.28f), Red = new Color(0.9f, 0.28f, 0.3f);
        static readonly Color Cyan = new Color(0.55f, 0.95f, 1f);

        SimulationHost host;
        StructureView view;
        Material status;
        Material[] instanced;
        TextMesh holo;
        Transform holoRoot;
        string lastText;

        /// <summary>Machines with a state light and hologram (extractor, recipe machines, Fabricador).</summary>
        public static bool Handles(GameData data, string def) =>
            data.CatalogById.TryGetValue(def, out var b) && (b.Produces || b.Machine == MachineKind.Fabricator);

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            if (host == null || view == null) { enabled = false; return; }
            Transform panel = null;
            foreach (var t in GetComponentsInChildren<Transform>())
            {
                if (t.name == "StatusLight" && t.TryGetComponent<Renderer>(out var r))
                {
                    instanced = r.materials;
                    foreach (var m in instanced) if (m.name.StartsWith("M_Status")) status = m;
                }
                if (t.name == "RatePanel") panel = t;
            }
            holoRoot = new GameObject("RateHologram").transform;
            holoRoot.SetParent(transform, false);
            if (panel != null) holoRoot.position = panel.position + Vector3.up * 0.45f;
            else
            {
                var bounds = new Bounds(transform.position, Vector3.zero);
                foreach (var r in GetComponentsInChildren<Renderer>()) bounds.Encapsulate(r.bounds);
                holoRoot.position = new Vector3(bounds.center.x, bounds.max.y + 0.6f, bounds.center.z);
            }
            holo = holoRoot.gameObject.AddComponent<TextMesh>();
            holo.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            holo.GetComponent<MeshRenderer>().sharedMaterial = holo.font.material;
            holo.anchor = TextAnchor.MiddleCenter;
            holo.alignment = TextAlignment.Center;
            holo.fontSize = 48;
            holo.characterSize = 0.035f;
            holo.color = Cyan;
        }

        void Update()
        {
            var st = host.World.GetStructure(view.Id);
            if (st == null) return;
            Color c = st.State switch
            {
                MachineState.Working => Green,
                MachineState.NoPower => Red,
                _ => Amber * (0.6f + 0.4f * Mathf.Sin(Time.time * 8f)),
            };
            if (status != null)
            {
                status.SetColor("_BaseColor", c);
                status.SetColor("_EmissionColor", c * 4f);
            }
            string text = Text(st);
            if (text != lastText) { holo.text = text; lastText = text; }
            var cam = Camera.main;
            if (cam != null) holoRoot.rotation = Quaternion.LookRotation(holoRoot.position - cam.transform.position, Vector3.up);
        }

        string Text(Structure st)
        {
            var w = host.World;
            string state = MachinePanel.StateText(st.State);
            if (host.Data.CatalogById[st.Def].Machine == MachineKind.Fabricator)
                return w.FabricatorLot(st, out var f, out int pieces, out int done, out _, out _)
                    ? $"{host.Data.Items[host.Data.ItemIndex(f.Output)].Name} {done}/{pieces}\n{state}" : state;
            var r = w.MachineRecipe(st);
            if (r == null) return state;
            string name = host.Data.Items[host.Data.ItemIndex(r.Output)].Name;
            return st.State == MachineState.Working || st.State == MachineState.LowPower
                ? $"{w.MachineRatePerMinute(st):0.#}/min {name}" : $"{name}\n{state}";
        }

        void OnDestroy()
        {
            if (instanced != null) foreach (var m in instanced) Destroy(m);
        }
    }
}
