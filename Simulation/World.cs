using System;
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

    /// <summary>
    /// Construção colocada livremente no mundo pelo PAD (D21/D24): módulos da base, máquinas, veículos, móveis.
    /// Posição na coordenada verdadeira do mapa (origem no centro, x leste, z norte) em milímetros; giro em décimos de grau.
    /// Inteiros para ser determinístico (D5). Máquinas, tubos e conectores da fábrica: D36, World.Factory.cs.
    /// </summary>
    public sealed class Structure
    {
        public int Id;
        public string Def = "";     // id do catálogo (Data/buildings.json)
        public int X, Y, Z;         // mm
        public int Yaw;             // décimos de grau, 0..3599
        // Câmara de ar (Def == "airlock"): estado da pressão, portas e a porta que abre quando o ciclo terminar.
        public AirlockState Air = AirlockState.Pressurized;
        public int AirTimer;        // ticks na etapa atual
        public bool OuterOpen, InnerOpen;
        public int AirPending = -1; // -1 nenhuma · 0 porta externa · 1 escotilha interna
        public List<int> Occupants = new List<int>();   // jogadores dentro da câmara (o Unity avisa: SetAirlockOccupant)
        public int EmptyTicks;      // ticks com porta aberta e ninguém dentro
        // Veículo (Data/vehicles.json, D32) e bateria da rede (Data/power.json, D34): carga em W·tick.
        public long Charge;
        public bool MotorOn;
        // Veículo (D39): vida em milésimos (1000 = novo, 0 = não anda) e porta-malas (mesmos espaços do inventário).
        public int Health = World.FullHealth;
        public Slot[] Trunk = new Slot[0];
        // Energia (D34): fração recebida no último tick, em milésimos (1000 = tudo). RtgW = RTG embutido (só a peça do início).
        public int Power = 1000;
        public int RtgW;
        // Robô (Data/power.json "robots"): o que está fazendo, o poste escolhido e onde trabalha (para voltar).
        public RobotMode Robot;
        public int RobotTarget = -1;
        public int HomeX, HomeZ;
        // Montagem aos poucos (D41): ticks de laser que faltam (0 = pronta e funcionando) e o total, para mostrar.
        public int BuildLeft, BuildTotal;
        // Máquina (D36): receita escolhida, progresso (soma do ‰ de energia × % do nível por tick; a receita fica pronta em
        // ticks × 100000) e estoques de entrada/saída por índice de item. Extrator: item e teor do depósito embaixo.
        public string? Recipe;
        public int Progress;
        public int[] In = new int[0];
        public int[] Out = new int[0];
        public MachineState State;
        public int Item = -1;
        public Grade Grade;
        public int Tier = 1;        // 1 = Mk1 (D37: kit de melhoria sobe no lugar)
        public int NextOut;         // conector: próxima saída do round-robin
        // Tubo: itens dentro (índice do item) e posição de cada um em mm a partir do Socket_A, em ordem de posição.
        public List<int> Cargo = new List<int>();
        public List<int> CargoPos = new List<int>();
        // Fabricador (D19/D37): fila de pedidos (o material já saiu do inventário), tamanho do lote atual (0 = nenhum) e
        // quantas peças dele já foram para a bandeja (Out).
        public List<FabJob> Jobs = new List<FabJob>();
        public int LotPieces, LotDone;
    }

    /// <summary>Pedido na fila do Fabricador: receita de Data/fabricator.json e peças que ainda faltam.</summary>
    public sealed class FabJob
    {
        public string Recipe = "";
        public int Count;
    }

    /// <summary>Estado de uma máquina (D36): luz verde = Working; âmbar = NoInput/OutputFull/LowPower; vermelha = NoPower.</summary>
    public enum MachineState { Working, NoInput, OutputFull, LowPower, NoPower }
    public enum RobotMode { Work, ToCharger, Charging, ToHome }

    /// <summary>Cabo de energia (D40) entre as tomadas de duas estruturas. Items = cabos gastos (voltam ao remover).</summary>
    public sealed class Cable
    {
        public int Id;
        public int A, B;
        public int Items;
    }

    /// <summary>Uma rede elétrica: fundações encostadas (e o que está em cima) + cabos (D40) e o balanço do último tick.
    /// Calculada, não salva.</summary>
    public sealed class PowerNetwork
    {
        public List<int> Members = new List<int>();   // ids, em ordem
        public long GenW, DemandW, SuppliedW;           // geração, pedido e entregue no último tick
        public long StoredWh, CapacityWh;               // baterias
    }

    /// <summary>Etapas da câmara de ar. Sair: Pressurized → Depressurizing → Depressurized. Entrar: Depressurized →
    /// Cleaning (jatos de ar tiram a poeira) → Pressurizing → Pressurized.</summary>
    public enum AirlockState { Pressurized, Depressurizing, Depressurized, Cleaning, Pressurizing }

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
        // Análise com o laser (D41): materiais já analisados (em ordem de análise) e Ciência acumulada (D28).
        public List<string> Analyzed = new List<string>();
        public int Science;
        public List<int> ScanQueue = new List<int>();   // setores esperando, na ordem em que foram pedidos
        public List<Structure> Structures = new List<Structure>();   // ordenada por Id
        public List<Cable> Cables = new List<Cable>();               // idem (D40)
        /// <summary>Teste/depuração: construir sem gastar materiais (e desmontar sem devolver).</summary>
        public bool FreeBuild;
    }

    // Só adicionar no fim (o save/rede guarda o número).
    public enum CommandKind
    {
        Place, Remove, Rotate, PickUpDrop, AddPlayer, MoveSlot, GiveItems,
        SetPlayerCell, SplitSlot, DropSlot, EquipCargoModule, UnequipCargoModule, SortInventory, ScanSector,
        StartCollect, StopCollect, CancelScan, SetRecipe, PlaceStructure, RemoveStructure, SpawnStructure,
        OperateDoor, CycleAirlock, SetAirlockOccupant, SetFreeBuild, MoveStructure, SetVehicleMotor,
        MachineInsert, MachineTake, UpgradeMachine, FabricatorEnqueue, FabricatorCancel,
        DamageVehicle, RepairVehicle, TrunkPut, TrunkTake,
        SetPlayerIndoors, DockSuit, WearSuit,
        StartAssemble, StartAnalyze, HolsterLaser,
        ConnectCable, RemoveCable,
        SetHotbarSlot,
    }

    /// <summary>Comando = dado puro e serializável. Única forma de mudar o estado. No co-op vai pela rede.</summary>
    public sealed class Command
    {
        public CommandKind Kind;
        public BuildingType Type;
        public int X, Y, Rotation, Id;
        public int PlayerId, Item, Count, From, To, Socket;
        public string? Recipe;   // SetRecipe: receita · PlaceStructure/SpawnStructure: id do catálogo
        public int Z;            // PlaceStructure/SpawnStructure: X, Y, Z em mm e Rotation = giro em décimos de grau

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
        /// <summary>Constrói a estrutura do catálogo na posição (mm) e giro (décimos de grau); o custo sai do inventário.</summary>
        public static Command PlaceStructure(int playerId, string def, int xMm, int yMm, int zMm, int yawTenths) =>
            new Command { Kind = CommandKind.PlaceStructure, PlayerId = playerId, Recipe = def, X = xMm, Y = yMm, Z = zMm, Rotation = yawTenths };
        /// <summary>Desmonta a estrutura; o custo volta para o inventário (o que não couber vai pro chão na célula do jogador).</summary>
        public static Command RemoveStructure(int playerId, int id) => new Command { Kind = CommandKind.RemoveStructure, PlayerId = playerId, Id = id };
        /// <summary>Começo do jogo: estrutura que os robôs já montaram (D19), sem custo.</summary>
        public static Command SpawnStructure(string def, int xMm, int yMm, int zMm, int yawTenths) =>
            new Command { Kind = CommandKind.SpawnStructure, Recipe = def, X = xMm, Y = yMm, Z = zMm, Rotation = yawTenths };
        public const int OuterDoor = 0, InnerDoor = 1;
        /// <summary>Pede a porta da câmara de ar (0 externa, 1 interna): fecha se estiver aberta; abre se a pressão deixar;
        /// senão fecha a outra porta, faz o ciclo e abre esta no fim (D21: nunca as duas abertas).</summary>
        public static Command OperateDoor(int structureId, int door) => new Command { Kind = CommandKind.OperateDoor, Id = structureId, Count = door };
        /// <summary>Teste/depuração: liga/desliga construir sem custo.</summary>
        public static Command SetFreeBuild(bool on) => new Command { Kind = CommandKind.SetFreeBuild, Count = on ? 1 : 0 };
        /// <summary>O jogador entrou (inside = true) ou saiu da câmara de ar. Vazia com porta aberta por autoCloseTicks → fecha.</summary>
        public static Command SetAirlockOccupant(int structureId, int playerId, bool inside) =>
            new Command { Kind = CommandKind.SetAirlockOccupant, Id = structureId, PlayerId = playerId, Count = inside ? 1 : 0 };
        /// <summary>Painel da câmara de ar: fecha as duas portas e cicla para o outro estado (sair ou entrar).</summary>
        public static Command CycleAirlock(int structureId) => new Command { Kind = CommandKind.CycleAirlock, Id = structureId };
        /// <summary>O Unity avisa quando o jogador entra ou sai de um lugar pressurizado (lá dentro o traje não gasta).</summary>
        public static Command SetPlayerIndoors(int playerId, bool indoors) => new Command { Kind = CommandKind.SetPlayerIndoors, PlayerId = playerId, Count = indoors ? 1 : 0 };
        /// <summary>Tira o traje e pendura na estação do traje (só dentro da base); ele recarrega pela rede.</summary>
        public static Command DockSuit(int playerId, int stationId) => new Command { Kind = CommandKind.DockSuit, PlayerId = playerId, Id = stationId };
        public static Command WearSuit(int playerId) => new Command { Kind = CommandKind.WearSuit, PlayerId = playerId };
        /// <summary>Laser (D41): montar a estrutura apontada (segurando; StopCollect para qualquer uso do laser).</summary>
        public static Command StartAssemble(int playerId, int structureId) => new Command { Kind = CommandKind.StartAssemble, PlayerId = playerId, Id = structureId };
        /// <summary>Laser (D41): analisar o depósito da célula (segurando).</summary>
        public static Command StartAnalyze(int playerId, int x, int y) => new Command { Kind = CommandKind.StartAnalyze, PlayerId = playerId, X = x, Y = y };
        /// <summary>Guarda (true) ou saca (false) o laser. Guardado não coleta, não analisa nem monta.</summary>
        /// <summary>Espaço `slot` da barra de itens aponta para o tipo `item` (-1 = limpa). O item não precisa estar no
        /// inventário (o espaço fica apagado com 0).</summary>
        public static Command SetHotbarSlot(int playerId, int slot, int item) =>
            new Command { Kind = CommandKind.SetHotbarSlot, PlayerId = playerId, From = slot, Item = item };
        public static Command HolsterLaser(int playerId, bool holster) => new Command { Kind = CommandKind.HolsterLaser, PlayerId = playerId, Count = holster ? 1 : 0 };
        /// <summary>Troca a receita. Grade antiga (Building): o que estava dentro vai pro chão. Máquina (Structure, D36): o
        /// progresso zera e os estoques ficam (dá para tirar à mão).</summary>
        public static Command SetRecipe(int id, string recipe) => new Command { Kind = CommandKind.SetRecipe, Id = id, Recipe = recipe };
        /// <summary>Veículo dirigido/estacionado (D32): nova posição da estrutura em mm e giro em décimos de grau.</summary>
        public static Command MoveStructure(int id, int xMm, int yMm, int zMm, int yawTenths) =>
            new Command { Kind = CommandKind.MoveStructure, Id = id, X = xMm, Y = yMm, Z = zMm, Rotation = yawTenths };
        /// <summary>Motor do veículo ligado (acelerando: gasta bateria) ou desligado (parado perto de um poste: recarrega).</summary>
        public static Command SetVehicleMotor(int id, bool on) => new Command { Kind = CommandKind.SetVehicleMotor, Id = id, Count = on ? 1 : 0 };
        /// <summary>Do inventário para a entrada da máquina: até `count` do item (o que couber). Items do resultado = quanto foi.</summary>
        public static Command MachineInsert(int playerId, int machineId, int item, int count) =>
            new Command { Kind = CommandKind.MachineInsert, PlayerId = playerId, Id = machineId, Item = item, Count = count };
        /// <summary>Da saída (ou da entrada, fromInput) da máquina para o inventário: até `count` (o que couber).</summary>
        public static Command MachineTake(int playerId, int machineId, int item, int count, bool fromInput = false) =>
            new Command { Kind = CommandKind.MachineTake, PlayerId = playerId, Id = machineId, Item = item, Count = count, From = fromInput ? 1 : 0 };
        /// <summary>Kit de melhoria (D37): gasta 1 upgradeItem do inventário e sobe a máquina um nível, no lugar.</summary>
        /// <summary>Pede `count` peças ao Fabricador; o material (inputCount × count) sai do inventário na hora (D19).</summary>
        public static Command FabricatorEnqueue(int playerId, int fabricatorId, string recipe, int count) =>
            new Command { Kind = CommandKind.FabricatorEnqueue, PlayerId = playerId, Id = fabricatorId, Recipe = recipe, Count = count };
        /// <summary>Cancela o pedido `index` da fila; o material das peças que faltavam volta ao inventário (o resto, chão).</summary>
        public static Command FabricatorCancel(int playerId, int fabricatorId, int index) =>
            new Command { Kind = CommandKind.FabricatorCancel, PlayerId = playerId, Id = fabricatorId, From = index };
        public static Command UpgradeMachine(int playerId, int machineId) =>
            new Command { Kind = CommandKind.UpgradeMachine, PlayerId = playerId, Id = machineId };
        /// <summary>Batida (D39): tira `amount` ‰ da vida do veículo (o Unity calcula pelo impacto, Data/vehicles.json).</summary>
        public static Command DamageVehicle(int vehicleId, int amount) => new Command { Kind = CommandKind.DamageVehicle, Id = vehicleId, Count = amount };
        /// <summary>Bancada de mecânico (D39): gasta World.RepairCost do inventário e volta a vida a 1000. Só na garagem.</summary>
        public static Command RepairVehicle(int playerId, int vehicleId) => new Command { Kind = CommandKind.RepairVehicle, PlayerId = playerId, Id = vehicleId };
        /// <summary>Porta-malas (D39): a pilha do espaço do jogador vai para o veículo (o que couber). Items = quanto foi.</summary>
        public static Command TrunkPut(int playerId, int vehicleId, int playerSlot) => new Command { Kind = CommandKind.TrunkPut, PlayerId = playerId, Id = vehicleId, From = playerSlot };
        /// <summary>Porta-malas (D39): a pilha do espaço do veículo vai para o inventário (o que couber). Items = quanto foi.</summary>
        public static Command TrunkTake(int playerId, int vehicleId, int trunkSlot) => new Command { Kind = CommandKind.TrunkTake, PlayerId = playerId, Id = vehicleId, From = trunkSlot };
        /// <summary>Cabo de energia (D40) entre as tomadas de duas estruturas; gasta 1 cabo a cada cable.mmPerItem do
        /// comprimento (Data/power.json) do inventário. EntityId = id do cabo.</summary>
        public static Command ConnectCable(int playerId, int structA, int structB) =>
            new Command { Kind = CommandKind.ConnectCable, PlayerId = playerId, From = structA, To = structB };
        /// <summary>Início/vitrine/testes: cabo já instalado, sem custo (como SpawnStructure). Alcance e tomadas valem.</summary>
        public static Command SpawnCable(int structA, int structB) => ConnectCable(0, structA, structB);
        /// <summary>Tira o cabo; os cabos voltam ao inventário (o que não couber vai pro chão). Items = quanto voltou.</summary>
        public static Command RemoveCable(int playerId, int cableId) => new Command { Kind = CommandKind.RemoveCable, PlayerId = playerId, Id = cableId };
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

    public sealed partial class World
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
            foreach (var st in s.Structures)   // itens novos no fim de items.json: estoques crescem
            {
                if (st.In.Length > 0 && st.In.Length < data.Items.Count) { Array.Resize(ref st.In, data.Items.Count); Array.Resize(ref st.Out, data.Items.Count); }
                if (data.Vehicles.TryGetValue(st.Def, out var v) && st.Trunk.Length < v.TrunkSlots)   // saves antigos / porta-malas maior
                    st.Trunk = st.Trunk.Concat(Inventory.Create(v.TrunkSlots - st.Trunk.Length)).ToArray();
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
        /// <summary>O que se coleta à mão na célula: o nó, ou solo marciano em qualquer chão sem nó (D26, Caio 11/12/2026).</summary>
        public ResourceNode CollectTarget(int x, int y) =>
            NodeAt(x, y) ?? new ResourceNode { X = x, Y = y, Item = "martian_soil", Grade = Grade.Low };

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
        public IReadOnlyList<Structure> Structures => s.Structures;
        public bool FreeBuild => s.FreeBuild;
        public Structure? GetStructure(int id) => s.Structures.FirstOrDefault(x => x.Id == id);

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
            if (c.Kind == CommandKind.SpawnStructure || c.Kind == CommandKind.PlaceStructure
                || c.Kind == CommandKind.RemoveStructure || c.Kind == CommandKind.MoveStructure) { networks = null; lines = null; }   // refaz as redes e os tubos
            if (c.Kind == CommandKind.ConnectCable || c.Kind == CommandKind.RemoveCable) { networks = null; return CableCommand(c); }
            if (c.Kind == CommandKind.Place) return Place(c);
            if (c.Kind == CommandKind.AddPlayer)
            {
                var p = new Player
                {
                    Id = s.NextId++, Inventory = Inventory.Create(Data.Player.InventorySlots), CargoModules = new bool[Data.Player.CargoModuleSockets],
                    SuitCharge = Data.Suit.Capacity,
                };
                s.Players.Add(p);
                return CommandResult.Success(p.Id);
            }
            if (c.Kind == CommandKind.ScanSector || c.Kind == CommandKind.CancelScan) return Scan(c);
            if (c.Kind == CommandKind.SetPlayerIndoors || c.Kind == CommandKind.DockSuit || c.Kind == CommandKind.WearSuit) return Suit(c);
            if (c.Kind == CommandKind.StartAssemble || c.Kind == CommandKind.StartAnalyze || c.Kind == CommandKind.HolsterLaser) return Laser(c);
            if (c.Kind == CommandKind.SpawnStructure) return Spawn(c);
            if (c.Kind == CommandKind.SetFreeBuild) { s.FreeBuild = c.Count == 1; return CommandResult.Success(0); }
            if (c.Kind == CommandKind.OperateDoor || c.Kind == CommandKind.CycleAirlock || c.Kind == CommandKind.SetAirlockOccupant) return Airlock(c);
            if (c.Kind == CommandKind.MoveStructure || c.Kind == CommandKind.SetVehicleMotor || c.Kind == CommandKind.DamageVehicle) return Vehicle(c);
            if (c.Kind != CommandKind.Remove && c.Kind != CommandKind.Rotate && c.Kind != CommandKind.SetRecipe) return ApplyPlayer(c);
            var b = Get(c.Id);
            if (b == null) return c.Kind == CommandKind.SetRecipe ? SetMachineRecipe(c) : CommandResult.Fail("unknown_entity");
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
                    if (p.SuitDock >= 0) return CommandResult.Fail("no_suit");
                    if (p.SuitCharge <= 0) return CommandResult.Fail("suit_empty");
                    if (p.LaserHolstered) return CommandResult.Fail("laser_holstered");
                    var node = CollectTarget(c.X, c.Y);
                    if (!Inventory.HasRoom(inv, Data, Data.ItemIndex(node.Item))) return CommandResult.Fail("inventory_full");
                    if (!p.Collecting || p.CollectX != c.X || p.CollectY != c.Y) p.CollectProgress = 0;
                    StopLaser(p);
                    p.Collecting = true; p.CollectX = c.X; p.CollectY = c.Y;
                    return CommandResult.Success(p.Id);

                case CommandKind.StopCollect:   // para qualquer uso do laser (coletar, analisar, montar)
                    StopLaser(p);
                    return CommandResult.Success(p.Id);

                case CommandKind.PlaceStructure:
                {
                    if (c.Recipe == null || !Data.CatalogById.TryGetValue(c.Recipe, out var def) || def.Model == "")
                        return CommandResult.Fail("unknown_structure");
                    if (s.FreeBuild) return Spawn(c);   // modo de teste: ignora custo e pesquisa
                    if (def.Locked) return CommandResult.Fail("locked");
                    if (!Unlocked(def.Id)) return CommandResult.Fail("not_analyzed");
                    var placement = PlacementError(def, c.X, c.Z);   // antes de pagar
                    if (placement != null) return CommandResult.Fail(placement);
                    foreach (var cost in def.Cost)
                        if (Inventory.CountOf(inv, Data.ItemIndex(cost.Key)) < cost.Value) return CommandResult.Fail("missing_items");
                    foreach (var cost in def.Cost) Inventory.Remove(inv, Data.ItemIndex(cost.Key), cost.Value);
                    var placed = Spawn(c);
                    if (placed.Ok) StartFrame(GetStructure(placed.EntityId)!);   // D41: fica em montagem até o laser terminar
                    return placed;
                }

                case CommandKind.RemoveStructure:
                {
                    var st = GetStructure(c.Id);
                    if (st == null) return CommandResult.Fail("unknown_entity");
                    s.Structures.Remove(st);
                    DropMachineContents(st);   // D36: o que estava dentro cai no chão
                    int cableItems = RemoveCablesOf(st.Id);   // D40: os cabos dela saem junto e voltam como item
                    var refund = new int[Data.Items.Count];
                    if (s.FreeBuild) return CommandResult.Success(st.Id, refund);
                    if (cableItems > 0)
                    {
                        int ci = Data.ItemIndex(Data.Power.Cable.Item);
                        refund[ci] += Inventory.Add(inv, Data, ci, cableItems);   // o que não coube (vai pro chão abaixo)
                    }
                    foreach (var cost in Data.CatalogById[st.Def].Cost)
                    {
                        int item = Data.ItemIndex(cost.Key);
                        refund[item] += Inventory.Add(inv, Data, item, cost.Value);   // o que não coube
                    }
                    if (refund.Sum() > 0)
                    {
                        if (p.HasCell) AddDrop(p.X, p.Y, refund);
                        else AddDrop(0, 0, refund);
                    }
                    return CommandResult.Success(st.Id, refund);
                }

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

                case CommandKind.SetHotbarSlot:
                    if (c.From < 0 || c.From >= p.Hotbar.Length) return CommandResult.Fail("invalid_slot");
                    if (c.Item < -1 || c.Item >= Data.Items.Count) return CommandResult.Fail("invalid_item");
                    p.Hotbar[c.From] = c.Item;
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

                case CommandKind.MachineInsert:
                case CommandKind.MachineTake:
                case CommandKind.UpgradeMachine:
                    return MachineHand(c, p);
                case CommandKind.FabricatorEnqueue:
                case CommandKind.FabricatorCancel:
                    return FabricatorOrder(c, p);
                case CommandKind.RepairVehicle:
                case CommandKind.TrunkPut:
                case CommandKind.TrunkTake:
                    return VehicleHand(c, p);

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

        CommandResult Spawn(Command c)
        {
            // Spawn direto (início, testes) aceita peça sem modelo: o Unity mostra um cubo. O PAD continua pedindo modelo.
            if (c.Recipe == null || !Data.CatalogById.ContainsKey(c.Recipe)) return CommandResult.Fail("unknown_structure");
            var placement = PlacementError(Data.CatalogById[c.Recipe], c.X, c.Z);
            if (placement != null) return CommandResult.Fail(placement);
            var st = new Structure { Id = s.NextId++, Def = c.Recipe, X = c.X, Y = c.Y, Z = c.Z, Yaw = ((c.Rotation % 3600) + 3600) % 3600 };
            InitMachine(st);
            if (Data.Vehicles.TryGetValue(c.Recipe, out var v)) { st.Charge = v.Capacity; st.Trunk = Inventory.Create(v.TrunkSlots); }   // chega carregado
            if (Data.Power.RobotById.TryGetValue(c.Recipe, out var rd)) { st.Charge = rd.Capacity; st.HomeX = st.X; st.HomeZ = st.Z; }
            // RTG só na peça que já vem no início (MOXIE, D34); construída pelo jogador não tem.
            if (c.Kind == CommandKind.SpawnStructure && Data.Power.ById.TryGetValue(c.Recipe, out var pe)) st.RtgW = pe.StartRtgW;
            s.Structures.Add(st);
            return CommandResult.Success(st.Id);
        }

        CommandResult Vehicle(Command c)
        {
            var st = GetStructure(c.Id);
            if (st == null) return CommandResult.Fail("unknown_entity");
            if (c.Kind == CommandKind.SetVehicleMotor)
            {
                if (!Data.Vehicles.ContainsKey(st.Def)) return CommandResult.Fail("not_a_vehicle");
                if (c.Count == 1 && st.Health <= 0) return CommandResult.Fail("vehicle_broken");
                st.MotorOn = c.Count == 1;
                return CommandResult.Success(st.Id);
            }
            if (c.Kind == CommandKind.DamageVehicle) return Damage(st, c.Count);
            // Qualquer estrutura (a garagem também estaciona veículos ainda não dirigíveis).
            st.X = c.X; st.Y = c.Y; st.Z = c.Z;
            st.Yaw = ((c.Rotation % 3600) + 3600) % 3600;
            return CommandResult.Success(st.Id);
        }

        /// <summary>Carga da bateria em 0..100 (só veículos; outros = 0).</summary>
        public int ChargePercent(Structure st) =>
            Data.Vehicles.TryGetValue(st.Def, out var v) ? (int)(st.Charge * 100 / v.Capacity) : 0;

        // Motor ligado gasta; desligado perto de um poste de recarga (ou estacionado na garagem) recarrega na fração de
        // energia que o carregador recebe.
        void StepVehicle(Structure st, VehicleDef v)
        {
            if (st.MotorOn) { st.Charge = System.Math.Max(0, st.Charge - v.DrainW); return; }
            var post = ChargingPostFor(st, v);
            if (post != null) st.Charge = System.Math.Min(v.Capacity, st.Charge + (long)v.ChargeW * post.Power / 1000);
        }

        /// <summary>Poste que recarrega o veículo agora (o primeiro no alcance, por Id), ou null se não precisa/não tem.</summary>
        Structure? ChargingPostFor(Structure st, VehicleDef v)
        {
            if (st.MotorOn || st.Charge >= v.Capacity) return null;
            long r = v.ChargeRangeM * 1000L;
            foreach (var post in s.Structures)
            {
                if (post.Def != "charging_post" && post.Def != "garage") continue;   // garagem recarrega quem está nas vagas
                long dx = post.X - st.X, dz = post.Z - st.Z;
                if (dx * dx + dz * dz <= r * r) return post;
            }
            return null;
        }

        // ---------- Energia (D34, design/energia.md) ----------

        List<PowerNetwork>? networks;   // null = refazer (alguma peça entrou, saiu ou mudou de lugar)
        static readonly PowerGroup[] Groups = { PowerGroup.Life, PowerGroup.Recharge, PowerGroup.Production };

        /// <summary>Tick dentro do sol atual: 0 = nascer do Sol, DayTicks = pôr do Sol, até SolTicks (noite).</summary>
        public long SolTick => (s.Tick + Data.Power.StartTick) % Data.Power.SolTicks;
        public bool IsNight => SolTick >= Data.Power.DayTicks;
        /// <summary>Luz do Sol em milésimos: parábola (0 ao nascer e ao pôr, 1000 ao meio-dia), 0 à noite. Inteiro → determinístico.</summary>
        public int SunLevel
        {
            get
            {
                long t = SolTick, d = Data.Power.DayTicks;
                return t >= d ? 0 : (int)(4 * t * (d - t) * 1000 / (d * d));
            }
        }

        public IReadOnlyList<PowerNetwork> PowerNetworks => networks ??= BuildNetworks();
        public PowerNetwork? PowerNetworkOf(int structureId) => PowerNetworks.FirstOrDefault(n => n.Members.Contains(structureId));

        // Redes (D40/D42, definitivo): só as peças da base encaixadas conduzem entre si e para os móveis dentro delas
        // (BaseLinks, World.Cables.cs); o resto só por cabo. Fundações não conduzem. Componentes conexos = redes.
        // ponytail: O(peças da base × peças) nos pares; grade espacial quando houver centenas de peças da base.
        List<PowerNetwork> BuildNetworks()
        {
            var parts = s.Structures.Where(st => st.BuildLeft == 0 && Data.Power.ById.ContainsKey(st.Def)).ToList();
            var root = Enumerable.Range(0, parts.Count).ToArray();
            int Find(int i) { while (root[i] != i) i = root[i] = root[root[i]]; return i; }
            var index = new Dictionary<int, int>();
            for (int i = 0; i < parts.Count; i++) index[parts[i].Id] = i;
            for (int i = 0; i < parts.Count; i++)
            {
                if (Data.Power.ById[parts[i].Def].BaseMm == 0) continue;
                for (int j = 0; j < parts.Count; j++)
                    if (j != i && BaseLinks(parts[i], parts[j])) root[Find(j)] = Find(i);
            }
            foreach (var cable in s.Cables)
                if (index.TryGetValue(cable.A, out int a) && index.TryGetValue(cable.B, out int b)) root[Find(b)] = Find(a);
            var byRoot = new Dictionary<int, PowerNetwork>();
            var list = new List<PowerNetwork>();
            for (int i = 0; i < parts.Count; i++)   // em ordem de Id: redes e membros saem ordenados
            {
                int k = Find(i);
                if (!byRoot.TryGetValue(k, out var net)) { byRoot[k] = net = new PowerNetwork(); list.Add(net); }
                net.Members.Add(parts[i].Id);
            }
            return list;
        }

        /// <summary>Quanto a peça pede agora (W). Câmara de ar só no ciclo; poste de recarga = o que os veículos puxam.</summary>
        long DemandW(Structure st, PowerEntryDef e)
        {
            if (st.Def == "airlock")
                return st.Air == AirlockState.Depressurizing || st.Air == AirlockState.Cleaning || st.Air == AirlockState.Pressurizing ? e.LoadW : 0;
            if (st.Def == "suit_station") return SuitStationDemandW(st);
            if (st.Def == "charging_post" || st.Def == "garage")
            {
                // ponytail: a recarga da garagem entra no grupo Vida da garagem (prioridade maior que Recarga);
                // separar em dois consumidores se isso pesar no balanceamento.
                long w = st.Def == "garage" ? e.LoadW : 0;
                foreach (var veh in s.Structures)
                {
                    if (Data.Vehicles.TryGetValue(veh.Def, out var v) && ChargingPostFor(veh, v) == st) w += v.ChargeW;
                    if (veh.Robot == RobotMode.Charging && veh.RobotTarget == st.Id && Data.Power.RobotById.TryGetValue(veh.Def, out var rd)
                        && veh.Charge < rd.Capacity) w += rd.ChargeW;
                }
                return w;
            }
            // Máquina parada (sem entrada ou saída cheia) gasta só IdlePercent; parada por falta de energia pede tudo.
            var def = Data.CatalogById[st.Def];
            if ((def.Produces || def.Machine == MachineKind.Fabricator) && (st.State == MachineState.NoInput || st.State == MachineState.OutputFull))
                return (long)e.LoadW * Data.Power.IdlePercent / 100;
            return e.LoadW;
        }

        // Por rede: gera (sol + RTG), atende Vida → Recarga → Produção (o grupo que não coube inteiro recebe a mesma
        // fração), tira da bateria o que faltou e guarda a sobra. W por tick = W·tick, a mesma unidade da carga.
        void StepPower()
        {
            int sun = SunLevel;
            foreach (var net in PowerNetworks)
            {
                var members = net.Members.Select(id => GetStructure(id)!).ToList();
                long gen = 0, discharge = 0;
                var demand = new long[Groups.Length];
                var demandOf = new long[members.Count];
                for (int i = 0; i < members.Count; i++)
                {
                    var st = members[i];
                    var e = Data.Power.ById[st.Def];
                    gen += (long)e.PeakW * sun / 1000 + st.RtgW;
                    if (e.StoreWh > 0) discharge += System.Math.Min(st.Charge, e.MaxW);
                    demand[(int)e.Group] += demandOf[i] = DemandW(st, e);
                }
                long avail = gen + discharge, used = 0;
                var share = new int[Groups.Length];
                for (int g = 0; g < Groups.Length; g++)
                {
                    long give = System.Math.Min(demand[g], avail);
                    share[g] = demand[g] == 0 ? 1000 : (int)(give * 1000 / demand[g]);
                    avail -= give; used += give;
                }
                long fromBattery = System.Math.Max(0, used - gen), surplus = System.Math.Max(0, gen - used);
                long stored = 0, capacity = 0;
                for (int i = 0; i < members.Count; i++)
                {
                    var st = members[i];
                    var e = Data.Power.ById[st.Def];
                    st.Power = demandOf[i] > 0 ? share[(int)e.Group] : 1000;
                    if (e.StoreWh == 0) continue;
                    long take = System.Math.Min(fromBattery, System.Math.Min(st.Charge, e.MaxW));
                    st.Charge -= take; fromBattery -= take;
                    long put = System.Math.Min(surplus, System.Math.Min(e.Capacity - st.Charge, e.MaxW - take));
                    st.Charge += put; surplus -= put;
                    stored += st.Charge; capacity += e.Capacity;
                }
                net.GenW = gen; net.DemandW = demand.Sum(); net.SuppliedW = used;
                net.StoredWh = stored / 72000; net.CapacityWh = capacity / 72000;
            }
        }

        CommandResult Airlock(Command c)
        {
            var st = GetStructure(c.Id);
            if (st == null) return CommandResult.Fail("unknown_entity");
            if (st.Def != "airlock") return CommandResult.Fail("not_an_airlock");
            if (c.Kind == CommandKind.SetAirlockOccupant)
            {
                if (GetPlayer(c.PlayerId) == null) return CommandResult.Fail("unknown_player");
                st.Occupants.Remove(c.PlayerId);
                if (c.Count == 1) { st.Occupants.Add(c.PlayerId); st.Occupants.Sort(); }
                st.EmptyTicks = 0;
                return CommandResult.Success(st.Id);
            }
            bool cycling = st.Air == AirlockState.Depressurizing || st.Air == AirlockState.Cleaning || st.Air == AirlockState.Pressurizing;
            if (c.Kind == CommandKind.CycleAirlock)
            {
                if (cycling) return CommandResult.Fail("airlock_cycling");
                if (st.Air == AirlockState.Pressurized && SuitlessInside(st)) return CommandResult.Fail("no_suit");
                st.OuterOpen = st.InnerOpen = false;
                st.AirPending = -1;
                StartCycle(st);
                return CommandResult.Success(st.Id);
            }
            int door = c.Count;
            if (door != Command.OuterDoor && door != Command.InnerDoor) return CommandResult.Fail("invalid_door");
            bool open = door == Command.OuterDoor ? st.OuterOpen : st.InnerOpen;
            if (open)
            {
                if (door == Command.OuterDoor) st.OuterOpen = false; else st.InnerOpen = false;
                // Alguém dentro e as duas portas fechadas: o ciclo começa sozinho e abre a outra porta no fim (Caio 10/12).
                if (st.Occupants.Count > 0 && !st.OuterOpen && !st.InnerOpen && !cycling)
                {
                    var target = door == Command.OuterDoor ? AirlockState.Pressurized : AirlockState.Depressurized;
                    if (st.Air != target && !(target == AirlockState.Depressurized && SuitlessInside(st)))
                    {
                        st.AirPending = door == Command.OuterDoor ? Command.InnerDoor : Command.OuterDoor;
                        StartCycle(st);
                    }
                }
                return CommandResult.Success(st.Id);
            }
            if (cycling) { st.AirPending = door; return CommandResult.Success(st.Id); }   // abre quando terminar
            var ready = door == Command.OuterDoor ? AirlockState.Depressurized : AirlockState.Pressurized;
            if (st.Air == ready)
            {
                if (door == Command.OuterDoor) { st.InnerOpen = false; st.OuterOpen = true; }
                else { st.OuterOpen = false; st.InnerOpen = true; }
                return CommandResult.Success(st.Id);
            }
            st.OuterOpen = st.InnerOpen = false;
            st.AirPending = door;
            StartCycle(st);
            return CommandResult.Success(st.Id);
        }

        void StartCycle(Structure st)
        {
            st.AirTimer = 0;
            st.Air = st.Air == AirlockState.Pressurized ? AirlockState.Depressurizing
                   : Data.Airlock.CleanTicks > 0 ? AirlockState.Cleaning : AirlockState.Pressurizing;
        }

        void StepAirlock(Structure st)
        {
            var def = Data.Airlock;
            // Ninguém dentro e uma porta aberta: depois de autoCloseTicks, fecha (a câmara nunca fica aberta à toa).
            if ((st.OuterOpen || st.InnerOpen) && st.Occupants.Count == 0)
            {
                if (++st.EmptyTicks >= def.AutoCloseTicks) { st.OuterOpen = st.InnerOpen = false; st.EmptyTicks = 0; }
            }
            else st.EmptyTicks = 0;
            switch (st.Air)
            {
                case AirlockState.Depressurizing:
                    if (++st.AirTimer < def.DepressurizeTicks) return;
                    st.Air = AirlockState.Depressurized;
                    break;
                case AirlockState.Cleaning:
                    if (++st.AirTimer < def.CleanTicks) return;
                    st.Air = AirlockState.Pressurizing;
                    st.AirTimer = 0;
                    return;
                case AirlockState.Pressurizing:
                    if (++st.AirTimer < def.PressurizeTicks) return;
                    st.Air = AirlockState.Pressurized;
                    break;
                default:
                    return;
            }
            st.AirTimer = 0;
            if (st.AirPending == Command.OuterDoor && st.Air == AirlockState.Depressurized) st.OuterOpen = true;
            else if (st.AirPending == Command.InnerDoor && st.Air == AirlockState.Pressurized) st.InnerOpen = true;
            else if (st.AirPending >= 0) { StartCycle(st); return; }   // pediram a outra porta no meio do ciclo: cicla de volta
            st.AirPending = -1;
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
            StepPower();   // antes das peças: o veículo recarrega com a fração que o poste recebeu
            foreach (var b in s.Buildings) Step(b, Data.Buildings[b.Type]);
            foreach (var p in s.Players) { StepSuit(p); StepCollect(p); StepLaser(p); }
            foreach (var st in s.Structures)
            {
                if (st.BuildLeft > 0) continue;   // em montagem (D41): ainda não funciona
                if (st.Def == "airlock") StepAirlock(st);
                else if (Data.Vehicles.TryGetValue(st.Def, out var v)) StepVehicle(st, v);
                else if (Data.Power.RobotById.TryGetValue(st.Def, out var rd)) StepRobot(st, rd);
                else if (Data.CatalogById[st.Def].Produces) StepMachine(st);
                else if (Data.CatalogById[st.Def].Machine == MachineKind.Fabricator) StepFabricator(st);
            }
            StepTubes();   // depois das máquinas: o que ficou pronto já pode sair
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
            var node = CollectTarget(p.CollectX, p.CollectY);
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
