// Mars terrain without splat maps (free alternative to MicroSplat): the material decides per pixel from the slope and
// the height, so no per-tile painting, no reimport and no extra memory for the ~700 streamed tiles.
//   flats  = fine regolith (sand) with gravel patches (large world-space blotches, height-blended)
//   slopes = layered rock, TRIPLANAR (no stretching on the canyon walls and mesa cliffs) with horizontal strata
//            coloured by world height, like the layered mesas of the concepts
// Layer textures (Art/Shared/Terrain/terrain_*.png, ferramentas/texturas/montar_terreno.py) carry only the SHAPE:
// R tone (mean 0.5), GB normal XY, A height. Colours are the D12 Mars palette, set on the material.
// World-space mapping follows the floating origin through the global _MarteOrigin (FloatingOrigin).
// Works on streamed Terrains (instanced: heightmap + per-pixel normal from the terrain textures) and on the horizon /
// backdrop meshes (mesh normals) — use a material without GPU instancing for the meshes.
Shader "Marte/Terrain"
{
    Properties
    {
        [NoScaleOffset] _Sand ("Sand (R tone, GB normal, A height)", 2D) = "gray" {}
        [NoScaleOffset] _Gravel ("Gravel", 2D) = "gray" {}
        [NoScaleOffset] _Rock ("Rock", 2D) = "gray" {}
        [NoScaleOffset] _Macro ("Macro noise (R)", 2D) = "gray" {}
        _SandTiling ("Sand: metres per repeat", Float) = 4
        _GravelTiling ("Gravel: metres per repeat", Float) = 3
        _RockTiling ("Rock: metres per repeat", Float) = 10
        _MacroScale ("Macro blotches (m)", Float) = 300

        [Header(Colours D12)]
        _SandColor ("Sand", Color) = (0.725, 0.525, 0.341, 1)       // #B98657
        _SandLight ("Sand light", Color) = (0.788, 0.651, 0.49, 1)  // #C9A67D
        _GravelColor ("Gravel", Color) = (0.561, 0.357, 0.224, 1)   // #8F5B39
        _RockColorA ("Rock strata A", Color) = (0.478, 0.286, 0.176, 1) // #7A492D
        _RockColorB ("Rock strata B", Color) = (0.725, 0.525, 0.341, 1) // #B98657
        _RockDark ("Rock dark bands", Color) = (0.396, 0.227, 0.133, 1) // #653A22
        _Contrast ("Texture tone contrast", Range(0, 1.5)) = 0.9

        [Header(Blending)]
        _GravelAmount ("Gravel amount", Range(0, 1)) = 0.45
        _SlopeStart ("Rock from slope (1 - n.y)", Range(0, 1)) = 0.16
        _SlopeEnd ("Rock full at slope", Range(0, 1)) = 0.3
        _StrataHeight ("Strata band height (m)", Float) = 7
        _StrataContrast ("Strata contrast", Range(0, 1)) = 0.7
        _StrataWobble ("Strata wobble (bands)", Range(0, 1)) = 0.25
        [Header(Erosion on steep faces)]
        _ErosionStrength ("Gully strength", Range(0, 1)) = 0.8
        _ErosionWidth ("Gully spacing (m)", Float) = 9
        _ErosionLength ("Gully length (m)", Float) = 70
        _ErosionNormal ("Gully relief (normal)", Range(0, 3)) = 1.4
        _NormalStrength ("Normal strength", Range(0, 2)) = 1
        _Smoothness ("Smoothness", Range(0, 1)) = 0.08
        _AOFromHeight ("Crevice darkening", Range(0, 1)) = 0.5
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry-100" "TerrainCompatible" = "True" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _SandColor, _SandLight, _GravelColor, _RockColorA, _RockColorB, _RockDark;
            float _SandTiling, _GravelTiling, _RockTiling, _MacroScale, _StrataHeight;
            half _Contrast, _GravelAmount, _SlopeStart, _SlopeEnd, _StrataContrast, _NormalStrength, _Smoothness, _AOFromHeight;
            half _StrataWobble, _ErosionStrength, _ErosionNormal;
            float _ErosionWidth, _ErosionLength;
        CBUFFER_END
        float4 _MarteOrigin;   // global: floating-origin offset (x, 0, z) → true map position = positionWS + offset

        // Terrain instancing (drawInstanced): vertices come from the terrain heightmap.
        float4 _TerrainHeightmapRecipSize, _TerrainHeightmapScale;
        #ifdef UNITY_INSTANCING_ENABLED
            TEXTURE2D(_TerrainHeightmapTexture);
            TEXTURE2D(_TerrainNormalmapTexture); SAMPLER(sampler_TerrainNormalmapTexture);
        #endif
        UNITY_INSTANCING_BUFFER_START(Terrain)
            UNITY_DEFINE_INSTANCED_PROP(float4, _TerrainPatchInstanceData)   // xBase, yBase, skipScale, ~
        UNITY_INSTANCING_BUFFER_END(Terrain)

        void TerrainInstancing(inout float4 positionOS, inout float3 normalOS, inout float2 uv)
        {
        #ifdef UNITY_INSTANCING_ENABLED
            float4 patch = UNITY_ACCESS_INSTANCED_PROP(Terrain, _TerrainPatchInstanceData);
            float2 coords = (positionOS.xy + patch.xy) * patch.z;
            float h = _TerrainHeightmapTexture.Load(int3(coords, 0)).r;   // R16 heightmap (UnpackHeightmap on PC)
            positionOS.xz = coords * _TerrainHeightmapScale.xz;
            positionOS.y = h * _TerrainHeightmapScale.y;
            normalOS = _TerrainNormalmapTexture.Load(int3(coords, 0)).rgb * 2 - 1;
            uv = coords * _TerrainHeightmapRecipSize.zw;
        #endif
        }

        struct Attributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            float2 uv : TEXCOORD0;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP _FORWARD_PLUS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma instancing_options assumeuniformscaling nomatrices nolightprobe nolightmap
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_Sand); SAMPLER(sampler_Sand);
            TEXTURE2D(_Gravel);
            TEXTURE2D(_Rock);
            TEXTURE2D(_Macro);

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;          // terrain 0..1 (per-pixel normal when instanced)
                half fogFactor : TEXCOORD3;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings vert (Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                TerrainInstancing(v.positionOS, v.normalOS, v.uv);
                VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = v.uv;
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            // Packed layer: GB = normal XY → tangent-space normal.
            half3 LayerNormal(half4 t)
            {
                half2 xy = (t.gb * 2.0h - 1.0h) * _NormalStrength;
                return half3(xy, sqrt(saturate(1.0h - dot(xy, xy))));
            }
            half3 Tone(half3 colour, half r) { return colour * lerp(1.0h, 2.0h * r, _Contrast); }

            half4 frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float3 n = normalize(i.normalWS);
            #ifdef UNITY_INSTANCING_ENABLED
                n = normalize(TransformObjectToWorldNormal(SAMPLE_TEXTURE2D(_TerrainNormalmapTexture, sampler_TerrainNormalmapTexture, i.uv).rgb * 2 - 1));
            #endif
                float3 p = i.positionWS + float3(_MarteOrigin.x, 0, _MarteOrigin.z);

                half macro = SAMPLE_TEXTURE2D(_Macro, sampler_Sand, p.xz / _MacroScale).r;
                half macro2 = SAMPLE_TEXTURE2D(_Macro, sampler_Sand, p.xz / (_MacroScale * 0.23)).r;

                // Flats: sand at two scales (breaks the repetition), gravel in patches, height-blended.
                half4 s1 = SAMPLE_TEXTURE2D(_Sand, sampler_Sand, p.xz / _SandTiling);
                half4 s2 = SAMPLE_TEXTURE2D(_Sand, sampler_Sand, p.xz / (_SandTiling * 4.3));
                half4 sand = lerp(s1, s2, 0.35h + 0.3h * macro2);
                half4 gravel = SAMPLE_TEXTURE2D(_Gravel, sampler_Sand, p.xz / _GravelTiling);
                half gw = saturate(((macro * 0.6h + macro2 * 0.4h) - (1.0h - _GravelAmount)) * 5.0h);
                gw = saturate((gw - 0.5h) * 2.0h + 0.5h + (gravel.a - sand.a) * gw * (1.0h - gw) * 4.0h);
                half4 ground = lerp(sand, gravel, gw);
                half3 groundCol = lerp(Tone(lerp(_SandColor.rgb, _SandLight.rgb, macro2), sand.r), Tone(_GravelColor.rgb, gravel.r), gw);
                half3 gn = LayerNormal(ground);
                gn = half3(gn.xy + n.xz, abs(gn.z) * n.y);
                float3 groundN = normalize(gn.xzy);

                // Slopes: triplanar layered rock (whiteout-blended normals), strata by world height.
                float3 bw = pow(abs(n), 4.0);
                bw /= (bw.x + bw.y + bw.z);
                half4 rx = SAMPLE_TEXTURE2D(_Rock, sampler_Sand, p.zy / _RockTiling);
                half4 ry = SAMPLE_TEXTURE2D(_Rock, sampler_Sand, p.xz / _RockTiling);
                half4 rz = SAMPLE_TEXTURE2D(_Rock, sampler_Sand, p.xy / _RockTiling);
                half4 rock = rx * bw.x + ry * bw.y + rz * bw.z;
                half3 tx = LayerNormal(rx), ty = LayerNormal(ry), tz = LayerNormal(rz);
                tx = half3(tx.xy + n.zy, abs(tx.z) * n.x);
                ty = half3(ty.xy + n.xz, abs(ty.z) * n.y);
                tz = half3(tz.xy + n.xy, abs(tz.z) * n.z);
                float3 rockN = normalize(tx.zyx * bw.x + ty.xzy * bw.y + tz.xyz * bw.z);

                // Erosion (Caio 11/12, ref. hud_B.jpg): vertical gullies down the steep faces. Coordinate along the face =
                // horizontal tangent (continuous around a mesa, no triplanar seams); noise stretched vertically.
                float3 tH = normalize(float3(-n.z, 0, n.x) + float3(1e-4, 0, 0));
                float h = dot(p.xz, tH.xz);
                float2 gq = float2(h / _ErosionWidth, p.y / _ErosionLength);
                half g0 = SAMPLE_TEXTURE2D(_Macro, sampler_Sand, gq).r;
                half g1 = SAMPLE_TEXTURE2D(_Macro, sampler_Sand, gq + float2(0.04, 0)).r;
                half g2 = SAMPLE_TEXTURE2D(_Macro, sampler_Sand, gq * float2(2.7, 1.6) + 0.37).r;   // finer rills
                half gully = saturate((0.5h - (g0 * 0.7h + g2 * 0.3h)) * 3.0h);                    // 1 inside a gully
                half dgdh = ((g1 - g0) / 0.04h) * 0.7h;                                             // slope across the face

                // Strata: separate beds of varying thickness and colour (hash per bed), not a sine: light resistant
                // caprock beds, dark beds, the rest between A and B. Beds sag a little inside the gullies.
                float wob = ((macro - 0.5) * 2.0 + (rock.a - 0.5) * 0.3) * _StrataWobble - gully * 0.35;
                float yb = p.y / _StrataHeight + wob;
                yb += 0.45 * sin(yb * 0.83) + 0.25 * sin(yb * 2.17 + 1.3);           // uneven thickness
                float kb = floor(yb), fb = yb - kb;
                float hA = frac(sin(kb * 12.9898) * 43758.5453), hB = frac(sin((kb + 1) * 12.9898) * 43758.5453);
                float aa = min(fwidth(yb) * 1.5, 0.5);                                // soft edge, no shimmering far away
                float hb = lerp(hA, hB, smoothstep(1 - aa - 0.04, 1, fb));
                half3 bedCol = lerp(_RockColorA.rgb, _RockColorB.rgb, hb);
                bedCol = lerp(bedCol, _RockDark.rgb, step(hb, 0.22) * 0.85);
                bedCol = lerp(bedCol, _SandLight.rgb, step(0.86, hb) * 0.75);         // caprock / light beds
                half3 rockCol = lerp(lerp(_RockColorA.rgb, _RockColorB.rgb, 0.5h), bedCol, _StrataContrast);
                half ledge = smoothstep(0.0, 0.08, fb) * (1 - smoothstep(0.92, 1.0, fb)); // shadow line under each bed
                rockCol *= lerp(0.82h, 1.0h, ledge);
                rockCol = lerp(rockCol, rockCol * 0.62h, gully * _ErosionStrength);   // gullies darker
                rockCol = Tone(rockCol, rock.r);
                // Gully relief: tilt the rock normal across the face.
                rockN = normalize(rockN + tH * (dgdh * _ErosionNormal * _ErosionStrength * 0.35));

                // Rock where it is steep; sand fills the rock's crevices first (height blend).
                half slope = 1.0h - saturate(n.y);
                half rw = smoothstep(_SlopeStart, _SlopeEnd, slope + (macro2 - 0.5h) * 0.06h);
                rw = saturate((rw - 0.5h) * 2.0h + 0.5h + (rock.a - ground.a) * rw * (1.0h - rw) * 4.0h);

                half3 albedo = lerp(groundCol, rockCol, rw);
                float3 nWS = normalize(lerp(groundN, rockN, rw));
                half heightAO = lerp(ground.a, rock.a, rw);

                SurfaceData s = (SurfaceData)0;
                s.albedo = albedo;
                s.smoothness = _Smoothness;
                s.occlusion = lerp(1.0h, 0.55h + 0.45h * heightAO, _AOFromHeight);
                s.normalTS = half3(0, 0, 1);
                s.alpha = 1;

                InputData id = (InputData)0;
                id.positionWS = i.positionWS;
                id.positionCS = i.positionCS;
                id.normalWS = nWS;
                id.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.positionWS);
                id.shadowCoord = TransformWorldToShadowCoord(i.positionWS);
                id.fogCoord = i.fogFactor;
                id.bakedGI = SampleSH(nWS);
                id.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.positionCS);
                id.shadowMask = half4(1, 1, 1, 1);

                half4 c = UniversalFragmentPBR(id, s);
                c.rgb = MixFog(c.rgb, i.fogFactor);
                return half4(c.rgb, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma instancing_options assumeuniformscaling nomatrices nolightprobe nolightmap
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection, _LightPosition;

            float4 vert (Attributes v) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(v);
                TerrainInstancing(v.positionOS, v.normalOS, v.uv);
                float3 posWS = TransformObjectToWorld(v.positionOS.xyz);
                float3 nWS = TransformObjectToWorldNormal(v.normalOS);
            #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 lightDir = normalize(_LightPosition - posWS);
            #else
                float3 lightDir = _LightDirection;
            #endif
                float4 positionCS = TransformWorldToHClip(ApplyShadowBias(posWS, nWS, lightDir));
            #if UNITY_REVERSED_Z
                positionCS.z = min(positionCS.z, UNITY_NEAR_CLIP_VALUE);
            #else
                positionCS.z = max(positionCS.z, UNITY_NEAR_CLIP_VALUE);
            #endif
                return positionCS;
            }
            half4 frag () : SV_Target { return 0; }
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
            #pragma multi_compile_instancing
            #pragma instancing_options assumeuniformscaling nomatrices nolightprobe nolightmap
            float4 vert (Attributes v) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(v);
                TerrainInstancing(v.positionOS, v.normalOS, v.uv);
                return TransformObjectToHClip(v.positionOS.xyz);
            }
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
            #pragma multi_compile_instancing
            #pragma instancing_options assumeuniformscaling nomatrices nolightprobe nolightmap
            struct Varyings { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; };
            Varyings vert (Attributes v)
            {
                UNITY_SETUP_INSTANCE_ID(v);
                TerrainInstancing(v.positionOS, v.normalOS, v.uv);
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
