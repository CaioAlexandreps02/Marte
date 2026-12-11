using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Robôs com bateria (D34) e máquina parada gastando pouco (idlePercent).
    public class RobotTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static World NewWorld() => new World(Data, new ResourceNode[0]);
        static int Spawn(World w, string def, int xM, int zM = 0) => w.Apply(Command.SpawnStructure(def, xM * 1000, 0, zM * 1000, 0)).EntityId;

        [Test]
        public void Robot_RunsLow_GoesToThePost_Recharges_AndComesBack()
        {
            var w = NewWorld();
            var rd = Data.Power.RobotById["robot_multi"];
            var robot = w.GetStructure(Spawn(w, "robot_multi", 0))!;
            int post = Spawn(w, "charging_post", 20);
            var bat = w.GetStructure(Spawn(w, "battery", 22))!;
            Wiring.All(w);
            bat.Charge = Data.Power.ById["battery"].Capacity;
            w.Apply(Command.SpawnCable(post, bat.Id));
            Assert.That(robot.Charge, Is.EqualTo(rd.Capacity), "chega carregado");

            int guard = 0;
            while (robot.Robot == RobotMode.Work && guard++ < 100000) w.Tick();
            Assert.That(robot.Robot, Is.EqualTo(RobotMode.ToCharger));
            Assert.That(robot.Charge * 100, Is.LessThanOrEqualTo(rd.Capacity * rd.LowPercent));
            Assert.That(robot.RobotTarget, Is.EqualTo(post));

            while (robot.Robot == RobotMode.ToCharger && guard++ < 200000) w.Tick();
            Assert.That(robot.Robot, Is.EqualTo(RobotMode.Charging));
            Assert.That(robot.X, Is.EqualTo(20000 - rd.ChargeRangeMm), "para ao alcance do poste");
            w.Tick();
            Assert.That(w.PowerNetworkOf(post)!.DemandW, Is.EqualTo(rd.ChargeW), "o poste puxa a recarga do robô");

            while (robot.Robot == RobotMode.Charging && guard++ < 300000) w.Tick();
            Assert.That(robot.Charge, Is.EqualTo(rd.Capacity));
            while (robot.Robot == RobotMode.ToHome && guard++ < 400000) w.Tick();
            Assert.That(robot.Robot, Is.EqualTo(RobotMode.Work));
            Assert.That((robot.X, robot.Z), Is.EqualTo((0, 0)), "voltou ao posto");
        }

        [Test]
        public void Robot_WithoutPower_WaitsAtThePost()
        {
            var w = NewWorld();
            var robot = w.GetStructure(Spawn(w, "robot_multi", 0))!;
            Spawn(w, "charging_post", 10);   // poste sem rede com energia
            int guard = 0;
            while (robot.Robot != RobotMode.Charging && guard++ < 200000) w.Tick();
            long c = robot.Charge;
            for (int i = 0; i < 100; i++) w.Tick();
            Assert.That(robot.Robot, Is.EqualTo(RobotMode.Charging));
            Assert.That(robot.Charge, Is.EqualTo(c), "sem energia no poste, não carrega");
        }

        [Test]
        public void IdleMachine_DrawsOnlyIdlePercent()
        {
            var w = NewWorld();
            int fab = Spawn(w, "fabricator", 0);
            var bat = w.GetStructure(Spawn(w, "battery", 2))!;
            Wiring.All(w);
            bat.Charge = Data.Power.ById["battery"].Capacity;
            w.Apply(Command.SpawnCable(fab, bat.Id));
            w.Tick(); w.Tick();   // 1º tick: estado ainda não calculado; depois, parado sem pedido
            Assert.That(w.GetStructure(fab)!.State, Is.EqualTo(MachineState.NoInput));
            Assert.That(w.PowerNetworkOf(fab)!.DemandW, Is.EqualTo(Data.Power.ById["fabricator"].LoadW * Data.Power.IdlePercent / 100));
        }
    }
}
