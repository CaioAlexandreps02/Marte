using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Marte.Simulation
{
    public enum BuildingType { Miner, Conveyor, Smelter, Storage }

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

    /// <summary>Satélite de prospecção (D18): setores no sistema de referência do terreno.</summary>
    public sealed class SatelliteDef
    {
        public SatelliteDef(int sectorKm, int columns, int rows, int scanTicks, int[] baseSector, int initialRadius)
        {
            SectorKm = sectorKm; Columns = columns; Rows = rows; ScanTicks = scanTicks; BaseSector = baseSector; InitialRadius = initialRadius;
        }
        public int SectorKm { get; }
        public int Columns { get; }
        public int Rows { get; }
        public int ScanTicks { get; }
        public int[] BaseSector { get; }
        public int InitialRadius { get; }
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

    // Significado de Ticks/Capacity por tipo: ver comentário em Data/buildings.json.
    // Type == null: entrada só do catálogo do PAD (máquina que ainda não existe na simulação).
    public sealed class BuildingDef
    {
        public BuildingDef(BuildingType? type, int ticks, int capacity, string? recipe, string? id = null, string? name = null,
            string? category = null, string? icon = null, Dictionary<string, int>? cost = null, string? description = null, bool locked = false)
        {
            Type = type; Ticks = ticks; Capacity = capacity; Recipe = recipe;
            Id = id ?? type?.ToString() ?? ""; Name = name ?? Id; Category = category ?? ""; Icon = icon ?? "";
            Cost = cost ?? new Dictionary<string, int>(); Description = description ?? ""; Locked = locked;
        }
        public BuildingType? Type { get; }
        public string Id { get; }
        public string Name { get; }
        public string Category { get; }
        public string Icon { get; }
        public Dictionary<string, int> Cost { get; }   // id do item → quantidade
        public string Description { get; }
        public bool Locked { get; }                    // requer pesquisa
        public int Ticks { get; }
        public int Capacity { get; }
        public string? Recipe { get; }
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
            SatelliteDef satellite, SuitDef suit)
        {
            Items = items;
            Player = player;
            Satellite = satellite;
            Suit = suit;
            if (player.InventorySlots <= 0 || player.CargoModuleSlots < 0 || player.CargoModuleSockets < 0)
                throw new InvalidDataException("player: inventorySlots must be > 0, cargo module values >= 0");
            foreach (var it in items)
            {
                if (it.Stack <= 0) throw new InvalidDataException($"item '{it.Id}': stack must be > 0");
                if (it.CategoryOrder < 0) throw new InvalidDataException($"item '{it.Id}': unknown category '{it.Category}'");
            }
            itemIndex = items.Select((it, i) => (it.Id, i)).ToDictionary(p => p.Id, p => p.i);
            if (player.CargoModuleSockets > 0) CargoModuleItem = ItemIndex(player.CargoModuleItem ?? "");
            if (satellite.Columns <= 0 || satellite.Rows <= 0 || satellite.ScanTicks <= 0 || satellite.BaseSector.Length != 2)
                throw new InvalidDataException("satellite: columns/rows/scanTicks must be > 0 and baseSector = [x, z]");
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
                if ((t == BuildingType.Miner || t == BuildingType.Conveyor) && b.Ticks <= 0) throw new InvalidDataException($"building '{t}': ticks must be > 0");
                if (t == BuildingType.Smelter && (b.Recipe == null || !Recipes.ContainsKey(b.Recipe))) throw new InvalidDataException($"building '{t}': unknown recipe '{b.Recipe}'");
            }
        }

        public IReadOnlyList<ItemDef> Items { get; }
        public IReadOnlyDictionary<string, RecipeDef> Recipes { get; }
        public IReadOnlyDictionary<BuildingType, BuildingDef> Buildings { get; }
        public PlayerDef Player { get; }
        public SatelliteDef Satellite { get; }
        public SuitDef Suit { get; }
        /// <summary>Todas as entradas de buildings.json na ordem do arquivo (catálogo do PAD), inclusive as sem tipo.</summary>
        public IReadOnlyList<BuildingDef> Catalog { get; }
        /// <summary>Índice do item "módulo de carga" (-1 se o traje não tem encaixes).</summary>
        public int CargoModuleItem { get; } = -1;

        public int ItemIndex(string id) =>
            itemIndex.TryGetValue(id, out var i) ? i : throw new InvalidDataException($"unknown item '{id}'");

        public static GameData Load(string dataDir) => new GameData(
            Read<List<ItemDef>>(dataDir, "items.json"),
            Read<List<RecipeDef>>(dataDir, "recipes.json"),
            Read<List<BuildingDef>>(dataDir, "buildings.json"),
            Read<PlayerDef>(dataDir, "player.json"),
            Read<SatelliteDef>(dataDir, "satellite.json"),
            Read<SuitDef>(dataDir, "suit.json"));

        static T Read<T>(string dir, string file) =>
            JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(dir, file)), JsonOptions)
            ?? throw new InvalidDataException($"{file} is empty");
    }
}
