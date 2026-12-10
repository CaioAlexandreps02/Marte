using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Comandos do PAD (D20): dividir, descartar, ordenar, módulos de carga e satélite.
    public class PadTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static readonly int Ore = Data.ItemIndex("iron_ore");
        static readonly int Regolith = Data.ItemIndex("martian_soil");
        static readonly int Ingot = Data.ItemIndex("iron_ingot");
        static readonly int Module = Data.CargoModuleItem;
        static int Slots => Data.Player.InventorySlots;
        static int Extra => Data.Player.CargoModuleSlots;

        static (World w, int p) NewPlayer()
        {
            var w = new World(Data, new ResourceNode[0]);
            return (w, w.Apply(Command.AddPlayer()).EntityId);
        }

        static Slot[] Inv(World w, int p) => w.GetPlayer(p)!.Inventory;
        static string Reason(World w, Command c) => w.Apply(c).Reason ?? "ok";

        [Test]
        public void SplitSlot_MovesHalfToEmptySlot()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Ore, 7));
            Assert.That(w.Apply(Command.SplitSlot(p, 0, 5)).Ok);
            Assert.That((Inv(w, p)[0].Count, Inv(w, p)[5].Item, Inv(w, p)[5].Count), Is.EqualTo((4, Ore, 3)));

            w.Apply(Command.GiveItems(p, Regolith, 1));   // vai para o espaço 1
            Assert.That(Reason(w, Command.SplitSlot(p, 0, 5)), Is.EqualTo("slot_not_empty"));
            Assert.That(Reason(w, Command.SplitSlot(p, 1, 2)), Is.EqualTo("nothing_to_split"));
            Assert.That(Reason(w, Command.SplitSlot(p, 0, 0)), Is.EqualTo("invalid_slot"));
            Assert.That(Reason(w, Command.SplitSlot(p, 0, Slots)), Is.EqualTo("invalid_slot"));
        }

        [Test]
        public void DropSlot_PutsStackOnGroundAtPlayerCell_AndMerges()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Ore, 12));
            w.Apply(Command.GiveItems(p, Regolith, 5));
            Assert.That(Reason(w, Command.DropSlot(p, 0)), Is.EqualTo("player_position_unknown"));
            Assert.That(Inventory.CountOf(Inv(w, p), Ore), Is.EqualTo(12), "rejeitado não muda nada");

            w.Apply(Command.SetPlayerCell(p, 4, -2));
            var r = w.Apply(Command.DropSlot(p, 0));
            Assert.That(r.Ok);
            Assert.That(Inv(w, p)[0].Empty);
            w.Apply(Command.DropSlot(p, 1));
            var drop = w.DropAt(4, -2)!;
            Assert.That(drop.Id, Is.EqualTo(r.EntityId));
            Assert.That((drop.Items[Ore], drop.Items[Regolith], w.Drops.Count), Is.EqualTo((12, 5, 1)));
            Assert.That(Reason(w, Command.DropSlot(p, 0)), Is.EqualTo("slot_empty"));

            Assert.That(w.Apply(Command.PickUpDrop(p, drop.Id)).Ok, "o que foi descartado pode ser recolhido");
            Assert.That(Inventory.CountOf(Inv(w, p), Ore), Is.EqualTo(12));
        }

        [Test]
        public void SortInventory_MergesStacksByCategoryThenItem()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Module, 1));      // equipamento: vai pro fim
            w.Apply(Command.GiveItems(p, Ingot, 3));       // refinado
            w.Apply(Command.GiveItems(p, Ore, 10));        // bruto
            w.Apply(Command.GiveItems(p, Regolith, 4));    // bruto, índice menor que o minério
            w.Apply(Command.SplitSlot(p, 2, 10));          // minério em duas pilhas: 5 + 5
            Assert.That(w.Apply(Command.SortInventory(p)).Ok);

            var inv = Inv(w, p);
            Assert.That(inv.Take(4).Select(s => (s.Item, s.Count)),
                Is.EqualTo(new[] { (Regolith, 4), (Ore, 10), (Ingot, 3), (Module, 1) }));
            Assert.That(inv.Skip(4).All(s => s.Empty));
        }

        [Test]
        public void CargoModules_GrowAndShrinkTheSameGrid()
        {
            var (w, p) = NewPlayer();
            Assert.That(Reason(w, Command.EquipCargoModule(p, 0)), Is.EqualTo("no_cargo_module"));
            Assert.That(Reason(w, Command.EquipCargoModule(p, Data.Player.CargoModuleSockets)), Is.EqualTo("invalid_socket"));

            w.Apply(Command.GiveItems(p, Module, 2));
            Assert.That(w.Apply(Command.EquipCargoModule(p, 0)).Ok);
            Assert.That(Inv(w, p).Length, Is.EqualTo(Slots + Extra));
            Assert.That(Reason(w, Command.EquipCargoModule(p, 0)), Is.EqualTo("socket_occupied"));
            Assert.That(w.Apply(Command.EquipCargoModule(p, 1)).Ok);
            Assert.That(Inv(w, p).Length, Is.EqualTo(Slots + 2 * Extra));
            Assert.That(Inventory.CountOf(Inv(w, p), Module), Is.EqualTo(0));

            // Itens na última fileira impedem tirar o módulo.
            w.Apply(Command.GiveItems(p, Ore, 1));
            w.Apply(Command.MoveSlot(p, 0, Inv(w, p).Length - 1));
            Assert.That(Reason(w, Command.UnequipCargoModule(p, 0)), Is.EqualTo("extra_slots_not_empty"));
            Assert.That(Inv(w, p).Length, Is.EqualTo(Slots + 2 * Extra));

            w.Apply(Command.MoveSlot(p, Inv(w, p).Length - 1, 0));
            Assert.That(w.Apply(Command.UnequipCargoModule(p, 0)).Ok);
            Assert.That(Inv(w, p).Length, Is.EqualTo(Slots + Extra));
            Assert.That(Inventory.CountOf(Inv(w, p), Module), Is.EqualTo(1), "módulo volta para o inventário");
            Assert.That(Reason(w, Command.UnequipCargoModule(p, 0)), Is.EqualTo("socket_empty"));
        }

        [Test]
        public void UnequipCargoModule_NeedsRoomForTheModule()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Module, 1));
            w.Apply(Command.EquipCargoModule(p, 0));
            w.Apply(Command.GiveItems(p, Ore, Slots * Data.Items[Ore].Stack));  // enche os espaços de base
            Assert.That(Inv(w, p).Skip(Slots).All(s => s.Empty));
            Assert.That(Reason(w, Command.UnequipCargoModule(p, 0)), Is.EqualTo("inventory_full"));
        }

        [Test]
        public void ScanSector_BaseAreaStartsScanned_OneScanAtATime()
        {
            var sat = Data.Satellite;
            var (w, _) = NewPlayer();
            int bx = sat.BaseSector[0], bz = sat.BaseSector[1], r = sat.InitialRadius;
            Assert.That(w.ScannedSectorCount, Is.EqualTo((2 * r + 1) * (2 * r + 1)));
            Assert.That(w.IsSectorScanned(bx, bz) && w.IsSectorScanned(bx + r, bz - r));
            Assert.That(w.IsSectorScanned(bx + r + 1, bz), Is.False);

            Assert.That(Reason(w, Command.ScanSector(bx, bz)), Is.EqualTo("already_scanned"));
            Assert.That(Reason(w, Command.ScanSector(sat.Columns, 0)), Is.EqualTo("invalid_sector"));
            Assert.That(Reason(w, Command.ScanSector(0, -1)), Is.EqualTo("invalid_sector"));
            Assert.That(w.Apply(Command.ScanSector(0, 0)).Ok);
            // Ocupado: o próximo entra na fila (um por vez + fila) até maxQueue; depois "scan_busy".
            Assert.That(w.Apply(Command.ScanSector(1, 0)).Ok);
            Assert.That(Reason(w, Command.ScanSector(1, 0)), Is.EqualTo("already_queued"));
            for (int i = 1; i < sat.MaxQueue; i++) Assert.That(w.Apply(Command.ScanSector(1 + i, 0)).Ok);
            Assert.That(Reason(w, Command.ScanSector(0, 1)), Is.EqualTo("scan_busy"));

            for (int t = 0; t < sat.ScanTicks - 1; t++) w.Tick();
            Assert.That(w.IsSectorScanned(0, 0), Is.False);
            w.Tick();
            Assert.That(w.IsSectorScanned(0, 0));
            Assert.That(w.ScanningSector, Is.EqualTo(1), "o primeiro da fila começa sozinho");
            Assert.That(w.ScanQueue.Count, Is.EqualTo(sat.MaxQueue - 1));
        }

        [Test]
        public void CancelScan_RemovesFromQueueOrStopsCurrent()
        {
            var (w, _) = NewPlayer();
            w.Apply(Command.ScanSector(0, 0));
            w.Apply(Command.ScanSector(1, 0));
            w.Apply(Command.ScanSector(2, 0));
            for (int t = 0; t < 100; t++) w.Tick();
            Assert.That(w.Apply(Command.CancelScan(1, 0)).Ok);
            Assert.That(w.ScanQueue, Is.EqualTo(new[] { 2 }));
            Assert.That(w.Apply(Command.CancelScan(0, 0)).Ok, "cancelar o atual passa pro próximo");
            Assert.That((w.ScanningSector, w.ScanProgress, w.ScanQueue.Count), Is.EqualTo((2, 0, 0)));
            Assert.That(Reason(w, Command.CancelScan(5, 5)), Is.EqualTo("not_queued"));
        }

        [Test]
        public void Nodes_AreDiscoveredWhenTheirSectorIsScanned()
        {
            var sat = Data.Satellite;
            var hidden = new ResourceNode { X = 1, Y = 1, Item = "iron_ore", Sector = 0 };
            var visible = new ResourceNode { X = 2, Y = 2, Item = "martian_soil", Sector = -1 };
            var w = new World(Data, new[] { hidden, visible });
            Assert.That((w.IsDiscovered(hidden), w.IsDiscovered(visible)), Is.EqualTo((false, true)));
            w.Apply(Command.ScanSector(0, 0));
            for (int t = 0; t < sat.ScanTicks; t++) w.Tick();
            Assert.That(w.IsDiscovered(hidden));
            Assert.That(sat.SectorAt(1.5, 0.5), Is.EqualTo(0));
            Assert.That(sat.SectorAt(-0.1, 0), Is.EqualTo(-1));
        }

        [Test]
        public void Save_RoundTripsModulesCellAndScan()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.GiveItems(p, Module, 1));
            w.Apply(Command.EquipCargoModule(p, 1));
            w.Apply(Command.GiveItems(p, Ore, 30));
            w.Apply(Command.MoveSlot(p, 0, Slots + 2));
            w.Apply(Command.SetPlayerCell(p, -7, 9));
            w.Apply(Command.ScanSector(0, 0));
            for (int t = 0; t < 10; t++) w.Tick();

            var json = w.Save();
            var loaded = World.Load(Data, json);
            Assert.That(loaded.Save(), Is.EqualTo(json));
            var lp = loaded.GetPlayer(p)!;
            Assert.That((lp.Inventory.Length, lp.CargoModules[1], lp.Inventory[Slots + 2].Count), Is.EqualTo((Slots + Extra, true, 30)));
            Assert.That((loaded.ScanningSector, loaded.ScanProgress), Is.EqualTo((0, 10)));
            Assert.That(loaded.Apply(Command.UnequipCargoModule(p, 1)).Reason, Is.EqualTo("extra_slots_not_empty"));

            // Mesmo depois de carregar, a varredura termina no mesmo tick dos dois lados.
            for (int t = 0; t < Data.Satellite.ScanTicks; t++) { w.Tick(); loaded.Tick(); }
            Assert.That(loaded.Save(), Is.EqualTo(w.Save()));
        }

        [Test]
        public void Catalog_HasEveryBuildingTypeAndValidCosts()
        {
            Assert.That(Data.Catalog.Count(b => b.Type != null), Is.EqualTo(Data.Buildings.Count));
            Assert.That(Data.Catalog.All(b => b.Name != "" && b.Category != "" && b.Cost.Count > 0));
            Assert.That(Data.Items.All(i => i.CategoryOrder >= 0 && i.UsedIn != ""));
        }
    }
}
