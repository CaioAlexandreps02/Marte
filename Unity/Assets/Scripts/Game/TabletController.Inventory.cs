using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Inventário (D20): grid = the simulation's inventory (24/30/36 slots), 6 columns. Drag moves/swaps/merges (MoveSlot),
    // right click splits into the first empty slot (SplitSlot), dropping outside the PAD screen drops on the ground
    // (DropSlot at the player's cell), "Ordenar" sends SortInventory. Dropping on the item bar at the bottom (ItemBar,
    // D42) points that bar slot to the item type (SetHotbarSlot); the inventory does not change.
    public partial class TabletController
    {
        const int Columns = 6;
        const float DragThreshold = 6f;

        VisualElement invGrid, dragGhost;
        Label invCount;
        readonly List<VisualElement> slots = new List<VisualElement>();
        int dragFrom = -1, dropTarget = -1, hoverSlot = -1;
        bool dragging;
        Vector2 dragStart;
        ItemBar itemBar;

        void SetupInventory()
        {
            invGrid = root.Q("inv-grid");
            invCount = root.Q<Label>("inv-count");
            dragGhost = root.Q("drag-ghost");
            dragGhost.AddToClassList("item-icon");
            root.Q<Button>("inv-sort").clicked += () => Send(Command.SortInventory(host.LocalPlayerId));
        }

        void RefreshInventory()
        {
            var inv = host.LocalPlayer.Inventory;
            if (slots.Count != inv.Length) RebuildSlots(inv.Length);
            int used = 0;
            for (int i = 0; i < inv.Length; i++)
            {
                var s = inv[i];
                var e = slots[i];
                e.EnableInClassList("slot--empty", s.Empty);
                e.Q("mark").style.display = s.Empty ? DisplayStyle.Flex : DisplayStyle.None;
                foreach (var part in new[] { e.Q("icon"), e.Q("count"), e.Q("bar") })
                    part.style.display = s.Empty ? DisplayStyle.None : DisplayStyle.Flex;
                if (s.Empty) continue;
                used++;
                var def = host.Data.Items[s.Item];
                SetVariant(e.Q("icon"), "item--", def.Id);
                SetVariant(e.Q("bar"), "cat--", def.Category);
                e.Q<Label>("count").text = s.Count.ToString();
            }
            invCount.text = $"{used}/{inv.Length}";
        }

        void RebuildSlots(int count)
        {
            EndDrag();
            invGrid.Clear();
            slots.Clear();
            int rows = (count + Columns - 1) / Columns;
            float size = rows <= 4 ? 118f : rows == 5 ? 108f : 96f;   // 6 rows still fit the screen at 1080p
            invGrid.style.width = Columns * (size + 10f);
            for (int i = 0; i < count; i++)
            {
                int index = i;
                var slot = Element("slot", invGrid);
                slot.userData = index;
                slot.style.width = size;
                slot.style.height = size;
                Element("slot-empty-mark", slot).name = "mark";
                var icon = Element("item-icon", slot);
                icon.name = "icon";
                Text("", "slot-count", slot).name = "count";
                Element("slot-bar", slot).name = "bar";
                foreach (var child in slot.Children()) child.pickingMode = PickingMode.Ignore;

                slot.RegisterCallback<PointerDownEvent>(evt => OnSlotPointerDown(evt, index));
                slot.RegisterCallback<PointerMoveEvent>(evt => OnSlotPointerMove(evt, index));
                slot.RegisterCallback<PointerUpEvent>(OnSlotPointerUp);
                slot.RegisterCallback<PointerCaptureOutEvent>(_ => EndDrag());
                slot.RegisterCallback<PointerEnterEvent>(evt => { hoverSlot = index; ShowSlotTooltip(index, evt.position); });
                slot.RegisterCallback<PointerLeaveEvent>(_ => { if (hoverSlot == index) { hoverSlot = -1; HideTooltip(); } });
                slots.Add(slot);
            }
        }

        void ShowSlotTooltip(int index, Vector2 position)
        {
            var inv = host.LocalPlayer.Inventory;
            if (dragFrom >= 0 || index >= inv.Length || inv[index].Empty) return;
            var s = inv[index];
            var def = host.Data.Items[s.Item];
            string body = $"{s.Count} neste espaço · {Inventory.CountOf(inv, s.Item)} no total · pilha até {def.Stack}";
            if (def.Description != "") body += "\n" + def.Description;
            if (def.UsedIn != "") body += "\nUsado em: " + def.UsedIn;
            ShowTooltip(def.Name, body, position);
        }

        void OnSlotPointerDown(PointerDownEvent evt, int index)
        {
            var inv = host.LocalPlayer.Inventory;
            if (index >= inv.Length || inv[index].Empty) return;
            evt.StopPropagation();
            if (evt.button == 1)
            {
                SplitToFirstEmpty(index);
                return;
            }
            if (evt.button != 0) return;
            dragFrom = index;
            dragging = false;
            dragStart = evt.position;
            slots[index].CapturePointer(evt.pointerId);
        }

        void OnSlotPointerMove(PointerMoveEvent evt, int index)
        {
            Vector2 p = evt.position;
            if (dragFrom < 0)
            {
                if (hoverSlot == index && tooltip.style.display == DisplayStyle.Flex) MoveTooltip(p);
                return;
            }
            if (!dragging)
            {
                if ((p - dragStart).sqrMagnitude < DragThreshold * DragThreshold) return;
                dragging = true;
                HideTooltip();
                slots[dragFrom].AddToClassList("slot--drag-source");
                SetVariant(dragGhost, "item--", host.Data.Items[host.LocalPlayer.Inventory[dragFrom].Item].Id);
                if (dragGhost.parent != root) root.Add(dragGhost);   // above the item bar, which sits after the PAD
                dragGhost.BringToFront();
                dragGhost.style.display = DisplayStyle.Flex;
            }
            dragGhost.style.left = p.x - 42f;
            dragGhost.style.top = p.y - 42f;
            SetDropTarget(SlotAt(p));
        }

        void OnSlotPointerUp(PointerUpEvent evt)
        {
            if (dragFrom < 0) return;
            int from = dragFrom;
            bool wasDragging = dragging;
            Vector2 p = evt.position;
            EndDrag();
            if (slots[from].HasPointerCapture(evt.pointerId)) slots[from].ReleasePointer(evt.pointerId);
            if (!wasDragging) return;

            int to = SlotAt(p);
            if (itemBar == null) itemBar = FindFirstObjectByType<ItemBar>();
            int bar = itemBar != null ? itemBar.SlotAt(p) : -1;
            if (to >= 0) { if (to != from) Send(Command.MoveSlot(host.LocalPlayerId, from, to)); }
            else if (bar >= 0) Send(Command.SetHotbarSlot(host.LocalPlayerId, bar, host.LocalPlayer.Inventory[from].Item));
            else if (!pad.worldBound.Contains(p)) DropOnGround(from);
        }

        void EndDrag()
        {
            if (dragFrom >= 0 && dragFrom < slots.Count) slots[dragFrom].RemoveFromClassList("slot--drag-source");
            dragFrom = -1;
            dragging = false;
            if (dragGhost != null) dragGhost.style.display = DisplayStyle.None;
            SetDropTarget(-1);
        }

        void SetDropTarget(int index)
        {
            if (dropTarget >= 0 && dropTarget < slots.Count) slots[dropTarget].RemoveFromClassList("slot--drop-target");
            dropTarget = index;
            if (index >= 0 && index != dragFrom) slots[index].AddToClassList("slot--drop-target");
        }

        int SlotAt(Vector2 panelPosition)
        {
            for (var e = root.panel.Pick(panelPosition); e != null; e = e.parent)
                if (e.userData is int index && e.ClassListContains("slot")) return index;
            return -1;
        }

        void SplitToFirstEmpty(int index)
        {
            var inv = host.LocalPlayer.Inventory;
            int empty = System.Array.FindIndex(inv, s => s.Empty);
            if (empty < 0) ShowToast("Sem espaço vazio para dividir a pilha");
            else Send(Command.SplitSlot(host.LocalPlayerId, index, empty));
        }

        void DropOnGround(int index)
        {
            if (playerController == null) return;
            var s = host.LocalPlayer.Inventory[index];
            string what = $"{s.Count}× {host.Data.Items[s.Item].Name}";
            host.SyncPlayerCell(Marte.World.FloatingOrigin.ToTrueWorld(playerController.transform.position));
            // ponytail: the pile only exists in the simulation (ItemDrop); no 3D pile or pick-up key yet.
            if (Send(Command.DropSlot(host.LocalPlayerId, index))) ShowToast(what + " descartado no chão");
        }
    }
}
