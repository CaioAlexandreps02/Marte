namespace Marte.Simulation
{
    // Laser da mão (D41): um laser, três usos — coletar (World.cs, StepCollect), analisar depósitos e montar aos poucos
    // as construções colocadas pelo PAD. Um uso por vez; StopCollect para qualquer um. Guardado não faz nada.
    // ponytail: sem checar distância (o Unity só manda com a mira no alvo, como a coleta e as máquinas).
    public sealed partial class World
    {
        CommandResult Laser(Command c)
        {
            var p = GetPlayer(c.PlayerId);
            if (p == null) return CommandResult.Fail("unknown_player");
            if (c.Kind == CommandKind.HolsterLaser)
            {
                p.LaserHolstered = c.Count == 1;
                if (p.LaserHolstered) StopLaser(p);
                return CommandResult.Success(p.Id);
            }
            if (p.SuitDock >= 0) return CommandResult.Fail("no_suit");
            if (p.SuitCharge <= 0) return CommandResult.Fail("suit_empty");
            if (p.LaserHolstered) return CommandResult.Fail("laser_holstered");
            if (c.Kind == CommandKind.StartAssemble)
            {
                var st = GetStructure(c.Id);
                if (st == null) return CommandResult.Fail("unknown_entity");
                if (st.BuildLeft == 0) return CommandResult.Fail("already_built");
                StopLaser(p);
                p.Assembling = st.Id;
                return CommandResult.Success(p.Id);
            }
            // StartAnalyze
            if (!p.Analyzing || p.AnalyzeX != c.X || p.AnalyzeY != c.Y) p.AnalyzeProgress = 0;
            StopLaser(p);
            p.Analyzing = true; p.AnalyzeX = c.X; p.AnalyzeY = c.Y;
            return CommandResult.Success(p.Id);
        }

        static bool LaserOn(Player p) => p.Collecting || p.Analyzing || p.Assembling >= 0;

        static void StopLaser(Player p)
        {
            p.Collecting = false; p.CollectProgress = 0;
            p.Analyzing = false; p.AnalyzeProgress = 0;
            p.Assembling = -1;
        }

        void StepLaser(Player p)
        {
            if (p.Assembling >= 0)
            {
                var st = GetStructure(p.Assembling);
                if (st == null || st.BuildLeft == 0) { p.Assembling = -1; return; }
                if (--st.BuildLeft == 0) { p.Assembling = -1; networks = null; lines = null; }   // pronta: entra nas redes e tubos
                return;
            }
            if (!p.Analyzing || ++p.AnalyzeProgress < Data.Collection.AnalyzeTicks) return;
            var node = CollectTarget(p.AnalyzeX, p.AnalyzeY);
            p.Analyzing = false; p.AnalyzeProgress = 0;
            if (s.Analyzed.Contains(node.Item)) return;
            s.Analyzed.Add(node.Item);
            s.Science += Data.Collection.SciencePerNewItem;
        }

        /// <summary>Estrutura colocada pelo PAD: fica em montagem pelo tempo do custo (D41).</summary>
        void StartFrame(Structure st)
        {
            int items = 0;
            foreach (var cost in Data.CatalogById[st.Def].Cost) items += cost.Value;
            var c = Data.Collection;
            st.BuildTotal = st.BuildLeft = System.Math.Max(c.MinBuildTicks, System.Math.Min(c.MaxBuildTicks, items * c.TicksPerCostItem));
            networks = null; lines = null;
        }

        /// <summary>A construção já foi liberada por análise (ou não depende de nenhuma).</summary>
        public bool Unlocked(string buildingId) =>
            !Data.Collection.UnlockedBy.TryGetValue(buildingId, out var item) || s.Analyzed.Contains(item);

        public bool IsAnalyzed(string item) => s.Analyzed.Contains(item);
        public int Science => s.Science;

        /// <summary>Montagem de 0 a 1 (1 = pronta).</summary>
        public double BuildProgress(Structure st) => st.BuildTotal == 0 ? 1 : 1.0 - (double)st.BuildLeft / st.BuildTotal;
    }
}
