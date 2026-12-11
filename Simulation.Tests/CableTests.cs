using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Cabos de energia e condução da base (D40; D42 definitivo: só a base conduz, fundações não).
    public class CableTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static int CableItem => Data.ItemIndex(Data.Power.Cable.Item);

        static int Spawn(World w, string def, int xMm, int zMm = 0, int yMm = 0) =>
            w.Apply(Command.SpawnStructure(def, xMm, yMm, zMm, 0)).EntityId;

        static (World w, int p) New(int cables = 0)
        {
            var w = new World(Data, new ResourceNode[0]);
            int p = w.Apply(Command.AddPlayer()).EntityId;
            if (cables > 0) w.Apply(Command.GiveItems(p, CableItem, cables));
            return (w, p);
        }

        static int Cables(World w, int p) => Inventory.CountOf(w.GetPlayer(p)!.Inventory, CableItem);
        static bool Same(World w, int a, int b) => w.PowerNetworkOf(a) != null && w.PowerNetworkOf(a) == w.PowerNetworkOf(b);

        static int ChargedBattery(World w, int xMm)
        {
            int id = Spawn(w, "battery", xMm);
            w.GetStructure(id)!.Charge = Data.Power.ById["battery"].Capacity;
            return id;
        }

        [Test]
        public void SnappedBaseModules_ShareEnergy()
        {
            var (w, p) = New(100);
            int bat = ChargedBattery(w, -10000);
            long rm = Data.Power.ById["base_module"].BaseMm, rc = Data.Power.ById["corridor_short"].BaseMm;
            int moduleA = Spawn(w, "base_module", 0);
            int corridor = Spawn(w, "corridor_short", (int)(rm + rc));
            int moduleB = Spawn(w, "base_module", (int)(2 * rm + 2 * rc));   // módulo ↔ corredor ↔ módulo encaixados
            int loose = Spawn(w, "base_module", 60000);                       // longe, solto
            Assert.That(Same(w, moduleA, moduleB) && Same(w, moduleA, corridor), "a base encaixada é uma rede só");
            Assert.That(Same(w, bat, moduleA), Is.False, "ligar a base à rede ainda precisa de cabo");
            Assert.That(w.Apply(Command.ConnectCable(p, bat, moduleA)).Ok);
            Assert.That(w.Apply(Command.ConnectCable(p, bat, corridor)).Reason, Is.EqualTo("no_socket"), "corredor não tem tomada");
            w.Tick();
            Assert.That(w.GetStructure(moduleB)!.Power, Is.EqualTo(1000), "a energia passa pelo corredor até o outro módulo");
            Assert.That(w.GetStructure(loose)!.Power, Is.EqualTo(0));
        }

        [Test]
        public void FurnitureInsideAModule_GetsItsEnergy()
        {
            var (w, p) = New(100);
            int bat = ChargedBattery(w, -10000);
            int module = Spawn(w, "base_module", 0);
            int terminal = Spawn(w, "wall_terminal", 3000, 1000, 800);      // dentro do módulo
            int outside = Spawn(w, "wall_terminal", 30000);                   // fora de tudo
            int smelter = Spawn(w, "Smelter", 0, -3000);                      // máquina dentro do raio não é móvel
            Assert.That(w.Apply(Command.ConnectCable(p, bat, module)).Ok);
            w.Tick();
            Assert.That(Same(w, module, terminal));
            Assert.That(w.GetStructure(terminal)!.Power, Is.EqualTo(1000));
            Assert.That(w.GetStructure(outside)!.Power, Is.EqualTo(0));
            Assert.That(Same(w, module, smelter), Is.False, "máquinas só por cabo");
        }

        [Test]
        public void TouchingFoundations_DoNotLinkMachines()
        {
            var (w, _) = New();
            int f1 = Spawn(w, "foundation_4x4", 0), f2 = Spawn(w, "foundation_4x4", 4000);
            int bat = Spawn(w, "battery", 0, 0, 650), smelter = Spawn(w, "Smelter", 4000, 0, 650);
            Assert.That(Same(w, bat, smelter), Is.False);
            Assert.That(w.PowerNetworkOf(f1), Is.Null, "fundação não entra na rede");
            Assert.That(w.PowerNetworkOf(f2), Is.Null);
        }

        [Test]
        public void MachineOnAFoundation_WithoutCable_HasNoPower()
        {
            var (w, p) = New(100);
            Spawn(w, "foundation_4x4", 0);
            int bat = ChargedBattery(w, 1000);
            int smelter = Spawn(w, "Smelter", -1000, 0, 650);
            w.Tick();
            Assert.That(w.GetStructure(smelter)!.Power, Is.EqualTo(0), "na mesma fundação da bateria, sem cabo");
            Assert.That(w.Apply(Command.ConnectCable(p, bat, smelter)).Ok);
            w.Tick();
            Assert.That(w.GetStructure(smelter)!.Power, Is.EqualTo(1000));
        }

        [Test]
        public void Cable_JoinsTwoNetworks_AndSpendsOnePerHalfMetre()
        {
            var (w, p) = New(200);
            int a = Spawn(w, "battery", 0), b = Spawn(w, "base_module", 10200);
            Assert.That(Same(w, a, b), Is.False, "sem cabo, separadas");
            var r = w.Apply(Command.ConnectCable(p, a, b));
            Assert.That(r.Ok, r.Reason);
            Assert.That(Same(w, a, b));
            Assert.That(w.GetCable(r.EntityId)!.Items, Is.EqualTo(21), "10,2 m / 0,5 m = 20,4 → 21");
            Assert.That(Cables(w, p), Is.EqualTo(200 - 21));
            Assert.That(w.CablesAt(a), Is.EqualTo(1));
            Assert.That(w.Apply(Command.ConnectCable(p, b, a)).Reason, Is.EqualTo("already_connected"));
        }

        [Test]
        public void Cable_RespectsReach_ThePoleReachesFurther()
        {
            var (w, p) = New(1000);
            double maxM = Data.Power.Cable.MaxM;
            int a = Spawn(w, "battery", 0), near = Spawn(w, "solar_panel", (int)(maxM * 1000)), far = Spawn(w, "solar_panel", (int)(maxM * 1000) + 1);
            Assert.That(w.Apply(Command.ConnectCable(p, a, near)).Ok, "no limite exato");
            Assert.That(w.Apply(Command.ConnectCable(p, a, far)).Reason, Is.EqualTo("too_far"));
            int pole = Spawn(w, "power_pole", -(int)(maxM * 1000) - 10000);
            Assert.That(w.Apply(Command.ConnectCable(p, pole, a)).Ok, "o poste estica o cabo");
            Assert.That(Data.Power.CableReachMm("power_pole", "battery"), Is.GreaterThan((long)(maxM * 1000)));
            int corridor = Spawn(w, "corridor_short", 3000);
            Assert.That(w.Apply(Command.ConnectCable(p, a, corridor)).Reason, Is.EqualTo("no_socket"));
        }

        [Test]
        public void Cable_SocketLimit_PoleTakesMore()
        {
            var (w, p) = New(1000);
            int hub = Spawn(w, "battery", 0);
            int n = Data.Power.MaxCables("battery");
            for (int i = 0; i < n; i++) Assert.That(w.Apply(Command.ConnectCable(p, hub, Spawn(w, "solar_panel", 3000, i * 3000))).Ok);
            Assert.That(w.Apply(Command.ConnectCable(p, hub, Spawn(w, "solar_panel", -3000))).Reason, Is.EqualTo("socket_full"));
            Assert.That(Data.Power.MaxCables("power_pole"), Is.GreaterThan(n));
        }

        [Test]
        public void Cable_WithoutEnoughCable_FailsAndSpendsNothing()
        {
            var (w, p) = New(5);
            int a = Spawn(w, "battery", 0), b = Spawn(w, "solar_panel", 5000);   // 5 m = 10 cabos
            Assert.That(w.Apply(Command.ConnectCable(p, a, b)).Reason, Is.EqualTo("missing_items"));
            Assert.That(Cables(w, p), Is.EqualTo(5));
            Assert.That(w.Cables, Is.Empty);
            Assert.That(Same(w, a, b), Is.False);
        }

        [Test]
        public void RemoveCable_GivesTheCablesBack_AndSplitsTheNetwork()
        {
            var (w, p) = New(100);
            int a = Spawn(w, "battery", 0), b = Spawn(w, "solar_panel", 4000);
            int id = w.Apply(Command.ConnectCable(p, a, b)).EntityId;
            Assert.That(Cables(w, p), Is.EqualTo(92));
            var r = w.Apply(Command.RemoveCable(p, id));
            Assert.That(r.Ok);
            Assert.That(r.Items![CableItem], Is.EqualTo(8));
            Assert.That(Cables(w, p), Is.EqualTo(100));
            Assert.That(Same(w, a, b), Is.False);
            Assert.That(w.Apply(Command.RemoveCable(p, id)).Reason, Is.EqualTo("unknown_entity"));
        }

        [Test]
        public void DismantlingAnEnd_RemovesItsCables_AndGivesThemBack()
        {
            var (w, p) = New(100);
            int a = Spawn(w, "battery", 0), b = Spawn(w, "solar_panel", 4000), c = Spawn(w, "solar_panel", -4000);
            w.Apply(Command.ConnectCable(p, a, b));
            w.Apply(Command.ConnectCable(p, a, c));
            Assert.That(Cables(w, p), Is.EqualTo(84));
            int before = Cables(w, p);
            Assert.That(w.Apply(Command.RemoveStructure(p, a)).Ok);
            Assert.That(w.Cables, Is.Empty);
            Assert.That(Cables(w, p) - before, Is.EqualTo(16), "os dois cabos voltam ao inventário");
            Assert.That(Same(w, b, c), Is.False);
        }

        [Test]
        public void SaveLoad_KeepsTheCables()
        {
            var (w, p) = New(100);
            int a = Spawn(w, "battery", 0), b = Spawn(w, "solar_panel", 4000);
            int id = w.Apply(Command.ConnectCable(p, a, b)).EntityId;
            var loaded = World.Load(Data, w.Save());
            Assert.That(loaded.Cables.Select(c => (c.Id, c.A, c.B, c.Items)), Is.EqualTo(w.Cables.Select(c => (c.Id, c.A, c.B, c.Items))));
            Assert.That(Same(loaded, a, b));
            int next = loaded.Apply(Command.SpawnStructure("battery", 9000, 0, 0, 0)).EntityId;
            Assert.That(next, Is.GreaterThan(id), "ids continuam crescendo");
            Assert.That(loaded.Apply(Command.RemoveCable(p, id)).Items![CableItem], Is.EqualTo(8));
        }

        [Test]
        public void Fabricator_PrintsSeveralCablesPerIngot()
        {
            var (w, p) = New();
            int fab = Spawn(w, "fabricator", 0);
            var bat = w.GetStructure(Spawn(w, "battery", 2000))!;
            bat.Charge = Data.Power.ById["battery"].Capacity;
            Wiring.All(w);
            var f = Data.Fabricator["print_power_cable"];
            w.Apply(Command.GiveItems(p, Data.ItemIndex("copper_ingot"), 2));
            Assert.That(w.Apply(Command.FabricatorEnqueue(p, fab, "print_power_cable", 2)).Ok);
            for (int i = 0; i < f.BaseTicks + 2 * f.TicksPerPiece + 5; i++) w.Tick();
            Assert.That(w.GetStructure(fab)!.Out[CableItem], Is.EqualTo(2 * f.OutputCount));
        }

        [Test]
        public void CopperChain_OreToIngotToCable_InTheData()
        {
            Assert.That(Data.Recipes["smelt_copper"].Output, Is.EqualTo("copper_ingot"));
            Assert.That(Data.Recipes["assemble_cable"].OutputCount, Is.GreaterThan(Data.Fabricator["print_power_cable"].OutputCount),
                "a impressora faz o mesmo cabo, um pouco pior");
            Assert.That(Data.Items[CableItem].Stack, Is.GreaterThanOrEqualTo(100), "cabo empilha muito");
            Assert.That(Data.Start.BaseBox.Any(c => c.Item == Data.Power.Cable.Item && c.Count > 0), "a caixa do pouso traz um rolo");
            Assert.That(Data.CatalogById["Smelter"].Recipes, Does.Contain("smelt_copper"));
            Assert.That(Data.CatalogById["assembler"].Recipes, Does.Contain("assemble_cable"));
        }
    }
}
