using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Forearm tablet (D18), full-screen in the MVP: Tab opens/closes, Esc closes. The inventory page shows the local
    // player's slots from the simulation and moves stacks through commands (click a slot, then another).
    // F2 gives test items until hand collection exists.
    [RequireComponent(typeof(UIDocument))]
    public class TabletController : MonoBehaviour
    {
        [SerializeField] SimulationHost host;
        [SerializeField] Marte.Player.FirstPersonController playerController;
        [SerializeField] Marte.Player.FirstPersonArms arms;

        // The screen opens once the forearm is up (D18: raise the arm, look, the tablet fills the view).
        const float ShowScreenAt = 0.9f;
        bool wantOpen;

        static readonly string[] Pages = { "inventario", "mapa", "traje", "construcao" };

        VisualElement tablet;
        VisualElement grid;
        Label detail;
        readonly List<VisualElement> slots = new List<VisualElement>();
        readonly Dictionary<string, Button> tabs = new Dictionary<string, Button>();
        readonly Dictionary<string, VisualElement> pages = new Dictionary<string, VisualElement>();
        int selected = -1;

        public bool IsOpen { get; private set; }

        void OnEnable()
        {
            var root = GetComponent<UIDocument>().rootVisualElement;
            tablet = root.Q("tablet");
            grid = root.Q("inv-grid");
            detail = root.Q<Label>("inv-detail");
            foreach (var page in Pages)
            {
                var tab = root.Q<Button>("tab-" + page);
                tab.clicked += () => ShowPage(page);
                tabs[page] = tab;
                pages[page] = root.Q("page-" + page);
            }
            ShowPage("inventario");
            SetOpen(false);
            if (host != null) host.StateChanged += Refresh;
        }

        void OnDisable()
        {
            if (host != null) host.StateChanged -= Refresh;
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard == null) return;
            if (keyboard.tabKey.wasPressedThisFrame) Request(!wantOpen);
            else if (wantOpen && keyboard.escapeKey.wasPressedThisFrame) Request(false);
            if (wantOpen && !IsOpen && (arms == null || arms.TabletRaise >= ShowScreenAt)) SetOpen(true);
            if (keyboard.f2Key.wasPressedThisFrame) GiveTestItems();
        }

        // Tab: raise the arm first (input locked right away); the screen follows in SetOpen.
        void Request(bool open)
        {
            wantOpen = open;
            if (arms != null) arms.ShowTablet = open;
            if (playerController != null) playerController.InputEnabled = !open;
            if (!open) SetOpen(false);
        }

        void SetOpen(bool open)
        {
            IsOpen = open;
            tablet.EnableInClassList("tablet--open", open);
            selected = -1;
            if (playerController != null) playerController.InputEnabled = !open;
            var markers = FindFirstObjectByType<Marte.World.LandmarkMarkers>();
            if (markers != null) markers.LabelsHidden = open;
            Marte.Player.FirstPersonController.LockCursor(!open);
            if (open) Refresh();
        }

        void ShowPage(string name)
        {
            foreach (var page in Pages)
            {
                tabs[page].EnableInClassList("tab--active", page == name);
                pages[page].EnableInClassList("page--active", page == name);
            }
        }

        void Refresh()
        {
            if (host == null || host.World == null) return;
            var inventory = host.LocalPlayer.Inventory;
            while (slots.Count < inventory.Length) slots.Add(CreateSlot(slots.Count));

            for (int i = 0; i < slots.Count; i++)
            {
                var s = inventory[i];
                var element = slots[i];
                element.Q<Label>("slot-name").text = s.Empty ? "" : host.Data.Items[s.Item].Name;
                element.Q<Label>("slot-count").text = s.Empty ? "" : s.Count.ToString();
                element.EnableInClassList("slot--selected", i == selected);
            }

            if (selected >= 0 && !inventory[selected].Empty)
            {
                var s = inventory[selected];
                var item = host.Data.Items[s.Item];
                detail.text = $"{item.Name}: {s.Count} neste espaço (pilha até {item.Stack}) · {Inventory.CountOf(inventory, s.Item)} no total";
            }
            else
            {
                int used = 0;
                foreach (var s in inventory) if (!s.Empty) used++;
                detail.text = $"{used} de {inventory.Length} espaços ocupados";
            }
        }

        VisualElement CreateSlot(int index)
        {
            var slot = new VisualElement();
            slot.AddToClassList("slot");
            var name = new Label { name = "slot-name" };
            name.AddToClassList("slot-name");
            var count = new Label { name = "slot-count" };
            count.AddToClassList("slot-count");
            slot.Add(name);
            slot.Add(count);
            slot.RegisterCallback<ClickEvent>(_ => OnSlotClicked(index));
            grid.Add(slot);
            return slot;
        }

        void OnSlotClicked(int index)
        {
            var inventory = host.LocalPlayer.Inventory;
            if (selected < 0)
            {
                if (!inventory[index].Empty) selected = index;
            }
            else
            {
                if (index != selected) host.Apply(Command.MoveSlot(host.LocalPlayerId, selected, index));
                selected = -1;
            }
            Refresh();
        }

        void GiveTestItems()
        {
            if (host == null) return;
            int id = host.LocalPlayerId;
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("iron_ore"), 30));
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("martian_soil"), 20));
            host.Apply(Command.GiveItems(id, host.Data.ItemIndex("iron_ingot"), 8));
        }
    }
}
