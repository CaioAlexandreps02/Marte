using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    /// <summary>Testes: liga com cabo (sem custo) todas as peças com tomada, em cadeia na ordem de Id (D40).</summary>
    static class Wiring
    {
        public static void All(World w)
        {
            var ids = w.Structures.Where(st => w.HasSocket(st.Def)).Select(st => st.Id).ToList();
            for (int i = 1; i < ids.Count; i++)
            {
                var r = w.Apply(Command.SpawnCable(ids[i - 1], ids[i]));
                Assert.That(r.Ok || r.Reason == "already_connected", $"cabo {ids[i - 1]}–{ids[i]}: {r.Reason}");
            }
        }
    }

    // Energia (D34): sol, redes, painel, bateria, prioridade Vida → Recarga → Produção e RTG do MOXIE inicial.
    public class PowerTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static PowerDef P => Data.Power;

        static World NewWorld() => new World(Data, new ResourceNode[0]);
        static int Spawn(World w, string def, int xM, int zM = 0) => w.Apply(Command.SpawnStructure(def, xM * 1000, 0, zM * 1000, 0)).EntityId;
        static void TickTo(World w, long solTick) { while (w.SolTick != solTick) w.Tick(); }

        [Test]
        public void Sun_RisesPeaksAtNoonAndSets_DarkAtNight()
        {
            var w = NewWorld();
            Assert.That(w.SolTick, Is.EqualTo(P.StartTick), "o jogo começa de manhã");
            TickTo(w, 0);
            Assert.That(w.SunLevel, Is.EqualTo(0));
            TickTo(w, P.DayTicks / 2);
            Assert.That(w.SunLevel, Is.EqualTo(1000));
            Assert.That(w.IsNight, Is.False);
            TickTo(w, P.DayTicks + 1);
            Assert.That(w.SunLevel, Is.EqualTo(0));
            Assert.That(w.IsNight, Is.True);
        }

        [Test]
        public void Networks_PolesBridgeTheGapByCable_AndRebuildOnRemove()
        {
            var w = NewWorld();
            int panel = Spawn(w, "solar_panel", 0), far = Spawn(w, "battery", 40);
            Assert.That(w.Apply(Command.SpawnCable(panel, far)).Reason, Is.EqualTo("too_far"), "40 m: além do cabo comum");

            int pole = Spawn(w, "power_pole", 20);
            Assert.That(w.PowerNetworks.Count, Is.EqualTo(3), "sem cabo nada se liga (D40)");
            Assert.That(w.Apply(Command.SpawnCable(panel, pole)).Ok);
            Assert.That(w.Apply(Command.SpawnCable(pole, far)).Ok);
            Assert.That(w.PowerNetworks.Count, Is.EqualTo(1), "o poste liga os dois");
            Assert.That(w.PowerNetworkOf(panel)!.Members, Is.EqualTo(new[] { panel, far, pole }));

            int player = w.Apply(Command.AddPlayer()).EntityId;
            w.Apply(Command.SetFreeBuild(true));
            w.Apply(Command.RemoveStructure(player, pole));
            Assert.That(w.PowerNetworks.Count, Is.EqualTo(2));
            Assert.That(w.PowerNetworkOf(pole), Is.Null);
            Assert.That(w.Cables, Is.Empty, "os cabos do poste saíram com ele");
        }

        [Test]
        public void Panel_ChargesBatteryByDay_BatteryFeedsTheBaseAtNight()
        {
            var w = NewWorld();
            Spawn(w, "solar_panel", 0);
            int bat = Spawn(w, "battery", 4);
            Wiring.All(w);
            var battery = w.GetStructure(bat)!;
            TickTo(w, P.DayTicks / 2);
            long before = battery.Charge;
            w.Tick();
            Assert.That(battery.Charge - before, Is.EqualTo(P.ById["solar_panel"].PeakW), "meio-dia: a sobra inteira vai pra bateria");

            int module = Spawn(w, "base_module", 10);
            Wiring.All(w);
            TickTo(w, P.DayTicks + 10);   // noite
            before = battery.Charge;
            w.Tick();
            Assert.That(before - battery.Charge, Is.EqualTo(P.ById["base_module"].LoadW), "à noite a bateria paga o consumo");
            Assert.That(w.GetStructure(module)!.Power, Is.EqualTo(1000));
            var net = w.PowerNetworkOf(module)!;
            Assert.That((net.GenW, net.DemandW, net.SuppliedW), Is.EqualTo((0L, (long)P.ById["base_module"].LoadW, (long)P.ById["base_module"].LoadW)));
        }

        [Test]
        public void Shortage_LifeFirst_ThenProductionSharesWhatIsLeft()
        {
            var w = NewWorld();
            int bat = Spawn(w, "battery", 0);
            var battery = w.GetStructure(bat)!;
            int module = Spawn(w, "base_module", 8);
            int smelterA = Spawn(w, "Smelter", 4, 6), smelterB = Spawn(w, "Smelter", 4, -6);
            Wiring.All(w);
            foreach (int f in new[] { smelterA, smelterB })   // com minério: querem trabalhar (parado gastaria só idlePercent)
            {
                var st = w.GetStructure(f)!;
                for (int i = 0; i < st.In.Length; i++) st.In[i] = 50;
            }
            TickTo(w, P.DayTicks + 10);   // noite: só a bateria
            battery.Charge = P.ById["battery"].Capacity;
            w.Tick();

            long maxW = P.ById["battery"].MaxW, life = P.ById["base_module"].LoadW, prod = 2L * P.ById["Smelter"].LoadW;
            int expected = (int)((maxW - life) * 1000 / prod);
            Assert.That(w.GetStructure(module)!.Power, Is.EqualTo(1000), "vida primeiro");
            Assert.That(w.GetStructure(smelterA)!.Power, Is.EqualTo(expected));
            Assert.That(w.GetStructure(smelterB)!.Power, Is.EqualTo(expected), "mesma fração para o grupo inteiro");
            Assert.That(expected, Is.GreaterThan(0).And.LessThan(1000));

            battery.Charge = 0;
            w.Tick();
            Assert.That(w.GetStructure(module)!.Power, Is.EqualTo(0), "sem energia nenhuma");
        }

        [Test]
        public void StartMoxie_RunsOnItsRtg_ButABuiltOneNeedsTheGrid()
        {
            var w = NewWorld();
            int start = Spawn(w, "moxie", 0);
            int player = w.Apply(Command.AddPlayer()).EntityId;
            w.Apply(Command.SetFreeBuild(true));
            int built = w.Apply(Command.PlaceStructure(player, "moxie", 100000, 0, 0, 0)).EntityId;
            TickTo(w, P.DayTicks + 10);
            w.Tick();
            Assert.That(w.GetStructure(start)!.RtgW, Is.EqualTo(P.ById["moxie"].StartRtgW));
            Assert.That(w.GetStructure(start)!.Power, Is.EqualTo(1000), "o O₂ da base nunca para");
            Assert.That(w.GetStructure(built)!.Power, Is.EqualTo(0));
        }

        [Test]
        public void Save_KeepsBatteryChargeAndRtg()
        {
            var w = NewWorld();
            int moxie = Spawn(w, "moxie", 0), bat = Spawn(w, "battery", 50);
            w.GetStructure(bat)!.Charge = 12345;
            var loaded = World.Load(Data, w.Save());
            Assert.That(loaded.GetStructure(bat)!.Charge, Is.EqualTo(12345));
            Assert.That(loaded.GetStructure(moxie)!.RtgW, Is.EqualTo(P.ById["moxie"].StartRtgW));
            Assert.That(loaded.SolTick, Is.EqualTo(w.SolTick));
            Assert.That(loaded.PowerNetworks.Count, Is.EqualTo(2));
        }

        [Test]
        public void EveryPowerEntry_IsACatalogPiece()
        {
            Assert.That(P.Entries.Select(e => e.Id), Is.All.Matches<string>(id => Data.CatalogById.ContainsKey(id)));
            Assert.That(P.ById["solar_tracker"].PeakW, Is.GreaterThan(P.ById["solar_panel"].PeakW), "rastreador rende mais");
            Assert.That(Data.CatalogById["solar_tracker"].Locked, Is.True, "rastreador vem da pesquisa");
        }
    }
}
