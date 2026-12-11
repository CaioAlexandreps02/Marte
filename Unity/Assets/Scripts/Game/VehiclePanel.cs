using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Vehicle screens (D39), built in code inside the PAD's UIDocument like MachinePanel (same Tablet.uss classes):
    // - Mechanic bench (look at the garage's MechanicBench + E, BuildMode): the vehicles parked in that garage, each
    //   with name, health and battery bars and a "Consertar" button showing the cost (RepairVehicle).
    // - Trunk (behind a vehicle + E, RoverView): the vehicle's grid next to the player's inventory. Click a stack in
    //   the trunk = take it (TrunkTake); click a stack in the inventory = put it in (TrunkPut).
    // E or Esc closes. Added by StructureViews at runtime (no scene edit). Reads the simulation, sends commands (D5).
    public class VehiclePanel : MonoBehaviour
    {
        public static VehiclePanel Instance { get; private set; }

        static readonly Dictionary<string, string> Messages = new Dictionary<string, string>
        {
            ["missing_items"] = "Faltam itens no inventário",
            ["not_in_garage"] = "O veículo não está na garagem",
            ["not_damaged"] = "Já está inteiro",
            ["trunk_full"] = "Porta-malas cheio",
            ["inventory_full"] = "Inventário cheio",
        };

        SimulationHost host;
        Marte.Player.FirstPersonController controller;
        VisualElement panel, body;
        Label title, message;
        int garageId = -1, vehicleId = -1;   // bench → garageId; trunk → vehicleId
        int closedFrame = -1;
        int openedFrame = -1;   // the E that opened the panel must not close it in the same frame (Update order)
        string signature;
        readonly List<VisualElement> trunkSlots = new List<VisualElement>(), invSlots = new List<VisualElement>();

        const float SlotSize = 54f;   // 7 per 450 px column (slot margin 5 px)

        public bool IsOpen { get; private set; }

        void Awake() => Instance = this;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            controller = FindFirstObjectByType<Marte.Player.FirstPersonController>();
            var doc = FindFirstObjectByType<UIDocument>();
            if (host == null || doc == null) { enabled = false; return; }
            var root = doc.rootVisualElement.Q("root") ?? doc.rootVisualElement;

            panel = Element("machine-panel", root);
            panel.style.display = DisplayStyle.None;
            title = Text("", "h2", Element("row", panel));
            body = Element("", panel);
            var bottom = Element("row machine-row", panel);
            Element("spacer", bottom);
            var close = new Button(Close);
            close.AddToClassList("control");
            Text("Fechar (E)", "control-text", close);
            bottom.Add(close);
            message = Text("", "muted small", panel);

            host.Ticked += Refresh;
            host.StateChanged += Refresh;
        }

        void OnDestroy()
        {
            if (host != null) { host.Ticked -= Refresh; host.StateChanged -= Refresh; }
            if (Instance == this) Instance = null;
        }

        public void OpenBench(int garage) => Open(garage, -1, 640f, 230f);
        public void OpenTrunk(int vehicle) => Open(-1, vehicle, 1000f, 290f);

        void Open(int garage, int vehicle, float width, float halfHeight)
        {
            if (panel == null || Time.frameCount == closedFrame) return;
            garageId = garage;
            vehicleId = vehicle;
            signature = null;
            message.text = "";
            panel.style.width = width;
            panel.style.marginLeft = -width / 2f;
            panel.style.marginTop = -halfHeight;
            panel.style.display = DisplayStyle.Flex;
            IsOpen = true;
            openedFrame = Time.frameCount;
            if (controller != null) controller.InputEnabled = false;
            Marte.Player.FirstPersonController.LockCursor(false);
            Refresh();
        }

        public void Close()
        {
            if (!IsOpen) return;
            panel.style.display = DisplayStyle.None;
            IsOpen = false;
            closedFrame = Time.frameCount;
            if (controller != null) controller.InputEnabled = true;
            Marte.Player.FirstPersonController.LockCursor(true);
        }

        void Update()
        {
            var k = Keyboard.current;
            if (!IsOpen || k == null) return;
            if (Time.frameCount != closedFrame && Time.frameCount != openedFrame && (k.eKey.wasPressedThisFrame || k.escapeKey.wasPressedThisFrame)) Close();
        }

        void Refresh()
        {
            if (!IsOpen) return;
            if (garageId >= 0) RefreshBench();
            else RefreshTrunk();
        }

        // ---------------------------------------------------------------- mechanic bench

        void RefreshBench()
        {
            var w = host.World;
            var garage = w.GetStructure(garageId);
            if (garage == null) { Close(); return; }
            title.text = "Bancada de mecânico — vida dos veículos";
            var vehicles = w.VehiclesIn(garage).ToList();
            string sig = "b" + string.Join(",", vehicles.Select(v => v.Id));
            if (sig != signature)
            {
                signature = sig;
                body.Clear();
                if (vehicles.Count == 0) Text("Nenhum veículo estacionado nesta garagem.", "muted machine-label", body);
                foreach (var v in vehicles) BenchRow(v.Id);
            }
            var inv = host.LocalPlayer.Inventory;
            int row = 0;
            foreach (var v in vehicles)
            {
                var e = body[row++];
                SetMeter(e.Q("health"), v.Health / 1000f, $"Vida {v.Health / 10}%{(v.Health <= 0 ? " · " + RoverView.BrokenText : "")}");
                SetMeter(e.Q("battery"), w.ChargePercent(v) / 100f, $"Bateria {w.ChargePercent(v)}%");
                var button = e.Q<Button>();
                var cost = w.RepairCost(v);
                var parts = new List<string>();
                for (int i = 0; i < cost.Length; i++)
                    if (cost[i] > 0) parts.Add($"{cost[i]} {host.Data.Items[i].Name} (tem {Inventory.CountOf(inv, i)})");
                bool damaged = v.Health < World.FullHealth;
                button.SetEnabled(damaged);
                button.Q<Label>().text = damaged ? "Consertar — " + string.Join(" · ", parts) : "Inteiro";
            }
        }

        void BenchRow(int id)
        {
            var row = Element("machine-row", body);
            var st = host.World.GetStructure(id);
            Text(host.Data.CatalogById.TryGetValue(st.Def, out var b) ? b.Name : st.Def, "data", row);
            Meter(row, "health");
            Meter(row, "battery");
            var repair = new Button(() => Send(Command.RepairVehicle(host.LocalPlayerId, id)));
            repair.AddToClassList("control");
            repair.AddToClassList("control--primary");
            Text("", "control-text", repair);
            row.Add(repair);
        }

        static void Meter(VisualElement parent, string name)
        {
            var holder = Element("", parent);
            holder.name = name;
            Text("", "muted small", holder);
            Element("meter-fill", Element("meter", holder));
        }

        static void SetMeter(VisualElement holder, float value, string text)
        {
            holder.Q<Label>().text = text;
            var fill = holder.Q(className: "meter-fill");
            fill.style.width = Length.Percent(Mathf.Clamp01(value) * 100f);
            // Amber when low (no red: red is the alert colour, D22).
            fill.style.backgroundColor = value < 0.3f ? new StyleColor(new Color(1f, 0.76f, 0.28f)) : new StyleColor(StyleKeyword.Null);
        }

        // ---------------------------------------------------------------- trunk

        void RefreshTrunk()
        {
            var st = host.World.GetStructure(vehicleId);
            if (st == null) { Close(); return; }   // dismantled meanwhile (the trunk fell on the ground)
            var inv = host.LocalPlayer.Inventory;
            string sig = $"t{st.Trunk.Length},{inv.Length}";
            if (sig != signature)
            {
                signature = sig;
                body.Clear();
                var cols = Element("row", body);
                cols.style.alignItems = Align.FlexStart;
                var left = Element("", cols);
                left.style.width = 450;
                var right = Element("", cols);
                right.style.width = 450;
                right.style.marginLeft = 40;
                Text("", "muted small machine-label", left).name = "trunk-label";
                Text("Inventário — clique: pôr no porta-malas", "muted small machine-label", right);
                Grid(Element("machine-slots", left), trunkSlots, st.Trunk.Length, i => Command.TrunkTake(host.LocalPlayerId, vehicleId, i));
                Grid(Element("machine-slots", right), invSlots, inv.Length, i => Command.TrunkPut(host.LocalPlayerId, vehicleId, i));
            }
            string name = host.Data.CatalogById.TryGetValue(st.Def, out var b) ? b.Name : st.Def;
            title.text = $"Porta-malas — {name}";
            body.Q<Label>("trunk-label").text = $"Porta-malas ({st.Trunk.Count(s => !s.Empty)}/{st.Trunk.Length}) — clique: tirar para o inventário";
            Fill(trunkSlots, st.Trunk);
            Fill(invSlots, inv);
        }

        void Grid(VisualElement parent, List<VisualElement> list, int count, System.Func<int, Command> onClick)
        {
            list.Clear();
            for (int i = 0; i < count; i++)
            {
                int index = i;
                var slot = Element("slot", parent);
                slot.style.width = slot.style.height = SlotSize;
                Element("item-icon", slot).pickingMode = PickingMode.Ignore;
                Text("", "slot-count", slot);
                slot.RegisterCallback<PointerDownEvent>(_ => Send(onClick(index)));
                list.Add(slot);
            }
        }

        void Fill(List<VisualElement> list, Slot[] slots)
        {
            for (int i = 0; i < list.Count && i < slots.Length; i++)
            {
                var e = list[i];
                var s = slots[i];
                var icon = e.Q(className: "item-icon");
                icon.ClearClassList();
                icon.AddToClassList("item-icon");
                icon.style.display = s.Empty ? DisplayStyle.None : DisplayStyle.Flex;
                e.Q<Label>().text = s.Empty ? "" : s.Count.ToString();
                e.EnableInClassList("slot--empty", s.Empty);
                e.tooltip = s.Empty ? "" : host.Data.Items[s.Item].Name;
                if (!s.Empty) icon.AddToClassList("item--" + host.Data.Items[s.Item].Id);
            }
        }

        // ---------------------------------------------------------------- helpers

        void Send(Command c)
        {
            var result = host.Apply(c);
            message.text = result.Ok ? "" : result.Reason != null && Messages.TryGetValue(result.Reason, out var t) ? t : "Ação não permitida";
        }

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
    }
}
