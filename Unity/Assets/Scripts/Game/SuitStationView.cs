using Marte.Simulation;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    // Suit station (Caio 11/12/2026): next to it, inside the base, [E] hangs the suit to charge from the grid and [E]
    // again puts it back on. Uses the hud-airlock line like the bed and the garage (never both at once).
    // ponytail: the suit doesn't show on the stand yet; a suit mesh on the hanger when the station model gets one.
    public class SuitStationView : MonoBehaviour
    {
        const float Range = 2.5f;

        SimulationHost host;
        StructureView view;
        Label hud;
        string hudText = "";

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            view = GetComponent<StructureView>();
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc == null || host == null || view == null) { enabled = false; return; }
            hud = doc.rootVisualElement.Q<Label>("hud-airlock");
        }

        void Update()
        {
            var cam = Camera.main;
            var p = host.LocalPlayer;
            bool near = cam != null && p != null && Vector3.Distance(cam.transform.position, transform.position) < Range + 1f;
            if (!near) { SetHud(""); return; }
            var st = host.World.GetStructure(view.Id);
            int pct = (int)(host.World.SuitCharge01(p) * 100);
            bool mine = p.SuitDock == view.Id;
            if (mine)
                SetHud(st != null && st.Power <= 0 && pct < 100 ? $"Traje {pct}% — sem energia na rede · [E] Vestir" : $"Traje carregando {pct}% · [E] Vestir");
            else if (p.SuitDock >= 0) { SetHud("Estação do traje — seu traje está em outra estação"); return; }
            else SetHud($"[E] Pendurar o traje para carregar ({pct}%)");
            var kb = Keyboard.current;
            if (kb == null || !kb.eKey.wasPressedThisFrame) return;
            var r = host.Apply(mine ? Command.WearSuit(p.Id) : Command.DockSuit(p.Id, view.Id));
            if (!r.Ok) SetHud(r.Reason == "not_indoors" ? "Só dá para tirar o traje dentro da base" : r.Reason == "station_taken" ? "Estação ocupada" : r.Reason);
        }

        void SetHud(string text)
        {
            if (hud == null || text == hudText) return;
            if (text != "" || hud.text == hudText) hud.text = text;
            hudText = text;
        }

        void OnDestroy() { if (hud != null && hud.text == hudText) hud.text = ""; }
    }
}
