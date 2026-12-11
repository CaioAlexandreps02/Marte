using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Construção livre pelo PAD (D21/D24): estruturas com posição em mm e giro, pagas com o inventário.
    public class StructureTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));

        static (World w, int p) NewPlayer()
        {
            var w = new World(Data, new ResourceNode[0]);
            return (w, w.Apply(Command.AddPlayer()).EntityId);
        }

        static void GiveCost(World w, int p, BuildingDef def)
        {
            foreach (var c in def.Cost) w.Apply(Command.GiveItems(p, Data.ItemIndex(c.Key), c.Value));
        }

        [Test]
        public void Place_PaysTheCostAndKeepsPositionAndYaw()
        {
            var (w, p) = NewPlayer();
            var def = Data.CatalogById["corridor_short"];
            Assert.That(w.Apply(Command.PlaceStructure(p, def.Id, 1500, 400, -2000, 900)).Reason, Is.EqualTo("missing_items"));
            GiveCost(w, p, def);
            var r = w.Apply(Command.PlaceStructure(p, def.Id, 1500, 400, -2000, 900));
            Assert.That(r.Ok);
            var st = w.GetStructure(r.EntityId)!;
            Assert.That((st.Def, st.X, st.Y, st.Z, st.Yaw), Is.EqualTo((def.Id, 1500, 400, -2000, 900)));
            Assert.That(w.GetPlayer(p)!.Inventory.All(s => s.Empty), "custo saiu do inventário");
        }

        [Test]
        public void Place_RejectsUnknownLockedAndModelless()
        {
            var (w, p) = NewPlayer();
            Assert.That(w.Apply(Command.PlaceStructure(p, "nope", 0, 0, 0, 0)).Reason, Is.EqualTo("unknown_structure"));
            // Todo o catálogo tem modelo hoje (11/12/2026); a regra "sem modelo = não coloca" vale para entradas novas.
            foreach (var modelless in Data.Catalog.Where(b => b.Model == ""))
                Assert.That(w.Apply(Command.PlaceStructure(p, modelless.Id, 0, 0, 0, 0)).Reason, Is.EqualTo("unknown_structure"), "sem modelo");
            var locked = Data.Catalog.First(b => b.Locked && b.Model != "");
            GiveCost(w, p, locked);
            Assert.That(w.Apply(Command.PlaceStructure(p, locked.Id, 0, 0, 0, 0)).Reason, Is.EqualTo("locked"));
            w.Apply(Command.SetFreeBuild(true));
            Assert.That(w.Apply(Command.PlaceStructure(p, locked.Id, 0, 0, 0, 0)).Ok, Is.True, "construção livre ignora a pesquisa");
            w.Apply(Command.SetFreeBuild(false));
            Assert.That(w.Apply(Command.PlaceStructure(999, "corridor_short", 0, 0, 0, 0)).Reason, Is.EqualTo("unknown_player"));
        }

        [Test]
        public void Remove_RefundsTheCost()
        {
            var (w, p) = NewPlayer();
            var def = Data.CatalogById["base_module"];
            GiveCost(w, p, def);
            int id = w.Apply(Command.PlaceStructure(p, def.Id, 0, 0, 0, -450)).EntityId;
            Assert.That(w.GetStructure(id)!.Yaw, Is.EqualTo(3150), "giro normalizado para 0..3599");
            Assert.That(w.Apply(Command.RemoveStructure(p, id)).Ok);
            Assert.That(w.Structures, Is.Empty);
            foreach (var c in def.Cost)
                Assert.That(Inventory.CountOf(w.GetPlayer(p)!.Inventory, Data.ItemIndex(c.Key)), Is.EqualTo(c.Value));
            Assert.That(w.Apply(Command.RemoveStructure(p, id)).Reason, Is.EqualTo("unknown_entity"));
        }

        [Test]
        public void FreeBuild_PlacesWithoutCost_AndRemovesWithoutRefund()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.SetFreeBuild(true));
            int id = w.Apply(Command.PlaceStructure(p, "base_module", 0, 0, 0, 0)).EntityId;
            Assert.That(id, Is.GreaterThan(0));
            Assert.That(w.Apply(Command.RemoveStructure(p, id)).Ok);
            Assert.That(w.GetPlayer(p)!.Inventory.All(s => s.Empty), "sem custo e sem devolução");
            w.Apply(Command.SetFreeBuild(false));
            Assert.That(w.Apply(Command.PlaceStructure(p, "base_module", 0, 0, 0, 0)).Reason, Is.EqualTo("missing_items"));
            Assert.That(World.Load(Data, w.Save()).FreeBuild, Is.False);
        }

        [Test]
        public void StartStructures_AreCatalogEntriesWithModels_AndSpawnFree()
        {
            Assert.That(Data.Start.Structures, Is.Not.Empty);
            var w = new World(Data, new ResourceNode[0]);
            foreach (var s in Data.Start.Structures)
                Assert.That(w.Apply(Command.SpawnStructure(s.Id, 0, 0, 0, 0)).Ok, s.Id);
            Assert.That(w.Structures.Count, Is.EqualTo(Data.Start.Structures.Count));
        }

        [Test]
        public void Save_RoundTripsStructures()
        {
            var (w, p) = NewPlayer();
            w.Apply(Command.SpawnStructure("hub_x", 10, 20, 30, 1800));
            var json = w.Save();
            var loaded = World.Load(Data, json);
            Assert.That(loaded.Save(), Is.EqualTo(json));
            Assert.That(loaded.Structures.Single().Def, Is.EqualTo("hub_x"));
        }
    }
}
