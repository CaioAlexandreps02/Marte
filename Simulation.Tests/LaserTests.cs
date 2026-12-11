using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Laser da mão (D41): guardar, montar aos poucos e analisar (Ciência + liberar construções).
    public class LaserTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static CollectionDef L => Data.Collection;

        static (World w, Player p) New()
        {
            var w = new World(Data, new[] { new ResourceNode { X = 3, Y = 4, Item = "iron_ore", Grade = Grade.Medium } });
            return (w, w.GetPlayer(w.Apply(Command.AddPlayer()).EntityId)!);
        }

        static int Give(World w, Player p, string building)
        {
            foreach (var c in Data.CatalogById[building].Cost) w.Apply(Command.GiveItems(p.Id, Data.ItemIndex(c.Key), c.Value));
            return w.Apply(Command.PlaceStructure(p.Id, building, 0, 0, 0, 0)).EntityId;
        }

        [Test]
        public void Placed_IsAFrame_TheLaserAssemblesItOverTime_ThenItWorks()
        {
            var (w, p) = New();
            int pole = Give(w, p, "charging_post");
            var st = w.GetStructure(pole)!;
            Assert.That(st.BuildLeft, Is.GreaterThan(0), "colocada = em montagem");
            Assert.That(st.BuildTotal, Is.EqualTo(L.MinBuildTicks).Or.GreaterThan(L.MinBuildTicks));
            Assert.That(w.PowerNetworkOf(pole), Is.Null, "em montagem não entra na rede");

            Assert.That(w.Apply(Command.StartAssemble(p.Id, pole)).Ok);
            for (int i = 0; i < st.BuildTotal / 2; i++) w.Tick();
            Assert.That(w.BuildProgress(st), Is.EqualTo(0.5).Within(0.05));
            w.Apply(Command.StopCollect(p.Id));
            w.Tick();
            Assert.That(w.BuildProgress(st), Is.EqualTo(0.5).Within(0.05), "soltou o laser: para");

            w.Apply(Command.StartAssemble(p.Id, pole));
            while (st.BuildLeft > 0) w.Tick();
            Assert.That(p.Assembling, Is.EqualTo(-1));
            Assert.That(w.PowerNetworkOf(pole), Is.Not.Null, "pronta: entra na rede");
            Assert.That(w.Apply(Command.StartAssemble(p.Id, pole)).Reason, Is.EqualTo("already_built"));
        }

        [Test]
        public void Assembling_UsesSuitEnergy()
        {
            var (w, p) = New();
            int pole = Give(w, p, "charging_post");
            w.Apply(Command.SetPlayerIndoors(p.Id, true));
            w.Apply(Command.StartAssemble(p.Id, pole));
            long before = p.SuitCharge; w.Tick();
            Assert.That(before - p.SuitCharge, Is.EqualTo(Data.Suit.CollectW));
        }

        [Test]
        public void Holstered_TheLaserDoesNothing()
        {
            var (w, p) = New();
            w.Apply(Command.StartCollect(p.Id, 3, 4));
            w.Apply(Command.HolsterLaser(p.Id, true));
            Assert.That(p.Collecting, Is.False, "guardar para o laser");
            Assert.That(w.Apply(Command.StartCollect(p.Id, 3, 4)).Reason, Is.EqualTo("laser_holstered"));
            Assert.That(w.Apply(Command.StartAnalyze(p.Id, 3, 4)).Reason, Is.EqualTo("laser_holstered"));
            w.Apply(Command.HolsterLaser(p.Id, false));
            Assert.That(w.Apply(Command.StartCollect(p.Id, 3, 4)).Ok);
        }

        [Test]
        public void Analyze_FirstTimeGivesScience_AndUnlocks()
        {
            var (w, p) = New();
            foreach (var c in Data.CatalogById["Smelter"].Cost) w.Apply(Command.GiveItems(p.Id, Data.ItemIndex(c.Key), c.Value));
            Assert.That(w.Unlocked("Smelter"), Is.False);
            Assert.That(w.Apply(Command.PlaceStructure(p.Id, "Smelter", 0, 0, 0, 0)).Reason, Is.EqualTo("not_analyzed"));

            Assert.That(w.Apply(Command.StartAnalyze(p.Id, 3, 4)).Ok);
            for (int i = 0; i < L.AnalyzeTicks - 1; i++) w.Tick();
            Assert.That(w.IsAnalyzed("iron_ore"), Is.False);
            w.Tick();
            Assert.That(w.IsAnalyzed("iron_ore"), Is.True);
            Assert.That(w.Science, Is.EqualTo(L.SciencePerNewItem));
            Assert.That(w.Unlocked("Smelter"), Is.True);
            Assert.That(w.Apply(Command.PlaceStructure(p.Id, "Smelter", 0, 0, 0, 0)).Ok);

            w.Apply(Command.StartAnalyze(p.Id, 3, 4));
            for (int i = 0; i < L.AnalyzeTicks; i++) w.Tick();
            Assert.That(w.Science, Is.EqualTo(L.SciencePerNewItem), "2ª análise do mesmo material não dá Ciência");
        }
    }
}
