using System.Collections.Generic;
using System.Linq;

namespace Marte.Simulation
{
    // Cabos de energia (D40, revisa a D34): ligam as tomadas de duas peças de Data/power.json. O cabo é item de cobre
    // (Data/items.json, power_cable): 1 a cada cable.mmPerItem do comprimento, arredondado pra cima. Alcance = o maior
    // cableM das duas pontas (o poste estica), cabos por tomada = maxCables (o poste aceita mais).
    public sealed partial class World
    {
        public IReadOnlyList<Cable> Cables => s.Cables;
        public Cable? GetCable(int id) => s.Cables.FirstOrDefault(c => c.Id == id);
        public int CablesAt(int structureId) => s.Cables.Count(c => c.A == structureId || c.B == structureId);

        /// <summary>Comprimento do cabo entre as duas peças (mm, centro a centro, 3D).
        /// ponytail: centro da peça, não o Socket_Power do modelo (a simulação não conhece os modelos); levar a posição
        /// da tomada para buildings.json se a diferença incomodar no custo.</summary>
        public static long CableLengthMm(Structure a, Structure b)
        {
            long dx = a.X - b.X, dy = a.Y - b.Y, dz = a.Z - b.Z;
            return (long)System.Math.Ceiling(System.Math.Sqrt((double)(dx * dx + dy * dy + dz * dz)));
        }

        /// <summary>Cabos (itens) que um trecho de lengthMm gasta: 1 a cada mmPerItem, pra cima, no mínimo 1.</summary>
        public int CableItemsFor(long lengthMm) =>
            (int)System.Math.Max(1, (lengthMm + Data.Power.Cable.MmPerItem - 1) / Data.Power.Cable.MmPerItem);

        /// <summary>Por que não dá para ligar o cabo de a até b (código estável), ou null. items = quanto vai gastar.
        /// playerId 0 = sem custo (início/vitrine). O Unity usa para a prévia (verde/âmbar).</summary>
        public string? CableError(int playerId, int a, int b, out int items)
        {
            items = 0;
            var sa = GetStructure(a);
            var sb = GetStructure(b);
            if (sa == null || sb == null) return "unknown_entity";
            if (a == b) return "same_structure";
            if (!HasSocket(sa.Def) || !HasSocket(sb.Def)) return "no_socket";
            if (s.Cables.Any(c => (c.A == a && c.B == b) || (c.A == b && c.B == a))) return "already_connected";
            if (CablesAt(a) >= Data.Power.MaxCables(sa.Def) || CablesAt(b) >= Data.Power.MaxCables(sb.Def)) return "socket_full";
            long len = CableLengthMm(sa, sb);
            if (len > Data.Power.CableReachMm(sa.Def, sb.Def)) return "too_far";
            items = CableItemsFor(len);
            if (playerId == 0 || s.FreeBuild) return null;
            var p = GetPlayer(playerId);
            if (p == null) return "unknown_player";
            if (Inventory.CountOf(p.Inventory, Data.ItemIndex(Data.Power.Cable.Item)) < items) return "missing_items";
            return null;
        }

        CommandResult CableCommand(Command c)
        {
            if (c.Kind == CommandKind.ConnectCable)
            {
                var err = CableError(c.PlayerId, c.From, c.To, out int items);
                if (err != null) return CommandResult.Fail(err);
                bool free = c.PlayerId == 0 || s.FreeBuild;
                if (!free) Inventory.Remove(GetPlayer(c.PlayerId)!.Inventory, Data.ItemIndex(Data.Power.Cable.Item), items);
                var cable = new Cable { Id = s.NextId++, A = c.From, B = c.To, Items = free ? 0 : items };
                s.Cables.Add(cable);
                return CommandResult.Success(cable.Id);
            }
            var p = GetPlayer(c.PlayerId);
            if (p == null) return CommandResult.Fail("unknown_player");
            var cb = GetCable(c.Id);
            if (cb == null) return CommandResult.Fail("unknown_entity");
            s.Cables.Remove(cb);
            var back = new int[Data.Items.Count];
            int item = Data.ItemIndex(Data.Power.Cable.Item);
            back[item] = cb.Items;
            int left = Inventory.Add(p.Inventory, Data, item, cb.Items);
            if (left > 0)
            {
                var drop = new int[Data.Items.Count];
                drop[item] = left;
                if (p.HasCell) AddDrop(p.X, p.Y, drop);
                else { var (x, y) = CellOf(GetStructure(cb.A)?.X ?? 0, GetStructure(cb.A)?.Z ?? 0); AddDrop(x, y, drop); }
            }
            return CommandResult.Success(cb.Id, back);
        }

        /// <summary>Tira os cabos presos na peça (desmontada); devolve quantos itens de cabo eles valiam.</summary>
        int RemoveCablesOf(int structureId)
        {
            int items = 0;
            for (int i = s.Cables.Count - 1; i >= 0; i--)
                if (s.Cables[i].A == structureId || s.Cables[i].B == structureId) { items += s.Cables[i].Items; s.Cables.RemoveAt(i); }
            return items;
        }

        /// <summary>A peça tem tomada (aceita cabo). O Unity usa para a prévia do cabo.</summary>
        public bool HasSocket(string def) => Data.Power.ById.TryGetValue(def, out var e) && e.Socket;

        const long BaseLinkToleranceMm = 1000;

        // Condução da base (D42, definitivo): duas peças da base (baseM > 0) encaixadas — centros a no máximo a soma dos
        // alcances + tolerância, no plano X/Z — se ligam; um móvel (categoria "Móveis") com o centro dentro do alcance de
        // uma peça da base, e não abaixo dela, recebe energia dela. Fundações, paredes e o resto não conduzem.
        // ponytail: alcance = círculo em volta do centro (não os Socket_* do modelo, que a simulação não conhece): duas
        // peças lado a lado a menos de 1 m também se ligam, e um móvel colado do lado de fora do módulo também. Levar os
        // encaixes para buildings.json se isso aparecer no jogo.
        bool BaseLinks(Structure a, Structure b)
        {
            long ra = Data.Power.ById[a.Def].BaseMm, rb = Data.Power.ById[b.Def].BaseMm;
            long dx = a.X - b.X, dz = a.Z - b.Z, d2 = dx * dx + dz * dz;
            if (ra > 0 && rb > 0) { long r = ra + rb + BaseLinkToleranceMm; return d2 <= r * r; }
            if (ra == 0 && rb == 0) return false;
            var (inside, room, r2) = ra > 0 ? (b, a, ra) : (a, b, rb);
            return Data.CatalogById[inside.Def].Category == "Móveis" && d2 <= r2 * r2 && inside.Y >= room.Y - BaseLinkToleranceMm;
        }
    }
}
