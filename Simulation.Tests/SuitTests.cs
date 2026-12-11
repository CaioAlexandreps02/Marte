using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Bateria do traje (Caio 11/12/2026): gasta fora, mais coletando; recarrega pendurado na estação do traje.
    public class SuitTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static SuitDef S => Data.Suit;

        static (World w, Player p) New()
        {
            var w = new World(Data, new[] { new ResourceNode { X = 3, Y = 4, Item = "iron_ore", Grade = Grade.Medium } });
            return (w, w.GetPlayer(w.Apply(Command.AddPlayer()).EntityId)!);
        }

        [Test]
        public void Drains_Outside_MoreWhileCollecting_NotIndoors()
        {
            var (w, p) = New();
            Assert.That(p.SuitCharge, Is.EqualTo(S.Capacity), "começa cheio");
            w.Tick();
            Assert.That(S.Capacity - p.SuitCharge, Is.EqualTo(S.OutsideW));
            w.Apply(Command.StartCollect(p.Id, 3, 4));
            long before = p.SuitCharge; w.Tick();
            Assert.That(before - p.SuitCharge, Is.EqualTo(S.OutsideW + S.CollectW));
            w.Apply(Command.StopCollect(p.Id));
            w.Apply(Command.SetPlayerIndoors(p.Id, true));
            before = p.SuitCharge; w.Tick();
            Assert.That(p.SuitCharge, Is.EqualTo(before), "dentro da base não gasta");
        }

        [Test]
        public void EmptyBattery_StopsTheLaser()
        {
            var (w, p) = New();
            w.Apply(Command.StartCollect(p.Id, 3, 4));
            p.SuitCharge = S.OutsideW + S.CollectW;
            w.Tick();
            Assert.That(p.SuitCharge, Is.Zero);
            Assert.That(p.Collecting, Is.False);
            Assert.That(w.Apply(Command.StartCollect(p.Id, 3, 4)).Reason, Is.EqualTo("suit_empty"));
        }

        [Test]
        public void DockedOnTheStation_ChargesFromTheGrid_ThenWear()
        {
            var (w, p) = New();
            int station = w.Apply(Command.SpawnStructure("suit_station", 0, 0, 0, 0)).EntityId;
            var bat = w.GetStructure(w.Apply(Command.SpawnStructure("battery", 1000, 0, 0, 0)).EntityId)!;
            Wiring.All(w);
            bat.Charge = Data.Power.ById["battery"].Capacity;
            w.Apply(Command.SpawnCable(station, bat.Id));
            p.SuitCharge = 0;

            Assert.That(w.Apply(Command.DockSuit(p.Id, station)).Reason, Is.EqualTo("not_indoors"));
            w.Apply(Command.SetPlayerIndoors(p.Id, true));
            Assert.That(w.Apply(Command.DockSuit(p.Id, station)).Ok);
            Assert.That(w.Apply(Command.StartCollect(p.Id, 3, 4)).Reason, Is.EqualTo("no_suit"));
            w.Tick();
            Assert.That(w.PowerNetworkOf(station)!.DemandW, Is.EqualTo(S.ChargeW), "a estação puxa a recarga");
            for (long i = 0; i < S.Capacity / S.ChargeW + 5; i++) w.Tick();
            Assert.That(p.SuitCharge, Is.EqualTo(S.Capacity));
            w.Tick();
            Assert.That(w.PowerNetworkOf(station)!.DemandW, Is.Zero, "cheio: para de puxar");
            Assert.That(w.Apply(Command.WearSuit(p.Id)).Ok);
            Assert.That(p.SuitDock, Is.EqualTo(-1));
        }

        [Test]
        public void StationWithoutPower_DoesNotCharge()
        {
            var (w, p) = New();
            int station = w.Apply(Command.SpawnStructure("suit_station", 0, 0, 0, 0)).EntityId;
            w.Apply(Command.SetPlayerIndoors(p.Id, true));
            p.SuitCharge = 100;
            w.Apply(Command.DockSuit(p.Id, station));
            for (int i = 0; i < 50; i++) w.Tick();
            Assert.That(p.SuitCharge, Is.EqualTo(100));
        }

        [Test]
        public void WithoutTheSuit_TheAirlockDoesNotDepressurize()
        {
            var (w, p) = New();
            int station = w.Apply(Command.SpawnStructure("suit_station", 0, 0, 0, 0)).EntityId;
            int airlock = w.Apply(Command.SpawnStructure("airlock", 20000, 0, 0, 0)).EntityId;
            w.Apply(Command.SetPlayerIndoors(p.Id, true));
            w.Apply(Command.DockSuit(p.Id, station));
            w.Apply(Command.SetAirlockOccupant(airlock, p.Id, true));
            Assert.That(w.Apply(Command.CycleAirlock(airlock)).Reason, Is.EqualTo("no_suit"));
            w.Apply(Command.WearSuit(p.Id));
            Assert.That(w.Apply(Command.CycleAirlock(airlock)).Ok);
        }
    }
}
