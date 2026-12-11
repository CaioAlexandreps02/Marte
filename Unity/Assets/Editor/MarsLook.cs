using System.IO;
using Marte.World;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Marte.EditorTools
{
    // The scenery look of design/prototipos/hud-barra/hud_B.jpg (DECISOES, "Cenário (Caio)"), in one idempotent menu:
    //   1. VisualSetup.Apply (camera post, shadows, SSAO, the near-terrain material of the textures plan);
    //   2. far terrain (horizon + backdrop meshes) → Marte/Mountains (Assets/Materials/MarsMountains.mat): layered mesas,
    //      steep faces darker with erosion streaks, dust on flat tops, haze by distance and height;
    //   3. sky Marte/Sky Gradient (Assets/Materials/MarsSky.mat): caramel three-stop gradient, hazy sun, cirrus;
    //   4. dust fog (RenderSettings: the far shader reads the same density/colour), warm sun light;
    //   5. warm grading on the Global Volume profile (Neutral tonemapping kept: ACES pushes the caramel to orange-red).
    // Tuning: the values below (sky, fog, light, post) are re-applied on every run; the MATERIAL properties of
    // MarsMountains.mat are only set when the material is created (shader defaults = the tuned preview values), so
    // tweaks made in the inspector survive — delete the material to go back to the defaults.
    // The terrain shapes (mesas in layers) come from the Python pipeline: ferramentas/terreno (mapa.json → "estratos").
    public static class MarsLook
    {
        const string MountainsPath = "Assets/Materials/MarsMountains.mat";
        const string SkyPath = "Assets/Materials/MarsSky.mat";
        const string ProfilePath = "Assets/Settings/MarsVolumeProfile.asset";

        // ---- sky (sRGB), from the reference: zenith #B3786B, mid #D38C70, horizon #F8B080 ----
        static readonly Color SkyTop = new Color(0.70f, 0.47f, 0.42f);
        static readonly Color SkyMid = new Color(0.83f, 0.55f, 0.44f);
        static readonly Color SkyHorizon = new Color(0.97f, 0.69f, 0.50f);
        const float SkyExponent = 1f, SkyMidHeight = 0.22f;

        // ---- dust fog: also the haze of Marte/Mountains (density in 1/m, URP exponential fog) ----
        static readonly Color Dust = new Color(0.86f, 0.53f, 0.40f);
        const float FogDensity = 0.00004f;   // ~33% haze at 10 km, ~70% at 30 km (on the ground)

        // ---- sun (SunCycle takes these as the daytime values and dims/blues them at dusk) ----
        static readonly Color SunColor = new Color(1f, 0.84f, 0.68f);
        const float SunIntensity = 2.4f;
        const float AmbientIntensity = 1f;

        // ---- post (Global Volume profile) ----
        const float PostExposure = 0.15f, Contrast = 18f, Saturation = 12f, Temperature = 12f, Tint = 3f;
        static readonly Color ColorFilter = new Color(1f, 0.96f, 0.91f);
        const float BloomIntensity = 0.45f, BloomThreshold = 0.95f, BloomScatter = 0.65f, VignetteIntensity = 0.22f;

        [MenuItem("Marte/Visual/Apply Mars Look")]
        public static void Apply()
        {
            VisualSetup.Apply();
            ApplyFarTerrain();
            ApplySkyAndFog();
            ApplySun();
            ApplyPost();
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(UnityEngine.SceneManagement.SceneManager.GetActiveScene());
            AssetDatabase.SaveAssets();
            Debug.Log("[Marte] Mars look applied (far terrain, sky, fog, sun, post).");
        }

        static void ApplyFarTerrain()
        {
            var shader = Shader.Find("Marte/Mountains");
            if (shader == null) { Debug.LogError("[Marte] Shader Marte/Mountains not found (Assets/Shaders/Mountains.shader)."); return; }
            var mat = AssetDatabase.LoadAssetAtPath<Material>(MountainsPath);
            if (mat == null)
            {
                Directory.CreateDirectory(Path.Combine(Application.dataPath, "Materials"));
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, MountainsPath);
            }
            mat.shader = shader;
            EditorUtility.SetDirty(mat);

            var info = AssetDatabase.LoadAssetAtPath<JezeroWorldInfo>(JezeroTerrainImporter.WorldInfoPath);
            if (info == null) { Debug.LogWarning("[Marte] JezeroWorldInfo not found: run Marte/Terrain/Import Jezero first."); return; }
            info.horizonMaterial = mat;   // overrides MarsTerrainFar.mat set by VisualSetup (near tiles keep Marte/Terrain)
            EditorUtility.SetDirty(info);

            // The streamer builds the horizon/backdrop meshes in OnEnable: rebuild them with the new material.
            var streamer = Object.FindFirstObjectByType<TerrainStreamer>();
            if (streamer != null && streamer.enabled) { streamer.enabled = false; streamer.enabled = true; }
        }

        static void ApplySkyAndFog()
        {
            var shader = Shader.Find("Marte/Sky Gradient");
            var sky = AssetDatabase.LoadAssetAtPath<Material>(SkyPath);
            if (sky == null)
            {
                Directory.CreateDirectory(Path.Combine(Application.dataPath, "Materials"));
                sky = new Material(shader);
                AssetDatabase.CreateAsset(sky, SkyPath);
            }
            sky.shader = shader;
            sky.SetColor("_TopColor", SkyTop);
            sky.SetColor("_MidColor", SkyMid);
            sky.SetColor("_HorizonColor", SkyHorizon);
            sky.SetColor("_GroundColor", Dust);   // below the horizon = the fog: the world edge never shows
            sky.SetFloat("_Exponent", SkyExponent);
            sky.SetFloat("_MidHeight", SkyMidHeight);
            EditorUtility.SetDirty(sky);

            RenderSettings.skybox = sky;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogDensity = FogDensity;
            RenderSettings.fogColor = Dust;
            RenderSettings.ambientMode = AmbientMode.Skybox;
            RenderSettings.ambientIntensity = AmbientIntensity;
            DynamicGI.UpdateEnvironment();
        }

        static void ApplySun()
        {
            Light sun = RenderSettings.sun;
            if (sun == null)
                foreach (var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.type == LightType.Directional) { sun = l; break; }
            if (sun == null) { Debug.LogWarning("[Marte] No directional light in the scene."); return; }
            sun.color = SunColor;
            sun.intensity = SunIntensity;
            RenderSettings.sun = sun;
            EditorUtility.SetDirty(sun);
        }

        static void ApplyPost()
        {
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(ProfilePath);
            if (profile == null) { Debug.LogWarning($"[Marte] {ProfilePath} not found (VisualSetup creates it)."); return; }
            Get<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var color = Get<ColorAdjustments>(profile);
            color.postExposure.Override(PostExposure);
            color.contrast.Override(Contrast);
            color.saturation.Override(Saturation);
            color.colorFilter.Override(ColorFilter);
            var wb = Get<WhiteBalance>(profile);
            wb.temperature.Override(Temperature);
            wb.tint.Override(Tint);
            var bloom = Get<Bloom>(profile);
            bloom.intensity.Override(BloomIntensity);
            bloom.threshold.Override(BloomThreshold);
            bloom.scatter.Override(BloomScatter);
            Get<Vignette>(profile).intensity.Override(VignetteIntensity);
            EditorUtility.SetDirty(profile);
        }

        static T Get<T>(VolumeProfile profile) where T : VolumeComponent
        {
            if (profile.TryGet(out T c)) return c;
            c = profile.Add<T>();
            c.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
            AssetDatabase.AddObjectToAsset(c, profile);
            return c;
        }
    }
}
