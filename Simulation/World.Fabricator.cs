using System;

namespace Marte.Simulation
{
    // Fabricador (D19, papel fixado na D37): a impressora 3D pequena dentro da base, bancada do jogador, com fila pelo PAD.
    // Não é máquina de tubo. O material sai do INVENTÁRIO no pedido (escolha mais simples: não precisa abastecer a máquina
    // e o cancelamento devolve o que faltava imprimir). Lote = até maxPerBatch peças; tempo do lote = baseTicks +
    // ticksPerPiece × peças, e cada peça vai para a bandeja (Out) assim que termina: a 1ª em baseTicks + ticksPerPiece,
    // a seguinte ticksPerPiece depois. Velocidade = ‰ de energia (D34). Bandeja cheia = para e espera.
    public sealed partial class World
    {
        CommandResult FabricatorOrder(Command c, Player p)
        {
            var st = GetStructure(c.Id);
            if (st == null) return CommandResult.Fail("unknown_entity");
            if (Data.CatalogById[st.Def].Machine != MachineKind.Fabricator) return CommandResult.Fail("not_a_fabricator");
            var inv = p.Inventory;
            if (c.Kind == CommandKind.FabricatorEnqueue)
            {
                if (c.Recipe == null || !Data.Fabricator.TryGetValue(c.Recipe, out var f)) return CommandResult.Fail("invalid_recipe");
                if (c.Count <= 0) return CommandResult.Fail("invalid_count");
                int input = Data.ItemIndex(f.Input), need = f.InputCount * c.Count;
                if (Inventory.CountOf(inv, input) < need) return CommandResult.Fail("missing_items");
                Inventory.Remove(inv, input, need);
                st.Jobs.Add(new FabJob { Recipe = c.Recipe, Count = c.Count });
                return CommandResult.Success(st.Id);
            }
            if (c.From < 0 || c.From >= st.Jobs.Count) return CommandResult.Fail("invalid_job");
            var job = st.Jobs[c.From];
            var r = Data.Fabricator[job.Recipe];
            st.Jobs.RemoveAt(c.From);
            if (c.From == 0) { st.LotPieces = 0; st.LotDone = 0; st.Progress = 0; }
            var back = new int[Data.Items.Count];
            int item = Data.ItemIndex(r.Input);
            back[item] = r.InputCount * job.Count;
            int left = Inventory.Add(inv, Data, item, back[item]);
            if (left > 0)
            {
                var drop = new int[Data.Items.Count];
                drop[item] = left;
                if (p.HasCell) AddDrop(p.X, p.Y, drop);
                else { var (x, y) = CellOf(st.X, st.Z); AddDrop(x, y, drop); }
            }
            return CommandResult.Success(st.Id, back);
        }

        void StepFabricator(Structure st)
        {
            if (st.Jobs.Count == 0) { st.State = MachineState.NoInput; st.Progress = 0; return; }
            var job = st.Jobs[0];
            var r = Data.Fabricator[job.Recipe];
            if (st.LotPieces == 0) { st.LotPieces = Math.Min(job.Count, r.MaxPerBatch); st.LotDone = 0; st.Progress = 0; }
            int output = Data.ItemIndex(r.Output), cap = Data.CatalogById[st.Def].OutputCap;
            if (st.Out[output] >= cap) { st.State = MachineState.OutputFull; return; }
            if (st.Power <= 0) { st.State = MachineState.NoPower; return; }
            st.State = st.Power < 1000 ? MachineState.LowPower : MachineState.Working;
            if (st.Progress < LotTicks(r, st.LotPieces) * 1000) st.Progress += st.Power;
            while (st.LotDone < st.LotPieces && st.Out[output] < cap && st.Progress >= PieceEnd(r, st.LotDone) * 1000)
            {
                st.Out[output] += r.OutputCount;
                st.LotDone++;
                job.Count--;
            }
            if (st.LotDone < st.LotPieces) return;
            st.LotPieces = 0;
            if (job.Count == 0) st.Jobs.RemoveAt(0);
        }

        static int LotTicks(FabricatorRecipeDef r, int pieces) => r.BaseTicks + r.TicksPerPiece * pieces;
        static int PieceEnd(FabricatorRecipeDef r, int index) => r.BaseTicks + r.TicksPerPiece * (index + 1);

        /// <summary>Lote atual do Fabricador para mostrar (PAD e animação), ou false sem lote. piece = progresso da peça na
        /// mesa (a 1ª inclui o baseTicks), lot = do lote inteiro, ambos 0..1.</summary>
        public bool FabricatorLot(Structure st, out FabricatorRecipeDef recipe, out int pieces, out int done, out double piece, out double lot)
        {
            recipe = null!; pieces = done = 0; piece = lot = 0;
            if (st.Jobs.Count == 0 || !Data.Fabricator.TryGetValue(st.Jobs[0].Recipe, out recipe!)) return false;
            pieces = st.LotPieces > 0 ? st.LotPieces : Math.Min(st.Jobs[0].Count, recipe.MaxPerBatch);
            done = st.LotDone;
            double t = st.Progress / 1000.0;
            lot = Math.Min(1.0, t / LotTicks(recipe, pieces));
            double start = done == 0 ? 0 : PieceEnd(recipe, done - 1), end = PieceEnd(recipe, Math.Min(done, pieces - 1));
            piece = end > start ? Math.Max(0, Math.Min(1.0, (t - start) / (end - start))) : 1;
            return true;
        }
    }
}
