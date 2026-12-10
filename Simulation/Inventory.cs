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
        // Coleta à mão em andamento (D18): nó na célula (CollectX, CollectY), progresso em ticks até o próximo item.
        public bool Collecting;
        public int CollectX, CollectY, CollectProgress;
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

        /// <summary>Cabe pelo menos 1 unidade de `item`?</summary>
        public static bool CanAdd(Slot[] inv, GameData data, int item)
        {
            foreach (var s in inv)
                if (s.Empty || (s.Item == item && s.Count < data.Items[item].Stack)) return true;
            return false;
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
    }
}
