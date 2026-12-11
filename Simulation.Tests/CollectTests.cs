using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    public class CollectTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static readonly int Ore = Data.ItemIndex("iron_ore");
        static int Ticks(Grade g) => Data.Collection.HandTicksPerItem[g];

        static (World w, int player) NewWorld(Grade grade = Grade.Medium)
        {
            var w = new World(Data, new[] { new ResourceNode { X = 3, Y = 4, Item = "iron_ore", Grade = grade } });
            return (w, w.Apply(Command.AddPlayer()).EntityId);
        }

        static void Run(World w, int ticks) { for (int i = 0; i < ticks; i++) w.Tick(); }
        static int Ores(World w, int p) => Inventory.CountOf(w.GetPlayer(p)!.Inventory, Ore);

        [TestCase(Grade.Low)]
        [TestCase(Grade.Medium)]
        [TestCase(Grade.High)]
        public void Collect_GivesOneItemPerHandTicksOfTheGrade(Grade grade)
        {
            var (w, p) = NewWorld(grade);
            Assert.That(w.Apply(Command.StartCollect(p, 3, 4)).Ok);
            Run(w, Ticks(grade) * 5 - 1);
            Assert.That(Ores(w, p), Is.EqualTo(4));
            w.Tick();
            Assert.That(Ores(w, p), Is.EqualTo(5));
        }

        [Test]
        public void HigherGrade_IsFaster()
        {
            Assert.That(Ticks(Grade.High), Is.LessThan(Ticks(Grade.Medium)));
            Assert.That(Ticks(Grade.Medium), Is.LessThan(Ticks(Grade.Low)));
        }

        [Test]
        public void Stop_EndsCollectionAndDropsPartialProgress()
        {
            var (w, p) = NewWorld();
            w.Apply(Command.StartCollect(p, 3, 4));
            Run(w, Ticks(Grade.Medium) - 1);
            w.Apply(Command.StopCollect(p));
            Run(w, Ticks(Grade.Medium) * 3);
            Assert.That(Ores(w, p), Is.EqualTo(0));
            Assert.That(w.GetPlayer(p)!.Collecting, Is.False);
        }

        [Test]
        public void Collect_StopsWhenInventoryIsFull()
        {
            var (w, p) = NewWorld(Grade.High);
            int capacity = Data.Player.InventorySlots * Data.Items[Ore].Stack;
            w.Apply(Command.GiveItems(p, Ore, capacity - 2));
            w.Apply(Command.StartCollect(p, 3, 4));
            Run(w, Ticks(Grade.High) * 10);
            Assert.That(Ores(w, p), Is.EqualTo(capacity));
            Assert.That(w.GetPlayer(p)!.Collecting, Is.False);
            Assert.That(w.Apply(Command.StartCollect(p, 3, 4)).Reason, Is.EqualTo("inventory_full"));
        }

        [Test]
        public void BareGround_GivesMartianSoil_AndNeedsAKnownPlayer()
        {
            var (w, p) = NewWorld();
            Assert.That(w.Apply(Command.StartCollect(p, 0, 0)).Ok, "chão sem nó = solo marciano (D26)");
            Run(w, w.HandTicks(w.CollectTarget(0, 0)));
            Assert.That(Inventory.CountOf(w.GetPlayer(p)!.Inventory, Data.ItemIndex("martian_soil")), Is.EqualTo(1));
            Assert.That(w.Apply(Command.StartCollect(999, 3, 4)).Reason, Is.EqualTo("unknown_player"));
        }

        [Test]
        public void Save_KeepsCollectionInProgress()
        {
            var (w, p) = NewWorld();
            w.Apply(Command.StartCollect(p, 3, 4));
            Run(w, Ticks(Grade.Medium) + 5);
            var loaded = World.Load(Data, w.Save());
            Run(loaded, Ticks(Grade.Medium) - 5);
            Assert.That(Ores(loaded, p), Is.EqualTo(2));
        }

        [Test]
        public void NodesFile_Loads()
        {
            var nodes = GameData.LoadNodes(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
            Assert.That(nodes, Is.Not.Empty);
            foreach (var n in nodes) Data.ItemIndex(n.Item);   // item existe
        }
    }
}
