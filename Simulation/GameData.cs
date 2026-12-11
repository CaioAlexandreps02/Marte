using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Marte.Simulation
{
    public enum BuildingType { Miner, Conveyor, Smelter, Storage }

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
        public CollectionDef(Dictionary<Grade, int> handTicksPerItem, float handRangeM)
        {
            HandTicksPerItem = handTicksPerItem; HandRangeM = handRangeM;
        }
        public Dictionary<Grade, int> HandTicksPerItem { get; }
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

    /// <summary>Equipamento fixo e valores de exemplo do traje (só apresentação até a simulação do traje, Fatia 3).</summary>
    public sealed class SuitDef
    {
        public SuitDef(string helmet, string tank, string battery, string tool, int oxygenMinutes, int oxygenMaxMinutes, int energyPercent)
        {
            Helmet = helmet; Tank = tank; Battery = battery; Tool = tool;
            OxygenMinutes = oxygenMinutes; OxygenMaxMinutes = oxygenMaxMinutes; EnergyPercent = energyPercent;
        }
        public string Helmet { get; }
        public string Tank { get; }
        public string Battery { get; }
        public string Tool { get; }
        public int OxygenMinutes { get; }
        public int OxygenMaxMinutes { get; }
        public int EnergyPercent { get; }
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
            Dictionary<string, int>? cost = null, string? description = null, bool locked = false, string? model = null, double scale = 1)
        {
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
    }

    /// <summary>Receita do Fabricador (D19): impressão em lotes.</summary>
    public sealed class FabricatorRecipeDef
    {
        public FabricatorRecipeDef(string id, string input, int inputCount, string output, int maxPerBatch, int baseTicks, int ticksPerPiece)
        {
            Id = id; Input = input; InputCount = inputCount; Output = output;
            MaxPerBatch = maxPerBatch; BaseTicks = baseTicks; TicksPerPiece = ticksPerPiece;
        }
        public string Id { get; }
        public string Input { get; }
        public int InputCount { get; }       // por peça
        public string Output { get; }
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
            IEnumerable<FabricatorRecipeDef>? fabricator = null, StartDef? start = null, AirlockDef? airlock = null)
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
                ItemIndex(r.Input); ItemIndex(r.Output);
                if (r.InputCount <= 0 || r.OutputCount <= 0 || r.Ticks <= 0) throw new InvalidDataException($"recipe '{r.Id}': counts/ticks must be > 0");
            }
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
                if (f.InputCount <= 0 || f.MaxPerBatch <= 0 || f.BaseTicks <= 0 || f.TicksPerPiece < 0)
                    throw new InvalidDataException($"fabricator '{f.Id}': counts/ticks must be > 0");
            }
            Start = start ?? new StartDef(null);
            CatalogById = buildings.Where(b => b.Id != "").ToDictionary(b => b.Id);
            foreach (var s in Start.Structures)
                if (!CatalogById.TryGetValue(s.Id, out var def) || def.Model == "")
                    throw new InvalidDataException($"start structures: '{s.Id}' is not a catalog entry with a model");
            foreach (var c in Start.BaseBox)
                if (ItemIndex(c.Item) < 0 || c.Count <= 0) throw new InvalidDataException($"start baseBox: count of '{c.Item}' must be > 0");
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
            Read<AirlockDef>(dataDir, "airlock.json"));

        /// <summary>Nós de recurso do mapa (conteúdo, não balanceamento). Quem converte km em células é a apresentação.</summary>
        public static List<NodeDef> LoadNodes(string dataDir) => Read<List<NodeDef>>(dataDir, "nodes.json");

        static T Read<T>(string dir, string file) =>
            JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(dir, file)), JsonOptions)
            ?? throw new InvalidDataException($"{file} is empty");
    }
}
