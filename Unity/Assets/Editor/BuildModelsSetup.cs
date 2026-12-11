using System.IO;
using System.Linq;
using Marte.Game;
using UnityEditor;
using UnityEngine;

namespace Marte.EditorTools
{
    // Imports the Blender kits used by the build catalog (Data/buildings.json → "model") and fills Assets/Art/BuildModels.asset.
    // The FBX come from ferramentas/blender (Z up, no bake_space_transform), so they need Bake Axis Conversion (CLAUDE.md).
    public static class BuildModelsSetup
    {
        public const string AssetPath = "Assets/Art/BuildModels.asset";

        [MenuItem("Marte/Build/Setup Build Models")]
        public static BuildModels Setup()
        {
            var data = Marte.Simulation.GameData.Load(Path.Combine(Application.streamingAssetsPath, "Data"));
            var asset = AssetDatabase.LoadAssetAtPath<BuildModels>(AssetPath);
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<BuildModels>();
                AssetDatabase.CreateAsset(asset, AssetPath);
            }
            asset.entries.Clear();
            int missing = 0;
            // Catalog models + the maglev tray, the supply capsule (D30), the cargo rocket (D30), the 3D items that ride
            // the transport tube (TubeFlowView) and the resource deposits (ResourceNodeViews, one per item that has a node).
            // The rocket is a game entity, not a player build (no buildings.json entry). D30 logic (TODO): land it on the
            // pad's Socket_Land (bay facing the pad's −Y), open Hatch_In/Out/Fuel (+180°), extend the pad's Umbilical_Arm
            // (0° = docked: its Dock_In/Out/Fuel sit on the rocket's In_1 / Out_1 / Fuel_In, 8.6 m up the lower hull;
            // +40° = retracted for launch) and drive Leg_1..4 + Engine_FX_1..3. The factory tubes plug into the pad's
            // service stand (In_1 / Out_1 / Fuel_In, 1.0 m above the pad top, ports in buildings.json landing_pad).
            var models = data.Catalog.Select(b => b.Model).Where(m => m != "")
                .Concat(new[] { "Fabrica/bandeja", "Pouso/capsula_suprimentos", "Pouso/foguete_carga" })
                .Concat(data.Items.Select(i => "Materiais/" + i.Id).Where(m => File.Exists($"Assets/Art/{m}.fbx")))
                .Concat(data.Items.Select(i => "Depositos/" + i.Id).Where(m => File.Exists($"Assets/Art/{m}.fbx")));
            foreach (var model in models.Distinct())
            {
                string path = $"Assets/Art/{model}.fbx";
                var importer = AssetImporter.GetAtPath(path) as ModelImporter;
                if (importer == null) { Debug.LogWarning($"[Marte] Build model not found: {path}"); missing++; continue; }
                // Self-levelling legs (StructureViews.LevelLegs) stretch the "Legs" mesh at runtime: needs Read/Write.
                var loaded = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                bool hasLegs = loaded != null && loaded.GetComponentsInChildren<Transform>(true).Any(t => t.name.StartsWith("Legs"));
                if (!importer.bakeAxisConversion || importer.importAnimation || importer.animationType != ModelImporterAnimationType.None
                    || (hasLegs && !importer.isReadable))
                {
                    importer.bakeAxisConversion = true;
                    importer.importAnimation = false;
                    importer.animationType = ModelImporterAnimationType.None;
                    if (hasLegs) importer.isReadable = true;
                    importer.SaveAndReimport();
                }
                asset.entries.Add(new BuildModels.Entry { model = model, prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path) });
            }
            EditorUtility.SetDirty(asset);
            AssetDatabase.SaveAssets();
            Debug.Log($"[Marte] Build models: {asset.entries.Count} ready, {missing} missing.");
            return asset;
        }
    }
}
