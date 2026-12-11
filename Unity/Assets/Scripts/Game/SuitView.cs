using System.Collections.Generic;
using Marte.Simulation;
using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    // Suit battery (Caio 11/12/2026): tells the simulation when the player is inside a pressurized piece (there the suit
    // doesn't drain) and shows the charge at the bottom left; amber below 25%, red below 10% or empty (laser stops).
    // Indoors = a pressurized piece right above the camera (roof check). Added by SimulationHost.
    public class SuitView : MonoBehaviour
    {
        static readonly HashSet<string> Pressurized = new HashSet<string>
        {
            "base_module", "corridor_short", "corridor_long", "corridor_windows", "corridor_ramp",
            "hub_l", "hub_t", "hub_x", "regolith_habitat", "airlock",
        };

        SimulationHost host;
        Label label;
        bool indoors;
        float nextProbe;

        void Start()
        {
            host = GetComponent<SimulationHost>();
            var doc = FindFirstObjectByType<UIDocument>();
            if (host == null || doc == null) { enabled = false; return; }
            label = new Label { pickingMode = PickingMode.Ignore };
            label.style.position = Position.Absolute;
            label.style.left = 24; label.style.bottom = 20;
            label.style.fontSize = 15;
            label.style.unityFontStyleAndWeight = FontStyle.Bold;
            doc.rootVisualElement.Add(label);
        }

        void Update()
        {
            var p = host.LocalPlayer;
            if (p == null) return;
            if (Time.time >= nextProbe)
            {
                nextProbe = Time.time + 0.25f;
                bool now = Probe();
                if (now != indoors) { indoors = now; host.Apply(Command.SetPlayerIndoors(p.Id, now)); }
            }
            double k = host.World.SuitCharge01(p);
            if (p.SuitDock >= 0) { label.text = $"Traje na estação — {k * 100:0}%"; label.style.color = new Color(0.6f, 0.9f, 1f); return; }
            label.text = k <= 0 ? "⚠ Traje sem bateria — laser desligado" : $"Traje {k * 100:0}%{(indoors ? " · dentro" : "")}";
            label.style.color = k < 0.10 ? new Color(1f, 0.35f, 0.3f) : k < 0.25 ? new Color(1f, 0.75f, 0.25f) : new Color(0.85f, 0.95f, 1f);
        }

        bool Probe()
        {
            var cam = Camera.main;
            if (cam == null) return indoors;
            foreach (var hit in Physics.RaycastAll(cam.transform.position, Vector3.up, 12f, ~0, QueryTriggerInteraction.Ignore))
            {
                var view = hit.collider.GetComponentInParent<StructureView>();
                if (view == null || !Pressurized.Contains(view.Def)) continue;
                if (view.Def != "airlock") return true;
                var st = host.World.GetStructure(view.Id);
                if (st != null && st.Air == AirlockState.Pressurized) return true;
            }
            return false;
        }

        void OnDestroy() => label?.RemoveFromHierarchy();
    }
}
