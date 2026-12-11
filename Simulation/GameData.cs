using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Marte.Simulation
{
    public enum BuildingType { Miner, Conveyor, Smelter, Storage }

    /// <summary>Papel de uma peça colocada na fábrica (D36). None = só estrutura.</summary>
    public enum MachineKind { None, Extractor, Crafter, Storage, Tube, Connector, Fabricator }

    /// <summary>Porta para tubo (D35/D36): nome do empty no modelo e posição local em mm (como no Unity: y = altura).</summary>
    public sealed class PortDef
    {
        public PortDef(string name, int x, int y, int z) { Name = name; X = x; Y = y; Z = z; }
        public string Name { get; }
        public int X { get; }
        public int Y { get; }
        public int Z { get; }
        public bool IsIn => Name.StartsWith("In_");
        public bool IsOut => Name.StartsWith("Out_");
    }

    /// <summary>Teor do nó de recurso (D17): muda a velocidade da coleta à mão e das máquinas.</summary>
    public enum Grade { Low, Medium, High }

    public sealed class ItemDef
    {
        /// <summary>Categorias na ordem do "Ordenar" do inventário (D20).</summary>
        public static readonly string[] Categories = { "bruto", "refinado", "peca", "amostra", "equipamento" };

        public ItemDef(string id, string? name, int stack, string? category = null, string? description = null, string? usedIn = null)
        {
            Id = id; Name = name ?? id; Stack = stack; Category = category ?? ""; Description = description ?? ""; UsedIn = usedIn ?? "";
        }
        public string Id { get; }
        public string Name { get; }   // nome mostrado no jogo
        public int Stack { get; }     // tamanho da pilha num espaço do inventário
        public string Category { get; }
        public string Description { get; }
        public string UsedIn { get; }
        public int CategoryOrder => Array.IndexOf(Categories, Category);
    }

    /// <summary>Coleta à mão com o laser (D18).</summary>
    public sealed class CollectionDef
    {
        public CollectionDef(Dictionary<Grade, int> handTicksPerItem, float handRangeM, int ticksPerCostItem = 2,
            int minBuildTicks = 40, int maxBuildTicks = 2400, int analyzeTicks = 60, int sciencePerNewItem = 10,
            Dictionary<string, List<string>>? unlocks = null)
        {
            HandTicksPerItem = handTicksPerItem; HandRangeM = handRangeM;
            TicksPerCostItem = ticksPerCostItem; MinBuildTicks = minBuildTicks; MaxBuildTicks = maxBuildTicks;
            AnalyzeTicks = analyzeTicks; SciencePerNewItem = sciencePerNewItem;
            Unlocks = unlocks ?? new Dictionary<string, List<string>>();
            foreach (var u in Unlocks) foreach (var b in u.Value) UnlockedBy[b] = u.Key;
        }
        public Dictionary<Grade, int> HandTicksPerItem { get; }
        // Laser (D40): montagem aos poucos, análise de recursos e o que cada análise libera.
        public int TicksPerCostItem { get; }
        public int MinBuildTicks { get; }
        public int MaxBuildTicks { get; }
        public int AnalyzeTicks { get; }
        public int SciencePerNewItem { get; }
        public Dictionary<string, List<string>> Unlocks { get; }
        /// <summary>Construção → material que precisa ser analisado para liberá-la.</summary>
        public Dictionary<string, string> UnlockedBy { get; } = new Dictionary<string, string>();
        public float HandRangeM { get; }   // alcance: só a apresentação usa (a simulação ainda não sabe onde o jogador está)
    }

    /// <summary>Nó de recurso como está em Data/nodes.json (posição em km no sistema de referência do mapa).</summary>
    public sealed class NodeDef
    {
        public NodeDef(string item, Grade grade, double xKm, double zKm) { Item = item; Grade = grade; XKm = xKm; ZKm = zKm; }
        public string Item { get; }
        public Grade Grade { get; }
        public double XKm { get; }
        public double ZKm { get; }
    }

    public sealed class PlayerDef
    {
        public PlayerDef(int inventorySlots, int cargoModuleSlots, int cargoModuleSockets, string? cargoModuleItem)
        {
            InventorySlots = inventorySlots; CargoModuleSlots = cargoModuleSlots; CargoModuleSockets = cargoModuleSockets;
            CargoModuleItem = cargoModuleItem;
        }
        public int InventorySlots { get; }
        public int CargoModuleSlots { get; }     // espaços que cada módulo de carga soma
        public int CargoModuleSockets { get; }   // encaixes de carga no traje
        public string? CargoModuleItem { get; }  // id do item que é o módulo
    }

    /// <summary>Satélite de prospecção (D18): setores no sistema de referência do terreno, um por vez, com fila.</summary>
    public sealed class SatelliteDef
    {
        public SatelliteDef(int sectorKm, int columns, int rows, int scanTicks, int[] baseSector, int initialRadius, int maxQueue)
        {
            SectorKm = sectorKm; Columns = columns; Rows = rows; ScanTicks = scanTicks; BaseSector = baseSector; InitialRadius = initialRadius;
            MaxQueue = maxQueue;
        }
        public int SectorKm { get; }
        public int Columns { get; }
        public int Rows { get; }
        public int ScanTicks { get; }
        public int[] BaseSector { get; }
        public int InitialRadius { get; }
        /// <summary>Setores esperando na fila (sem contar o que está sendo varrido).</summary>
        public int MaxQueue { get; }

        /// <summary>Setor (índice z * columns + x) que contém o ponto em km de referência, ou -1 fora da grade.</summary>
        public int SectorAt(double xKm, double zKm)
        {
            int x = (int)Math.Floor(xKm / SectorKm), z = (int)Math.Floor(zKm / SectorKm);
            return x >= 0 && x < Columns && z >= 0 && z < Rows ? z * Columns + x : -1;
        }
    }

    /// <summary>Câmara de ar (D21): tempos do ciclo. Sair = despressurizar; entrar = limpar a poeira e pressurizar.</summary>
    public sealed class AirlockDef
    {
        public AirlockDef(int depressurizeTicks, int cleanTicks, int pressurizeTicks, int autoCloseTicks = 200)
        {
            DepressurizeTicks = depressurizeTicks; CleanTicks = cleanTicks; PressurizeTicks = pressurizeTicks;
            AutoCloseTicks = autoCloseTicks;
        }
        /// <summary>Câmara vazia com porta aberta por esse tempo → fecha as portas.</summary>
        public int AutoCloseTicks { get; }
        public int DepressurizeTicks { get; }
        public int CleanTicks { get; }
        public int PressurizeTicks { get; }
    }

    /// <summary>Veículo dirigível (D32): bateria e velocidade. Energia em Wh, potência em W (inteiros, D5).</summary>
    public sealed class VehicleDef
    {
        public VehicleDef(string id, int capacityWh, int drainW, int chargeW, int chargeRangeM, int maxSpeedKmh,
            int trunkSlots = 0, Dictionary<string, int>? repairPer10 = null, int crashMinKmh = 0, int crashDamagePerKmh = 0)
        {
            Id = id; CapacityWh = capacityWh; DrainW = drainW; ChargeW = chargeW; ChargeRangeM = chargeRangeM; MaxSpeedKmh = maxSpeedKmh;
            TrunkSlots = trunkSlots; RepairPer10 = repairPer10 ?? new Dictionary<string, int>();
            CrashMinKmh = crashMinKmh; CrashDamagePerKmh = crashDamagePerKmh;
        }
        /// <summary>Espaços do porta-malas (D39).</summary>
        public int TrunkSlots { get; }
        /// <summary>Conserto (D39): itens por cada 10% de dano (arredondado para cima).</summary>
        public Dictionary<string, int> RepairPer10 { get; }
        /// <summary>Batida (D39, só o Unity usa): dano = (km/h do impacto − CrashMinKmh) × CrashDamagePerKmh ‰.</summary>
        public int CrashMinKmh { get; }
        public int CrashDamagePerKmh { get; }
        public string Id { get; }            // id do catálogo (buildings.json)
        public int CapacityWh { get; }
        public int DrainW { get; }           // gasto com o motor ligado (acelerando)
        public int ChargeW { get; }          // recarga parado perto de um poste de recarga
        public int ChargeRangeM { get; }     // distância máxima até o poste (plano X/Z)
        public int MaxSpeedKmh { get; }      // só a apresentação usa (a física do veículo roda no Unity)
        /// <summary>Carga cheia em W·tick (1 Wh = 3600 s × 20 ticks).</summary>
        public long Capacity => (long)CapacityWh * 3600 * 20;
    }

    /// <summary>Prioridade na falta de energia (D34): Vida → Recarga → Produção.</summary>
    public enum PowerGroup { Life, Recharge, Production }

    /// <summary>Papel de uma peça do catálogo na rede elétrica (Data/power.json). Potência em W, energia em Wh.
    /// Peça com tomada (socket, padrão) aceita cabo (D40). Peça da base (baseM > 0) conduz para as peças da base
    /// encaixadas e para os móveis dentro dela (D42 "condução definitiva").</summary>
    public sealed class PowerEntryDef
    {
        public PowerEntryDef(string id, PowerGroup group = PowerGroup.Production, int loadW = 0, int peakW = 0,
            int storeWh = 0, int maxW = 0, int startRtgW = 0, double cableM = 0, int maxCables = 0, double baseM = 0, bool socket = true)
        {
            Id = id; Group = group; LoadW = loadW; PeakW = peakW; StoreWh = storeWh; MaxW = maxW; StartRtgW = startRtgW;
            CableM = cableM; MaxCables = maxCables; BaseM = baseM; Socket = socket;
        }
        public string Id { get; }
        public PowerGroup Group { get; }
        public int LoadW { get; }
        public int PeakW { get; }       // painel solar ao meio-dia
        public int StoreWh { get; }     // bateria
        public int MaxW { get; }        // bateria: carga/descarga máxima
        public int StartRtgW { get; }   // RTG embutido só na peça do início
        public double CableM { get; }   // alcance do cabo saindo desta tomada (0 = cable.maxM); poste: maior
        public int MaxCables { get; }   // cabos nesta tomada (0 = cable.maxPerSocket)
        public double BaseM { get; }    // peça da base: do centro até o encaixe mais longe (0 = não é peça da base)
        public bool Socket { get; }     // tem tomada (aceita cabo); corredores, hubs e anteparas não
        /// <summary>BaseM em mm (inteiro: a mesma conta em todas as máquinas, D5).</summary>
        public long BaseMm => (long)System.Math.Round(BaseM * 1000);
        /// <summary>Capacidade da bateria em W·tick.</summary>
        public long Capacity => (long)StoreWh * 3600 * 20;
    }

    /// <summary>Cabo de energia (D40): item gasto (1 a cada mmPerItem do comprimento), alcance e cabos por tomada.</summary>
    public sealed class CableDef
    {
        public CableDef(string item = "power_cable", double maxM = 25, int mmPerItem = 500, int maxPerSocket = 4)
        {
            Item = item; MaxM = maxM; MmPerItem = mmPerItem; MaxPerSocket = maxPerSocket;
        }
        public string Item { get; }
        public double MaxM { get; }
        public int MmPerItem { get; }
        public int MaxPerSocket { get; }
    }

    /// <summary>Robô com bateria (D34): trabalha no lugar onde foi posto e vai sozinho a um poste de recarga quando
    /// a carga cai a lowPercent. Energia em Wh, potência em W, velocidade em mm por tick.</summary>
    public sealed class RobotDef
    {
        public RobotDef(string id, int capacityWh, int workW, int chargeW, int lowPercent = 20, int speedMm = 30, double chargeRangeM = 3)
        {
            Id = id; CapacityWh = capacityWh; WorkW = workW; ChargeW = chargeW; LowPercent = lowPercent; SpeedMm = speedMm;
            ChargeRangeM = chargeRangeM;
        }
        public string Id { get; }
        public int CapacityWh { get; }
        public int WorkW { get; }
        public int ChargeW { get; }
        public int LowPercent { get; }
        public int SpeedMm { get; }
        public double ChargeRangeM { get; }
        public long Capacity => (long)CapacityWh * 3600 * 20;
        public long ChargeRangeMm => (long)System.Math.Round(ChargeRangeM * 1000);
    }

    /// <summary>Energia (D34): duração do sol e as peças que geram, guardam, gastam ou só conduzem energia.</summary>
    public sealed class PowerDef
    {
        public PowerDef(int dayTicks, int nightTicks, int startTick, List<PowerEntryDef>? entries = null, int idlePercent = 10,
            List<RobotDef>? robots = null, CableDef? cable = null)
        {
            Cable = cable ?? new CableDef();
            DayTicks = dayTicks; NightTicks = nightTicks; StartTick = startTick; IdlePercent = idlePercent;
            Entries = entries ?? new List<PowerEntryDef>();
            ById = Entries.ToDictionary(e => e.Id);
            Robots = robots ?? new List<RobotDef>();
            RobotById = Robots.ToDictionary(r => r.Id);
        }
        /// <summary>% do consumo que a máquina parada (sem entrada ou com a saída cheia) ainda gasta.</summary>
        public int IdlePercent { get; }
        public List<RobotDef> Robots { get; }
        public IReadOnlyDictionary<string, RobotDef> RobotById { get; }
        public int DayTicks { get; }
        public int NightTicks { get; }
        public int StartTick { get; }
        public List<PowerEntryDef> Entries { get; }
        public IReadOnlyDictionary<string, PowerEntryDef> ById { get; }
        public long SolTicks => (long)DayTicks + NightTicks;
        public CableDef Cable { get; }
        /// <summary>Alcance do cabo entre duas tomadas (mm): o maior das duas pontas (o poste estica).</summary>
        public long CableReachMm(string a, string b) =>
            (long)System.Math.Round(System.Math.Max(System.Math.Max(ById[a].CableM, ById[b].CableM), Cable.MaxM) * 1000);
        public int MaxCables(string id) => ById[id].MaxCables > 0 ? ById[id].MaxCables : Cable.MaxPerSocket;
    }

    /// <summary>Equipamento fixo e valores de exemplo do traje (só apresentação até a simulação do traje, Fatia 3).</summary>
    public sealed class SuitDef
    {
        public SuitDef(string helmet, string tank, string battery, string tool, int oxygenMinutes, int oxygenMaxMinutes,
            int batteryWh = 300, int outsideW = 500, int collectW = 1000, int chargeW = 1500)
        {
            Helmet = helmet; Tank = tank; Battery = battery; Tool = tool;
            OxygenMinutes = oxygenMinutes; OxygenMaxMinutes = oxygenMaxMinutes;
            BatteryWh = batteryWh; OutsideW = outsideW; CollectW = collectW; ChargeW = chargeW;
        }
        public string Helmet { get; }
        public string Tank { get; }
        public string Battery { get; }
        public string Tool { get; }
        public int OxygenMinutes { get; }
        public int OxygenMaxMinutes { get; }
        // Bateria do traje (Caio 11/12/2026): gasta fora da base (+ o laser coletando), recarrega pendurado na estação.
        public int BatteryWh { get; }
        public int OutsideW { get; }
        public int CollectW { get; }
        public int ChargeW { get; }
        /// <summary>Capacidade em W·tick.</summary>
        public long Capacity => (long)BatteryWh * 3600 * 20;
    }

    public sealed class RecipeDef
    {
        public RecipeDef(string id, string input, int inputCount, string output, int outputCount, int ticks)
        {
            Id = id; Input = input; InputCount = inputCount; Output = output; OutputCount = outputCount; Ticks = ticks;
        }
        public string Id { get; }
        public string Input { get; }
        public int InputCount { get; }
        public string Output { get; }
        public int OutputCount { get; }
        public int Ticks { get; }
    }

    /// <summary>Item e quantidade (estoque inicial).</summary>
    public sealed class ItemCount
    {
        public ItemCount(string item, int count) { Item = item; Count = count; }
        public string Item { get; }
        public int Count { get; }
    }

    // Significado de Ticks/Capacity por tipo: ver comentário em Data/buildings.json.
    // Type == null: entrada só do catálogo do PAD (máquina que ainda não existe na simulação).
    public sealed class BuildingDef
    {
        public BuildingDef(BuildingType? type, int ticks, int capacity, Dictionary<Grade, int>? ticksByGrade = null,
            List<string>? recipes = null, string? id = null, string? name = null, string? category = null, string? icon = null,
            Dictionary<string, int>? cost = null, string? description = null, bool locked = false, string? model = null, double scale = 1,
            MachineKind machine = MachineKind.None, int inputCap = 0, int outputCap = 0, List<int>? tiers = null, string? upgradeItem = null,
            List<PortDef>? ports = null, int lengthMm = 0, int tubeSpeed = 0, int tubeSpacing = 0)
        {
            Machine = machine; InputCap = inputCap; OutputCap = outputCap; Tiers = tiers ?? new List<int> { 100 };
            UpgradeItem = upgradeItem ?? ""; Ports = ports ?? new List<PortDef>();
            LengthMm = lengthMm; TubeSpeed = tubeSpeed; TubeSpacing = tubeSpacing;
            Model = model ?? "";
            Scale = scale > 0 ? scale : 1;
            Type = type; Ticks = ticks; Capacity = capacity;
            TicksByGrade = ticksByGrade ?? new Dictionary<Grade, int>();
            Recipes = recipes ?? new List<string>();
            Id = id ?? type?.ToString() ?? ""; Name = name ?? Id; Category = category ?? ""; Icon = icon ?? "";
            Cost = cost ?? new Dictionary<string, int>(); Description = description ?? ""; Locked = locked;
        }
        public BuildingType? Type { get; }
        public string Id { get; }
        public string Name { get; }
        public string Category { get; }
        public string Icon { get; }
        public Dictionary<string, int> Cost { get; }   // id do item → quantidade (sai do inventário ao construir)
        public string Description { get; }
        public bool Locked { get; }                    // requer pesquisa
        /// <summary>Modelo 3D (caminho em Unity/Assets/Art, ex. "Base/domo_pequeno"). Vazio = ainda sem modelo, não dá para colocar.</summary>
        public string Model { get; }
        /// <summary>Escala do modelo na apresentação (peças da base maiores que o modelo do Blender).</summary>
        public double Scale { get; }
        public int Ticks { get; }
        public int Capacity { get; }
        /// <summary>Extrator: ticks por item conforme o teor do depósito (D17).</summary>
        public Dictionary<Grade, int> TicksByGrade { get; }
        /// <summary>Forno: receitas que o jogador pode escolher; a primeira é a padrão.</summary>
        public List<string> Recipes { get; }
        // Máquinas (D36): ver o comentário de Data/buildings.json.
        public MachineKind Machine { get; }
        public int InputCap { get; }
        public int OutputCap { get; }
        /// <summary>Velocidade em % por nível (índice 0 = Mk1).</summary>
        public List<int> Tiers { get; }
        /// <summary>Item gasto para subir um nível no lugar (D37); vazio = não melhora.</summary>
        public string UpgradeItem { get; }
        public List<PortDef> Ports { get; }
        public int LengthMm { get; }
        public int TubeSpeed { get; }     // mm por tick
        public int TubeSpacing { get; }   // mm
        /// <summary>Extrator ou máquina com receita: tem progresso e estado.</summary>
        public bool Produces => Machine == MachineKind.Extractor || Machine == MachineKind.Crafter;
    }

    /// <summary>Receita do Fabricador (D19): impressão em lotes.</summary>
    public sealed class FabricatorRecipeDef
    {
        public FabricatorRecipeDef(string id, string input, int inputCount, string output, int maxPerBatch, int baseTicks, int ticksPerPiece,
            int outputCount = 1)
        {
            Id = id; Input = input; InputCount = inputCount; Output = output; OutputCount = outputCount;
            MaxPerBatch = maxPerBatch; BaseTicks = baseTicks; TicksPerPiece = ticksPerPiece;
        }
        public string Id { get; }
        public string Input { get; }
        public int InputCount { get; }       // por peça
        public string Output { get; }
        public int OutputCount { get; }      // itens que saem por peça (cabo: 1 lingote → vários)
        public int MaxPerBatch { get; }
        public int BaseTicks { get; }
        public int TicksPerPiece { get; }
    }

    /// <summary>Estrutura já montada pelos robôs no começo (D19): posição em metros a partir do início do jogador.</summary>
    public sealed class StartStructureDef
    {
        public StartStructureDef(string id, double eastM, double northM, double yawDeg)
        {
            Id = id; EastM = eastM; NorthM = northM; YawDeg = yawDeg;
        }
        public string Id { get; }       // id do catálogo (buildings.json)
        public double EastM { get; }
        public double NorthM { get; }
        public double YawDeg { get; }
    }

    /// <summary>Começo do jogo: o que a caixa da base inicial já tem (carga do pouso) e o que os robôs já montaram (D19).</summary>
    public sealed class StartDef
    {
        public StartDef(List<ItemCount>? baseBox, List<StartStructureDef>? structures = null)
        {
            BaseBox = baseBox ?? new List<ItemCount>();
            Structures = structures ?? new List<StartStructureDef>();
        }
        public List<ItemCount> BaseBox { get; }
        public List<StartStructureDef> Structures { get; }
    }

    /// <summary>Peça da vitrine de fábrica (TESTE): mm a partir do centro da célula do depósito da área.</summary>
    public sealed class DemoStructureDef
    {
        public DemoStructureDef(string id, int x, int y, int z, int yawDeg, string? recipe = null)
        {
            Id = id; X = x; Y = y; Z = z; YawDeg = yawDeg; Recipe = recipe;
        }
        public string Id { get; }
        public int X { get; }
        public int Y { get; }
        public int Z { get; }
        public int YawDeg { get; }
        public string? Recipe { get; }
    }

    /// <summary>Área da vitrine: depósito (km de referência, como nodes.json) + peças em volta.</summary>
    public sealed class DemoAreaDef
    {
        public DemoAreaDef(string name, double xKm, double zKm, List<DemoStructureDef>? structures, List<int[]>? cables = null)
        {
            Name = name; XKm = xKm; ZKm = zKm; Structures = structures ?? new List<DemoStructureDef>();
            Cables = cables ?? new List<int[]>();
        }
        /// <summary>Cabos de energia (D40): pares de índices em Structures.</summary>
        public List<int[]> Cables { get; }
        public string Name { get; }
        public double XKm { get; }
        public double ZKm { get; }
        public List<DemoStructureDef> Structures { get; }
    }

    /// <summary>Vitrine de fábrica (Data/demo.json, TESTE — contraria D29 de propósito; "enabled": false desliga).</summary>
    public sealed class DemoDef
    {
        public DemoDef(bool enabled, List<DemoAreaDef>? areas)
        {
            Enabled = enabled; Areas = areas ?? new List<DemoAreaDef>();
        }
        public bool Enabled { get; }
        public List<DemoAreaDef> Areas { get; }
    }

    /// <summary>Definições imutáveis carregadas de Data/*.json. Erro de dado = exceção (bug de conteúdo, não de gameplay).</summary>
    public sealed class GameData
    {
        // System.Text.Json (pacote NuGet, alvo netstandard2.0): suporta ctor imutável, campos públicos e
        // comentários em JSON sem escrever parser à mão. No Unity entra como DLL (+ dependências System.Memory etc.).
        // Alternativa se der atrito no Unity/IL2CPP: Newtonsoft (pacote oficial com.unity.nuget.newtonsoft-json).
        public static readonly JsonSerializerOptions JsonOptions = new JsonSerializerOptions
        {
            PropertyNameCaseInsensitive = true,
            IncludeFields = true,
            ReadCommentHandling = JsonCommentHandling.Skip,
            AllowTrailingCommas = true,
            Converters = { new JsonStringEnumConverter() },
        };

        readonly Dictionary<string, int> itemIndex;

        public GameData(IReadOnlyList<ItemDef> items, IEnumerable<RecipeDef> recipes, IReadOnlyList<BuildingDef> buildings, PlayerDef player,
            CollectionDef collection, SatelliteDef satellite, SuitDef suit,
            IEnumerable<FabricatorRecipeDef>? fabricator = null, StartDef? start = null, AirlockDef? airlock = null,
            IEnumerable<VehicleDef>? vehicles = null, PowerDef? power = null, DemoDef? demo = null)
        {
            Airlock = airlock ?? new AirlockDef(160, 50, 160);
            if (Airlock.DepressurizeTicks <= 0 || Airlock.CleanTicks < 0 || Airlock.PressurizeTicks <= 0)
                throw new InvalidDataException("airlock: ticks must be > 0 (clean >= 0)");
            Items = items;
            Player = player;
            Collection = collection;
            Satellite = satellite;
            Suit = suit;
            if (player.InventorySlots <= 0 || player.CargoModuleSlots < 0 || player.CargoModuleSockets < 0)
                throw new InvalidDataException("player: inventorySlots must be > 0, cargo module values >= 0");
            foreach (Grade g in Enum.GetValues(typeof(Grade)))
                if (!collection.HandTicksPerItem.TryGetValue(g, out var t) || t <= 0)
                    throw new InvalidDataException($"collection: handTicksPerItem.{g} must be > 0");
            foreach (var it in items)
            {
                if (it.Stack <= 0) throw new InvalidDataException($"item '{it.Id}': stack must be > 0");
                if (it.CategoryOrder < 0) throw new InvalidDataException($"item '{it.Id}': unknown category '{it.Category}'");
            }
            itemIndex = items.Select((it, i) => (it.Id, i)).ToDictionary(p => p.Id, p => p.i);
            if (player.CargoModuleSockets > 0) CargoModuleItem = ItemIndex(player.CargoModuleItem ?? "");
            if (satellite.Columns <= 0 || satellite.Rows <= 0 || satellite.ScanTicks <= 0 || satellite.BaseSector.Length != 2
                || satellite.MaxQueue < 0)
                throw new InvalidDataException("satellite: columns/rows/scanTicks must be > 0, maxQueue >= 0 and baseSector = [x, z]");
            Recipes = recipes.ToDictionary(r => r.Id);
            Catalog = buildings;
            Buildings = buildings.Where(b => b.Type != null).ToDictionary(b => b.Type!.Value);
            foreach (var b in buildings)
                foreach (var c in b.Cost)
                    if (ItemIndex(c.Key) < 0 || c.Value <= 0) throw new InvalidDataException($"building '{b.Id}': cost must be > 0");

            foreach (var r in Recipes.Values)
            {
                ItemIndex(r.Output);
                if (r.Input != "") ItemIndex(r.Input);
                if ((r.Input == "") != (r.InputCount == 0) || r.InputCount < 0 || r.OutputCount <= 0 || r.Ticks <= 0)
                    throw new InvalidDataException($"recipe '{r.Id}': counts/ticks must be > 0 (input \"\" = inputCount 0)");
            }
            foreach (var b in buildings) ValidateMachine(b);
            foreach (BuildingType t in Enum.GetValues(typeof(BuildingType)))
            {
                if (!Buildings.TryGetValue(t, out var b)) throw new InvalidDataException($"missing building '{t}'");
                if (b.Capacity <= 0) throw new InvalidDataException($"building '{t}': capacity must be > 0");
                if (t == BuildingType.Conveyor && b.Ticks <= 0) throw new InvalidDataException($"building '{t}': ticks must be > 0");
                if (t == BuildingType.Miner)
                    foreach (Grade g in Enum.GetValues(typeof(Grade)))
                        if (!b.TicksByGrade.TryGetValue(g, out var mt) || mt <= 0)
                            throw new InvalidDataException($"building '{t}': ticksByGrade.{g} must be > 0");
                if (t == BuildingType.Smelter && b.Recipes.Count == 0) throw new InvalidDataException($"building '{t}': needs at least one recipe");
                foreach (var r in b.Recipes)
                    if (!Recipes.ContainsKey(r)) throw new InvalidDataException($"building '{t}': unknown recipe '{r}'");
            }

            Fabricator = (fabricator ?? Enumerable.Empty<FabricatorRecipeDef>()).ToDictionary(f => f.Id);
            foreach (var f in Fabricator.Values)
            {
                ItemIndex(f.Input); ItemIndex(f.Output);
                if (f.InputCount <= 0 || f.OutputCount <= 0 || f.MaxPerBatch <= 0 || f.BaseTicks <= 0 || f.TicksPerPiece < 0)
                    throw new InvalidDataException($"fabricator '{f.Id}': counts/ticks must be > 0");
            }
            Start = start ?? new StartDef(null);
            CatalogById = buildings.Where(b => b.Id != "").ToDictionary(b => b.Id);
            foreach (var s in Start.Structures)
                if (!CatalogById.TryGetValue(s.Id, out var def) || def.Model == "")
                    throw new InvalidDataException($"start structures: '{s.Id}' is not a catalog entry with a model");
            foreach (var c in Start.BaseBox)
                if (ItemIndex(c.Item) < 0 || c.Count <= 0) throw new InvalidDataException($"start baseBox: count of '{c.Item}' must be > 0");
            Vehicles = (vehicles ?? Enumerable.Empty<VehicleDef>()).ToDictionary(v => v.Id);
            foreach (var v in Vehicles.Values)
            {
                if (!CatalogById.ContainsKey(v.Id)) throw new InvalidDataException($"vehicle '{v.Id}': not in buildings.json");
                if (v.CapacityWh <= 0 || v.DrainW <= 0 || v.ChargeW <= 0 || v.ChargeRangeM <= 0 || v.MaxSpeedKmh <= 0)
                    throw new InvalidDataException($"vehicle '{v.Id}': values must be > 0");
                if (v.TrunkSlots < 0 || v.CrashMinKmh < 0 || v.CrashDamagePerKmh < 0 || v.RepairPer10.Any(r => ItemIndex(r.Key) < 0 || r.Value <= 0))
                    throw new InvalidDataException($"vehicle '{v.Id}': trunk/crash must be >= 0 and repairPer10 known items > 0");
            }
            Demo = demo ?? new DemoDef(false, null);
            foreach (var a in Demo.Areas)
                foreach (var d in a.Structures)
                    if (!CatalogById.TryGetValue(d.Id, out var def) || (d.Recipe != null && !def.Recipes.Contains(d.Recipe)))
                        throw new InvalidDataException($"demo '{a.Name}': '{d.Id}' unknown or recipe '{d.Recipe}' not allowed");
            foreach (var a in Demo.Areas)
                foreach (var c in a.Cables)
                    if (c.Length != 2 || c.Any(i => i < 0 || i >= a.Structures.Count))
                        throw new InvalidDataException($"demo '{a.Name}': cable [{string.Join(",", c)}] needs 2 structure indices");
            Power = power ?? new PowerDef(24000, 12000, 0);
            if (Power.DayTicks <= 0 || Power.NightTicks < 0 || Power.StartTick < 0)
                throw new InvalidDataException("power: dayTicks must be > 0, nightTicks and startTick >= 0");
            foreach (var e in Power.Entries)
            {
                if (!CatalogById.ContainsKey(e.Id)) throw new InvalidDataException($"power '{e.Id}': not in buildings.json");
                if (e.LoadW < 0 || e.PeakW < 0 || e.StoreWh < 0 || e.MaxW < 0 || e.StartRtgW < 0 || e.CableM < 0 || e.MaxCables < 0 || e.BaseM < 0)
                    throw new InvalidDataException($"power '{e.Id}': values must be >= 0");
                if ((e.StoreWh > 0) != (e.MaxW > 0)) throw new InvalidDataException($"power '{e.Id}': battery needs storeWh and maxW");
            }
            ItemIndex(Power.Cable.Item);
            if (Power.Cable.MaxM <= 0 || Power.Cable.MmPerItem <= 0 || Power.Cable.MaxPerSocket <= 0)
                throw new InvalidDataException("power cable: maxM, mmPerItem and maxPerSocket must be > 0");
        }

        void ValidateMachine(BuildingDef b)
        {
            string Err(string what) => $"building '{b.Id}': {what}";
            foreach (var r in b.Recipes)
                if (!Recipes.ContainsKey(r)) throw new InvalidDataException(Err($"unknown recipe '{r}'"));
            if (b.Tiers.Count == 0 || b.Tiers.Any(t => t <= 0)) throw new InvalidDataException(Err("tiers must be > 0"));
            if (b.UpgradeItem != "") ItemIndex(b.UpgradeItem);
            if (b.Ports.Select(p => p.Name).Distinct().Count() != b.Ports.Count) throw new InvalidDataException(Err("duplicate port"));
            switch (b.Machine)
            {
                case MachineKind.Extractor:
                    foreach (Grade g in Enum.GetValues(typeof(Grade)))
                        if (!b.TicksByGrade.TryGetValue(g, out var t) || t <= 0) throw new InvalidDataException(Err($"ticksByGrade.{g} must be > 0"));
                    if (b.OutputCap <= 0) throw new InvalidDataException(Err("outputCap must be > 0"));
                    break;
                case MachineKind.Crafter:
                    if (b.Recipes.Count == 0 || b.OutputCap <= 0) throw new InvalidDataException(Err("crafter needs recipes and outputCap > 0"));
                    if (b.Recipes.Any(r => Recipes[r].InputCount > b.InputCap)) throw new InvalidDataException(Err("inputCap below a recipe input"));
                    break;
                case MachineKind.Fabricator:
                    if (b.OutputCap <= 0) throw new InvalidDataException(Err("outputCap must be > 0"));
                    break;
                case MachineKind.Storage:
                    if (b.InputCap <= 0) throw new InvalidDataException(Err("inputCap must be > 0"));
                    break;
                case MachineKind.Tube:
                    if (b.Ports.Count != 2 || b.LengthMm <= 0 || b.TubeSpeed <= 0 || b.TubeSpacing <= 0)
                        throw new InvalidDataException(Err("tube needs 2 ports, lengthMm, tubeSpeed and tubeSpacing > 0"));
                    break;
            }
        }

        public IReadOnlyList<ItemDef> Items { get; }
        public IReadOnlyDictionary<string, RecipeDef> Recipes { get; }
        public IReadOnlyDictionary<BuildingType, BuildingDef> Buildings { get; }
        public PlayerDef Player { get; }
        public CollectionDef Collection { get; }
        public SatelliteDef Satellite { get; }
        public SuitDef Suit { get; }
        public IReadOnlyDictionary<string, FabricatorRecipeDef> Fabricator { get; }
        public StartDef Start { get; }
        public AirlockDef Airlock { get; }
        /// <summary>Veículos dirigíveis por id do catálogo (Data/vehicles.json).</summary>
        public IReadOnlyDictionary<string, VehicleDef> Vehicles { get; }
        /// <summary>Energia: sol e papel de cada peça na rede (Data/power.json, D34).</summary>
        public PowerDef Power { get; }
        /// <summary>Vitrine de fábrica (TESTE, Data/demo.json; opcional).</summary>
        public DemoDef Demo { get; }
        /// <summary>Todas as entradas de buildings.json na ordem do arquivo (catálogo do PAD), inclusive as sem tipo.</summary>
        public IReadOnlyList<BuildingDef> Catalog { get; }
        public IReadOnlyDictionary<string, BuildingDef> CatalogById { get; }
        /// <summary>Índice do item "módulo de carga" (-1 se o traje não tem encaixes).</summary>
        public int CargoModuleItem { get; } = -1;

        public int ItemIndex(string id) =>
            itemIndex.TryGetValue(id, out var i) ? i : throw new InvalidDataException($"unknown item '{id}'");

        public static GameData Load(string dataDir) => new GameData(
            Read<List<ItemDef>>(dataDir, "items.json"),
            Read<List<RecipeDef>>(dataDir, "recipes.json"),
            Read<List<BuildingDef>>(dataDir, "buildings.json"),
            Read<PlayerDef>(dataDir, "player.json"),
            Read<CollectionDef>(dataDir, "collection.json"),
            Read<SatelliteDef>(dataDir, "satellite.json"),
            Read<SuitDef>(dataDir, "suit.json"),
            Read<List<FabricatorRecipeDef>>(dataDir, "fabricator.json"),
            Read<StartDef>(dataDir, "start.json"),
            Read<AirlockDef>(dataDir, "airlock.json"),
            Read<List<VehicleDef>>(dataDir, "vehicles.json"),
            Read<PowerDef>(dataDir, "power.json"),
            File.Exists(Path.Combine(dataDir, "demo.json")) ? Read<DemoDef>(dataDir, "demo.json") : null);

        /// <summary>Nós de recurso do mapa (conteúdo, não balanceamento). Quem converte km em células é a apresentação.</summary>
        public static List<NodeDef> LoadNodes(string dataDir) => Read<List<NodeDef>>(dataDir, "nodes.json");

        static T Read<T>(string dir, string file) =>
            JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(dir, file)), JsonOptions)
            ?? throw new InvalidDataException($"{file} is empty");
    }
}
