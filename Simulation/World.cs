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
        /// <summary>Setor do satélite que contém o nó (índice z * columns + x), ou -1 = sempre visível (ex.: Solo Marciano).</summary>
        public int Sector = -1;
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

    /// <summary>Tudo que é salvo. O mesmo formato serve pro sync de rede no co-op.</summary>
    public sealed class WorldState
    {
        public long Tick;
        public int NextId = 1;
        public List<ResourceNode> Nodes = new List<ResourceNode>();
        public List<Building> Buildings = new List<Building>(); // sempre ordenada por Id (Ids só crescem)
        public List<ItemDrop> Drops = new List<ItemDrop>();     // idem
        public List<Player> Players = new List<Player>();       // idem
        // Satélite (D18): setores varridos (índice = z * columns + x, em ordem crescente) e a varredura em andamento.
        public List<int> ScannedSectors = new List<int>();
        public int ScanningSector = -1;
        public int ScanProgress;  // ticks
        public List<int> ScanQueue = new List<int>();   // setores esperando, na ordem em que foram pedidos
    }

    // Só adicionar no fim (o save/rede guarda o número).
    public enum CommandKind
    {
        Place, Remove, Rotate, PickUpDrop, AddPlayer, MoveSlot, GiveItems,
        SetPlayerCell, SplitSlot, DropSlot, EquipCargoModule, UnequipCargoModule, SortInventory, ScanSector,
        StartCollect, StopCollect, CancelScan, SetRecipe,
    }

    /// <summary>Comando = dado puro e serializável. Única forma de mudar o estado. No co-op vai pela rede.</summary>
    public sealed class Command
    {
        public CommandKind Kind;
        public BuildingType Type;
        public int X, Y, Rotation, Id;
        public int PlayerId, Item, Count, From, To, Socket;
        public string? Recipe;

        public static Command Place(BuildingType type, int x, int y, int rotation) =>
            new Command { Kind = CommandKind.Place, Type = type, X = x, Y = y, Rotation = rotation };
        public static Command Remove(int id) => new Command { Kind = CommandKind.Remove, Id = id };
        public static Command Rotate(int id) => new Command { Kind = CommandKind.Rotate, Id = id };
        public static Command PickUpDrop(int playerId, int dropId) => new Command { Kind = CommandKind.PickUpDrop, PlayerId = playerId, Id = dropId };
        /// <summary>Entra um jogador (inventário vazio com os espaços de Data/player.json). EntityId = id do jogador.</summary>
        public static Command AddPlayer() => new Command { Kind = CommandKind.AddPlayer };
        public static Command MoveSlot(int playerId, int from, int to) => new Command { Kind = CommandKind.MoveSlot, PlayerId = playerId, From = from, To = to };
        /// <summary>Teste/depuração: põe itens no inventário (o que não couber é perdido). Items do resultado = quanto entrou.</summary>
        public static Command GiveItems(int playerId, int item, int count) => new Command { Kind = CommandKind.GiveItems, PlayerId = playerId, Item = item, Count = count };
        /// <summary>Unity informa a célula onde o jogador está (a simulação ainda não move o jogador). Só muda quando a célula muda.</summary>
        public static Command SetPlayerCell(int playerId, int x, int y) => new Command { Kind = CommandKind.SetPlayerCell, PlayerId = playerId, X = x, Y = y };
        /// <summary>Metade da pilha de `from` (arredondada pra baixo) vai para `to`, que precisa estar vazio.</summary>
        public static Command SplitSlot(int playerId, int from, int to) => new Command { Kind = CommandKind.SplitSlot, PlayerId = playerId, From = from, To = to };
        /// <summary>A pilha do espaço vai pro chão na célula do jogador (ItemDrop, merge se já houver). EntityId = id da pilha.</summary>
        public static Command DropSlot(int playerId, int slot) => new Command { Kind = CommandKind.DropSlot, PlayerId = playerId, From = slot };
        public static Command EquipCargoModule(int playerId, int socket) => new Command { Kind = CommandKind.EquipCargoModule, PlayerId = playerId, Socket = socket };
        public static Command UnequipCargoModule(int playerId, int socket) => new Command { Kind = CommandKind.UnequipCargoModule, PlayerId = playerId, Socket = socket };
        public static Command SortInventory(int playerId) => new Command { Kind = CommandKind.SortInventory, PlayerId = playerId };
        /// <summary>Satélite varre o setor (x, z) em Data/satellite.json → scanTicks. Um setor por vez; se ocupado, entra na fila.</summary>
        public static Command ScanSector(int sectorX, int sectorZ) => new Command { Kind = CommandKind.ScanSector, X = sectorX, Y = sectorZ };
        /// <summary>Tira o setor da fila ou para a varredura dele (o progresso se perde).</summary>
        public static Command CancelScan(int sectorX, int sectorZ) => new Command { Kind = CommandKind.CancelScan, X = sectorX, Y = sectorZ };
        /// <summary>Começa a coletar à mão (laser, D18) o nó na célula (x, y); segue a cada tick até StopCollect ou inventário cheio.</summary>
        public static Command StartCollect(int playerId, int x, int y) => new Command { Kind = CommandKind.StartCollect, PlayerId = playerId, X = x, Y = y };
        public static Command StopCollect(int playerId) => new Command { Kind = CommandKind.StopCollect, PlayerId = playerId };
        /// <summary>Troca a receita do forno. O que estava dentro vai pro chão (como ao remover).</summary>
        public static Command SetRecipe(int id, string recipe) => new Command { Kind = CommandKind.SetRecipe, Id = id, Recipe = recipe };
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

        public World(GameData data, IEnumerable<ResourceNode> nodes) : this(data, new WorldState { Nodes = nodes.ToList() })
        {
            var sat = data.Satellite;
            for (int dz = -sat.InitialRadius; dz <= sat.InitialRadius; dz++)
                for (int dx = -sat.InitialRadius; dx <= sat.InitialRadius; dx++)
                {
                    int x = sat.BaseSector[0] + dx, z = sat.BaseSector[1] + dz;
                    if (x >= 0 && x < sat.Columns && z >= 0 && z < sat.Rows) MarkScanned(z * sat.Columns + x);
                }
        }

        World(GameData data, WorldState state)
        {
            Data = data;
            s = state;
            foreach (var b in s.Buildings)
            {
                byId.Add(b.Id, b); grid.Add((b.X, b.Y), b);
                if (b.Type == BuildingType.Smelter && b.Recipe == null) b.Recipe = data.Buildings[b.Type].Recipes[0];   // saves antigos
            }
        }

        public GameData Data { get; }
        public long CurrentTick => s.Tick;
        public IReadOnlyList<Building> Buildings => s.Buildings;
        public IReadOnlyList<ResourceNode> Nodes => s.Nodes;
        public IReadOnlyList<ItemDrop> Drops => s.Drops;
        // ponytail: busca linear nas pilhas; indexar por célula quando houver muitas
        public ItemDrop? DropAt(int x, int y) => s.Drops.FirstOrDefault(d => d.X == x && d.Y == y);
        public IReadOnlyList<Player> Players => s.Players;
        public Player? GetPlayer(int id) => s.Players.FirstOrDefault(p => p.Id == id);
        public Building? Get(int id) => byId.TryGetValue(id, out var b) ? b : null;
        public Building? At(int x, int y) => grid.TryGetValue((x, y), out var b) ? b : null;
        // ponytail: busca linear nos nós; indexar por célula quando houver milhares
        public ResourceNode? NodeAt(int x, int y) => s.Nodes.FirstOrDefault(n => n.X == x && n.Y == y);
        public int HandTicks(ResourceNode node) => Data.Collection.HandTicksPerItem[node.Grade];
        /// <summary>O nó aparece no mapa (e destacado no terreno): sempre visível ou setor já varrido pelo satélite.</summary>
        public bool IsDiscovered(ResourceNode node) =>
            node.Sector < 0 || s.ScannedSectors.BinarySearch(node.Sector) >= 0;

        public bool IsSectorScanned(int x, int z) => s.ScannedSectors.BinarySearch(z * Data.Satellite.Columns + x) >= 0;
        public int ScannedSectorCount => s.ScannedSectors.Count;
        /// <summary>Setor sendo varrido (índice z * columns + x) ou -1.</summary>
        public int ScanningSector => s.ScanningSector;
        public int ScanProgress => s.ScanProgress;
        /// <summary>Setores esperando na fila do satélite (índices z * columns + x), na ordem.</summary>
        public IReadOnlyList<int> ScanQueue => s.ScanQueue;

        void MarkScanned(int index)
        {
            int i = s.ScannedSectors.BinarySearch(index);
            if (i < 0) s.ScannedSectors.Insert(~i, index);
        }

        public string Save() => JsonSerializer.Serialize(s, GameData.JsonOptions);

        public static World Load(GameData data, string json) =>
            new World(data, JsonSerializer.Deserialize<WorldState>(json, GameData.JsonOptions) ?? throw new InvalidDataException("empty save"));

        public CommandResult Apply(Command c)
        {
            if (c.Kind == CommandKind.Place) return Place(c);
            if (c.Kind == CommandKind.AddPlayer)
            {
                var p = new Player
                {
                    Id = s.NextId++, Inventory = Inventory.Create(Data.Player.InventorySlots), CargoModules = new bool[Data.Player.CargoModuleSockets],
                };
                s.Players.Add(p);
                return CommandResult.Success(p.Id);
            }
            if (c.Kind == CommandKind.ScanSector || c.Kind == CommandKind.CancelScan) return Scan(c);
            if (c.Kind != CommandKind.Remove && c.Kind != CommandKind.Rotate && c.Kind != CommandKind.SetRecipe) return ApplyPlayer(c);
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

        CommandResult ApplyPlayer(Command c)
        {
            var p = GetPlayer(c.PlayerId);
            if (p == null) return CommandResult.Fail("unknown_player");
            var inv = p.Inventory;
            bool Valid(int slot) => slot >= 0 && slot < inv.Length;
            switch (c.Kind)
            {
                case CommandKind.StartCollect:
                    var node = NodeAt(c.X, c.Y);
                    if (node == null) return CommandResult.Fail("no_resource_node");
                    if (!Inventory.HasRoom(inv, Data, Data.ItemIndex(node.Item))) return CommandResult.Fail("inventory_full");
                    if (!p.Collecting || p.CollectX != c.X || p.CollectY != c.Y) p.CollectProgress = 0;
                    p.Collecting = true; p.CollectX = c.X; p.CollectY = c.Y;
                    return CommandResult.Success(p.Id);

                case CommandKind.StopCollect:
                    p.Collecting = false; p.CollectProgress = 0;
                    return CommandResult.Success(p.Id);

                case CommandKind.MoveSlot:
                    if (!Valid(c.From) || !Valid(c.To)) return CommandResult.Fail("invalid_slot");
                    Inventory.Move(inv, Data, c.From, c.To);
                    return CommandResult.Success(p.Id);

                case CommandKind.SplitSlot:
                    if (!Valid(c.From) || !Valid(c.To) || c.From == c.To) return CommandResult.Fail("invalid_slot");
                    if (inv[c.From].Count < 2) return CommandResult.Fail("nothing_to_split");
                    if (!inv[c.To].Empty) return CommandResult.Fail("slot_not_empty");
                    int half = inv[c.From].Count / 2;
                    inv[c.To].Item = inv[c.From].Item; inv[c.To].Count = half;
                    inv[c.From].Count -= half;
                    return CommandResult.Success(p.Id);

                case CommandKind.DropSlot:
                    if (!Valid(c.From)) return CommandResult.Fail("invalid_slot");
                    if (inv[c.From].Empty) return CommandResult.Fail("slot_empty");
                    if (!p.HasCell) return CommandResult.Fail("player_position_unknown");
                    var dropped = new int[Data.Items.Count];
                    dropped[inv[c.From].Item] = inv[c.From].Count;
                    inv[c.From].Item = -1; inv[c.From].Count = 0;
                    return CommandResult.Success(AddDrop(p.X, p.Y, dropped), dropped);

                case CommandKind.SetPlayerCell:
                    p.HasCell = true; p.X = c.X; p.Y = c.Y;
                    return CommandResult.Success(p.Id);

                case CommandKind.SortInventory:
                    Inventory.Sort(inv, Data);
                    return CommandResult.Success(p.Id);

                case CommandKind.EquipCargoModule:
                    if (c.Socket < 0 || c.Socket >= p.CargoModules.Length) return CommandResult.Fail("invalid_socket");
                    if (p.CargoModules[c.Socket]) return CommandResult.Fail("socket_occupied");
                    if (Inventory.Remove(inv, Data.CargoModuleItem, 1) == 0) return CommandResult.Fail("no_cargo_module");
                    p.CargoModules[c.Socket] = true;
                    p.Inventory = inv.Concat(Inventory.Create(Data.Player.CargoModuleSlots)).ToArray();
                    return CommandResult.Success(p.Id);

                case CommandKind.UnequipCargoModule:
                    // A fileira que sai é sempre a última (a grade só cresce e encolhe pelo fim).
                    if (c.Socket < 0 || c.Socket >= p.CargoModules.Length) return CommandResult.Fail("invalid_socket");
                    if (!p.CargoModules[c.Socket]) return CommandResult.Fail("socket_empty");
                    var kept = inv.Take(inv.Length - Data.Player.CargoModuleSlots).ToArray();
                    if (inv.Skip(kept.Length).Any(x => !x.Empty)) return CommandResult.Fail("extra_slots_not_empty");
                    if (!Inventory.HasRoom(kept, Data, Data.CargoModuleItem)) return CommandResult.Fail("inventory_full");
                    p.CargoModules[c.Socket] = false;
                    p.Inventory = kept;
                    Inventory.Add(kept, Data, Data.CargoModuleItem, 1);
                    return CommandResult.Success(p.Id);

                case CommandKind.GiveItems:
                    if (c.Item < 0 || c.Item >= Data.Items.Count || c.Count <= 0) return CommandResult.Fail("invalid_item");
                    var given = new int[Data.Items.Count];
                    given[c.Item] = c.Count - Inventory.Add(p.Inventory, Data, c.Item, c.Count);
                    return CommandResult.Success(p.Id, given);

                case CommandKind.PickUpDrop: // o que cabe vai para o inventário; o resto continua no chão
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

                default:
                    return CommandResult.Fail("unknown_command");
            }
        }

        CommandResult Scan(Command c)
        {
            var sat = Data.Satellite;
            if (c.X < 0 || c.X >= sat.Columns || c.Y < 0 || c.Y >= sat.Rows) return CommandResult.Fail("invalid_sector");
            int index = c.Y * sat.Columns + c.X;
            int queued = s.ScanQueue.IndexOf(index);
            if (c.Kind == CommandKind.CancelScan)
            {
                if (queued >= 0) { s.ScanQueue.RemoveAt(queued); return CommandResult.Success(index); }
                if (s.ScanningSector != index) return CommandResult.Fail("not_queued");
                StartNextScan();
                return CommandResult.Success(index);
            }
            if (IsSectorScanned(c.X, c.Y)) return CommandResult.Fail("already_scanned");
            if (s.ScanningSector == index || queued >= 0) return CommandResult.Fail("already_queued");
            if (s.ScanningSector >= 0)
            {
                if (s.ScanQueue.Count >= sat.MaxQueue) return CommandResult.Fail("scan_busy");
                s.ScanQueue.Add(index);
                return CommandResult.Success(index);
            }
            s.ScanningSector = index;
            s.ScanProgress = 0;
            return CommandResult.Success(s.ScanningSector);
        }

        /// <summary>Passa para o próximo setor da fila (ou fica livre).</summary>
        void StartNextScan()
        {
            s.ScanProgress = 0;
            s.ScanningSector = -1;
            if (s.ScanQueue.Count == 0) return;
            s.ScanningSector = s.ScanQueue[0];
            s.ScanQueue.RemoveAt(0);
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
            if (items.Sum() > 0) AddDrop(b.X, b.Y, items);
        }

        /// <summary>Põe itens no chão na célula (merge se já houver pilha). Devolve o id da pilha.</summary>
        int AddDrop(int x, int y, int[] items)
        {
            var d = DropAt(x, y);
            if (d == null) s.Drops.Add(d = new ItemDrop { Id = s.NextId++, X = x, Y = y, Items = (int[])items.Clone() });
            else for (int i = 0; i < items.Length; i++) d.Items[i] += items[i];
            return d.Id;
        }

        /// <summary>Avança 1 tick (1/20 s). Ordem fixa por Id → determinístico.</summary>
        public void Tick()
        {
            foreach (var b in s.Buildings) Step(b, Data.Buildings[b.Type]);
            foreach (var p in s.Players) StepCollect(p);
            if (s.ScanningSector >= 0 && ++s.ScanProgress >= Data.Satellite.ScanTicks)
            {
                MarkScanned(s.ScanningSector);
                StartNextScan();
            }
            s.Tick++;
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
            if (!Inventory.HasRoom(p.Inventory, Data, item)) p.Collecting = false;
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
