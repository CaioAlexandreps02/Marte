using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Machine panel (D36): look at a machine + E (BuildMode) opens it; E or Esc closes. Built in code inside the
    // PAD's UIDocument (same Tablet.uss look, classes .machine-panel*). Shows the recipe (button cycles through the
    // allowed ones), the input and output stocks with item icons, a progress bar, the rate per minute and the state.
    // Input slot: left click = put from the inventory (up to one stack), right click = take back. Output slot: click =
    // take. Upgrade button = kit de melhoria (D37). Fabricador: its tray (take) and the current lot; orders go via the PAD.
    // Added by StructureViews at runtime (no scene edit). The UI only reads the simulation and sends commands (D5).
    public class MachinePanel : MonoBehaviour
    {
        public static MachinePanel Instance { get; private set; }

        static readonly Dictionary<string, string> Messages = new Dictionary<string, string>
        {
            ["machine_full"] = "Entrada da máquina cheia",
            ["item_not_accepted"] = "A receita atual não usa esse item",
            ["missing_items"] = "Não tem no inventário",
            ["inventory_full"] = "Inventário cheio",
            ["stock_empty"] = "Vazio",
            ["max_tier"] = "Já está no nível máximo",
            ["invalid_recipe"] = "Receita inválida",
        };

        SimulationHost host;
        Marte.Player.FirstPersonController controller;
        VisualElement panel, inputs, outputs;
        Label title, state, recipe, rate, message, inputLabel;
        VisualElement fill;
        Button recipeButton, upgradeButton;
        int machineId;
        int closedFrame = -1;
        int openedFrame = -1;   // the E that opened the panel must not close it in the same frame (Update order)
        string signature;

        public bool IsOpen { get; private set; }

        public static bool CanOpen(GameData data, string def) =>
            data.CatalogById.TryGetValue(def, out var b) && (b.Produces || b.Machine == MachineKind.Storage || b.Machine == MachineKind.Fabricator);

        public static string StateText(MachineState s) => s switch
        {
            MachineState.Working => "Trabalhando",
            MachineState.NoInput => "Sem entrada",
            MachineState.OutputFull => "Saída cheia",
            MachineState.LowPower => "Energia parcial",
            _ => "Sem energia",
        };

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
            var head = Element("row", panel);
            title = Text("", "h2", head);
            Element("spacer", head);
            state = Text("", "machine-state", head);

            var recipeRow = Element("row machine-row", panel);
            recipe = Text("", "data", recipeRow);
            Element("spacer", recipeRow);
            recipeButton = new Button(NextRecipe);
            recipeButton.AddToClassList("control");
            Text("Trocar receita", "control-text", recipeButton);
            recipeRow.Add(recipeButton);

            var meter = Element("meter", panel);
            fill = Element("meter-fill", meter);
            rate = Text("", "muted", panel);

            inputLabel = Text("Entrada — clique: pôr do inventário · botão direito: tirar", "muted small machine-label", panel);
            inputs = Element("machine-slots", panel);
            Text("Saída — clique: tirar para o inventário", "muted small machine-label", panel);
            outputs = Element("machine-slots", panel);

            var bottom = Element("row machine-row", panel);
            upgradeButton = new Button(() => Send(Command.UpgradeMachine(host.LocalPlayerId, machineId)));
            upgradeButton.AddToClassList("control");
            upgradeButton.AddToClassList("control--primary");
            Text("", "control-text", upgradeButton);
            bottom.Add(upgradeButton);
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

        public void Open(int id)
        {
            if (panel == null || Time.frameCount == closedFrame) return;
            machineId = id;
            signature = null;
            message.text = "";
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
            var st = host.World.GetStructure(machineId);
            if (st == null) { Close(); return; }   // dismantled meanwhile
            var data = host.Data;
            var def = data.CatalogById[st.Def];
            var w = host.World;
            bool fab = def.Machine == MachineKind.Fabricator, storage = def.Machine == MachineKind.Storage;

            title.text = def.Tiers.Count > 1 ? $"{def.Name}  Mk{st.Tier}" : def.Name;
            state.text = storage ? "" : StateText(st.State);
            state.EnableInClassList("machine-state--ok", st.State == MachineState.Working);
            state.EnableInClassList("machine-state--off", st.State == MachineState.NoPower);

            var r = w.MachineRecipe(st);
            recipeButton.style.display = def.Machine == MachineKind.Crafter && def.Recipes.Count > 1 ? DisplayStyle.Flex : DisplayStyle.None;
            double progress = 0;
            if (fab && w.FabricatorLot(st, out var f, out int pieces, out int done, out _, out double lot))
            {
                recipe.text = $"Imprimindo {data.Items[data.ItemIndex(f.Output)].Name}: {done}/{pieces} no lote · {st.Jobs.Count} pedido(s) na fila";
                progress = lot;
                rate.text = "Pedidos pelo PAD (Tab → Construção → Fabricador)";
            }
            else if (fab) { recipe.text = "Fila vazia"; rate.text = "Pedidos pelo PAD (Tab → Construção → Fabricador)"; }
            else if (storage) { recipe.text = $"{st.In.Sum()} / {def.InputCap} itens"; rate.text = ""; progress = st.In.Sum() / (double)def.InputCap; }
            else
            {
                recipe.text = r == null ? "Sem receita" : RecipeText(r);
                progress = w.MachineProgress(st);
                rate.text = $"{w.MachineRatePerMinute(st):0.#} /min · energia {st.Power / 10}% · velocidade do nível {w.TierPercent(st)}%";
            }
            fill.style.width = Length.Percent((float)(progress * 100));

            bool canUpgrade = def.UpgradeItem != "" && st.Tier < def.Tiers.Count;
            upgradeButton.style.display = canUpgrade ? DisplayStyle.Flex : DisplayStyle.None;
            if (canUpgrade)
            {
                int kit = data.ItemIndex(def.UpgradeItem);
                upgradeButton.Q<Label>().text = $"Melhorar para Mk{st.Tier + 1} (1 {data.Items[kit].Name}, tem {Inventory.CountOf(host.LocalPlayer.Inventory, kit)})";
            }

            // Slots: rebuilt only when the list of items (not the counts) changes.
            var inItems = new List<int>();
            if (!storage && !fab)
            {
                if (r != null && r.InputCount > 0) inItems.Add(data.ItemIndex(r.Input));
                for (int i = 0; i < st.In.Length; i++) if (st.In[i] > 0 && !inItems.Contains(i)) inItems.Add(i);
            }
            var outItems = new List<int>();
            var outStock = storage ? st.In : st.Out;
            if (r != null && !storage) outItems.Add(data.ItemIndex(r.Output));
            for (int i = 0; i < outStock.Length; i++) if (outStock[i] > 0 && !outItems.Contains(i)) outItems.Add(i);
            inputLabel.style.display = inputs.style.display =
                inItems.Count > 0 ? DisplayStyle.Flex : DisplayStyle.None;

            string sig = string.Join(",", inItems) + "|" + string.Join(",", outItems);
            if (sig != signature)
            {
                signature = sig;
                inputs.Clear();
                outputs.Clear();
                foreach (var it in inItems) Slot(inputs, it, true, storage);
                foreach (var it in outItems) Slot(outputs, it, false, storage);
            }
            int k = 0;
            foreach (var it in inItems) inputs[k++].Q<Label>().text = st.In[it].ToString();
            k = 0;
            foreach (var it in outItems) outputs[k++].Q<Label>().text = outStock[it].ToString();
        }

        string RecipeText(RecipeDef r)
        {
            var d = host.Data;
            string output = $"{r.OutputCount} {d.Items[d.ItemIndex(r.Output)].Name}";
            float seconds = r.Ticks / (float)World.TicksPerSecond;
            return r.InputCount > 0 ? $"{r.InputCount} {d.Items[d.ItemIndex(r.Input)].Name} → {output} em {seconds:0.#} s" : $"→ {output} em {seconds:0.#} s";
        }

        void Slot(VisualElement parent, int item, bool input, bool storage)
        {
            var slot = Element("slot machine-slot", parent);
            var icon = Element("item-icon item--" + host.Data.Items[item].Id, slot);
            icon.pickingMode = PickingMode.Ignore;
            Text("0", "slot-count", slot);
            slot.tooltip = host.Data.Items[item].Name;
            slot.RegisterCallback<PointerDownEvent>(e =>
            {
                int stack = host.Data.Items[item].Stack;
                if (input && e.button == 0) Send(Command.MachineInsert(host.LocalPlayerId, machineId, item, stack));
                else if (input) Send(Command.MachineTake(host.LocalPlayerId, machineId, item, stack, fromInput: true));
                else Send(Command.MachineTake(host.LocalPlayerId, machineId, item, stack, fromInput: storage));
            });
        }

        void NextRecipe()
        {
            var st = host.World.GetStructure(machineId);
            if (st == null) return;
            var list = host.Data.CatalogById[st.Def].Recipes;
            int i = list.IndexOf(st.Recipe ?? "");
            Send(Command.SetRecipe(machineId, list[(i + 1) % list.Count]));
        }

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
