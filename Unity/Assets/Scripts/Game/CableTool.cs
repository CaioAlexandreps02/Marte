using UnityEngine;
using UnityEngine.InputSystem;

namespace Marte.Game
{
    using Marte.Simulation;

    // Suit tool 4 "Cabo de energia" (D40): aim at a piece with a power socket (Data/power.json) and click → a provisional
    // cable hangs from its socket to the crosshair, green when in reach and the inventory has enough cable, amber when
    // not, with the length and how many cables it will spend (the simulation's own count: World.CableError). Click the
    // second piece → ConnectCable. Right click cancels.
    public class CableTool : MonoBehaviour
    {
        const float Reach = 30f;

        SimulationHost host;
        CableViews cables;
        ToolBar bar;
        Transform cam;
        LineRenderer preview;
        Material okMaterial, badMaterial;
        int from;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            cables = FindFirstObjectByType<CableViews>();
            bar = GetComponent<ToolBar>();
            okMaterial = BuildMode.Hologram(new Color(0.3f, 0.95f, 0.45f, 0.8f));
            badMaterial = BuildMode.Hologram(new Color(1f, 0.76f, 0.28f, 0.8f));   // amber (#FFC247), never red
            preview = CableViews.NewLine("CablePreview", okMaterial, 0.05f);
            preview.enabled = false;
        }

        public void Cancel()
        {
            from = 0;
            if (preview != null) preview.enabled = false;
        }

        void Update()
        {
            if (host == null || host.World == null || cables == null || ToolBar.Active != SuitTool.Cable || !bar.Playing)
            {
                if (from != 0 && ToolBar.Active != SuitTool.Cable) Cancel();
                return;
            }
            if (cam == null) cam = Camera.main != null ? Camera.main.transform : null;
            var mouse = Mouse.current;
            if (cam == null || mouse == null) return;

            var w = host.World;
            var data = host.Data;
            int have = Inventory.CountOf(host.LocalPlayer.Inventory, data.ItemIndex(data.Power.Cable.Item));
            StructureView aimed = null;
            bool hit = Physics.Raycast(cam.position, cam.forward, out var rh, Reach, ~0, QueryTriggerInteraction.Ignore);
            if (hit) aimed = rh.collider.GetComponentInParent<StructureView>();
            var aimedSt = aimed != null ? w.GetStructure(aimed.Id) : null;
            bool socket = aimedSt != null && aimedSt.BuildLeft == 0 && w.HasSocket(aimedSt.Def);
            string aimedName = aimedSt != null ? data.CatalogById[aimedSt.Def].Name : "";

            if (from == 0)
            {
                preview.enabled = false;
                bar.SetHint(socket ? $"{aimedName} — clique: puxar cabo daqui ({have} cabos)"
                    : aimedSt != null ? $"{aimedName} não tem tomada"
                    : $"Cabo de energia: mire numa peça com tomada ({have} cabos no inventário)");
                if (socket && mouse.leftButton.wasPressedThisFrame) from = aimedSt.Id;
                return;
            }

            var fromSt = w.GetStructure(from);
            var start = cables.SocketPoint(from);
            if (fromSt == null || !start.HasValue) { Cancel(); return; }
            if (mouse.rightButton.wasPressedThisFrame) { Cancel(); bar.SetHint(""); return; }

            bool target = socket && aimedSt.Id != from;
            Vector3 end;
            string error;
            int items;
            float meters;
            if (target)
            {
                end = cables.SocketPoint(aimedSt.Id) ?? rh.point;
                error = w.CableError(host.LocalPlayerId, from, aimedSt.Id, out items);
                meters = Marte.Simulation.World.CableLengthMm(fromSt, aimedSt) / 1000f;
            }
            else
            {
                end = hit ? rh.point : cam.position + cam.forward * Reach;
                meters = Vector3.Distance(start.Value, end);
                items = w.CableItemsFor((long)(meters * 1000f));
                error = meters * 1000f > data.Power.CableReachMm(fromSt.Def, fromSt.Def) ? "too_far"
                    : !w.FreeBuild && have < items ? "missing_items" : null;
            }
            preview.enabled = true;
            preview.sharedMaterial = error == null ? okMaterial : badMaterial;
            CableViews.Catenary(preview, start.Value, end);
            string what = target ? $" até {aimedName}" : "";
            bar.SetHint($"Cabo{what}: {meters:0.0} m · {items} cabos ({have} no inventário){Explain(error, fromSt, aimedSt, items - have)}\n" +
                        (target ? "Clique: ligar" : "Clique na outra peça com tomada") + " · Botão direito: cancelar");
            if (target && error == null && mouse.leftButton.wasPressedThisFrame)
            {
                if (host.Apply(Command.ConnectCable(host.LocalPlayerId, from, aimedSt.Id)).Ok) Cancel();
            }
        }

        string Explain(string error, Structure a, Structure b, int lack)
        {
            switch (error)
            {
                case null: return "";
                case "too_far":
                    long mm = host.Data.Power.CableReachMm(a.Def, b != null && host.Data.Power.ById.ContainsKey(b.Def) ? b.Def : a.Def);
                    return $" — longe demais (máx. {mm / 1000f:0.#} m)";
                case "missing_items": return $" — faltam {lack} cabos";
                case "socket_full": return " — tomada cheia";
                case "already_connected": return " — já estão ligadas";
                default: return $" — {error}";
            }
        }
    }
}
