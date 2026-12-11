using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    public enum SuitTool { Collector, Builder, Dismantle, Cable }

    // Suit toolbar (D24, layout of the D40): vertical bar on the RIGHT edge, 4 slots — 1 Coletor, 2 Projetor de
    // construção, 3 Desmontar, 4 Cabo de energia (with the cable count from the inventory). Keys 1–4 or the mouse wheel
    // (the wheel still rotates the hologram while a plan is being placed). PAD style: translucent navy, cyan outline,
    // active slot in cyan with its name beside it. Styles in Tablet.uss (.toolbar, .tool…).
    // No scene edit: installs itself (with CableViews and CableTool) after the scene loads when there is a SimulationHost.
    // The item bar of 8 at the bottom (version B, D42) is ItemBar.cs, installed together with this one.
    public class ToolBar : MonoBehaviour
    {
        const float DismantleReach = 12f;
        static readonly string[] Names = { "Coletor", "Projetor de construção", "Desmontar", "Cabo de energia" };
        static readonly string[] Glyphs = { "laser", "build", "drill", "energy" };

        public static SuitTool Active { get; private set; } = SuitTool.Collector;

        SimulationHost host;
        BuildMode build;
        CollectorTool collector;
        TabletController tablet;
        CableTool cableTool;
        CableViews cables;
        Marte.Player.FirstPersonArms arms;
        Marte.Player.FirstPersonController controller;
        Transform cam;
        readonly VisualElement[] slots = new VisualElement[4];
        Label count, hint, actionLabel;
        BuildingDef lastPlan;

        /// <summary>On foot, PAD closed, mouse captured: the tools take input.</summary>
        public bool Playing { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            if (FindFirstObjectByType<SimulationHost>() == null || FindFirstObjectByType<ToolBar>() != null) return;
            var go = new GameObject("SuitTools");
            go.AddComponent<CableViews>();
            go.AddComponent<ToolBar>();
            go.AddComponent<CableTool>();
            go.AddComponent<ItemBar>();
        }

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            build = FindFirstObjectByType<BuildMode>();
            collector = FindFirstObjectByType<CollectorTool>();
            tablet = FindFirstObjectByType<TabletController>();
            arms = FindFirstObjectByType<Marte.Player.FirstPersonArms>();
            controller = FindFirstObjectByType<Marte.Player.FirstPersonController>();
            cableTool = GetComponent<CableTool>();
            cables = GetComponent<CableViews>();
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc == null) return;
            var root = doc.rootVisualElement.Q("root") ?? doc.rootVisualElement;
            actionLabel = root.Q<Label>("hud-action");
            hint = new Label { name = "hud-tool", pickingMode = PickingMode.Ignore };
            hint.AddToClassList("hud-tool");
            root.Add(hint);
            var barEl = new VisualElement { name = "toolbar", pickingMode = PickingMode.Ignore };
            barEl.AddToClassList("toolbar");
            for (int i = 0; i < slots.Length; i++)
            {
                var slot = new VisualElement { pickingMode = PickingMode.Ignore };
                slot.AddToClassList("tool");
                var glyph = new VisualElement { pickingMode = PickingMode.Ignore };
                glyph.AddToClassList("glyph");
                glyph.AddToClassList("glyph--" + Glyphs[i]);
                slot.Add(glyph);
                var key = new Label((i + 1).ToString()) { pickingMode = PickingMode.Ignore };
                key.AddToClassList("tool-key");
                slot.Add(key);
                var name = new Label(Names[i]) { pickingMode = PickingMode.Ignore };
                name.AddToClassList("tool-name");
                slot.Add(name);
                if ((SuitTool)i == SuitTool.Cable)
                {
                    count = new Label("0") { pickingMode = PickingMode.Ignore };
                    count.AddToClassList("tool-count");
                    slot.Add(count);
                }
                slots[i] = slot;
                barEl.Add(slot);
            }
            root.Add(barEl);
            Select(SuitTool.Collector);
        }

        void Update()
        {
            if (host == null || host.World == null || slots[0] == null) return;
            var data = host.Data;
            count.text = Inventory.CountOf(host.LocalPlayer.Inventory, data.ItemIndex(data.Power.Cable.Item)).ToString();

            var keyboard = Keyboard.current;
            var mouse = Mouse.current;
            Playing = keyboard != null && mouse != null && (tablet == null || !tablet.IsOpen)
                && UnityEngine.Cursor.lockState == CursorLockMode.Locked
                && (controller == null || (controller.InputEnabled && controller.enabled));
            if (BuildMode.IsActive)
            {
                lastPlan = build.Current;
                if (Active != SuitTool.Builder) Select(SuitTool.Builder);   // the PAD started a plan
            }
            if (!Playing) return;

            if (keyboard.digit1Key.wasPressedThisFrame) Select(SuitTool.Collector);
            if (keyboard.digit2Key.wasPressedThisFrame) Select(SuitTool.Builder);
            if (keyboard.digit3Key.wasPressedThisFrame) Select(SuitTool.Dismantle);
            if (keyboard.digit4Key.wasPressedThisFrame) Select(SuitTool.Cable);
            float wheel = mouse.scroll.ReadValue().y;
            if (wheel != 0f && !BuildMode.IsActive) Select((SuitTool)(((int)Active + (wheel < 0f ? 1 : 3)) % 4));

            if (Active == SuitTool.Builder)
                SetHint(BuildMode.IsActive ? "" : lastPlan != null ? $"Projetor: 2 retoma {lastPlan.Name} · Tab → Construção: outra planta"
                                                                   : "Projetor de construção: Tab → Construção para escolher a planta");
            if (Active == SuitTool.Dismantle) UpdateDismantle(mouse);
        }

        // Tool 3: the aimed cable (D40) or structure goes away on click; the material comes back (D24).
        void UpdateDismantle(Mouse mouse)
        {
            if (cam == null) cam = Camera.main != null ? Camera.main.transform : null;
            if (cam == null) return;
            var ray = new Ray(cam.position, cam.forward);
            bool hit = Physics.Raycast(ray, out var rh, DismantleReach, ~0, QueryTriggerInteraction.Ignore);
            int cable = cables != null ? cables.Aim(ray, hit ? rh.distance : DismantleReach, out _) : 0;
            if (cable != 0)
            {
                var c = host.World.GetCable(cable);
                SetHint($"Cabo de energia ({c?.Items ?? 0} cabos) — clique: remover (os cabos voltam)");
                if (mouse.leftButton.wasPressedThisFrame) host.Apply(Command.RemoveCable(host.LocalPlayerId, cable));
                return;
            }
            var view = hit ? rh.collider.GetComponentInParent<StructureView>() : null;
            var st = view != null ? host.World.GetStructure(view.Id) : null;
            if (st == null) { SetHint("Desmontar: mire numa construção ou num cabo"); return; }
            SetHint($"{host.Data.CatalogById[st.Def].Name} — clique: desmontar (o material e os cabos voltam)");
            if (mouse.leftButton.wasPressedThisFrame) host.Apply(Command.RemoveStructure(host.LocalPlayerId, st.Id));
        }

        void Select(SuitTool tool)
        {
            if (tool != SuitTool.Builder && build != null && BuildMode.IsActive) build.End();
            if (tool != SuitTool.Cable && cableTool != null) cableTool.Cancel();
            if (tool != SuitTool.Collector && Active == SuitTool.Collector && host != null && host.World != null)
            {
                host.Apply(Command.StopCollect(host.LocalPlayerId));
                if (actionLabel != null) actionLabel.text = "";
            }
            if (collector != null) collector.enabled = tool == SuitTool.Collector;   // the laser only in slot 1
            if (arms != null && tool != SuitTool.Collector) arms.ToolHidden = true;  // CollectorTool shows it again
            // Projetor: lembra a última planta (D24) — 2 de novo retoma (clicar só constrói depois, no BuildMode).
            if (tool == SuitTool.Builder && build != null && !BuildMode.IsActive && lastPlan != null) build.Begin(lastPlan);
            Active = tool;
            for (int i = 0; i < slots.Length; i++) slots[i]?.EnableInClassList("tool--active", i == (int)tool);
            SetHint("");
        }

        public void SetHint(string text)
        {
            if (hint != null && hint.text != text) hint.text = text;
        }
    }
}
