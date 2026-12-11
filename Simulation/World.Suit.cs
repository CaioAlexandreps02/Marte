namespace Marte.Simulation
{
    // Bateria do traje (Caio 11/12/2026, D10): gasta fora de lugar pressurizado (outsideW) e mais com o laser coletando
    // (collectW). Dentro da base o jogador pendura o traje na estação do traje e ele recarrega pela rede (chargeW, grupo
    // Recarga). Sem traje não dá para coletar nem despressurizar a câmara de ar. Bateria vazia: o laser para.
    // ponytail: bateria vazia só para o laser; consequência maior (frio, desmaio como o O₂ da D10) quando o O₂ for simulado.
    public sealed partial class World
    {
        CommandResult Suit(Command c)
        {
            var p = GetPlayer(c.PlayerId);
            if (p == null) return CommandResult.Fail("unknown_player");
            switch (c.Kind)
            {
                case CommandKind.SetPlayerIndoors:
                    p.Indoors = c.Count == 1;
                    return CommandResult.Success(p.Id);
                case CommandKind.DockSuit:
                {
                    var st = GetStructure(c.Id);
                    if (st == null || st.Def != "suit_station") return CommandResult.Fail("not_a_suit_station");
                    if (p.SuitDock >= 0) return CommandResult.Fail("no_suit");
                    if (!p.Indoors) return CommandResult.Fail("not_indoors");
                    foreach (var o in s.Players) if (o.SuitDock == st.Id) return CommandResult.Fail("station_taken");
                    p.SuitDock = st.Id; StopLaser(p);
                    return CommandResult.Success(p.Id);
                }
                default:   // WearSuit
                    if (p.SuitDock < 0) return CommandResult.Fail("already_wearing");
                    p.SuitDock = -1;
                    return CommandResult.Success(p.Id);
            }
        }

        void StepSuit(Player p)
        {
            var suit = Data.Suit;
            if (p.SuitDock >= 0)
            {
                var station = GetStructure(p.SuitDock);
                if (station == null) { p.SuitDock = -1; return; }   // estação desmontada: o traje volta para o jogador
                p.SuitCharge = System.Math.Min(suit.Capacity, p.SuitCharge + (long)suit.ChargeW * station.Power / 1000);
                return;
            }
            long drain = (p.Indoors ? 0 : suit.OutsideW) + (LaserOn(p) ? suit.CollectW : 0);
            p.SuitCharge = System.Math.Max(0, p.SuitCharge - drain);
            if (p.SuitCharge == 0) StopLaser(p);
        }

        /// <summary>A estação puxa a recarga do traje pendurado (0 sem traje ou com ele cheio).</summary>
        long SuitStationDemandW(Structure st)
        {
            foreach (var p in s.Players)
                if (p.SuitDock == st.Id) return p.SuitCharge < Data.Suit.Capacity ? Data.Suit.ChargeW : 0;
            return 0;
        }

        bool SuitlessInside(Structure airlock)
        {
            foreach (int id in airlock.Occupants)
                if (GetPlayer(id)?.SuitDock >= 0) return true;
            return false;
        }

        /// <summary>Carga do traje de 0 a 1 (HUD e PAD).</summary>
        public double SuitCharge01(Player p) => Data.Suit.Capacity == 0 ? 0 : (double)p.SuitCharge / Data.Suit.Capacity;
    }
}
