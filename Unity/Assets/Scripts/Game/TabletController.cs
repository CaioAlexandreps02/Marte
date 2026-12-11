using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // PAD — forearm tablet (D18; visual approved in D20: design/prototipos/pad/pad.html).
    // Tab opens/closes with a short zoom from the forearm (USS transition, Tablet.uss), Esc closes, 1–4 switch tabs.
    // One partial file per tab: Inventory, Suit, Map, Build. The UI only reads the simulation and sends commands (D5).
    // The astronaut raises the left forearm while the zoom plays (FirstPersonArms). F2 gives test items.
    [RequireComponent(typeof(UIDocument))]
    public partial class TabletController : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] Marte.Player.FirstPersonController playerController;
        [SerializeField] Marte.Player.FirstPersonArms arms;
        [SerializeField] Waypoint waypoint;
        [SerializeField] BuildMode buildMode;

        const long AnimationMs = 350;   // keep in sync with the .housing transition in Tablet.uss
        static readonly string[] Pages = { "inventario", "traje", "mapa", "construcao" };

        // Player-facing text for command rejections (CommandResult.Reason).
        static readonly Dictionary<string, string> Messages = new Dictionary<string, string>
        {
            ["nothing_to_split"] = "Pilha pequena demais para dividir",
            ["slot_not_empty"] = "O espaço de destino não está vazio",
            ["player_position_unknown"] = "Posição do jogador desconhecida",
            ["no_cargo_module"] = "Nenhum módulo de carga no inventário",
            ["extra_slots_not_empty"] = "Esvazie a última fileira do inventário para tirar o módulo",
            ["inventory_full"] = "Inventário cheio: sem espaço para guardar o módulo",
            ["already_scanned"] = "Setor já varrido",
            ["scan_busy"] = "Fila do satélite cheia",
            ["already_queued"] = "Setor já está na fila do satélite",
            ["missing_items"] = "Faltam materiais no inventário",
            ["locked"] = "Requer pesquisa",
            ["needs_deposit"] = "O extrator precisa ficar sobre um depósito",
            ["deposit_taken"] = "Esse depósito já tem um extrator",
        };

        VisualElement root, tablet, pad, tooltip, toast;
        Label tooltipTitle, tooltipBody, toastText;
        readonly Dictionary<string, VisualElement> tabs = new Dictionary<string, VisualElement>();
        readonly Dictionary<string, VisualElement> pages = new Dictionary<string, VisualElement>();
        string currentPage;
        IVisualElementScheduledItem toastTimer;
        bool built;

        public bool IsOpen { get; private set; }

        void OnEnable()
        {
            if (host != null) { host.StateChanged += Refresh; host.Ticked += OnTicked; }
        }

        void OnDisable()
        {
            if (host != null) { host.StateChanged -= Refresh; host.Ticked -= OnTicked; }
        }

        // Start, not OnEnable: SimulationHost.Awake (which loads Data) may run after this object's OnEnable.
        void Start()
        {
            if (host == null || host.World == null) { Debug.LogError("[Marte] TabletController needs the SimulationHost."); return; }
            root = GetComponent<UIDocument>().rootVisualElement;
            tablet = root.Q("tablet");
            pad = root.Q("pad");
            tooltip = root.Q("tooltip");
            tooltipTitle = root.Q<Label>("tooltip-title");
            tooltipBody = root.Q<Label>("tooltip-body");
            toast = root.Q("toast");
            toastText = root.Q<Label>("toast-text");
            foreach (var page in Pages)
            {
                var tab = root.Q("tab-" + page);
                tab.RegisterCallback<ClickEvent>(_ => ShowPage(page));
                tabs[page] = tab;
                pages[page] = root.Q("page-" + page);
            }
            SetupInventory();
            SetupSuit();
            SetupMap();
            SetupBuild();
            built = true;
            ShowPage("inventario");
            tablet.style.display = DisplayStyle.None;
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard == null || !built) return;
            if (keyboard.tabKey.wasPressedThisFrame)
            {
                if (buildMode != null && BuildMode.IsActive) buildMode.End();
                SetOpen(!IsOpen);
            }
            else if (IsOpen && keyboard.escapeKey.wasPressedThisFrame) SetOpen(false);
            if (IsOpen)
            {
                if (keyboard.digit1Key.wasPressedThisFrame) ShowPage(Pages[0]);
                if (keyboard.digit2Key.wasPressedThisFrame) ShowPage(Pages[1]);
                if (keyboard.digit3Key.wasPressedThisFrame) ShowPage(Pages[2]);
                if (keyboard.digit4Key.wasPressedThisFrame) ShowPage(Pages[3]);
                if (currentPage == "mapa") UpdatePlayerOnMap();
            }
            if (keyboard.f2Key.wasPressedThisFrame) { if (keyboard.shiftKey.isPressed) GiveMaterialSamples(); else GiveTestItems(); }
        }

        void SetOpen(bool open)
        {
            IsOpen = open;
            if (arms != null) arms.ShowTablet = open;
            EndDrag();
            HideTooltip();
            if (playerController != null) playerController.InputEnabled = !open;
            var markers = FindFirstObjectByType<Marte.World.LandmarkMarkers>();
            if (markers != null) markers.LabelsHidden = open;
            Marte.Player.FirstPersonController.LockCursor(!open);

            if (open)
            {
                tablet.style.display = DisplayStyle.Flex;
                Refresh();
                // A moment later, so the closed pose is resolved first and the zoom transition actually plays.
                tablet.schedule.Execute(() => { if (IsOpen) tablet.AddToClassList("tablet--open"); }).StartingIn(20);
            }
            else
            {
                tablet.RemoveFromClassList("tablet--open");
                tablet.schedule.Execute(() => { if (!IsOpen) tablet.style.display = DisplayStyle.None; }).StartingIn(AnimationMs + 30);
            }
        }

        void ShowPage(string name)
        {
            currentPage = name;
            HideTooltip();
            foreach (var page in Pages)
            {
                tabs[page].EnableInClassList("tab--active", page == name);
                pages[page].EnableInClassList("page--active", page == name);
            }
            Refresh();
        }

        void Refresh()
        {
            if (!built || !IsOpen) return;
            RefreshInventory();
            RefreshSuit();
            RefreshMap();
            RefreshBuild();
            RefreshFabricator();
        }

        void OnTicked()
        {
            if (built && IsOpen && currentPage == "mapa") TickMap();
            if (built && IsOpen && currentPage == "construcao") TickFabricator();
        }

        /// <summary>Sends a command; a rejection shows a short message instead of failing silently.</summary>
        bool Send(Command command)
        {
            var result = host.Apply(command);
            if (!result.Ok) ShowToast(result.Reason != null && Messages.TryGetValue(result.Reason, out var text) ? text : "Ação não permitida");
            return result.Ok;
        }

        // ---- Tooltip and toast ----

        void ShowTooltip(string title, string body, Vector2 panelPosition)
        {
            tooltipTitle.text = title;
            tooltipBody.text = body;
            tooltipBody.style.display = string.IsNullOrEmpty(body) ? DisplayStyle.None : DisplayStyle.Flex;
            tooltip.style.display = DisplayStyle.Flex;
            MoveTooltip(panelPosition);
        }

        void MoveTooltip(Vector2 p)
        {
            float x = p.x + 18f, y = p.y + 18f;
            if (x + 300f > tablet.layout.width) x = p.x - 308f;
            if (y + 150f > tablet.layout.height) y = p.y - 150f;
            tooltip.style.left = x;
            tooltip.style.top = y;
        }

        void HideTooltip()
        {
            if (tooltip != null) tooltip.style.display = DisplayStyle.None;
        }

        void ShowToast(string text)
        {
            toastText.text = text;
            toast.style.display = DisplayStyle.Flex;
            toastTimer?.Pause();
            toastTimer = toast.schedule.Execute(() => toast.style.display = DisplayStyle.None).StartingIn(2600);
        }

        // ---- Small element helpers ----

        static VisualElement Element(string classes, VisualElement parent)
        {
            var e = new VisualElement();
            foreach (var c in classes.Split(' ')) if (c.Length > 0) e.AddToClassList(c);
            parent?.Add(e);
            return e;
        }

        static Label Text(string text, string classes, VisualElement parent)
        {
            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            foreach (var c in classes.Split(' ')) if (c.Length > 0) label.AddToClassList(c);
            parent?.Add(label);
            return label;
        }

        static VisualElement Glyph(string name, VisualElement parent)
        {
            var g = Element("glyph glyph--" + name, parent);
            g.pickingMode = PickingMode.Ignore;
            return g;
        }

        /// <summary>Swaps a "prefix + value" class (e.g. item--iron_ore), remembering the previous one in userData.</summary>
        static void SetVariant(VisualElement e, string prefix, string value)
        {
            if (e.userData is string old) e.RemoveFromClassList(old);
            string cls = prefix + value;
            e.AddToClassList(cls);
            e.userData = cls;
        }

        void GiveTestItems()
        {
            if (host == null || host.World == null) return;
            int id = host.LocalPlayerId;
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("iron_ore"), 30));
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("martian_soil"), 20));
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("iron_ingot"), 8));
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("iron_plate"), 20));
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("concrete"), 20));
            if (host.Data.CargoModuleItem >= 0) host.Apply(Command.GiveItems(id, host.Data.CargoModuleItem, 1));
        }

        // Shift+F2: 5 of each material from design/materiais (to check the inventory icons).
        void GiveMaterialSamples()
        {
            if (host == null || host.World == null) return;
            foreach (var item in new[] { "silica", "basalt", "ice", "gypsum", "white_stone", "olivine", "serpentine", "carbonate",
                "apatite", "heavy_sand", "fluorite", "iron_nickel", "samples", "co2", "nitrogen", "hydrogen", "catalyst", "seeds",
                "nuclear_fuel", "polymers" })
                host.Apply(Command.GiveItems(host.LocalPlayerId, host.Data.ItemIndex(item), 5));
        }
    }
}
