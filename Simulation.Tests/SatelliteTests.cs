using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    public class SatelliteTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static int ScanTicks => Data.Satellite.ScanTicks;
        static int Cells => Data.Satellite.SectorCells;

        static World NewWorld() => new World(Data, new[]
        {
            new ResourceNode { X = 10, Y = 10, Item = "iron_ore" },          // setor (0, 0)
            new ResourceNode { X = -1, Y = Cells, Item = "martian_soil" },       // setor (-1, 1)
        });

        static void Run(World w, int ticks) { for (int i = 0; i < ticks; i++) w.Tick(); }

        [Test]
        public void SectorOf_RoundsDownForNegativeCells()
        {
            var w = NewWorld();
            Assert.That(w.SectorOf(0, 0), Is.EqualTo((0, 0)));
            Assert.That(w.SectorOf(Cells - 1, Cells), Is.EqualTo((0, 1)));
            Assert.That(w.SectorOf(-1, -Cells), Is.EqualTo((-1, -1)));
            Assert.That(w.SectorOf(-Cells - 1, 0), Is.EqualTo((-2, 0)));
        }

        [Test]
        public void Scan_RevealsSectorAfterScanTicks()
        {
            var w = NewWorld();
            var node = w.NodeAt(10, 10)!;
            Assert.That(w.Apply(Command.QueueScan(0, 0)).Ok);
            Run(w, ScanTicks - 1);
            Assert.That(w.IsDiscovered(node), Is.False);
            w.Tick();
            Assert.That(w.IsDiscovered(node), Is.True);
            Assert.That(w.Satellite.Queue, Is.Empty);
            Assert.That(w.IsDiscovered(w.NodeAt(-1, Cells)!), Is.False);
        }

        [Test]
        public void Queue_ScansOneSectorAtATimeInOrder()
        {
            var w = NewWorld();
            w.Apply(Command.QueueScan(0, 0));
            w.Apply(Command.QueueScan(-1, 1));
            Run(w, ScanTicks);
            Assert.That(w.IsScanned(0, 0), Is.True);
            Assert.That(w.IsScanned(-1, 1), Is.False);
            Run(w, ScanTicks);
            Assert.That(w.IsScanned(-1, 1), Is.True);
        }

        [Test]
        public void Queue_RejectsDuplicatesScannedAndFull()
        {
            var w = NewWorld();
            w.Apply(Command.RevealSector(5, 5));
            Assert.That(w.Apply(Command.QueueScan(5, 5)).Reason, Is.EqualTo("already_scanned"));
            w.Apply(Command.QueueScan(0, 0));
            Assert.That(w.Apply(Command.QueueScan(0, 0)).Reason, Is.EqualTo("already_queued"));
            for (int i = 1; i < Data.Satellite.MaxQueue; i++) Assert.That(w.Apply(Command.QueueScan(i, 0)).Ok);
            Assert.That(w.Apply(Command.QueueScan(99, 0)).Reason, Is.EqualTo("queue_full"));
        }

        [Test]
        public void Cancel_FrontSectorLosesProgress()
        {
            var w = NewWorld();
            w.Apply(Command.QueueScan(0, 0));
            w.Apply(Command.QueueScan(1, 0));
            Run(w, ScanTicks / 2);
            Assert.That(w.Apply(Command.CancelScan(0, 0)).Ok);
            Assert.That(w.Satellite.Progress, Is.EqualTo(0));
            Run(w, ScanTicks);
            Assert.That(w.IsScanned(1, 0), Is.True);
            Assert.That(w.IsScanned(0, 0), Is.False);
            Assert.That(w.Apply(Command.CancelScan(0, 0)).Reason, Is.EqualTo("not_queued"));
        }

        [Test]
        public void Reveal_IsInstantAndLeavesTheQueue()
        {
            var w = NewWorld();
            w.Apply(Command.QueueScan(0, 0));
            Assert.That(w.Apply(Command.RevealSector(0, 0)).Ok);
            Assert.That(w.IsScanned(0, 0), Is.True);
            Assert.That(w.Satellite.Queue, Is.Empty);
        }

        [Test]
        public void SaveLoad_KeepsScannedSectorsQueueAndProgress()
        {
            var w = NewWorld();
            w.Apply(Command.RevealSector(0, 0));
            w.Apply(Command.QueueScan(-1, 1));
            Run(w, 100);
            var loaded = World.Load(Data, w.Save());
            Assert.That(loaded.IsScanned(0, 0), Is.True);
            Assert.That(loaded.Satellite.Progress, Is.EqualTo(100));
            Run(loaded, ScanTicks - 100);
            Assert.That(loaded.IsScanned(-1, 1), Is.True);
        }
    }
}
