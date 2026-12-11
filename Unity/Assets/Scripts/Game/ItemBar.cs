using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Item bar (D42, version B — design/prototipos/hud-barra/hud_B.jpg): 8 slots at the bottom centre, PAD style like the
    // ToolBar. Each slot POINTS to an item type (Player.Hotbar in the simulation, so it goes in the save), Subnautica
    // style: it shows the icon and the TOTAL count of that item in the inventory; at 0 the slot stays, dimmed.
    // Keys 5 6 7 8 9 0 - = select a slot and show the item name above the bar for ~2 s. The active tool is still the one
    // on the right (ToolBar): for now this bar is only a shortcut.
    // Assign: drag an item from the PAD grid onto a slot (TabletController.OnSlotPointerUp → SlotAt). With the PAD open,
    // drag a slot onto another to swap, or off the bar to clear it. Styles in Tablet.uss (.hotbar…).
    public class ItemBar : MonoBehaviour
    {
        public static readonly string[] KeyNames = { "5", "6", "7", "8", "9", "0", "-", "=" };
        static readonly Key[] Keys = { Key.Digit5, Key.Digit6, Key.Digit7, Key.Digit8, Key.Digit9, Key.Digit0, Key.Minus, Key.Equals };
        const float NameSeconds = 2f;

        /// <summary>Selected slot (-1 = none). UI state only; the assignment itself lives in Player.Hotbar.</summary>
        public static int Selected { get; private set; } = -1;

        SimulationHost host;
        ToolBar tools;
        readonly VisualElement[] slots = new VisualElement[Player.HotbarSlots];
        readonly VisualElement[] icons = new VisualElement[Player.HotbarSlots];
        readonly Label[] counts = new Label[Player.HotbarSlots];
        Label nameLabel;
        float nameUntil;
        int dragFrom = -1;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            tools = GetComponent<ToolBar>();
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc == null || host == null) return;
            var root = doc.rootVisualElement.Q("root") ?? doc.rootVisualElement;
            var bar = new VisualElement { name = "hotbar", pickingMode = PickingMode.Ignore };
            bar.AddToClassList("hotbar");
            nameLabel = new Label { pickingMode = PickingMode.Ignore };
            nameLabel.AddToClassList("hotbar-name");
            bar.Add(nameLabel);
            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.AddToClassList("hotbar-row");
            bar.Add(row);
            for (int i = 0; i < slots.Length; i++)
            {
                int index = i;
                var slot = new VisualElement { userData = index };   // pickable: drop target while the PAD is open
                slot.AddToClassList("hotbar-slot");
                icons[i] = new VisualElement { pickingMode = PickingMode.Ignore };
                icons[i].AddToClassList("item-icon");
                slot.Add(icons[i]);
                var key = new Label(KeyNames[i]) { pickingMode = PickingMode.Ignore };
                key.AddToClassList("tool-key");
                slot.Add(key);
                counts[i] = new Label { pickingMode = PickingMode.Ignore };
                counts[i].AddToClassList("tool-count");
                slot.Add(counts[i]);
                slot.RegisterCallback<PointerDownEvent>(evt => OnPointerDown(evt, index));
                slot.RegisterCallback<PointerUpEvent>(OnPointerUp);
                slot.RegisterCallback<PointerCaptureOutEvent>(_ => EndDrag());
                slots[i] = slot;
                row.Add(slot);
            }
            root.Add(bar);   // after the PAD (tablet) in the tree: stays on top, visible and droppable with the PAD open
        }

        void Update()
        {
            if (host == null || host.World == null || slots[0] == null) return;
            var player = host.LocalPlayer;
            for (int i = 0; i < slots.Length; i++)
            {
                int item = player.Hotbar[i];
                int n = item >= 0 ? Inventory.CountOf(player.Inventory, item) : 0;
                slots[i].EnableInClassList("hotbar-slot--empty", item < 0);
                slots[i].EnableInClassList("hotbar-slot--zero", item >= 0 && n == 0);
                icons[i].style.display = item >= 0 ? DisplayStyle.Flex : DisplayStyle.None;
                if (item >= 0) SetVariant(icons[i], "item--" + host.Data.Items[item].Id);
                string text = item >= 0 ? n.ToString() : "";
                if (counts[i].text != text) counts[i].text = text;
            }
            nameLabel.style.display = Time.unscaledTime < nameUntil ? DisplayStyle.Flex : DisplayStyle.None;

            var keyboard = Keyboard.current;
            if (keyboard == null || tools == null || !tools.Playing) return;
            for (int i = 0; i < Keys.Length; i++)
                if (keyboard[Keys[i]].wasPressedThisFrame) Select(i);
        }

        void Select(int index)
        {
            Selected = index;
            for (int i = 0; i < slots.Length; i++) slots[i].EnableInClassList("hotbar-slot--active", i == index);
            int item = host.LocalPlayer.Hotbar[index];
            nameLabel.text = item >= 0 ? host.Data.Items[item].Name : "Vazio — arraste um item do PAD (Tab) para cá";
            nameUntil = Time.unscaledTime + NameSeconds;
            // ponytail: selecting does not use the item yet (no consumables). When they exist, use the selected item here
            // (e.g. a UseItem command on left click while Selected >= 0) instead of only showing its name.
        }

        /// <summary>Hotbar slot under a panel position (-1 = none). TabletController drops PAD items here.</summary>
        public int SlotAt(Vector2 panelPosition)
        {
            for (int i = 0; i < slots.Length; i++)
                if (slots[i] != null && slots[i].worldBound.Contains(panelPosition)) return i;
            return -1;
        }

        // Only reachable with the cursor free (PAD open): while playing the cursor is locked.
        void OnPointerDown(PointerDownEvent evt, int index)
        {
            if (evt.button != 0 || host.LocalPlayer.Hotbar[index] < 0) return;
            evt.StopPropagation();
            dragFrom = index;
            slots[index].AddToClassList("hotbar-slot--drag");
            slots[index].CapturePointer(evt.pointerId);
        }

        void OnPointerUp(PointerUpEvent evt)
        {
            if (dragFrom < 0) return;
            int from = dragFrom;
            if (slots[from].HasPointerCapture(evt.pointerId)) slots[from].ReleasePointer(evt.pointerId);
            EndDrag();
            int to = SlotAt(evt.position);
            if (to == from) return;
            var bar = host.LocalPlayer.Hotbar;
            int moved = bar[from], other = to >= 0 ? bar[to] : -1;
            if (to >= 0) host.Apply(Command.SetHotbarSlot(host.LocalPlayerId, to, moved));   // swap
            host.Apply(Command.SetHotbarSlot(host.LocalPlayerId, from, other));               // off the bar: clear
        }

        void EndDrag()
        {
            if (dragFrom >= 0) slots[dragFrom].RemoveFromClassList("hotbar-slot--drag");
            dragFrom = -1;
        }

        static void SetVariant(VisualElement e, string cls)
        {
            if (e.userData is string old) { if (old == cls) return; e.RemoveFromClassList(old); }
            e.AddToClassList(cls);
            e.userData = cls;
        }
    }
}
