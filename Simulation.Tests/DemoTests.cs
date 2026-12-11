using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Vitrine de fábrica (TESTE, Data/demo.json): tudo encaixado, itens chegando nas caixas e energia que nunca zera.
    public class DemoTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static int Ix(string id) => Data.ItemIndex(id);
        const int Minute = 20 * 60;

        sealed class Area { public DemoAreaDef Def = null!; public List<Structure> Parts = new List<Structure>(); }

        // Cada área no centro da célula do seu depósito, como o SimulationHost faz no Unity (chão plano em y = 0).
        static (World w, List<Area> areas) Build()
        {
            var defs = Data.Demo.Areas;
            var nodes = defs.Select((a, i) =>
            {
                string ore = a.Name.Contains("ferro") ? "iron_ore" : "basalt";
                return new ResourceNode { X = i * 100, Y = 0, Item = ore, Grade = Grade.Medium };
            }).ToArray();
            var w = new World(Data, nodes);
            var areas = new List<Area>();
            for (int i = 0; i < defs.Count; i++)
            {
                int before = w.Structures.Count;
                Assert.That(w.SpawnDemo(defs[i], i * 100 * World.CellMm + World.CellMm / 2, 0, World.CellMm / 2), Is.Empty, defs[i].Name);
                areas.Add(new Area { Def = defs[i], Parts = w.Structures.Skip(before).ToList() });
            }
            return (w, areas);
        }

        static IEnumerable<Structure> Boxes(Area a) => a.Parts.Where(p => Data.CatalogById[p.Def].Machine == MachineKind.Storage);
        static int InBoxes(Area a, string item) => Boxes(a).Sum(b => b.In[Ix(item)]);

        [Test]
        public void Demo_IsEnabledAndHasBothLines()
        {
            Assert.That(Data.Demo.Enabled, Is.True, "a vitrine está desligada em Data/demo.json");
            Assert.That(Data.Demo.Areas.Count, Is.EqualTo(2));
        }

        [Test]
        public void Demo_EverythingIsLinked()
        {
            var (w, areas) = Build();
            var lines = w.TubeLines;
            var tubesInLines = new HashSet<int>(lines.Where(l => l.Sink != 0).SelectMany(l => l.Tubes));
            foreach (var a in areas)
                foreach (var st in a.Parts)
                {
                    var def = Data.CatalogById[st.Def];
                    string who = $"{a.Def.Name} / {st.Def} em ({st.X}, {st.Z})";
                    if (def.Machine == MachineKind.Tube)
                        Assert.That(tubesInLines, Does.Contain(st.Id), $"{who}: tubo fora de uma linha completa");
                    if (def.Ports.Count == 0 || def.Machine == MachineKind.Tube || def.Machine == MachineKind.Connector) continue;
                    int outs = def.Ports.Count(p => p.IsOut);
                    Assert.That(lines.Count(l => l.Source == st.Id && l.Sink != 0), Is.EqualTo(outs), $"{who}: saída solta");
                    if (def.Ports.Any(p => p.IsIn))   // a Montadora usa só In_1 (In_2 fica livre de propósito)
                        Assert.That(lines.Count(l => l.Sink == st.Id), Is.GreaterThanOrEqualTo(1), $"{who}: entrada solta");
                }
        }

        [Test]
        public void Demo_ProducesThroughAWholeSolAndPowerNeverDrops()
        {
            var (w, areas) = Build();
            var iron = areas.Single(a => a.Def.Name.Contains("ferro"));
            var basalt = areas.Single(a => a.Def.Name.Contains("basalto"));
            var loads = areas.SelectMany(a => a.Parts)
                .Where(p => Data.Power.ById.TryGetValue(p.Def, out var e) && e.LoadW > 0).ToList();
            Assert.That(loads.Count, Is.GreaterThan(5));

            int ticks = (int)Data.Power.SolTicks + 2 * Minute;   // um sol inteiro (com a noite) e um pouco
            int minPower = 1000, at = -1;
            int warm = 3 * Minute, measure = 10 * Minute;   // mede o ritmo antes de as caixas encherem
            int ingot0 = 0, plate0 = 0, concrete0 = 0, ingotM = 0, plateM = 0, concreteM = 0;
            for (int t = 1; t <= ticks; t++)
            {
                w.Tick();
                foreach (var p in loads)
                    if (p.Power < minPower) { minPower = p.Power; at = t; }
                if (t == warm) { ingot0 = InBoxes(iron, "iron_ingot"); plate0 = InBoxes(iron, "iron_plate"); concrete0 = InBoxes(basalt, "concrete"); }
                if (t == warm + measure)
                {
                    ingotM = InBoxes(iron, "iron_ingot") - ingot0;
                    plateM = InBoxes(iron, "iron_plate") - plate0;
                    concreteM = InBoxes(basalt, "concrete") - concrete0;
                }
            }
            double perMin(int n) => n * 1.0 / (measure / Minute);
            TestContext.WriteLine($"por minuto: lingotes {perMin(ingotM):0.#}, placas {perMin(plateM):0.#}, concreto {perMin(concreteM):0.#}; " +
                $"energia mínima {minPower}‰ (tick {at}); no fim: lingotes {InBoxes(iron, "iron_ingot")}, placas {InBoxes(iron, "iron_plate")}, " +
                $"concreto {InBoxes(basalt, "concrete")}");
            foreach (var net in w.PowerNetworks)
                TestContext.WriteLine($"rede: {net.Members.Count} peças, guardado {net.StoredWh}/{net.CapacityWh} Wh");

            Assert.That(minPower, Is.EqualTo(1000), "energia faltou em algum momento (dia ou noite)");
            Assert.That(perMin(ingotM), Is.InRange(25, 35), "metade dos lingotes (60/min dos 2 fornos) vai para a caixa");
            Assert.That(perMin(plateM), Is.InRange(12, 18), "a Montadora recebe 30 lingotes/min → 15 placas/min");
            Assert.That(perMin(concreteM), Is.InRange(12, 18), "forno de concreto: 2 basalto → 1 em 4 s = 15/min");
            var fluids = basalt.Parts.Where(p => p.Def == "moisture_extractor" || p.Def == "moisture_extractor_dome" || p.Def == "moxie").ToList();
            Assert.That(fluids.Count, Is.EqualTo(3), "extrator de umidade v1 + v2 (domo) + MOXIE");
            foreach (var f in fluids) Assert.That(f.Out.Sum(), Is.GreaterThan(0), $"{f.Def} não produziu (estoque interno)");
        }
    }
}
