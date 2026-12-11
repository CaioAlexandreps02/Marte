// Far terrain (horizon + backdrop meshes of TerrainStreamer): the layered mesas of the scenery reference
// (design/prototipos/hud-barra/hud_B.jpg). No textures — everything is procedural in world space, so it reads at 3–50 km:
//   - strata: two families of horizontal bands by true height (fine + coarse), wobbling with world-space noise and
//     faded to their mean where a band gets thinner than a pixel (no shimmering far away);
//   - steep faces: strata rock, darker, with vertical erosion streaks; flats: regolith in large patches;
//     flat HIGH tops: light dust;
//   - aerial perspective: dust haze by distance AND height (thins out above the camera), tinted towards the sun.
//     Density and colour come from the scene fog (RenderSettings, Lighting window), so the streamed tiles (URP fog)
//     and these meshes fade the same way; past _HazeFullStart it goes to 100 % so the backdrop edge never shows.
// Applied by Marte → Visual → Apply Mars Look (Assets/Materials/MarsMountains.mat → JezeroWorldInfo.horizonMaterial).
// Same look as the Blender preview (ferramentas/blender/preview_cenario.py). World-space x/z follow the floating origin
// through the global _MarteOrigin (FloatingOrigin); height (y) is never shifted.
Shader "Marte/Mountains"
{
    Properties
    {
        [Header(Strata rock D12)]
        _RockA ("Rock: rust", Color) = (0.46, 0.21, 0.13, 1)
        _RockB ("Rock: ochre", Color) = (0.64, 0.33, 0.21, 1)
        _RockC ("Rock: cream", Color) = (0.78, 0.50, 0.36, 1)
        _StrataFine ("Fine band height (m)", Float) = 16
        _StrataCoarse ("Coarse band height (m)", Float) = 62
        _FineWeight ("Fine bands weight", Range(0, 1)) = 0.4
        _StrataWobble ("Band wobble (m)", Float) = 6
        _WobbleScale ("Band wobble scale (m)", Float) = 900

        [Header(Slope)]
        _SlopeStart ("Rock from slope (1 - n.y)", Range(0, 1)) = 0.05
        _SlopeEnd ("Rock full at slope", Range(0, 1)) = 0.45
        _SteepDark ("Steep faces darkening", Range(0, 1)) = 0.35
        _GullyScale ("Erosion streaks: width, height (m)", Vector) = (25, 350, 0, 0)

        [Header(Ground and dust)]
        _GroundDark ("Ground dark (gravel)", Color) = (0.48, 0.25, 0.15, 1)
        _GroundLight ("Ground light (dust)", Color) = (0.70, 0.44, 0.29, 1)
        _GroundScale ("Ground patches (m)", Float) = 120
        _Dust ("Dust on high flat tops", Color) = (0.80, 0.55, 0.40, 1)
        _DustHeight ("Dust from / full at height y (m)", Vector) = (550, 950, 0, 0)

        [Header(Lighting and haze)]
        _Ambient ("Ambient strength", Range(0, 2)) = 0.8
        _HazeHeight ("Haze thinning height (m)", Float) = 900
        _HazeSunColor ("Haze glow towards the sun", Color) = (0.35, 0.28, 0.2, 1)
        _HazeSunPower ("Haze glow tightness", Range(1, 64)) = 8
        _HazeFullStart ("Haze 100% from (m)", Float) = 38000
        _HazeFullEnd ("Haze 100% at (m)", Float) = 48000
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry-50" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _RockA, _RockB, _RockC, _GroundDark, _GroundLight, _Dust, _HazeSunColor;
            float4 _GullyScale, _DustHeight;
            float _StrataFine, _StrataCoarse, _FineWeight, _StrataWobble, _WobbleScale, _SlopeStart, _SlopeEnd, _SteepDark;
            float _GroundScale, _Ambient, _HazeHeight, _HazeSunPower, _HazeFullStart, _HazeFullEnd;
        CBUFFER_END
        float4 _MarteOrigin;   // global (FloatingOrigin): true map position = positionWS + (x, 0, z)

        struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; };
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; };

            Varyings vert (Attributes v)
            {
                Varyings o;
                VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                return o;
            }

            float Hash2(float2 p) { float3 q = frac(p.xyx * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
            float Hash3(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
            float Noise2(float2 x)
            {
                float2 i = floor(x), f = frac(x), u = f * f * (3 - 2 * f);
                return lerp(lerp(Hash2(i), Hash2(i + float2(1, 0)), u.x), lerp(Hash2(i + float2(0, 1)), Hash2(i + 1), u.x), u.y);
            }
            float Noise3(float3 x)
            {
                float3 i = floor(x), f = frac(x), u = f * f * (3 - 2 * f);
                float a = lerp(lerp(Hash3(i), Hash3(i + float3(1, 0, 0)), u.x), lerp(Hash3(i + float3(0, 1, 0)), Hash3(i + float3(1, 1, 0)), u.x), u.y);
                float b = lerp(lerp(Hash3(i + float3(0, 0, 1)), Hash3(i + float3(1, 0, 1)), u.x), lerp(Hash3(i + float3(0, 1, 1)), Hash3(i + 1), u.x), u.y);
                return lerp(a, b, u.z);
            }

            // One band family, faded to its mean (0.5) where the band is thinner than ~a pixel.
            float Bands(float y, float h, float phase)
            {
                float b = 0.5 + 0.5 * sin(6.2832 * y / h + phase);
                return lerp(b, 0.5, saturate(fwidth(y) / h * 1.5));
            }

            half4 frag (Varyings i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                float3 p = i.positionWS + float3(_MarteOrigin.x, 0, _MarteOrigin.z);

                // Strata by height, wobbling a little in x/z (layers are never perfectly flat).
                float w1 = Noise2(p.xz / _WobbleScale), w2 = Noise2(p.xz / (_WobbleScale * 0.23));
                float y = p.y + (w1 - 0.5) * 2.0 * _StrataWobble + (w2 - 0.5) * _StrataWobble;
                float t = lerp(Bands(y, _StrataCoarse, 1.3), Bands(y, _StrataFine, 0.0), _FineWeight);
                half3 rock = lerp(lerp(_RockA.rgb, _RockB.rgb, smoothstep(0.15, 0.5, t)), _RockC.rgb, smoothstep(0.7, 0.9, t));

                // Steep faces: rock, darker, with vertical erosion streaks. Flats: regolith patches.
                float steep = smoothstep(_SlopeStart, _SlopeEnd, 1.0 - saturate(n.y));
                float gully = Noise3(float3(p.x / _GullyScale.x, p.y / _GullyScale.y, p.z / _GullyScale.x));
                rock *= lerp(1.0, lerp(0.62, 0.9, gully) * (1.0 - _SteepDark * 0.5), steep);
                float g = Noise2(p.xz / _GroundScale) * 0.65 + Noise2(p.xz / (_GroundScale * 0.21)) * 0.35;
                half3 ground = lerp(_GroundDark.rgb, _GroundLight.rgb, smoothstep(0.3, 0.7, g));
                half3 albedo = lerp(ground, rock, pow(steep, 0.7));
                float flatTop = smoothstep(0.93, 0.99, n.y) * smoothstep(_DustHeight.x, _DustHeight.y, p.y);
                albedo = lerp(albedo, _Dust.rgb, flatTop);

                // Light: sun (Lambert, no shadows on these meshes) + sky ambient.
                Light sun = GetMainLight();
                half3 lit = albedo * (sun.color * saturate(dot(n, sun.direction)) + SampleSH(n) * _Ambient);

                // Dust haze: exponential in distance, thinner above the camera (integral of exp(-h/H) along the ray).
                float3 v = i.positionWS - _WorldSpaceCameraPos;
                float dist = length(v);
                float density = unity_FogParams.y * 0.6931472;        // URP EXP fog: y = density / ln 2
                float kdh = (i.positionWS.y - _WorldSpaceCameraPos.y) / max(_HazeHeight, 1.0);
                float heightTerm = abs(kdh) > 1e-3 ? (1.0 - exp(-kdh)) / kdh : 1.0;
                float haze = 1.0 - exp(-density * dist * min(heightTerm, 3.0));
                haze = max(haze, smoothstep(_HazeFullStart, _HazeFullEnd, dist));
                half3 hazeColor = unity_FogColor.rgb
                                + _HazeSunColor.rgb * pow(saturate(dot(v / max(dist, 1e-3), sun.direction)), _HazeSunPower) * saturate(sun.direction.y * 4.0);
                return half4(lerp(lit, hazeColor, haze), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On ColorMask R

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert (Attributes v) : SV_POSITION { return TransformObjectToHClip(v.positionOS.xyz); }
            half frag () : SV_Target { return 0; }
            ENDHLSL
        }

        // Normals for SSAO.
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            ZWrite On

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct Varyings { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; };
            Varyings vert (Attributes v)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                return o;
            }
            half4 frag (Varyings i) : SV_Target { return half4(NormalizeNormalPerPixel(i.normalWS), 0.0); }
            ENDHLSL
        }
    }
    Fallback Off
}
