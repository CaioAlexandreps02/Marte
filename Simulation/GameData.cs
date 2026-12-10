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
        public ItemDef(string id, string? name, int stack) { Id = id; Name = name ?? id; Stack = stack; }
        public string Id { get; }
        public string Name { get; }   // nome mostrado no jogo
        public int Stack { get; }     // tamanho da pilha num espaço do inventário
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

    /// <summary>Satélite de prospecção (D18): varre um setor por vez, com fila.</summary>
    public sealed class SatelliteDef
    {
        public SatelliteDef(int sectorCells, int scanTicks, int maxQueue)
        {
            SectorCells = sectorCells; ScanTicks = scanTicks; MaxQueue = maxQueue;
        }
        public int SectorCells { get; }   // lado do setor em células
        public int ScanTicks { get; }     // ticks para varrer um setor
        public int MaxQueue { get; }      // setores na fila, contando o que está sendo varrido
    }

    public sealed class PlayerDef
    {
        public PlayerDef(int inventorySlots) { InventorySlots = inventorySlots; }
        public int InventorySlots { get; }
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

    /// <summary>Item e quantidade (custos, estoque inicial).</summary>
    public sealed class ItemCount
    {
        public ItemCount(string item, int count) { Item = item; Count = count; }
        public string Item { get; }
        public int Count { get; }
    }

    // Significado de Ticks/Capacity por tipo: ver comentário em Data/buildings.json.
    public sealed class BuildingDef
    {
        public BuildingDef(BuildingType type, int ticks, int capacity, Dictionary<Grade, int>? ticksByGrade,
                           List<string>? recipes, List<ItemCount>? cost)
        {
            Type = type; Ticks = ticks; Capacity = capacity;
            TicksByGrade = ticksByGrade ?? new Dictionary<Grade, int>();
            Recipes = recipes ?? new List<string>();
            Cost = cost ?? new List<ItemCount>();
        }
        public BuildingType Type { get; }
        public int Ticks { get; }
        public int Capacity { get; }
        /// <summary>Extrator: ticks por item conforme o teor do depósito (D17).</summary>
        public Dictionary<Grade, int> TicksByGrade { get; }
        /// <summary>Forno: receitas que o jogador pode escolher; a primeira é a padrão.</summary>
        public List<string> Recipes { get; }
        /// <summary>O que custa construir (sai do inventário).</summary>
        public List<ItemCount> Cost { get; }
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

    /// <summary>Começo do jogo: o que a caixa da base inicial já tem (carga do pouso, D19).</summary>
    public sealed class StartDef
    {
        public StartDef(List<ItemCount>? baseBox) { BaseBox = baseBox ?? new List<ItemCount>(); }
        public List<ItemCount> BaseBox { get; }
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

        public GameData(IReadOnlyList<ItemDef> items, IEnumerable<RecipeDef> recipes, IEnumerable<BuildingDef> buildings, PlayerDef player,
                        CollectionDef collection, SatelliteDef satellite,
                        IEnumerable<FabricatorRecipeDef>? fabricator = null, StartDef? start = null)
        {
            Items = items;
            Player = player;
            Collection = collection;
            Satellite = satellite;
            if (satellite.SectorCells <= 0 || satellite.ScanTicks <= 0 || satellite.MaxQueue <= 0)
                throw new InvalidDataException("satellite: sectorCells, scanTicks and maxQueue must be > 0");
            foreach (Grade g in Enum.GetValues(typeof(Grade)))
                if (!collection.HandTicksPerItem.TryGetValue(g, out var t) || t <= 0)
                    throw new InvalidDataException($"collection: handTicksPerItem.{g} must be > 0");
            if (player.InventorySlots <= 0) throw new InvalidDataException("player: inventorySlots must be > 0");
            foreach (var it in items)
                if (it.Stack <= 0) throw new InvalidDataException($"item '{it.Id}': stack must be > 0");
            itemIndex = items.Select((it, i) => (it.Id, i)).ToDictionary(p => p.Id, p => p.i);
            Recipes = recipes.ToDictionary(r => r.Id);
            Buildings = buildings.ToDictionary(b => b.Type);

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
                CheckCounts(b.Cost, $"building '{t}' cost");
            }

            Fabricator = (fabricator ?? Enumerable.Empty<FabricatorRecipeDef>()).ToDictionary(f => f.Id);
            foreach (var f in Fabricator.Values)
            {
                ItemIndex(f.Input); ItemIndex(f.Output);
                if (f.InputCount <= 0 || f.MaxPerBatch <= 0 || f.BaseTicks <= 0 || f.TicksPerPiece < 0)
                    throw new InvalidDataException($"fabricator '{f.Id}': counts/ticks must be > 0");
            }
            Start = start ?? new StartDef(null);
            CheckCounts(Start.BaseBox, "start baseBox");
        }

        public IReadOnlyList<ItemDef> Items { get; }
        public IReadOnlyDictionary<string, RecipeDef> Recipes { get; }
        public IReadOnlyDictionary<BuildingType, BuildingDef> Buildings { get; }
        public IReadOnlyDictionary<string, FabricatorRecipeDef> Fabricator { get; private set; } = new Dictionary<string, FabricatorRecipeDef>();
        public StartDef Start { get; private set; } = new StartDef(null);
        public PlayerDef Player { get; }
        public CollectionDef Collection { get; }
        public SatelliteDef Satellite { get; }

        public int ItemIndex(string id) =>
            itemIndex.TryGetValue(id, out var i) ? i : throw new InvalidDataException($"unknown item '{id}'");

        public static GameData Load(string dataDir) => new GameData(
            Read<List<ItemDef>>(dataDir, "items.json"),
            Read<List<RecipeDef>>(dataDir, "recipes.json"),
            Read<List<BuildingDef>>(dataDir, "buildings.json"),
            Read<PlayerDef>(dataDir, "player.json"),
            Read<CollectionDef>(dataDir, "collection.json"),
            Read<SatelliteDef>(dataDir, "satellite.json"),
            Read<List<FabricatorRecipeDef>>(dataDir, "fabricator.json"),
            Read<StartDef>(dataDir, "start.json"));

        void CheckCounts(IEnumerable<ItemCount> counts, string where)
        {
            foreach (var c in counts)
            {
                ItemIndex(c.Item);
                if (c.Count <= 0) throw new InvalidDataException($"{where}: count of '{c.Item}' must be > 0");
            }
        }

        /// <summary>Nós de recurso do mapa (conteúdo, não balanceamento). Quem converte km em células é a apresentação.</summary>
        public static List<NodeDef> LoadNodes(string dataDir) => Read<List<NodeDef>>(dataDir, "nodes.json");

        static T Read<T>(string dir, string file) =>
            JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(dir, file)), JsonOptions)
            ?? throw new InvalidDataException($"{file} is empty");
    }
}
