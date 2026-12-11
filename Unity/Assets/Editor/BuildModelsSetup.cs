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
            foreach (var model in data.Catalog.Select(b => b.Model).Where(m => m != "").Distinct())
            {
                string path = $"Assets/Art/{model}.fbx";
                var importer = AssetImporter.GetAtPath(path) as ModelImporter;
                if (importer == null) { Debug.LogWarning($"[Marte] Build model not found: {path}"); missing++; continue; }
                if (!importer.bakeAxisConversion || importer.importAnimation || importer.animationType != ModelImporterAnimationType.None)
                {
                    importer.bakeAxisConversion = true;
                    importer.importAnimation = false;
                    importer.animationType = ModelImporterAnimationType.None;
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
