using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Fabricador (D19/D37): fila pelo PAD, material sai do inventário no pedido, lotes, peças na bandeja, energia, save.
    public class FabricatorTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static int Ix(string id) => Data.ItemIndex(id);

        static (World w, int p, int fab) New(bool power = true)
        {
            var w = new World(Data, new ResourceNode[0]);
            int p = w.Apply(Command.AddPlayer()).EntityId;
            int fab = w.Apply(Command.SpawnStructure("fabricator", 0, 0, 0, 0)).EntityId;
            if (power)
            {
                var b = w.GetStructure(w.Apply(Command.SpawnStructure("battery", 2000, 0, 0, 0)).EntityId)!;
                b.Charge = Data.Power.ById["battery"].Capacity;
                Wiring.All(w);
            }
            return (w, p, fab);
        }

        static void Run(World w, int ticks) { for (int i = 0; i < ticks; i++) w.Tick(); }

        [Test]
        public void Enqueue_TakesMaterial_PrintsInLots_PiecesGoToTheTray()
        {
            var (w, p, fab) = New();
            var r = Data.Fabricator["print_iron_plate"];
            int ingot = Ix("iron_ingot"), plate = Ix("iron_plate");
            Assert.That(w.Apply(Command.FabricatorEnqueue(p, fab, r.Id, 12)).Reason, Is.EqualTo("missing_items"));
            w.Apply(Command.GiveItems(p, ingot, 50));
            Assert.That(w.Apply(Command.FabricatorEnqueue(p, fab, r.Id, 12)).Ok);
            Assert.That(Inventory.CountOf(w.GetPlayer(p)!.Inventory, ingot), Is.EqualTo(50 - 12 * r.InputCount));
            var st = w.GetStructure(fab)!;

            Run(w, r.BaseTicks + r.TicksPerPiece - 1);
            Assert.That(st.Out[plate], Is.Zero);
            Assert.That(w.FabricatorLot(st, out _, out int pieces, out _, out double piece, out _));
            Assert.That(pieces, Is.EqualTo(r.MaxPerBatch));
            Assert.That(piece, Is.GreaterThan(0.9));
            Run(w, 1);
            Assert.That(st.Out[plate], Is.EqualTo(1), "1ª peça: baseTicks + ticksPerPiece");
            Run(w, r.TicksPerPiece * (r.MaxPerBatch - 1));
            Assert.That(st.Out[plate], Is.EqualTo(r.MaxPerBatch), "lote 1 inteiro");
            Run(w, r.BaseTicks + r.TicksPerPiece * 2);
            Assert.That(st.Out[plate], Is.EqualTo(12));
            Assert.That(st.Jobs, Is.Empty);
            Assert.That(w.FabricatorLot(st, out _, out _, out _, out _, out _), Is.False);

            var got = w.Apply(Command.MachineTake(p, fab, plate, 100));
            Assert.That(got.Items![plate], Is.EqualTo(12), "tira da bandeja à mão");
        }

        [Test]
        public void Cancel_ReturnsTheMaterialOfThePiecesNotPrinted()
        {
            var (w, p, fab) = New();
            var r = Data.Fabricator["print_iron_beam"];
            int ingot = Ix("iron_ingot");
            w.Apply(Command.GiveItems(p, ingot, 50));
            w.Apply(Command.FabricatorEnqueue(p, fab, r.Id, 4));
            w.Apply(Command.FabricatorEnqueue(p, fab, "print_iron_plate", 2));
            Assert.That(w.GetStructure(fab)!.Jobs.Select(j => j.Recipe), Is.EqualTo(new[] { r.Id, "print_iron_plate" }));
            Run(w, r.BaseTicks + r.TicksPerPiece);   // 1 viga pronta
            Assert.That(w.Apply(Command.FabricatorCancel(p, fab, 0)).Items![ingot], Is.EqualTo(3 * r.InputCount));
            Assert.That(Inventory.CountOf(w.GetPlayer(p)!.Inventory, ingot), Is.EqualTo(50 - 4 * 3 - 2 * 2 + 3 * 3));
            Assert.That(w.GetStructure(fab)!.Jobs.Single().Recipe, Is.EqualTo("print_iron_plate"));
            Assert.That(w.Apply(Command.FabricatorCancel(p, fab, 5)).Reason, Is.EqualTo("invalid_job"));
        }

        [Test]
        public void PartialPower_PrintsSlower_NoPowerStops()
        {
            var (w, p, fab) = New(power: false);
            w.Apply(Command.GiveItems(p, Ix("iron_ingot"), 50));
            w.Apply(Command.FabricatorEnqueue(p, fab, "print_iron_plate", 1));
            Run(w, 200);
            Assert.That(w.GetStructure(fab)!.State, Is.EqualTo(MachineState.NoPower));
            Assert.That(w.GetStructure(fab)!.Progress, Is.Zero);

            var (h, hp, hfab) = New();
            int other = h.Apply(Command.SpawnStructure("fabricator", 0, 0, 1000, 0)).EntityId;   // 2 × 10 kW numa bateria de 15 kW = 75%
            Wiring.All(h);
            h.Apply(Command.GiveItems(hp, Ix("iron_ingot"), 50));
            h.Apply(Command.FabricatorEnqueue(hp, hfab, "print_iron_plate", 1));
            h.Apply(Command.FabricatorEnqueue(hp, other, "print_iron_plate", 1));
            Run(h, 100);
            Assert.That(h.GetStructure(hfab)!.State, Is.EqualTo(MachineState.LowPower), "os dois imprimindo dividem a bateria");
            Assert.That(h.GetStructure(hfab)!.Progress, Is.EqualTo(100 * 750), "75% da energia = 75% da velocidade");
        }

        [Test]
        public void SaveLoad_MidLot_ContinuesTheSame()
        {
            var (w, p, fab) = New();
            w.Apply(Command.GiveItems(p, Ix("iron_ingot"), 50));
            w.Apply(Command.FabricatorEnqueue(p, fab, "print_iron_beam", 7));
            Run(w, 333);
            var b = World.Load(Data, w.Save());
            Run(w, 500); Run(b, 500);
            Assert.That(b.Save(), Is.EqualTo(w.Save()));
            var stF = w.GetStructure(fab)!;
            Assert.That(stF.Out[Ix("iron_beam")], Is.GreaterThan(0));
            w.Apply(Command.SetFreeBuild(true));
            int left = stF.Jobs.Sum(j => j.Count) * Data.Fabricator["print_iron_beam"].InputCount;
            int tray = stF.Out[Ix("iron_beam")];
            w.Apply(Command.RemoveStructure(p, fab));
            var drop = w.DropAt(0, 0)!;
            Assert.That((drop.Items[Ix("iron_ingot")], drop.Items[Ix("iron_beam")]), Is.EqualTo((left, tray)), "desmontar: fila e bandeja caem no chão");
        }
    }
}
