using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Máquinas funcionando (D36): extrator → tubo → forno → tubo → depósito, energia, à mão, receita, desmontar, save.
    public class MachineTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static int Ix(string id) => Data.ItemIndex(id);

        // Linha reta, tudo com giro 0, fluxo para −X (portas: Data/buildings.json). Extrator no depósito da célula (0, 0).
        sealed class Line
        {
            public World W = null!;
            public int P, Miner, Tube1, Smelter, Tube2, Box;
            public Structure S(int id) => W.GetStructure(id)!;
        }

        static World NewWorld() => new World(Data, new[] { new ResourceNode { X = 0, Y = 0, Item = "iron_ore", Grade = Grade.Medium } });

        static int Spawn(World w, string def, int x, int y, int z = 0, int yaw = 0) =>
            w.Apply(Command.SpawnStructure(def, x, y, z, yaw)).EntityId;

        /// <summary>Baterias cheias ao lado (o bastante para extrator + forno). batteries = 0: sem energia.</summary>
        static void Batteries(World w, int count, int x = -5000)
        {
            for (int i = 0; i < count; i++)
            {
                var b = w.GetStructure(Spawn(w, "battery", x, 0))!;
                b.Charge = Data.Power.ById["battery"].Capacity;
            }
            Wiring.All(w);   // D40: tudo no chão, sem fundação → cabo
        }

        static Line Build(int batteries = 2)
        {
            var l = new Line { W = NewWorld() };
            l.P = l.W.Apply(Command.AddPlayer()).EntityId;
            l.Miner = Spawn(l.W, "Miner", 0, 0);            // Out_1 em (−2000, 1650)
            l.Tube1 = Spawn(l.W, "Conveyor", -4000, 650);   // A (−2000) → B (−6000)
            l.Smelter = Spawn(l.W, "Smelter", -10000, 650); // In_1 (−6000), Out_1 (−14000)
            l.Tube2 = Spawn(l.W, "Conveyor", -16000, 650);  // A (−14000) → B (−18000)
            l.Box = Spawn(l.W, "Storage", -18450, 650);     // In_1 (−18000)
            Batteries(l.W, batteries);
            return l;
        }

        static void Run(World w, int ticks) { for (int i = 0; i < ticks; i++) w.Tick(); }

        [Test]
        public void ExtractorTubeFurnaceStorage_ProducesIngots()
        {
            var l = Build();
            Assert.That(l.W.TubeLines.Count, Is.EqualTo(2));
            Assert.That(l.W.TubeLines.Select(t => (t.Source, t.Sink)), Is.EqualTo(new[] { (l.Miner, l.Smelter), (l.Smelter, l.Box) }));
            Assert.That(l.S(l.Miner).Item, Is.EqualTo(Ix("iron_ore")));
            Run(l.W, 20 * 120);   // 2 min
            int ingots = l.S(l.Box).In[Ix("iron_ingot")];
            Assert.That(ingots, Is.InRange(50, 60), "forno a 30/min, menos o tempo de encher a linha");
            Assert.That(l.S(l.Miner).Out.Sum(), Is.GreaterThanOrEqualTo(Data.CatalogById["Miner"].OutputCap - 1),
                "o extrator (60/min) é mais rápido que o forno (30/min): a saída dele fica cheia");
            Assert.That(l.S(l.Smelter).State, Is.EqualTo(MachineState.Working));
        }

        [Test]
        public void Tube_QueuesWithSpacingWhenTheEndIsBlocked()
        {
            var l = Build();
            l.W.Apply(Command.SetRecipe(l.Smelter, "make_concrete"));   // minério não entra mais: a linha 1 trava
            Run(l.W, 20 * 30);
            var tube = l.S(l.Tube1);
            int len = Data.CatalogById["Conveyor"].LengthMm, gap = Data.CatalogById["Conveyor"].TubeSpacing;
            Assert.That(tube.Cargo.Count, Is.EqualTo(len / gap + 1), "fila cheia: um a cada espaçamento, da ponta para trás");
            Assert.That(tube.CargoPos.Last(), Is.EqualTo(len), "o da frente parado na ponta");
            for (int i = 1; i < tube.CargoPos.Count; i++) Assert.That(tube.CargoPos[i] - tube.CargoPos[i - 1], Is.GreaterThanOrEqualTo(gap));
            Assert.That(l.S(l.Miner).Out[Ix("iron_ore")], Is.EqualTo(Data.CatalogById["Miner"].OutputCap), "nada se perde: fica na saída");
            Assert.That(l.S(l.Miner).State, Is.EqualTo(MachineState.OutputFull));
            Assert.That(l.S(l.Smelter).State, Is.EqualTo(MachineState.NoInput));
        }

        [Test]
        public void Speed_IsProportionalToPower()
        {
            // Um forno sozinho com minério à mão: 1 bateria (15 kW) = 100%; dois fornos na mesma bateria = 50% cada.
            int Ingots(int furnaces)
            {
                var w = NewWorld();
                int p = w.Apply(Command.AddPlayer()).EntityId;
                var ids = Enumerable.Range(0, furnaces).Select(i => Spawn(w, "Smelter", 0, 0, i * 1000)).ToList();
                Batteries(w, 1, 0);
                foreach (var id in ids) w.GetStructure(id)!.In[Ix("iron_ore")] = 10;
                Run(w, 40 * 4);   // 4 receitas a 100%
                Assert.That(w.GetStructure(ids[0])!.State, Is.EqualTo(furnaces == 1 ? MachineState.Working : MachineState.LowPower));
                return w.GetStructure(ids[0])!.Out[Ix("iron_ingot")];
            }
            Assert.That(Ingots(1), Is.EqualTo(4));
            Assert.That(Ingots(2), Is.EqualTo(2));

            var dark = Build(batteries: 0);
            Run(dark.W, 100);
            Assert.That(dark.S(dark.Miner).State, Is.EqualTo(MachineState.NoPower));
            Assert.That(dark.S(dark.Miner).Out.Sum(), Is.Zero);
        }

        [Test]
        public void HandInsertAndTake_RespectInventoryAndStacks()
        {
            var l = Build();
            int ore = Ix("iron_ore"), ingot = Ix("iron_ingot");
            l.W.Apply(Command.GiveItems(l.P, ore, 30));
            var r = l.W.Apply(Command.MachineInsert(l.P, l.Smelter, ore, 30));
            Assert.That(r.Items![ore], Is.EqualTo(Data.CatalogById["Smelter"].InputCap), "só o que cabe na entrada");
            Assert.That(Inventory.CountOf(l.W.GetPlayer(l.P)!.Inventory, ore), Is.EqualTo(30 - r.Items[ore]));
            Assert.That(l.W.Apply(Command.MachineInsert(l.P, l.Smelter, ore, 5)).Reason, Is.EqualTo("machine_full"));
            Assert.That(l.W.Apply(Command.MachineInsert(l.P, l.Smelter, Ix("basalt"), 1)).Reason, Is.EqualTo("item_not_accepted"));

            Assert.That(l.W.Apply(Command.MachineTake(l.P, l.Smelter, ore, 3, fromInput: true)).Items![ore], Is.EqualTo(3));
            l.S(l.Box).In[ingot] = 5000;   // mais que o inventário aguenta (pilha 50)
            var take = l.W.Apply(Command.MachineTake(l.P, l.Box, ingot, 5000, fromInput: true));
            var inv = l.W.GetPlayer(l.P)!.Inventory;
            Assert.That(take.Items![ingot], Is.EqualTo(Inventory.CountOf(inv, ingot)));
            Assert.That(l.S(l.Box).In[ingot], Is.EqualTo(5000 - take.Items[ingot]), "o que não coube fica na caixa");
            Assert.That(inv.All(s => !s.Empty));
            Assert.That(l.W.Apply(Command.MachineTake(l.P, l.Box, ingot, 1, fromInput: true)).Reason, Is.EqualTo("inventory_full"));
            Assert.That(l.W.Apply(Command.MachineTake(l.P, l.Smelter, ingot, 1)).Reason, Is.EqualTo("stock_empty"));
        }

        [Test]
        public void SetRecipe_ChangesWhatTheFurnaceMakes()
        {
            var l = Build();
            Assert.That(l.S(l.Smelter).Recipe, Is.EqualTo("smelt_iron"), "a 1ª receita é a padrão");
            Assert.That(l.W.Apply(Command.SetRecipe(l.Smelter, "assemble_plate")).Reason, Is.EqualTo("invalid_recipe"));
            Assert.That(l.W.Apply(Command.SetRecipe(l.Miner, "smelt_iron")).Reason, Is.EqualTo("no_recipe_choice"));
            Assert.That(l.W.Apply(Command.SetRecipe(l.Smelter, "make_concrete")).Ok);
            l.S(l.Smelter).In[Ix("basalt")] = 4;
            Run(l.W, 80 * 2);
            int c = Ix("concrete");
            Assert.That(l.S(l.Smelter).Out[c] + l.S(l.Tube2).Cargo.Count(i => i == c) + l.S(l.Box).In[c], Is.EqualTo(2));
        }

        [Test]
        public void Dismantle_DropsTheContentsOnTheGround()
        {
            var l = Build();
            Run(l.W, 20 * 20);
            var smelter = l.S(l.Smelter);
            var tube = l.S(l.Tube1);
            int inside = smelter.In.Sum() + smelter.Out.Sum(), inTube = tube.Cargo.Count;
            Assert.That(inside + inTube, Is.GreaterThan(0));
            l.W.Apply(Command.SetFreeBuild(true));
            l.W.Apply(Command.RemoveStructure(l.P, l.Smelter));
            l.W.Apply(Command.RemoveStructure(l.P, l.Tube1));
            var (cx, cy) = World.CellOf(-10000, 0);
            var (tx, ty) = World.CellOf(-4000, 0);
            Assert.That(l.W.DropAt(cx, cy)!.Items.Sum(), Is.EqualTo(inside));
            Assert.That(l.W.DropAt(tx, ty)!.Items.Sum(), Is.EqualTo(inTube));
            Assert.That(l.W.TubeLines, Is.Empty, "sem forno e sem tubo não há linha");
        }

        [Test]
        public void SaveLoad_MidProduction_ContinuesTheSame()
        {
            var a = Build();
            Run(a.W, 20 * 17 + 7);
            var b = World.Load(Data, a.W.Save());
            Run(a.W, 20 * 30);
            Run(b, 20 * 30);
            Assert.That(b.Save(), Is.EqualTo(a.W.Save()));
            Assert.That(b.GetStructure(a.Box)!.In[Ix("iron_ingot")], Is.GreaterThan(0));
        }

        [Test]
        public void Extractor_NeedsAFreeDeposit()
        {
            var w = NewWorld();
            Assert.That(w.Apply(Command.SpawnStructure("Miner", 40000, 0, 40000, 0)).Reason, Is.EqualTo("needs_deposit"));
            Assert.That(w.Apply(Command.SpawnStructure("Miner", 1000, 0, 1000, 0)).Ok);
            Assert.That(w.Apply(Command.SpawnStructure("Miner", 3000, 0, 3000, 0)).Reason, Is.EqualTo("deposit_taken"));
            int p = w.Apply(Command.AddPlayer()).EntityId;
            foreach (var c in Data.CatalogById["Miner"].Cost) w.Apply(Command.GiveItems(p, Ix(c.Key), c.Value));
            Assert.That(w.Apply(Command.PlaceStructure(p, "Miner", 2000, 0, 2000, 0)).Reason, Is.EqualTo("deposit_taken"));
            Assert.That(Inventory.CountOf(w.GetPlayer(p)!.Inventory, Ix("iron_plate")), Is.EqualTo(36), "não pagou");
        }

        [Test]
        public void Connector_SplitsEvenly()
        {
            // Extrator → tubo → conector → 2 tubos → 2 depósitos (o conector em −6500; saídas para −X e para +Z).
            var w = NewWorld();
            int miner = Spawn(w, "Miner", 0, 0);
            Spawn(w, "Conveyor", -4000, 650);                   // A −2000 → B −6000
            Spawn(w, "tube_connector", -6500, 650);              // A −6000, B −7000, C (−6500, z 500), D (−6500, z −500)
            Spawn(w, "Conveyor", -9000, 650);                    // A −7000 → B −11000
            int box1 = Spawn(w, "Storage", -11450, 650);
            Spawn(w, "Conveyor", -6500, 650, 2500, 900);         // giro 90°: A (−6500, z 500) → B (−6500, z 4500)
            int box2 = Spawn(w, "Storage", -6500, 650, 4950, 900);  // In_1 (450, 0, 0) girado 90° = (0, 0, −450)
            Batteries(w, 1, -3000);
            Assert.That(w.TubeLines.Count, Is.EqualTo(3));
            Run(w, 20 * 60);
            int a = w.GetStructure(box1)!.In.Sum(), b = w.GetStructure(box2)!.In.Sum();
            Assert.That(a + b, Is.GreaterThan(40));
            Assert.That(System.Math.Abs(a - b), Is.LessThanOrEqualTo(1), "divide por igual");
            Assert.That(w.GetStructure(miner)!.Item, Is.EqualTo(Ix("iron_ore")));
        }

        [Test]
        public void UpgradeKit_RaisesTierInPlace_KeepsTheTubes()
        {
            var l = Build();
            int kit = Ix("upgrade_kit");
            Assert.That(l.W.Apply(Command.UpgradeMachine(l.P, l.Smelter)).Reason, Is.EqualTo("missing_items"));
            l.W.Apply(Command.GiveItems(l.P, kit, 5));
            Assert.That(l.W.Apply(Command.UpgradeMachine(l.P, l.Smelter)).Ok);
            Assert.That(l.S(l.Smelter).Tier, Is.EqualTo(2));
            Assert.That(l.W.TubeLines.Count, Is.EqualTo(2), "continua ligado");
            Assert.That(l.W.TierPercent(l.S(l.Smelter)), Is.EqualTo(Data.CatalogById["Smelter"].Tiers[1]));
            l.W.Apply(Command.UpgradeMachine(l.P, l.Smelter));
            Assert.That(l.W.Apply(Command.UpgradeMachine(l.P, l.Smelter)).Reason, Is.EqualTo("max_tier"));
            Assert.That(Inventory.CountOf(l.W.GetPlayer(l.P)!.Inventory, kit), Is.EqualTo(3));
            Assert.That(l.W.Apply(Command.UpgradeMachine(l.P, l.Tube1)).Reason, Is.EqualTo("not_a_machine"));
        }
    }
}
