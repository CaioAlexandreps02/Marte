using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    using Marte.Simulation;

    // Sun from the simulation clock (D34, Data/power.json): the scene's directional light rises in the east, crosses the
    // southern sky (Jezero is ~18° N) and sets in the west over DayTicks; at night it is off, the ambient dims and the
    // sky and the dust fog go dark.
    // Night sky (Marte/Sky Gradient): stars, Phobos, Deimos and the Earth, all from the same clock (same for everyone
    // in co-op, presentation only). Base lights (warm point lights) come on at night if their piece has power.
    // Also writes the energy line of the HUD (hud-power): sol clock and the power network nearest the player.
    // Added by SimulationHost at runtime (no scene edit needed).
    public class SunCycle : MonoBehaviour
    {
        const float NightAmbient = 0.22f;
        const float HudRangeM = 30f;
        static readonly Color SunsetTint = new Color(0.66f, 0.78f, 0.9f);   // D12: Mars sunset is blue (#A9C6E6)
        // Night sky (Marte/Sky Gradient): almost black zenith, dark rust horizon; the fog follows the horizon.
        static readonly Color NightTop = new Color(0.015f, 0.016f, 0.03f), NightHorizon = new Color(0.07f, 0.045f, 0.035f);

        // Moons, from the real periods (Phobos 0.319 sol, Deimos 1.262 sol) seen from the ground, which turns once a sol:
        // Phobos goes round faster than Mars spins, so it moves west → east (~2.14 turns a sol); Deimos drifts
        // east → west (~0.21 turns a sol). Equatorial orbits, so from Jezero (18° N) they ride lower in the south.
        const float PhobosTurnsPerSol = -2.136f, DeimosTurnsPerSol = 0.208f;
        const float PhobosStart = 1.0f, DeimosStart = 2.4f;   // radians, any value
        const float EarthBehindSun = 0.55f;                   // radians after the Sun: an evening star
        // Night lights: piece → (height above its origin, range), in metres.
        static readonly System.Collections.Generic.Dictionary<string, (float y, float range)> Lamps =
            new System.Collections.Generic.Dictionary<string, (float, float)>
            {
                ["base_module"] = (3.5f, 16f), ["airlock"] = (3.5f, 9f), ["garage"] = (5f, 16f), ["power_pole"] = (6.6f, 12f),
                ["hub_l"] = (3f, 8f), ["hub_t"] = (3f, 8f), ["hub_x"] = (3f, 8f),
            };
        static readonly Color LampColor = new Color(1f, 0.85f, 0.63f);   // M_Light (#FFD9A0)

        SimulationHost host;
        readonly System.Collections.Generic.List<(Light light, int id)> lamps = new System.Collections.Generic.List<(Light, int)>();
        float nextLampScan;
        Light sun;
        float dayIntensity, dayAmbient;
        Color dayColor, dayFog, dayTop, dayHorizon, dayGround, daySun, dayHalo;
        Material sky;   // a copy: changing RenderSettings.skybox itself would edit the asset in the editor
        Label hud;
        StructureViews views;
        float nextHud;

        /// <summary>Direction towards the Sun (world space) for a tick inside the sol: east → south → west by day,
        /// below the horizon at night.</summary>
        public static Vector3 Direction(World w) => SkyDir(SunAngle(w), 0.34f);

        /// <summary>Sun angle along its arc: 0 = east horizon, π = west horizon (the day and the night are stretched).</summary>
        static float SunAngle(World w)
        {
            var p = w.Data.Power;
            long t = w.SolTick;
            return t < p.DayTicks ? Mathf.PI * t / p.DayTicks : Mathf.PI + Mathf.PI * (t - p.DayTicks) / Mathf.Max(1, p.NightTicks);
        }

        /// <summary>Point of an arc that rises in the east (a = 0), leans `south` towards −Z and sets in the west (a = π).</summary>
        static Vector3 SkyDir(float a, float south) =>
            new Vector3(Mathf.Cos(a), Mathf.Sin(a) * Mathf.Sqrt(1f - south * south), -Mathf.Sin(a) * south).normalized;

        /// <summary>Uniform sol count since the start (for the moons, which don't care about the stretched day).</summary>
        static float Sols(World w) => (float)((w.CurrentTick + w.Data.Power.StartTick) / (double)w.Data.Power.SolTicks % 1000.0);

        void Start()
        {
            host = GetComponent<SimulationHost>();
            sun = RenderSettings.sun;
            if (sun == null)
                foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.type == LightType.Directional) { sun = l; break; }
            if (sun != null) { dayIntensity = sun.intensity; dayColor = sun.color; }
            else Debug.LogWarning("[Marte] SunCycle: no directional light in the scene.");
            dayAmbient = RenderSettings.ambientIntensity;
            dayFog = RenderSettings.fogColor;
            if (RenderSettings.skybox != null && RenderSettings.skybox.HasProperty("_TopColor"))
            {
                sky = new Material(RenderSettings.skybox);
                RenderSettings.skybox = sky;
                dayTop = sky.GetColor("_TopColor"); dayHorizon = sky.GetColor("_HorizonColor"); dayGround = sky.GetColor("_GroundColor");
                daySun = sky.GetColor("_SunColor"); dayHalo = sky.GetColor("_SunHaloColor");
            }
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc != null) hud = doc.rootVisualElement.Q<Label>("hud-power");
            views = FindFirstObjectByType<StructureViews>();
        }

        void Update()
        {
            if (host == null || host.World == null) return;
            var w = host.World;
            float level = w.SunLevel / 1000f;
            if (sun != null)
            {
                sun.transform.rotation = Quaternion.LookRotation(-Direction(w));
                sun.intensity = dayIntensity * Mathf.Sqrt(level);   // sqrt: low sun still lights the ground
                sun.color = Color.Lerp(dayColor * SunsetTint, dayColor, Mathf.Sqrt(level));
                sun.enabled = level > 0f;
            }
            float k = Mathf.Sqrt(level);   // 0 at night, rises fast after sunrise
            RenderSettings.ambientIntensity = Mathf.Lerp(dayAmbient * NightAmbient, dayAmbient, k);
            RenderSettings.fogColor = Color.Lerp(NightHorizon, dayFog, k);
            if (sky != null)
            {
                sky.SetColor("_TopColor", Color.Lerp(NightTop, dayTop, k));
                sky.SetColor("_HorizonColor", Color.Lerp(NightHorizon, dayHorizon, k));
                sky.SetColor("_GroundColor", Color.Lerp(NightHorizon, dayGround, k));
                sky.SetColor("_SunColor", daySun * k);      // no sun disc or halo at night (the light is off)
                sky.SetColor("_SunHaloColor", dayHalo * k);
                float sols = Sols(w), tau = 2f * Mathf.PI;
                sky.SetVector("_SunDir", Direction(w));
                sky.SetFloat("_Night", 1f - k);
                sky.SetVector("_PhobosDir", SkyDir(PhobosStart + tau * PhobosTurnsPerSol * sols, 0.57f));
                sky.SetVector("_DeimosDir", SkyDir(DeimosStart + tau * DeimosTurnsPerSol * sols, 0.47f));
                sky.SetVector("_EarthDir", SkyDir(SunAngle(w) + EarthBehindSun, 0.3f));
            }
            UpdateLamps(w, k < 0.35f);
            if (hud != null && Time.time >= nextHud) { nextHud = Time.time + 0.25f; UpdateHud(w); }
        }

        void OnDestroy()
        {
            if (sky != null) Destroy(sky);
        }

        // New pieces get their lamp on the next scan (once a second).
        void UpdateLamps(World w, bool night)
        {
            if (views != null && Time.time >= nextLampScan)
            {
                nextLampScan = Time.time + 1f;
                lamps.RemoveAll(l => l.light == null);
                foreach (var go in views.Instances)
                {
                    if (go == null || !go.TryGetComponent<StructureView>(out var v) || !Lamps.TryGetValue(v.Def, out var spec)) continue;
                    if (go.transform.Find("NightLight") != null) continue;
                    var lampGo = new GameObject("NightLight");
                    lampGo.transform.SetParent(go.transform, false);
                    lampGo.transform.position = go.transform.position + Vector3.up * spec.y;
                    var light = lampGo.AddComponent<Light>();
                    light.type = LightType.Point;
                    light.range = spec.range;
                    light.intensity = 2.5f;
                    light.color = LampColor;
                    light.shadows = LightShadows.None;
                    lamps.Add((light, v.Id));
                }
            }
            foreach (var (light, id) in lamps)
            {
                if (light == null) continue;
                // On at night if the network has any energy (sun, RTG or battery) and, for consumers, they get some.
                var st = w.GetStructure(id);
                var net = st != null ? w.PowerNetworkOf(id) : null;
                light.enabled = night && net != null && (net.GenW > 0 || net.StoredWh > 0) && st.Power > 0;
            }
        }

        void UpdateHud(World w)
        {
            string clock = SolClock(w);
            var net = NearestNetwork(w);
            if (net == null) { hud.text = clock; return; }
            string battery = net.CapacityWh > 0 ? $"  ·  bateria {net.StoredWh * 100 / net.CapacityWh}%" : "";
            string warn = net.SuppliedW < net.DemandW ? $"  ·  ⚠ {net.SuppliedW * 100 / net.DemandW}% da energia" : "";
            hud.text = $"{clock}  ·  rede: gera {Kw(net.GenW)} · usa {Kw(net.DemandW)}{battery}{warn}";
        }

        /// <summary>Sol clock shown to the player: sunrise 06:00, sunset 18:00 (the day and the night are stretched).</summary>
        static string SolClock(World w)
        {
            var p = w.Data.Power;
            long t = w.SolTick;
            float h = t < p.DayTicks ? 6f + 12f * t / p.DayTicks : 18f + 12f * (t - p.DayTicks) / Mathf.Max(1, p.NightTicks);
            h %= 24f;
            return $"☀ {(int)h:00}:{(int)(h % 1f * 60f):00}" + (w.IsNight ? " (noite)" : "");
        }

        static string Kw(long w) => $"{w / 1000f:0.#} kW";

        // The network with a piece within HudRangeM of the camera (StructureViews local space = true map position).
        PowerNetwork NearestNetwork(World w)
        {
            var cam = Camera.main;
            if (cam == null || views == null) return null;
            Vector3 me = views.transform.InverseTransformPoint(cam.transform.position);
            PowerNetwork best = null;
            float bestD = HudRangeM * HudRangeM;
            foreach (var net in w.PowerNetworks)
                foreach (int id in net.Members)
                {
                    var st = w.GetStructure(id);
                    float dx = st.X / 1000f - me.x, dz = st.Z / 1000f - me.z, d = dx * dx + dz * dz;
                    if (d < bestD) { bestD = d; best = net; }
                }
            return best;
        }
    }
}
