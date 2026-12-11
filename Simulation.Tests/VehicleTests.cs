using System.IO;
using NUnit.Framework;

namespace Marte.Simulation.Tests
{
    // Dirigir veículos (D32): posição do veículo na simulação e bateria (gasta com o motor, recarrega no poste).
    public class VehicleTests
    {
        static readonly GameData Data = GameData.Load(Path.Combine(TestContext.CurrentContext.TestDirectory, "Data"));
        static VehicleDef Rover => Data.Vehicles["rover_open"];

        static (World w, int rover) NewRover(int xMm = 0, int zMm = 0)
        {
            var w = new World(Data, new ResourceNode[0]);
            return (w, w.Apply(Command.SpawnStructure("rover_open", xMm, 0, zMm, 0)).EntityId);
        }

        [Test]
        public void MoveStructure_UpdatesPositionAndYaw_MotorOnlyForVehicles()
        {
            var (w, id) = NewRover();
            Assert.That(w.Apply(Command.MoveStructure(id, 12000, 3500, -7000, -900)).Ok);
            var st = w.GetStructure(id)!;
            Assert.That((st.X, st.Y, st.Z, st.Yaw), Is.EqualTo((12000, 3500, -7000, 2700)));

            int post = w.Apply(Command.SpawnStructure("charging_post", 0, 0, 0, 0)).EntityId;
            Assert.That(w.Apply(Command.MoveStructure(post, 1, 1, 1, 0)).Ok, "garagem move qualquer estrutura");
            Assert.That(w.Apply(Command.SetVehicleMotor(post, true)).Reason, Is.EqualTo("not_a_vehicle"));
            Assert.That(w.Apply(Command.MoveStructure(999, 1, 1, 1, 0)).Reason, Is.EqualTo("unknown_entity"));
            Assert.That(World.Load(Data, w.Save()).GetStructure(id)!.X, Is.EqualTo(12000), "sobrevive ao save");
        }

        [Test]
        public void Battery_StartsFull_DrainsWithMotorOn_AndStopsAtZero()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            Assert.That(w.ChargePercent(st), Is.EqualTo(100));

            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(Rover.Capacity), "motor desligado e sem poste: não muda");

            w.Apply(Command.SetVehicleMotor(id, true));
            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(Rover.Capacity - Rover.DrainW));

            long ticksToEmpty = Rover.Capacity / Rover.DrainW + 1;
            for (long i = 0; i < ticksToEmpty; i++) w.Tick();
            Assert.That(st.Charge, Is.EqualTo(0));
            Assert.That(w.ChargePercent(st), Is.EqualTo(0));
        }

        [Test]
        public void Battery_RechargesOnlyStoppedNearAChargingPost()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            w.Apply(Command.SetVehicleMotor(id, true));
            for (int i = 0; i < 100; i++) w.Tick();
            long low = st.Charge;

            int range = Rover.ChargeRangeM * 1000;
            w.Apply(Command.SpawnStructure("charging_post", range + 1000, 0, 0, 0));   // longe demais
            // O poste precisa de energia (D34): duas baterias cheias ligadas nele dão conta da recarga inteira.
            foreach (var at in new[] { range + 2000, range + 3000 })
                w.GetStructure(w.Apply(Command.SpawnStructure("battery", at, 0, 0, 0)).EntityId)!.Charge = Data.Power.ById["battery"].Capacity;
            Wiring.All(w);
            w.Apply(Command.SetVehicleMotor(id, false));
            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(low), "fora do alcance do poste");

            w.Apply(Command.MoveStructure(id, 1000, 0, 0, 0));   // estacionou perto
            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(low + Rover.ChargeW));

            w.Apply(Command.SetVehicleMotor(id, true));
            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(low + Rover.ChargeW - Rover.DrainW), "motor ligado não recarrega");

            w.Apply(Command.SetVehicleMotor(id, false));
            for (int i = 0; i < 200; i++) w.Tick();
            Assert.That(st.Charge, Is.EqualTo(Rover.Capacity), "para no máximo");
        }

        [Test]
        public void Garage_RechargesParkedVehicle()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            st.Charge = 0;
            w.Apply(Command.SpawnStructure("garage", 2000, 0, 0, 0));   // rover estacionado na vaga, a 2 m do centro
            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(0), "garagem sem energia não recarrega");
            foreach (var at in new[] { 6000, 7000 })
                w.GetStructure(w.Apply(Command.SpawnStructure("battery", at, 0, 0, 0)).EntityId)!.Charge = Data.Power.ById["battery"].Capacity;
            Wiring.All(w);
            w.Tick();
            Assert.That(st.Charge, Is.EqualTo(Rover.ChargeW), "garagem com energia recarrega o veículo parado");
        }

        [Test]
        public void ChargingPost_WithoutPower_DoesNotRecharge()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            st.Charge = 0;
            w.Apply(Command.SpawnStructure("charging_post", 1000, 0, 0, 0));
            for (int i = 0; i < 20; i++) w.Tick();
            Assert.That(st.Charge, Is.EqualTo(0), "poste fora de qualquer rede com energia");
        }

        // ---------- D39: vida, conserto na garagem e porta-malas ----------

        static int Plate => Data.ItemIndex("iron_plate");
        static int Pipe => Data.ItemIndex("iron_pipe");

        [Test]
        public void Damage_LowersHealth_AndZeroLocksTheMotor()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            Assert.That(st.Health, Is.EqualTo(World.FullHealth));
            Assert.That(w.Apply(Command.DamageVehicle(id, 0)).Reason, Is.EqualTo("invalid_amount"));
            Assert.That(w.Apply(Command.DamageVehicle(id, 300)).Ok);
            Assert.That(st.Health, Is.EqualTo(700));

            w.Apply(Command.SetVehicleMotor(id, true));
            w.Apply(Command.DamageVehicle(id, 5000));
            Assert.That(st.Health, Is.EqualTo(0), "não passa de zero");
            Assert.That(st.MotorOn, Is.False, "quebrou: o motor para");
            Assert.That(w.Apply(Command.SetVehicleMotor(id, true)).Reason, Is.EqualTo("vehicle_broken"));
            Assert.That(w.Apply(Command.SetVehicleMotor(id, false)).Ok, "desligar sempre pode");
            Assert.That(World.Load(Data, w.Save()).GetStructure(id)!.Health, Is.EqualTo(0), "sobrevive ao save");
        }

        [Test]
        public void RepairCost_GrowsWithDamage_RoundedUpPer10Percent()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            Assert.That(w.RepairCost(st)[Plate], Is.EqualTo(0));
            st.Health = 990;   // 1% → arredonda para 10%
            Assert.That((w.RepairCost(st)[Plate], w.RepairCost(st)[Pipe]), Is.EqualTo((Rover.RepairPer10["iron_plate"], Rover.RepairPer10["iron_pipe"])));
            st.Health = 640;   // 36% → 4 passos
            Assert.That(w.RepairCost(st)[Plate], Is.EqualTo(4 * Rover.RepairPer10["iron_plate"]));
            st.Health = 0;
            Assert.That(w.RepairCost(st)[Pipe], Is.EqualTo(10 * Rover.RepairPer10["iron_pipe"]));
        }

        [Test]
        public void Repair_OnlyInGarage_ConsumesItems_FailsWithoutThem()
        {
            var (w, id) = NewRover();
            var st = w.GetStructure(id)!;
            int player = w.Apply(Command.AddPlayer()).EntityId;
            var inv = w.GetPlayer(player)!.Inventory;
            Assert.That(w.Apply(Command.RepairVehicle(player, id)).Reason, Is.EqualTo("not_in_garage"));
            int garage = w.Apply(Command.SpawnStructure("garage", 2000, 0, 0, 0)).EntityId;
            Assert.That(w.VehiclesIn(w.GetStructure(garage)!), Is.EquivalentTo(new[] { st }));
            Assert.That(w.Apply(Command.RepairVehicle(player, id)).Reason, Is.EqualTo("not_damaged"));

            w.Apply(Command.DamageVehicle(id, 250));   // 25% → 3 passos
            var cost = w.RepairCost(st);
            w.Apply(Command.GiveItems(player, Plate, cost[Plate] + 1));
            Assert.That(w.Apply(Command.RepairVehicle(player, id)).Reason, Is.EqualTo("missing_items"), "falta o tubo");
            Assert.That(Inventory.CountOf(inv, Plate), Is.EqualTo(cost[Plate] + 1), "falhou sem gastar nada");

            w.Apply(Command.GiveItems(player, Pipe, cost[Pipe]));
            Assert.That(w.Apply(Command.RepairVehicle(player, id)).Ok);
            Assert.That(st.Health, Is.EqualTo(World.FullHealth));
            Assert.That((Inventory.CountOf(inv, Plate), Inventory.CountOf(inv, Pipe)), Is.EqualTo((1, 0)));
        }

        [Test]
        public void Trunk_SizePerVehicle_Transfer_SaveLoad_AndDropOnDismantle()
        {
            var (w, id) = NewRover();
            int truck = w.Apply(Command.SpawnStructure("cargo_truck", 50000, 0, 0, 0)).EntityId;
            var st = w.GetStructure(id)!;
            Assert.That(st.Trunk.Length, Is.EqualTo(Rover.TrunkSlots));
            Assert.That(w.GetStructure(truck)!.Trunk.Length, Is.EqualTo(Data.Vehicles["cargo_truck"].TrunkSlots));
            Assert.That(Data.Vehicles["cargo_truck"].TrunkSlots, Is.GreaterThan(Rover.TrunkSlots));

            int player = w.Apply(Command.AddPlayer()).EntityId;
            var inv = w.GetPlayer(player)!.Inventory;
            w.Apply(Command.GiveItems(player, Plate, 30));
            int slot = System.Array.FindIndex(inv, x => x.Item == Plate);
            var put = w.Apply(Command.TrunkPut(player, id, slot));
            Assert.That(put.Ok && put.Items![Plate] == 30);
            Assert.That((Inventory.CountOf(inv, Plate), Inventory.CountOf(st.Trunk, Plate)), Is.EqualTo((0, 30)));
            Assert.That(w.Apply(Command.TrunkPut(player, id, slot)).Reason, Is.EqualTo("slot_empty"));
            Assert.That(w.Apply(Command.TrunkTake(player, id, 99)).Reason, Is.EqualTo("invalid_slot"));

            // Porta-malas cheio: nada entra.
            foreach (var t in st.Trunk) if (t.Empty) { t.Item = Pipe; t.Count = Data.Items[Pipe].Stack; }
            w.Apply(Command.GiveItems(player, Pipe, 1));
            Assert.That(w.Apply(Command.TrunkPut(player, id, System.Array.FindIndex(inv, x => x.Item == Pipe))).Reason, Is.EqualTo("trunk_full"));

            int plateSlot = System.Array.FindIndex(st.Trunk, x => x.Item == Plate);
            Assert.That(w.Apply(Command.TrunkTake(player, id, plateSlot)).Items![Plate], Is.EqualTo(30));
            w.Apply(Command.TrunkPut(player, id, System.Array.FindIndex(inv, x => x.Item == Plate)));

            var loaded = World.Load(Data, w.Save());
            Assert.That(Inventory.CountOf(loaded.GetStructure(id)!.Trunk, Plate), Is.EqualTo(30), "porta-malas no save");

            w.Apply(Command.SetFreeBuild(true));   // desmontar sem devolver o custo: só o porta-malas vai pro chão
            w.Apply(Command.RemoveStructure(player, id));
            Assert.That(w.Drops.Count, Is.EqualTo(1));
            Assert.That(w.Drops[0].Items[Plate], Is.EqualTo(30));
            Assert.That(w.Drops[0].Items[Pipe], Is.EqualTo((Rover.TrunkSlots - 1) * Data.Items[Pipe].Stack));
        }
    }
}
