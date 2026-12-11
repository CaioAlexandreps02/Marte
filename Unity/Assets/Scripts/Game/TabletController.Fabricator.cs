using System.Linq;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Fabricador no PAD (D19/D37): one row per Data/fabricator.json recipe (+1 piece, +1 lot), then the real queue —
    // current lot with progress and time left, the rest waiting — each with ✕ to cancel (the material comes back).
    // The material leaves the inventory when ordering; finished pieces wait on the fabricator's tray (look + E).
    // ponytail: orders go to the first fabricator built; pick the nearest/aimed one when there are several.
    public partial class TabletController
    {
        VisualElement printRecipes, printQueue;
        Label printStatus;
        Label printTime;
        VisualElement printFill;
        string printSignature;

        void SetupFabricator()
        {
            printRecipes = root.Q("print-recipes");
            printQueue = root.Q("print-queue");
            printStatus = root.Q<Label>("print-status");
            foreach (var f in host.Data.Fabricator.Values)
            {
                var row = Element("print-recipe", printRecipes);
                Element("item-icon item--" + f.Output, row).pickingMode = PickingMode.Ignore;
                Text($"{host.Data.Items[host.Data.ItemIndex(f.Output)].Name} ({f.InputCount} {host.Data.Items[host.Data.ItemIndex(f.Input)].Name})", "muted small", row);
                Element("spacer", row);
                var recipe = f;
                AddButton(row, "+1", () => Order(recipe, 1));
                AddButton(row, $"+{f.MaxPerBatch}", () => Order(recipe, recipe.MaxPerBatch));
            }
        }

        static void AddButton(VisualElement parent, string text, System.Action action)
        {
            var b = new Button(action);
            b.AddToClassList("control");
            Text(text, "control-text", b);
            parent.Add(b);
        }

        Structure Fabricator() =>
            host.World.Structures.FirstOrDefault(s => host.Data.CatalogById[s.Def].Machine == MachineKind.Fabricator);

        void Order(FabricatorRecipeDef recipe, int count)
        {
            var fab = Fabricator();
            if (fab == null) { ShowToast("Construa um Fabricador primeiro"); return; }
            if (Send(Command.FabricatorEnqueue(host.LocalPlayerId, fab.Id, recipe.Id, count)))
                ShowToast($"Pedido: {host.Data.Items[host.Data.ItemIndex(recipe.Output)].Name} ×{count}");
        }

        void RefreshFabricator()
        {
            if (printQueue == null) return;
            var fab = Fabricator();
            string sig = FabSignature(fab);
            if (sig != printSignature)
            {
                printSignature = sig;
                printQueue.Clear();
                printTime = null; printFill = null;
                if (fab != null)
                    for (int i = 0; i < fab.Jobs.Count; i++)
                    {
                        var job = fab.Jobs[i];
                        var f = host.Data.Fabricator[job.Recipe];
                        var order = Element("print-order", printQueue);
                        var line = Element("print-line", order);
                        Text($"{host.Data.Items[host.Data.ItemIndex(f.Output)].Name} ×{job.Count}", "print-name", line);
                        Element("spacer", line);
                        var time = Text("", "print-time", line);
                        int index = i, id = fab.Id;
                        var cancel = new Button(() => Send(Command.FabricatorCancel(host.LocalPlayerId, id, index)));
                        cancel.AddToClassList("control");
                        cancel.AddToClassList("print-cancel");
                        Text("✕", "control-text", cancel);
                        line.Add(cancel);
                        var fill = Element("meter-fill", Element("meter", order));
                        if (i == 0) { printTime = time; printFill = fill; }
                        else time.text = "na fila";
                    }
            }
            TickFabricator();
        }

        static string FabSignature(Structure fab) =>
            fab == null ? "none" : fab.Id + ":" + string.Join(",", fab.Jobs.Select(j => j.Recipe + "x" + j.Count));

        void TickFabricator()
        {
            var fab = Fabricator();
            if (printStatus == null) return;
            if (fab == null) { printStatus.text = "Nenhum Fabricador construído"; return; }
            if (FabSignature(fab) != printSignature) { RefreshFabricator(); return; }
            printStatus.text = fab.Jobs.Count == 0 ? "Parado — faça um pedido" : MachinePanel.StateText(fab.State);
            if (printFill == null || !host.World.FabricatorLot(fab, out var f, out int pieces, out int done, out _, out double lot)) return;
            printFill.style.width = Length.Percent((float)(lot * 100));
            double ticksLeft = (1 - lot) * (f.BaseTicks + f.TicksPerPiece * pieces) * 1000.0 / System.Math.Max(1, fab.Power);
            int s = (int)(ticksLeft / World.TicksPerSecond);
            printTime.text = $"lote {done}/{pieces} · {s / 60}:{s % 60:00}";
        }
    }
}
