using System.Collections.Generic;
using System.Linq;

namespace Marte.Simulation
{
    // Veículos (D39): vida (batidas no Unity → DamageVehicle), conserto na bancada da garagem e porta-malas.
    public sealed partial class World
    {
        public const int FullHealth = 1000;

        /// <summary>Garagem em cujas vagas o veículo está (a até chargeRangeM do centro dela, como a recarga), ou null.</summary>
        public Structure? GarageOf(Structure vehicle)
        {
            if (!Data.Vehicles.TryGetValue(vehicle.Def, out var v)) return null;
            long r = v.ChargeRangeM * 1000L;
            foreach (var g in s.Structures)
            {
                if (g.Def != "garage") continue;
                long dx = g.X - vehicle.X, dz = g.Z - vehicle.Z;
                if (dx * dx + dz * dz <= r * r) return g;
            }
            return null;
        }

        /// <summary>Veículos estacionados nesta garagem (tela da bancada de mecânico).</summary>
        public IEnumerable<Structure> VehiclesIn(Structure garage) => s.Structures.Where(st => GarageOf(st) == garage);

        /// <summary>Itens para voltar a vida a 1000: repairPer10 × cada 10% de dano, arredondado para cima (por índice).</summary>
        public int[] RepairCost(Structure vehicle)
        {
            var cost = new int[Data.Items.Count];
            if (!Data.Vehicles.TryGetValue(vehicle.Def, out var v)) return cost;
            int steps = (FullHealth - vehicle.Health + 99) / 100;
            foreach (var c in v.RepairPer10) cost[Data.ItemIndex(c.Key)] += c.Value * steps;
            return cost;
        }

        CommandResult Damage(Structure st, int amount)
        {
            if (!Data.Vehicles.ContainsKey(st.Def)) return CommandResult.Fail("not_a_vehicle");
            if (amount <= 0) return CommandResult.Fail("invalid_amount");
            st.Health = System.Math.Max(0, st.Health - amount);
            if (st.Health == 0) st.MotorOn = false;   // quebrado: o motor para na hora
            return CommandResult.Success(st.Id);
        }

        // ponytail: sem checar distância do jogador (como as máquinas; o Unity só oferece perto da traseira/bancada).
        CommandResult VehicleHand(Command c, Player p)
        {
            var st = GetStructure(c.Id);
            if (st == null) return CommandResult.Fail("unknown_entity");
            if (!Data.Vehicles.ContainsKey(st.Def)) return CommandResult.Fail("not_a_vehicle");
            var inv = p.Inventory;
            var moved = new int[Data.Items.Count];
            if (c.Kind == CommandKind.RepairVehicle)
            {
                if (GarageOf(st) == null) return CommandResult.Fail("not_in_garage");
                if (st.Health >= FullHealth) return CommandResult.Fail("not_damaged");
                var cost = RepairCost(st);
                for (int i = 0; i < cost.Length; i++)
                    if (Inventory.CountOf(inv, i) < cost[i]) return CommandResult.Fail("missing_items");
                for (int i = 0; i < cost.Length; i++) if (cost[i] > 0) Inventory.Remove(inv, i, cost[i]);
                st.Health = FullHealth;
                return CommandResult.Success(st.Id, cost);
            }
            // Pôr/tirar a pilha inteira de um espaço; o que não couber fica onde estava.
            var (from, to) = c.Kind == CommandKind.TrunkPut ? (inv, st.Trunk) : (st.Trunk, inv);
            if (c.From < 0 || c.From >= from.Length) return CommandResult.Fail("invalid_slot");
            var slot = from[c.From];
            if (slot.Empty) return CommandResult.Fail("slot_empty");
            int item = slot.Item, left = Inventory.Add(to, Data, item, slot.Count);
            if (left == slot.Count) return CommandResult.Fail(c.Kind == CommandKind.TrunkPut ? "trunk_full" : "inventory_full");
            moved[item] = slot.Count - left;
            slot.Count = left;
            if (left == 0) slot.Item = -1;
            return CommandResult.Success(st.Id, moved);
        }
    }
}
