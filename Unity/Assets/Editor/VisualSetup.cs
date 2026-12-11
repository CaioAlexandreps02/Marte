using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Marte.EditorTools
{
    // Lighting and post-processing (textures plan, step 1): the camera renders post, a Mars volume profile
    // (neutral tonemapping that keeps the D12 palette, light grading, soft bloom, vignette), long shadows so the canyon
    // and mesas read from the ground, and stronger SSAO. Also run at the end of Setup World, Water and Player.
    public static class VisualSetup
    {
        const string ProfilePath = "Assets/Settings/MarsVolumeProfile.asset";

        // Shadows: 4 cascades out to 300 m (≈ 9 / 36 / 105 / 300 m) on a 4096 map — sharp at the feet, long on the canyon.
        const float ShadowDistanceM = 300f;
        static readonly Vector3 CascadeSplits = new Vector3(0.03f, 0.12f, 0.35f);
        const int ShadowMapResolution = 4096;

        [MenuItem("Marte/Visual/Setup Lighting and Post-processing")]
        public static void Apply()
        {
            if (Camera.main != null) ConfigureCamera(Camera.main);
            else Debug.LogWarning("[Marte] No main camera: run Marte/Scene/Setup World, Water and Player first.");
            SetupVolume(EnsureProfile());
            SetupShadows();
            SetupSsao();
            SetupTerrainMaterial();
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(UnityEngine.SceneManagement.SceneManager.GetActiveScene());
            Debug.Log("[Marte] Lighting and post-processing set up.");
        }

        // Terrain without splat maps (Marte/Terrain: rock by slope, triplanar + strata; sand/gravel on the flats).
        // Two materials: the streamed Terrains (GPU instancing on, terrain heightmap path) and the horizon/backdrop
        // meshes (instancing off, mesh normals). Free alternative to MicroSplat (kept as the second option).
        const string TerrainDir = "Assets/Art/Shared/Terrain";

        [MenuItem("Marte/Visual/Setup Terrain Material")]
        public static void SetupTerrainMaterial()
        {
            var shader = Shader.Find("Marte/Terrain");
            if (shader == null) { Debug.LogError("[Marte] Shader Marte/Terrain not found (Assets/Shaders/Terrain.shader)."); return; }
            var info = AssetDatabase.LoadAssetAtPath<Marte.World.JezeroWorldInfo>(JezeroTerrainImporter.WorldInfoPath);
            if (info == null) { Debug.LogWarning("[Marte] JezeroWorldInfo not found: run Marte/Terrain/Import Jezero first."); return; }

            foreach (var layer in new[] { "sand", "gravel", "rock" })
            {
                if (!(AssetImporter.GetAtPath($"{TerrainDir}/terrain_{layer}.png") is TextureImporter ti))
                {
                    Debug.LogError($"[Marte] {TerrainDir}/terrain_{layer}.png missing (ferramentas/texturas/montar_terreno.py).");
                    return;
                }
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = false;                       // packed data: tone, normal XY, height
                ti.wrapMode = TextureWrapMode.Repeat;
                ti.mipmapEnabled = true;
                ti.anisoLevel = 8;                            // seen at grazing angles all the time
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.SaveAndReimport();
            }
            info.terrainMaterial = EnsureTerrainMaterial($"{TerrainDir}/MarsTerrain.mat", shader, true);
            info.horizonMaterial = EnsureTerrainMaterial($"{TerrainDir}/MarsTerrainFar.mat", shader, false);
            EditorUtility.SetDirty(info);
            AssetDatabase.SaveAssets();
        }

        static Material EnsureTerrainMaterial(string path, Shader shader, bool instanced)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.shader = shader;   // values tuned in the editor stay; textures follow the code
            mat.SetTexture("_Sand", AssetDatabase.LoadAssetAtPath<Texture2D>($"{TerrainDir}/terrain_sand.png"));
            mat.SetTexture("_Gravel", AssetDatabase.LoadAssetAtPath<Texture2D>($"{TerrainDir}/terrain_gravel.png"));
            mat.SetTexture("_Rock", AssetDatabase.LoadAssetAtPath<Texture2D>($"{TerrainDir}/terrain_rock.png"));
            mat.SetTexture("_Macro", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Shared/Kit/Textures/kit_detail.png"));
            mat.enableInstancing = instanced;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// <summary>A camera made from code has post-processing off; turn it on with SMAA.</summary>
        public static void ConfigureCamera(Camera cam)
        {
            var data = cam.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            data.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            data.antialiasingQuality = AntialiasingQuality.High;
            data.renderShadows = true;
            EditorUtility.SetDirty(data);
        }

        static VolumeProfile EnsureProfile()
        {
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(ProfilePath);
            if (profile == null)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(Path.Combine(Application.dataPath, "..", ProfilePath)));
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, ProfilePath);
            }

            // Neutral, not ACES: ACES shifts the caramel sky and the rust towards orange-red and crushes the shadows.
            Get<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);

            var color = Get<ColorAdjustments>(profile);
            color.postExposure.Override(0.1f);
            color.contrast.Override(12f);
            color.saturation.Override(6f);

            Get<WhiteBalance>(profile).temperature.Override(6f);   // a touch warmer: dust light (D12)

            // Shadows a little cooler, highlights warm: the blue-ish Mars shade against the butterscotch light.
            var smh = Get<ShadowsMidtonesHighlights>(profile);
            smh.shadows.Override(new Vector4(0.96f, 0.98f, 1.04f, 0f));
            smh.highlights.Override(new Vector4(1.03f, 1f, 0.96f, 0f));

            var bloom = Get<Bloom>(profile);
            bloom.threshold.Override(1.0f);   // only HDR: sun disc, lamps, emissive screens
            bloom.intensity.Override(0.3f);
            bloom.scatter.Override(0.6f);
            bloom.highQualityFiltering.Override(true);

            var vignette = Get<Vignette>(profile);
            vignette.intensity.Override(0.18f);
            vignette.smoothness.Override(0.4f);

            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        /// <summary>The component of the profile, added (and saved inside the profile asset) if missing.</summary>
        static T Get<T>(VolumeProfile profile) where T : VolumeComponent
        {
            if (profile.TryGet(out T c)) return c;
            c = profile.Add<T>();
            c.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
            AssetDatabase.AddObjectToAsset(c, profile);
            return c;
        }

        static void SetupVolume(VolumeProfile profile)
        {
            // No ?? here: Unity's fake-null objects slip past it.
            var go = GameObject.Find("Global Volume");
            if (go == null) go = new GameObject("Global Volume");
            var volume = go.GetComponent<Volume>();
            if (volume == null) volume = go.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 0f;
            volume.sharedProfile = profile;
            EditorUtility.SetDirty(volume);
        }

        // The active URP asset (Quality level, else Graphics settings).
        static UniversalRenderPipelineAsset ActiveAsset() =>
            (QualitySettings.renderPipeline ?? GraphicsSettings.defaultRenderPipeline) as UniversalRenderPipelineAsset;

        static void SetupShadows()
        {
            var asset = ActiveAsset();
            if (asset == null) { Debug.LogWarning("[Marte] No URP asset active."); return; }
            var so = new SerializedObject(asset);
            so.FindProperty("m_ShadowDistance").floatValue = ShadowDistanceM;
            so.FindProperty("m_ShadowCascadeCount").intValue = 4;
            so.FindProperty("m_Cascade4Split").vector3Value = CascadeSplits;
            so.FindProperty("m_MainLightShadowmapResolution").intValue = ShadowMapResolution;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(asset);
        }

        // SSAO is already a feature of the PC renderer (weak: 0.4 over 30 cm); make it read on rocks and base seams.
        static void SetupSsao()
        {
            var asset = ActiveAsset();
            if (asset == null) return;
            var list = new SerializedObject(asset).FindProperty("m_RendererDataList");
            if (list == null || list.arraySize == 0) return;
            var data = list.GetArrayElementAtIndex(0).objectReferenceValue as ScriptableRendererData;
            if (data == null) return;
            foreach (var feature in data.rendererFeatures)
            {
                if (feature == null || feature.GetType().Name != "ScreenSpaceAmbientOcclusion") continue;
                var so = new SerializedObject(feature);
                so.FindProperty("m_Settings.Intensity").floatValue = 0.9f;
                so.FindProperty("m_Settings.Radius").floatValue = 0.5f;
                so.FindProperty("m_Settings.DirectLightingStrength").floatValue = 0.2f;
                so.ApplyModifiedPropertiesWithoutUndo();
                feature.SetActive(true);
                EditorUtility.SetDirty(feature);
                EditorUtility.SetDirty(data);
                return;
            }
            Debug.LogWarning("[Marte] SSAO feature not found on the active renderer.");
        }
    }
}
