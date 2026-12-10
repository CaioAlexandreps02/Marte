using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace Marte.Simulation
{
    public sealed class ResourceNode
    {
        public int X, Y;
        public string Item = "";
        public Grade Grade = Grade.Medium;
    }

    /// <summary>
    /// Estado de uma construção (1 célula). Uma classe só pra todos os tipos: cada tipo usa os campos que precisa.
    /// Rotation: 0 = Norte (+Y), 1 = Leste (+X), 2 = Sul, 3 = Oeste. Saída sempre na frente.
    /// </summary>
    public sealed class Building
    {
        public int Id;
        public BuildingType Type;
        public int X, Y, Rotation;
        public int Timer;   // miner: progresso do próximo item; conveyor: progresso do item da frente; smelter: progresso da receita
        public int Item;    // miner: item do nó de recurso
        public Grade Grade; // miner: teor do nó (velocidade, D17)
        public string? Recipe; // smelter: receita escolhida (uma das permitidas em Data/buildings.json)
        public int Input;   // smelter: itens de entrada no buffer
        public int Output;  // miner/smelter: itens esperando pra sair
        public List<int> Belt = new List<int>();  // conveyor: fila de itens (índice 0 = frente), só ints
        public int[] Stored = new int[0];         // storage: quantidade por índice de item
    }

    /// <summary>
    /// Pilha de itens no chão (conteúdo de uma construção removida). Fica guardada à parte das construções:
    /// não ocupa a célula (dá pra construir em cima e a pilha continua lá) e no máximo 1 pilha por célula (merge).
    /// </summary>
    public sealed class ItemDrop
    {
        public int Id;
        public int X, Y;
        public int[] Items = new int[0];  // quantidade por índice de item
    }

    /// <summary>Setor do mapa (coordenadas de setor, não de célula).</summary>
    public sealed class Sector
    {
        public int X, Y;
    }

    /// <summary>Satélite de prospecção (D18), compartilhado pela colônia: setores já varridos e fila (índice 0 = varrendo).</summary>
    public sealed class SatelliteState
    {
        public List<Sector> Scanned = new List<Sector>();
        public List<Sector> Queue = new List<Sector>();
        public int Progress;   // ticks do setor da frente da fila
    }

    /// <summary>Tudo que é salvo. O mesmo formato serve pro sync de rede no co-op.</summary>
    public sealed class WorldState
    {
        public long Tick;
        public int NextId = 1;
        public List<ResourceNode> Nodes = new List<ResourceNode>();
        public List<Building> Buildings = new List<Building>(); // sempre ordenada por Id (Ids só crescem)
        public List<ItemDrop> Drops = new List<ItemDrop>();     // idem
        public List<Player> Players = new List<Player>();       // idem
        public SatelliteState Satellite = new SatelliteState();
    }

    public enum CommandKind { Place, Remove, Rotate, PickUpDrop, AddPlayer, MoveSlot, GiveItems, StartCollect, StopCollect,
                              QueueScan, CancelScan, RevealSector, SetRecipe }

    /// <summary>Comando = dado puro e serializável. Única forma de mudar o estado. No co-op vai pela rede.</summary>
    public sealed class Command
    {
        public CommandKind Kind;
        public BuildingType Type;
        public int X, Y, Rotation, Id;
        public int PlayerId, Item, Count, From, To;
        public string? Recipe;

        public static Command Place(BuildingType type, int x, int y, int rotation) =>
            new Command { Kind = CommandKind.Place, Type = type, X = x, Y = y, Rotation = rotation };
        public static Command Remove(int id) => new Command { Kind = CommandKind.Remove, Id = id };
        public static Command Rotate(int id) => new Command { Kind = CommandKind.Rotate, Id = id };
        /// <summary>Troca a receita do forno. O que estava dentro vai pro chão (como ao remover).</summary>
        public static Command SetRecipe(int id, string recipe) => new Command { Kind = CommandKind.SetRecipe, Id = id, Recipe = recipe };
        public static Command PickUpDrop(int playerId, int dropId) => new Command { Kind = CommandKind.PickUpDrop, PlayerId = playerId, Id = dropId };
        /// <summary>Entra um jogador (inventário vazio com os espaços de Data/player.json). EntityId = id do jogador.</summary>
        public static Command AddPlayer() => new Command { Kind = CommandKind.AddPlayer };
        public static Command MoveSlot(int playerId, int from, int to) => new Command { Kind = CommandKind.MoveSlot, PlayerId = playerId, From = from, To = to };
        /// <summary>Teste/depuração: põe itens no inventário (o que não couber é perdido). Items do resultado = quanto entrou.</summary>
        public static Command GiveItems(int playerId, int item, int count) => new Command { Kind = CommandKind.GiveItems, PlayerId = playerId, Item = item, Count = count };
        /// <summary>Começa a coletar à mão (laser, D18) o nó na célula (x, y); segue a cada tick até StopCollect ou inventário cheio.</summary>
        public static Command StartCollect(int playerId, int x, int y) => new Command { Kind = CommandKind.StartCollect, PlayerId = playerId, X = x, Y = y };
        public static Command StopCollect(int playerId) => new Command { Kind = CommandKind.StopCollect, PlayerId = playerId };
        /// <summary>Põe o setor (x, y) na fila do satélite (D18). Coordenadas de setor: ver World.SectorOf.</summary>
        public static Command QueueScan(int sectorX, int sectorY) => new Command { Kind = CommandKind.QueueScan, X = sectorX, Y = sectorY };
        /// <summary>Tira o setor da fila; se era o que estava sendo varrido, o progresso se perde.</summary>
        public static Command CancelScan(int sectorX, int sectorY) => new Command { Kind = CommandKind.CancelScan, X = sectorX, Y = sectorY };
        /// <summary>Marca o setor como varrido na hora (setor da base no início do jogo; depuração).</summary>
        public static Command RevealSector(int sectorX, int sectorY) => new Command { Kind = CommandKind.RevealSector, X = sectorX, Y = sectorY };
    }

    public readonly struct CommandResult
    {
        CommandResult(bool ok, string? reason, int id, int[]? items) { Ok = ok; Reason = reason; EntityId = id; Items = items; }
        public bool Ok { get; }
        public string? Reason { get; }  // código estável, ex. "cell_occupied"
        public int EntityId { get; }
        public int[]? Items { get; }    // PickUpDrop: itens recolhidos (quantidade por índice)
        public static CommandResult Success(int id, int[]? items = null) => new CommandResult(true, null, id, items);
        public static CommandResult Fail(string reason) => new CommandResult(false, reason, 0, null);
    }

    public sealed class World
    {
        public const int TicksPerSecond = 20;
        static readonly int[] Dx = { 0, 1, 0, -1 };
        static readonly int[] Dy = { 1, 0, -1, 0 };

        readonly WorldState s;
        readonly Dictionary<int, Building> byId = new Dictionary<int, Building>();
        readonly Dictionary<(int, int), Building> grid = new Dictionary<(int, int), Building>();
        readonly HashSet<(int, int)> scanned = new HashSet<(int, int)>();

        public World(GameData data, IEnumerable<ResourceNode> nodes) : this(data, new WorldState { Nodes = nodes.ToList() }) { }

        World(GameData data, WorldState state)
        {
            Data = data;
            s = state;
            foreach (var b in s.Buildings)
            {
                byId.Add(b.Id, b); grid.Add((b.X, b.Y), b);
                if (b.Type == BuildingType.Smelter && b.Recipe == null) b.Recipe = data.Buildings[b.Type].Recipes[0];   // saves antigos
            }
            foreach (var sec in s.Satellite.Scanned) scanned.Add((sec.X, sec.Y));
        }

        public GameData Data { get; }
        public long CurrentTick => s.Tick;
        public IReadOnlyList<Building> Buildings => s.Buildings;
        public IReadOnlyList<ResourceNode> Nodes => s.Nodes;
        public IReadOnlyList<ItemDrop> Drops => s.Drops;
        // ponytail: busca linear nas pilhas; indexar por célula quando houver muitas
        public ItemDrop? DropAt(int x, int y) => s.Drops.FirstOrDefault(d => d.X == x && d.Y == y);
        // ponytail: busca linear nos nós; indexar por célula quando houver milhares
        public ResourceNode? NodeAt(int x, int y) => s.Nodes.FirstOrDefault(n => n.X == x && n.Y == y);
        public int HandTicks(ResourceNode node) => Data.Collection.HandTicksPerItem[node.Grade];
        public IReadOnlyList<Player> Players => s.Players;
        public Player? GetPlayer(int id) => s.Players.FirstOrDefault(p => p.Id == id);
        public Building? Get(int id) => byId.TryGetValue(id, out var b) ? b : null;
        public Building? At(int x, int y) => grid.TryGetValue((x, y), out var b) ? b : null;

        /// <summary>Setor que contém a célula (divisão arredondando pra baixo, vale para células negativas).</summary>
        public (int X, int Y) SectorOf(int cellX, int cellY) =>
            (FloorDiv(cellX, Data.Satellite.SectorCells), FloorDiv(cellY, Data.Satellite.SectorCells));
        public bool IsScanned(int sectorX, int sectorY) => scanned.Contains((sectorX, sectorY));
        /// <summary>O nó aparece no mapa (e destacado no terreno) depois que o satélite varreu o setor dele.</summary>
        public bool IsDiscovered(ResourceNode node) { var (x, y) = SectorOf(node.X, node.Y); return IsScanned(x, y); }
        public SatelliteState Satellite => s.Satellite;

        static int FloorDiv(int a, int b) => a >= 0 ? a / b : (a - b + 1) / b;

        public string Save() => JsonSerializer.Serialize(s, GameData.JsonOptions);

        public static World Load(GameData data, string json) =>
            new World(data, JsonSerializer.Deserialize<WorldState>(json, GameData.JsonOptions) ?? throw new InvalidDataException("empty save"));

        public CommandResult Apply(Command c)
        {
            if (c.Kind == CommandKind.Place) return Place(c);
            if (c.Kind == CommandKind.AddPlayer)
            {
                var p = new Player { Id = s.NextId++, Inventory = Inventory.Create(Data.Player.InventorySlots) };
                s.Players.Add(p);
                return CommandResult.Success(p.Id);
            }
            if (c.Kind == CommandKind.QueueScan || c.Kind == CommandKind.CancelScan || c.Kind == CommandKind.RevealSector)
                return ApplySatellite(c);
            if (c.Kind == CommandKind.PickUpDrop || c.Kind == CommandKind.MoveSlot || c.Kind == CommandKind.GiveItems
                || c.Kind == CommandKind.StartCollect || c.Kind == CommandKind.StopCollect)
                return ApplyPlayer(c);
            var b = Get(c.Id);
            if (b == null) return CommandResult.Fail("unknown_entity");
            if (c.Kind == CommandKind.SetRecipe)
            {
                if (b.Type != BuildingType.Smelter) return CommandResult.Fail("no_recipe_choice");
                if (c.Recipe == null || !Data.Buildings[b.Type].Recipes.Contains(c.Recipe)) return CommandResult.Fail("invalid_recipe");
                if (c.Recipe == b.Recipe) return CommandResult.Success(b.Id);
                DropContents(b);
                b.Input = 0; b.Output = 0; b.Timer = 0;
                b.Recipe = c.Recipe;
                return CommandResult.Success(b.Id);
            }
            if (c.Kind == CommandKind.Rotate)
            {
                b.Rotation = (b.Rotation + 1) % 4;
                return CommandResult.Success(b.Id);
            }
            if (c.Kind == CommandKind.Remove)
            {
                s.Buildings.Remove(b); byId.Remove(b.Id); grid.Remove((b.X, b.Y));
                DropContents(b);
                return CommandResult.Success(b.Id);
            }
            return CommandResult.Fail("unknown_command");
        }

        CommandResult ApplySatellite(Command c)
        {
            var sat = s.Satellite;
            int queued = sat.Queue.FindIndex(q => q.X == c.X && q.Y == c.Y);
            switch (c.Kind)
            {
                case CommandKind.QueueScan:
                    if (IsScanned(c.X, c.Y)) return CommandResult.Fail("already_scanned");
                    if (queued >= 0) return CommandResult.Fail("already_queued");
                    if (sat.Queue.Count >= Data.Satellite.MaxQueue) return CommandResult.Fail("queue_full");
                    sat.Queue.Add(new Sector { X = c.X, Y = c.Y });
                    return CommandResult.Success(0);

                case CommandKind.CancelScan:
                    if (queued < 0) return CommandResult.Fail("not_queued");
                    RemoveFromQueue(queued);
                    return CommandResult.Success(0);

                default: // RevealSector
                    if (queued >= 0) RemoveFromQueue(queued);
                    MarkScanned(c.X, c.Y);
                    return CommandResult.Success(0);
            }
        }

        void RemoveFromQueue(int index)
        {
            s.Satellite.Queue.RemoveAt(index);
            if (index == 0) s.Satellite.Progress = 0;
        }

        void MarkScanned(int x, int y)
        {
            if (scanned.Add((x, y))) s.Satellite.Scanned.Add(new Sector { X = x, Y = y });
        }

        CommandResult ApplyPlayer(Command c)
        {
            var p = GetPlayer(c.PlayerId);
            if (p == null) return CommandResult.Fail("unknown_player");
            switch (c.Kind)
            {
                case CommandKind.StartCollect:
                    var node = NodeAt(c.X, c.Y);
                    if (node == null) return CommandResult.Fail("no_resource_node");
                    if (!Inventory.CanAdd(p.Inventory, Data, Data.ItemIndex(node.Item))) return CommandResult.Fail("inventory_full");
                    if (!p.Collecting || p.CollectX != c.X || p.CollectY != c.Y) p.CollectProgress = 0;
                    p.Collecting = true; p.CollectX = c.X; p.CollectY = c.Y;
                    return CommandResult.Success(p.Id);

                case CommandKind.StopCollect:
                    p.Collecting = false; p.CollectProgress = 0;
                    return CommandResult.Success(p.Id);

                case CommandKind.MoveSlot:
                    if (c.From < 0 || c.From >= p.Inventory.Length || c.To < 0 || c.To >= p.Inventory.Length) return CommandResult.Fail("invalid_slot");
                    Inventory.Move(p.Inventory, Data, c.From, c.To);
                    return CommandResult.Success(p.Id);

                case CommandKind.GiveItems:
                    if (c.Item < 0 || c.Item >= Data.Items.Count || c.Count <= 0) return CommandResult.Fail("invalid_item");
                    var given = new int[Data.Items.Count];
                    given[c.Item] = c.Count - Inventory.Add(p.Inventory, Data, c.Item, c.Count);
                    return CommandResult.Success(p.Id, given);

                default: // PickUpDrop: o que cabe vai para o inventário; o resto continua no chão
                    var d = s.Drops.FirstOrDefault(x => x.Id == c.Id);
                    if (d == null) return CommandResult.Fail("unknown_entity");
                    var picked = new int[Data.Items.Count];
                    for (int i = 0; i < d.Items.Length; i++)
                    {
                        if (d.Items[i] == 0) continue;
                        int left = Inventory.Add(p.Inventory, Data, i, d.Items[i]);
                        picked[i] = d.Items[i] - left;
                        d.Items[i] = left;
                    }
                    if (d.Items.Sum() == 0) s.Drops.Remove(d);
                    return CommandResult.Success(d.Id, picked);
            }
        }

        CommandResult Place(Command c)
        {
            if (!Data.Buildings.ContainsKey(c.Type)) return CommandResult.Fail("unknown_building_type");
            if (c.Rotation < 0 || c.Rotation > 3) return CommandResult.Fail("invalid_rotation");
            if (At(c.X, c.Y) != null) return CommandResult.Fail("cell_occupied");

            var b = new Building { Id = s.NextId, Type = c.Type, X = c.X, Y = c.Y, Rotation = c.Rotation };
            if (c.Type == BuildingType.Miner)
            {
                // ponytail: busca linear nos nós; indexar por célula quando houver milhares
                var node = s.Nodes.FirstOrDefault(n => n.X == c.X && n.Y == c.Y);
                if (node == null) return CommandResult.Fail("miner_needs_resource_node");
                b.Item = Data.ItemIndex(node.Item);
                b.Grade = node.Grade;
            }
            if (c.Type == BuildingType.Smelter) b.Recipe = Data.Buildings[c.Type].Recipes[0];
            if (c.Type == BuildingType.Storage) b.Stored = new int[Data.Items.Count];

            s.NextId++;
            s.Buildings.Add(b); byId.Add(b.Id, b); grid.Add((b.X, b.Y), b);
            return CommandResult.Success(b.Id);
        }

        /// <summary>Conteúdo da construção removida vai pro chão na mesma célula (merge se já houver pilha).</summary>
        void DropContents(Building b)
        {
            var items = new int[Data.Items.Count];
            foreach (var it in b.Belt) items[it]++;
            for (int i = 0; i < b.Stored.Length; i++) items[i] += b.Stored[i];
            if (b.Type == BuildingType.Miner) items[b.Item] += b.Output;
            if (b.Type == BuildingType.Smelter)
            {
                var r = Data.Recipes[b.Recipe!];
                items[Data.ItemIndex(r.Input)] += b.Input;
                items[Data.ItemIndex(r.Output)] += b.Output;
            }
            if (items.Sum() == 0) return;

            var d = DropAt(b.X, b.Y);
            if (d == null) s.Drops.Add(new ItemDrop { Id = s.NextId++, X = b.X, Y = b.Y, Items = items });
            else for (int i = 0; i < items.Length; i++) d.Items[i] += items[i];
        }

        /// <summary>Avança 1 tick (1/20 s). Ordem fixa por Id → determinístico.</summary>
        public void Tick()
        {
            foreach (var b in s.Buildings) Step(b, Data.Buildings[b.Type]);
            foreach (var p in s.Players) StepCollect(p);
            StepSatellite();
            s.Tick++;
        }

        /// <summary>Varre o setor da frente da fila; ao terminar, passa pro próximo.</summary>
        void StepSatellite()
        {
            var sat = s.Satellite;
            if (sat.Queue.Count == 0) return;
            if (++sat.Progress < Data.Satellite.ScanTicks) return;
            var done = sat.Queue[0];
            RemoveFromQueue(0);
            MarkScanned(done.X, done.Y);
        }

        /// <summary>Coleta à mão: 1 item a cada HandTicks do teor; para sozinha se o nó sumir ou o inventário encher.</summary>
        void StepCollect(Player p)
        {
            if (!p.Collecting) return;
            var node = NodeAt(p.CollectX, p.CollectY);
            if (node == null) { p.Collecting = false; p.CollectProgress = 0; return; }
            if (++p.CollectProgress < HandTicks(node)) return;
            p.CollectProgress = 0;
            int item = Data.ItemIndex(node.Item);
            Inventory.Add(p.Inventory, Data, item, 1);
            if (!Inventory.CanAdd(p.Inventory, Data, item)) p.Collecting = false;
        }

        void Step(Building b, BuildingDef def)
        {
            switch (b.Type)
            {
                case BuildingType.Miner:
                    // Buffer cheio = minerador para (back-pressure).
                    if (b.Output < def.Capacity && ++b.Timer >= def.TicksByGrade[b.Grade]) { b.Output++; b.Timer = 0; }
                    if (b.Output > 0 && Push(b, b.Item)) b.Output--;
                    break;

                case BuildingType.Conveyor:
                    // Só o item da frente anda; os de trás esperam na fila → vazão de 1 item a cada `Ticks`.
                    if (b.Belt.Count == 0) break;
                    if (b.Timer < def.Ticks) b.Timer++;
                    if (b.Timer >= def.Ticks && Push(b, b.Belt[0])) { b.Belt.RemoveAt(0); b.Timer = 0; }
                    break;

                case BuildingType.Smelter:
                    var r = Data.Recipes[b.Recipe!];
                    if (b.Input >= r.InputCount && b.Output + r.OutputCount <= def.Capacity && ++b.Timer >= r.Ticks)
                    {
                        b.Input -= r.InputCount; b.Output += r.OutputCount; b.Timer = 0;
                    }
                    if (b.Output > 0 && Push(b, Data.ItemIndex(r.Output))) b.Output--;
                    break;
            }
        }

        /// <summary>Tenta entregar `item` pra construção na frente de `from`.</summary>
        bool Push(Building from, int item)
        {
            var to = At(from.X + Dx[from.Rotation], from.Y + Dy[from.Rotation]);
            if (to == null) return false;
            var def = Data.Buildings[to.Type];
            int side = SideTowards(to, from);
            switch (to.Type)
            {
                case BuildingType.Conveyor: // entra por trás ou pelos lados, nunca pela frente
                    if (side == to.Rotation || to.Belt.Count >= def.Capacity) return false;
                    to.Belt.Add(item);
                    return true;
                case BuildingType.Smelter:  // só por trás e só o item da receita
                    var r = Data.Recipes[to.Recipe!];
                    if (side != (to.Rotation + 2) % 4 || item != Data.ItemIndex(r.Input) || to.Input >= def.Capacity) return false;
                    to.Input++;
                    return true;
                case BuildingType.Storage:  // qualquer lado
                    if (to.Stored.Sum() >= def.Capacity) return false;
                    to.Stored[item]++;
                    return true;
                default:
                    return false;
            }
        }

        static int SideTowards(Building to, Building from)
        {
            for (int i = 0; i < 4; i++)
                if (to.X + Dx[i] == from.X && to.Y + Dy[i] == from.Y) return i;
            return -1;
        }
    }
}
