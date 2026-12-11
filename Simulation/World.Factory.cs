using System;
using System.Collections.Generic;
using System.Linq;

namespace Marte.Simulation
{
    /// <summary>
    /// Trecho de tubo calculado (não salvo): cadeia de tubos encaixados pelas portas, de uma saída (máquina ou conector)
    /// até uma entrada (máquina ou conector) ou até o nada (os itens param na ponta). Refeito quando algo é construído,
    /// desmontado ou movido. Os itens ficam nos próprios tubos (Structure.Cargo/CargoPos), que são salvos.
    /// </summary>
    public sealed class TubeLine
    {
        public int Source, Sink;               // ids; Sink 0 = ponta solta
        public bool FromConnector, ToConnector;
        public List<int> Tubes = new List<int>();         // da saída para a entrada
        public List<bool> Forward = new List<bool>();     // true = o item anda do Socket_A para o Socket_B
        public int Length, Speed = int.MaxValue, Spacing;  // mm, mm/tick, mm
    }

    // Máquinas funcionando (D36): extrator, receitas, estoques, tubos de cápsulas e conector.
    public sealed partial class World
    {
        public const int CellMm = 4000;          // célula da grade dos depósitos e das pilhas no chão (= SimGrid no Unity)
        const long LinkToleranceMm = 300;        // duas portas mais perto que isto estão encaixadas

        List<TubeLine>? lines;   // null = refazer
        readonly Dictionary<int, List<TubeLine>> connectorOuts = new Dictionary<int, List<TubeLine>>();
        readonly Dictionary<(int, Grade, int), RecipeDef> extractRecipes = new Dictionary<(int, Grade, int), RecipeDef>();

        public IReadOnlyList<TubeLine> TubeLines => lines ??= BuildLines();

        static int FloorDiv(int a, int b) => a >= 0 ? a / b : -((-a + b - 1) / b);

        /// <summary>Célula (x leste, y norte) de uma posição em mm.</summary>
        public static (int x, int y) CellOf(int xMm, int zMm) => (FloorDiv(xMm, CellMm), FloorDiv(zMm, CellMm));

        /// <summary>Depósito sob a posição: o nó da célula ou de uma vizinha, o de centro mais perto.</summary>
        public ResourceNode? NodeUnder(int xMm, int zMm)
        {
            var (cx, cy) = CellOf(xMm, zMm);
            ResourceNode? best = null;
            long bestD = long.MaxValue;
            foreach (var n in s.Nodes)   // ponytail: busca linear, como NodeAt
            {
                if (Math.Abs(n.X - cx) > 1 || Math.Abs(n.Y - cy) > 1) continue;
                long dx = (n.X * 2L + 1) * CellMm / 2 - xMm, dz = (n.Y * 2L + 1) * CellMm / 2 - zMm;
                if (dx * dx + dz * dz < bestD) { bestD = dx * dx + dz * dz; best = n; }
            }
            return best;
        }

        /// <summary>
        /// Monta uma área da vitrine de fábrica (TESTE, Data/demo.json) com o centro (mm) no depósito; mesmos comandos
        /// do início (SpawnStructure + SetRecipe). Devolve o que falhou ("id: motivo"); vazio = tudo montado.
        /// </summary>
        public List<string> SpawnDemo(DemoAreaDef area, int xMm, int yMm, int zMm)
        {
            var errors = new List<string>();
            var ids = new List<int>();
            foreach (var d in area.Structures)
            {
                var r = Apply(Command.SpawnStructure(d.Id, xMm + d.X, yMm + d.Y, zMm + d.Z, ((d.YawDeg % 360 + 360) % 360) * 10));
                ids.Add(r.Ok ? r.EntityId : 0);
                if (r.Ok && d.Recipe != null) r = Apply(Command.SetRecipe(r.EntityId, d.Recipe));
                if (!r.Ok) errors.Add($"{d.Id}: {r.Reason}");
            }
            foreach (var c in area.Cables)   // cabos de energia (D40): índices das peças acima
            {
                var r = Apply(Command.SpawnCable(ids[c[0]], ids[c[1]]));
                if (!r.Ok) errors.Add($"cabo {c[0]}–{c[1]}: {r.Reason}");
            }
            return errors;
        }

        /// <summary>Por que a peça não pode ficar aqui (código estável), ou null. Extrator: um por depósito (D36).</summary>
        string? PlacementError(BuildingDef def, int xMm, int zMm)
        {
            if (def.Machine != MachineKind.Extractor) return null;
            var node = NodeUnder(xMm, zMm);
            if (node == null) return "needs_deposit";
            foreach (var other in s.Structures)
                if (Data.CatalogById[other.Def].Machine == MachineKind.Extractor && NodeUnder(other.X, other.Z) == node) return "deposit_taken";
            return null;
        }

        void InitMachine(Structure st)
        {
            var def = Data.CatalogById[st.Def];
            if (def.Machine == MachineKind.None || def.Machine == MachineKind.Tube || def.Machine == MachineKind.Connector) return;
            st.In = new int[Data.Items.Count];
            st.Out = new int[Data.Items.Count];
            st.Recipe = def.Recipes.FirstOrDefault();
            if (def.Machine != MachineKind.Extractor) return;
            var node = NodeUnder(st.X, st.Z)!;   // PlacementError já garantiu
            st.Item = Data.ItemIndex(node.Item);
            st.Grade = node.Grade;
            BreakOutcrop(node, st);
        }

        // D37: extrator posto com o aglomerado ainda inteiro → o aglomerado se desfaz e as pedras caem no chão.
        // ponytail: a simulação ainda não tem aglomerado finito por nó (D29: "estoque da parte de cima por nó"); quando
        // tiver, mover o que sobrou dele para AddDrop(CellOf(st)) aqui e zerar o aglomerado.
        void BreakOutcrop(ResourceNode node, Structure st) { }

        /// <summary>Receita que a máquina roda agora (extrator: o item do depósito no ritmo do teor), ou null.</summary>
        public RecipeDef? MachineRecipe(Structure st)
        {
            var def = Data.CatalogById[st.Def];
            if (def.Machine == MachineKind.Crafter) return st.Recipe != null && Data.Recipes.TryGetValue(st.Recipe, out var r) ? r : null;
            if (def.Machine != MachineKind.Extractor || st.Item < 0) return null;
            var key = (st.Item, st.Grade, 0);
            if (!extractRecipes.TryGetValue(key, out var x))
                extractRecipes[key] = x = new RecipeDef("extract", "", 0, Data.Items[st.Item].Id, 1, def.TicksByGrade[st.Grade]);
            return x;
        }

        /// <summary>Velocidade em % do nível atual (Mk1 = Tiers[0]).</summary>
        public int TierPercent(Structure st)
        {
            var t = Data.CatalogById[st.Def].Tiers;
            return t[Math.Min(Math.Max(st.Tier, 1), t.Count) - 1];
        }

        /// <summary>Itens por minuto agora (energia × nível); 0 parada. Só para mostrar.</summary>
        public double MachineRatePerMinute(Structure st)
        {
            var r = MachineRecipe(st);
            if (r == null || (st.State != MachineState.Working && st.State != MachineState.LowPower)) return 0;
            return r.OutputCount * 60.0 * TicksPerSecond / r.Ticks * st.Power / 1000.0 * TierPercent(st) / 100.0;
        }

        /// <summary>Progresso da receita atual, 0..1. Só para mostrar.</summary>
        public double MachineProgress(Structure st)
        {
            var r = MachineRecipe(st);
            return r == null ? 0 : Math.Min(1.0, st.Progress / (r.Ticks * 100000.0));
        }

        // Entrada → receita → saída. Para (e espera) sem entrada ou com a saída cheia; velocidade = ‰ de energia × nível.
        void StepMachine(Structure st)
        {
            var def = Data.CatalogById[st.Def];
            var r = MachineRecipe(st);
            if (r == null) { st.State = MachineState.NoInput; return; }
            int input = r.InputCount > 0 ? Data.ItemIndex(r.Input) : -1, output = Data.ItemIndex(r.Output);
            if (input >= 0 && st.In[input] < r.InputCount) { st.State = MachineState.NoInput; return; }
            if (st.Out[output] + r.OutputCount > def.OutputCap) { st.State = MachineState.OutputFull; return; }
            if (st.Power <= 0) { st.State = MachineState.NoPower; return; }
            st.State = st.Power < 1000 ? MachineState.LowPower : MachineState.Working;
            st.Progress += st.Power * TierPercent(st);
            int done = r.Ticks * 100000;
            if (st.Progress < done) return;
            st.Progress -= done;
            if (input >= 0) st.In[input] -= r.InputCount;
            st.Out[output] += r.OutputCount;
        }

        /// <summary>Quantos do item ainda cabem na entrada (0 = a máquina não aceita esse item agora).</summary>
        public int InputRoom(Structure st, int item)
        {
            var def = Data.CatalogById[st.Def];
            if (def.Machine == MachineKind.Storage) return def.InputCap - st.In.Sum();
            if (def.Machine != MachineKind.Crafter) return 0;
            var r = MachineRecipe(st);
            return r != null && r.InputCount > 0 && Data.ItemIndex(r.Input) == item ? Math.Max(0, def.InputCap - st.In[item]) : 0;
        }

        CommandResult SetMachineRecipe(Command c)
        {
            var st = GetStructure(c.Id);
            if (st == null) return CommandResult.Fail("unknown_entity");
            var def = Data.CatalogById[st.Def];
            if (def.Machine != MachineKind.Crafter) return CommandResult.Fail("no_recipe_choice");
            if (c.Recipe == null || !def.Recipes.Contains(c.Recipe)) return CommandResult.Fail("invalid_recipe");
            if (c.Recipe != st.Recipe) { st.Recipe = c.Recipe; st.Progress = 0; }
            return CommandResult.Success(st.Id);
        }

        // Pôr/tirar à mão e kit de melhoria. ponytail: sem checar distância (o Unity só deixa a mira alcançar ~12 m).
        CommandResult MachineHand(Command c, Player p)
        {
            var st = GetStructure(c.Id);
            if (st == null) return CommandResult.Fail("unknown_entity");
            var def = Data.CatalogById[st.Def];
            if (def.Machine != MachineKind.Extractor && def.Machine != MachineKind.Crafter && def.Machine != MachineKind.Storage
                && def.Machine != MachineKind.Fabricator)
                return CommandResult.Fail("not_a_machine");
            var inv = p.Inventory;
            var moved = new int[Data.Items.Count];
            if (c.Kind == CommandKind.UpgradeMachine)
            {
                if (def.UpgradeItem == "" || st.Tier >= def.Tiers.Count) return CommandResult.Fail("max_tier");
                if (Inventory.Remove(inv, Data.ItemIndex(def.UpgradeItem), 1) == 0) return CommandResult.Fail("missing_items");
                st.Tier++;
                return CommandResult.Success(st.Id);
            }
            if (c.Item < 0 || c.Item >= Data.Items.Count || c.Count <= 0) return CommandResult.Fail("invalid_item");
            if (c.Kind == CommandKind.MachineInsert)
            {
                int room = InputRoom(st, c.Item);
                if (room <= 0) return CommandResult.Fail(def.Machine == MachineKind.Crafter && MachineRecipe(st)?.Input == Data.Items[c.Item].Id
                    ? "machine_full" : "item_not_accepted");
                int n = Math.Min(c.Count, Math.Min(room, Inventory.CountOf(inv, c.Item)));
                if (n <= 0) return CommandResult.Fail("missing_items");
                Inventory.Remove(inv, c.Item, n);
                st.In[c.Item] += n;
                moved[c.Item] = n;
                return CommandResult.Success(st.Id, moved);
            }
            var stock = c.From == 1 ? st.In : st.Out;
            int want = Math.Min(c.Count, stock[c.Item]);
            if (want <= 0) return CommandResult.Fail("stock_empty");
            int taken = want - Inventory.Add(inv, Data, c.Item, want);
            if (taken == 0) return CommandResult.Fail("inventory_full");
            stock[c.Item] -= taken;
            moved[c.Item] = taken;
            return CommandResult.Success(st.Id, moved);
        }

        /// <summary>Estoques e itens no tubo vão para uma pilha no chão na célula da peça (D36).</summary>
        void DropMachineContents(Structure st)
        {
            var items = new int[Data.Items.Count];
            for (int i = 0; i < st.In.Length; i++) items[i] += st.In[i] + st.Out[i];
            foreach (var it in st.Cargo) items[it]++;
            foreach (var t in st.Trunk) if (!t.Empty) items[t.Item] += t.Count;   // porta-malas do veículo (D39)
            foreach (var job in st.Jobs) { var f = Data.Fabricator[job.Recipe]; items[Data.ItemIndex(f.Input)] += f.InputCount * job.Count; }
            if (items.Sum() == 0) return;
            var (x, y) = CellOf(st.X, st.Z);
            AddDrop(x, y, items);
        }

        // ---------- Tubos (D35/D36) ----------

        // Seno em milionésimos por décimo de grau: tabela inteira (o giro é inteiro, a conta também, D5).
        static readonly int[] SinMicro = Enumerable.Range(0, 3600).Select(i => (int)Math.Round(Math.Sin(i * Math.PI / 1800) * 1000000)).ToArray();

        /// <summary>Posição da porta no mundo (mm). Mesmo giro do Unity: Quaternion.Euler(0, yaw, 0).</summary>
        public static (long x, long y, long z) PortPosition(Structure st, PortDef p)
        {
            long sin = SinMicro[st.Yaw], cos = SinMicro[(st.Yaw + 900) % 3600];
            return (st.X + (p.X * cos + p.Z * sin) / 1000000, (long)st.Y + p.Y, st.Z + (p.Z * cos - p.X * sin) / 1000000);
        }

        // Encaixe = duas portas a menos de LinkToleranceMm. Depois cada saída (de máquina ou de conector) segue os tubos
        // até achar uma entrada. ponytail: O(n²) nas portas, como as redes de energia; grade espacial com centenas de peças.
        List<TubeLine> BuildLines()
        {
            connectorOuts.Clear();
            var ports = new List<(Structure st, int i, long x, long y, long z)>();
            foreach (var st in s.Structures)
            {
                var def = Data.CatalogById[st.Def];
                if (def.Machine == MachineKind.None || st.BuildLeft > 0) continue;   // em montagem não liga tubo (D41)
                for (int i = 0; i < def.Ports.Count; i++)
                {
                    var (x, y, z) = PortPosition(st, def.Ports[i]);
                    ports.Add((st, i, x, y, z));
                }
            }
            var link = new Dictionary<(int, int), (Structure st, int i)>();
            long tol = LinkToleranceMm * LinkToleranceMm;
            for (int a = 0; a < ports.Count; a++)
                for (int b = a + 1; b < ports.Count; b++)
                {
                    var pa = ports[a]; var pb = ports[b];
                    if (pa.st == pb.st) continue;
                    long dx = pa.x - pb.x, dy = pa.y - pb.y, dz = pa.z - pb.z;
                    if (dx * dx + dy * dy + dz * dz > tol) continue;
                    if (!link.ContainsKey((pa.st.Id, pa.i)) && !link.ContainsKey((pb.st.Id, pb.i)))
                    {
                        link[(pa.st.Id, pa.i)] = (pb.st, pb.i);
                        link[(pb.st.Id, pb.i)] = (pa.st, pa.i);
                    }
                }

            var result = new List<TubeLine>();
            foreach (var st in s.Structures)
            {
                var def = Data.CatalogById[st.Def];
                bool conn = def.Machine == MachineKind.Connector;
                if (!conn && !def.Produces) continue;
                for (int i = 0; i < def.Ports.Count; i++)
                {
                    if (!conn && !def.Ports[i].IsOut) continue;
                    var line = new TubeLine { Source = st.Id, FromConnector = conn };
                    var seen = new HashSet<int>();
                    bool has = link.TryGetValue((st.Id, i), out var cur);
                    while (has && Data.CatalogById[cur.st.Def].Machine == MachineKind.Tube)
                    {
                        if (!seen.Add(cur.st.Id)) { has = false; line.Tubes.Clear(); break; }   // tubo em anel
                        var tube = Data.CatalogById[cur.st.Def];
                        line.Tubes.Add(cur.st.Id);
                        line.Forward.Add(cur.i == 0);
                        line.Length += tube.LengthMm;
                        line.Speed = Math.Min(line.Speed, tube.TubeSpeed);
                        line.Spacing = Math.Max(line.Spacing, tube.TubeSpacing);
                        has = link.TryGetValue((cur.st.Id, 1 - cur.i), out cur);
                    }
                    if (line.Tubes.Count == 0) continue;
                    if (has)
                    {
                        var sinkDef = Data.CatalogById[cur.st.Def];
                        if (sinkDef.Machine == MachineKind.Connector) { if (conn) continue; line.ToConnector = true; }
                        else if (!sinkDef.Ports[cur.i].IsIn) continue;   // saída com saída: não liga
                        line.Sink = cur.st.Id;
                    }
                    else if (conn) continue;   // ponytail: conector → ponta solta / conector → conector não andam
                    result.Add(line);
                    if (conn)
                    {
                        if (!connectorOuts.TryGetValue(st.Id, out var outs)) connectorOuts[st.Id] = outs = new List<TubeLine>();
                        outs.Add(line);
                    }
                }
            }
            return result;
        }

        readonly List<(int abs, int item)> moving = new List<(int, int)>();
        readonly List<(int abs, int item)> kept = new List<(int, int)>();
        readonly List<(int abs, int item)> probe = new List<(int, int)>();   // Inject roda no meio do passo de outra linha

        // Junta os itens da linha (posição ao longo da linha inteira), anda da frente para trás respeitando o espaçamento,
        // entrega na ponta, puxa um da máquina de saída e devolve cada item ao seu tubo.
        void StepTubes()
        {
            foreach (var line in TubeLines)
            {
                if (line.FromConnector && !LineHasItems(line)) continue;
                var source = line.FromConnector ? null : GetStructure(line.Source);
                if (!LineHasItems(line) && (source == null || source.Out.Sum() == 0)) continue;
                Gather(line, moving);
                moving.Sort((a, b) => b.abs.CompareTo(a.abs));   // frente primeiro
                kept.Clear();
                foreach (var (abs, item) in moving)
                {
                    int limit = kept.Count == 0 ? line.Length : kept[kept.Count - 1].abs - line.Spacing;
                    int next = Math.Max(abs, Math.Min(abs + line.Speed, limit));
                    if (kept.Count == 0 && next >= line.Length && Deliver(line, item)) continue;
                    kept.Add((next, item));
                }
                if (source != null && (kept.Count == 0 || kept[kept.Count - 1].abs >= line.Spacing))
                {
                    int item = Array.FindIndex(source.Out, n => n > 0);   // o de menor índice: determinístico
                    if (item >= 0) { source.Out[item]--; kept.Add((0, item)); }
                }
                Scatter(line, kept);
            }
        }

        bool LineHasItems(TubeLine line)
        {
            foreach (var id in line.Tubes) if (GetStructure(id)!.Cargo.Count > 0) return true;
            return false;
        }

        void Gather(TubeLine line, List<(int abs, int item)> into)
        {
            into.Clear();
            int off = 0;
            for (int k = 0; k < line.Tubes.Count; k++)
            {
                var tube = GetStructure(line.Tubes[k])!;
                int len = Data.CatalogById[tube.Def].LengthMm;
                for (int j = 0; j < tube.Cargo.Count; j++)
                    into.Add((off + (line.Forward[k] ? tube.CargoPos[j] : len - tube.CargoPos[j]), tube.Cargo[j]));
                off += len;
            }
        }

        void Scatter(TubeLine line, List<(int abs, int item)> items)
        {
            foreach (var id in line.Tubes) { var t = GetStructure(id)!; t.Cargo.Clear(); t.CargoPos.Clear(); }
            foreach (var (abs, item) in items)
            {
                int off = 0;
                for (int k = 0; k < line.Tubes.Count; k++)
                {
                    var tube = GetStructure(line.Tubes[k])!;
                    int len = Data.CatalogById[tube.Def].LengthMm;
                    if (abs < off + len || k == line.Tubes.Count - 1)
                    {
                        int along = Math.Min(abs - off, len), pos = line.Forward[k] ? along : len - along;
                        int at = 0;   // mantém em ordem de posição a partir do Socket_A
                        while (at < tube.CargoPos.Count && tube.CargoPos[at] <= pos) at++;
                        tube.Cargo.Insert(at, item);
                        tube.CargoPos.Insert(at, pos);
                        break;
                    }
                    off += len;
                }
            }
        }

        bool Deliver(TubeLine line, int item)
        {
            if (line.Sink == 0) return false;
            var sink = GetStructure(line.Sink)!;
            if (line.ToConnector) return ConnectorPush(sink, item);
            if (InputRoom(sink, item) <= 0) return false;
            sink.In[item]++;
            return true;
        }

        // Conector: o item entra direto na próxima saída que tem espaço (round-robin) — divide por igual e junta.
        bool ConnectorPush(Structure conn, int item)
        {
            if (!connectorOuts.TryGetValue(conn.Id, out var outs) || outs.Count == 0) return false;
            for (int k = 0; k < outs.Count; k++)
            {
                int idx = (conn.NextOut + k) % outs.Count;
                if (!Inject(outs[idx], item)) continue;
                conn.NextOut = (idx + 1) % outs.Count;
                return true;
            }
            return false;
        }

        // Põe o item no começo da linha se o de trás já andou o espaçamento.
        bool Inject(TubeLine line, int item)
        {
            Gather(line, probe);
            foreach (var (abs, _) in probe) if (abs < line.Spacing) return false;
            var first = GetStructure(line.Tubes[0])!;
            int pos = line.Forward[0] ? 0 : Data.CatalogById[first.Def].LengthMm;
            if (line.Forward[0]) { first.Cargo.Insert(0, item); first.CargoPos.Insert(0, pos); }
            else { first.Cargo.Add(item); first.CargoPos.Add(pos); }
            return true;
        }
    }
}
