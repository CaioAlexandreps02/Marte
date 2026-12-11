using System.Linq;

namespace Marte.Simulation
{
    /// <summary>Um espaço do inventário: um tipo de item (índice em GameData.Items) e a quantidade. Item -1 = vazio.</summary>
    public sealed class Slot
    {
        public int Item = -1;
        public int Count;
        [System.Text.Json.Serialization.JsonIgnore] public bool Empty => Count == 0;
    }

    /// <summary>Jogador (D5: entidade com ID, sem singleton). Single-player = host com um jogador.</summary>
    public sealed class Player
    {
        public int Id;
        public Slot[] Inventory = new Slot[0];
        /// <summary>Encaixes de carga do traje (true = módulo encaixado). Cada módulo soma uma fileira no fim do inventário.</summary>
        public bool[] CargoModules = new bool[0];
        /// <summary>Última célula conhecida (SetPlayerCell, mandado pelo Unity). Usada para descartar itens no chão.</summary>
        public bool HasCell;
        public int X, Y;
        // Coleta à mão em andamento (D18): nó na célula (CollectX, CollectY), progresso em ticks até o próximo item.
        public bool Collecting;
        public int CollectX, CollectY, CollectProgress;
        // Traje (bateria, W·tick): carga, se está dentro de um lugar pressurizado (o Unity avisa: SetPlayerIndoors) e a
        // estação em que o traje está pendurado (-1 = vestido).
        public long SuitCharge;
        public bool Indoors;
        public int SuitDock = -1;
        // Laser (D41): guardado ou na mão; montando uma estrutura (id, -1 = não) ou analisando um nó (célula + progresso).
        public bool LaserHolstered;
        public int Assembling = -1;
        public bool Analyzing;
        public int AnalyzeX, AnalyzeY, AnalyzeProgress;
        /// <summary>Barra de itens embaixo (D42, versão B): cada espaço aponta para um TIPO de item (índice em
        /// GameData.Items, -1 = vazio), não para um espaço do inventário; a contagem vem do inventário.</summary>
        public int[] Hotbar = System.Linq.Enumerable.Repeat(-1, HotbarSlots).ToArray();
        public const int HotbarSlots = 8;
    }

    /// <summary>Regras do inventário de espaços com pilhas (D18). Só a simulação chama; o Unity manda comandos.</summary>
    public static class Inventory
    {
        public static Slot[] Create(int slots)
        {
            var inv = new Slot[slots];
            for (int i = 0; i < slots; i++) inv[i] = new Slot();
            return inv;
        }

        /// <summary>Guarda `count` de `item`: completa pilhas do mesmo item, depois ocupa espaços vazios. Devolve o que sobrou.</summary>
        public static int Add(Slot[] inv, GameData data, int item, int count)
        {
            int stack = data.Items[item].Stack;
            foreach (var s in inv)
            {
                if (count == 0) return 0;
                if (s.Item != item || s.Count >= stack) continue;
                int n = System.Math.Min(stack - s.Count, count);
                s.Count += n; count -= n;
            }
            foreach (var s in inv)
            {
                if (count == 0) return 0;
                if (!s.Empty) continue;
                int n = System.Math.Min(stack, count);
                s.Item = item; s.Count = n; count -= n;
            }
            return count;
        }

        /// <summary>Tira até `count` de `item` (dos últimos espaços para os primeiros). Devolve quanto tirou.</summary>
        public static int Remove(Slot[] inv, int item, int count)
        {
            int removed = 0;
            for (int i = inv.Length - 1; i >= 0 && removed < count; i--)
            {
                var s = inv[i];
                if (s.Item != item) continue;
                int n = System.Math.Min(s.Count, count - removed);
                s.Count -= n; removed += n;
                if (s.Count == 0) s.Item = -1;
            }
            return removed;
        }

        public static int CountOf(Slot[] inv, int item)
        {
            int total = 0;
            foreach (var s in inv) if (s.Item == item) total += s.Count;
            return total;
        }

        /// <summary>Move a pilha de `from` para `to`: junta se for o mesmo item (até o limite da pilha), senão troca.</summary>
        public static void Move(Slot[] inv, GameData data, int from, int to)
        {
            var a = inv[from];
            var b = inv[to];
            if (from == to || a.Empty) return;
            if (b.Item == a.Item)
            {
                int n = System.Math.Min(data.Items[a.Item].Stack - b.Count, a.Count);
                b.Count += n; a.Count -= n;
                if (a.Count == 0) a.Item = -1;
                return;
            }
            (a.Item, b.Item) = (b.Item, a.Item);
            (a.Count, b.Count) = (b.Count, a.Count);
        }

        /// <summary>Junta as pilhas e reorganiza do começo: por categoria (ItemDef.Categories), depois pela ordem do item.</summary>
        public static void Sort(Slot[] inv, GameData data)
        {
            var totals = new int[data.Items.Count];
            foreach (var s in inv)
            {
                if (!s.Empty) totals[s.Item] += s.Count;
                s.Item = -1; s.Count = 0;
            }
            var order = System.Linq.Enumerable.Range(0, totals.Length)
                .Where(i => totals[i] > 0).OrderBy(i => data.Items[i].CategoryOrder).ThenBy(i => i);
            foreach (int i in order) Add(inv, data, i, totals[i]);   // sempre cabe: juntar só libera espaço
        }

        /// <summary>Cabe pelo menos 1 de `item`?</summary>
        public static bool HasRoom(Slot[] inv, GameData data, int item) =>
            inv.Any(s => s.Empty || (s.Item == item && s.Count < data.Items[item].Stack));
    }
}
