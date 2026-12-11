// The "skin" of every kit piece (D25, visual step 3): base, factory and vehicles share a few material templates
// (Art/Shared/Kit/*.mat) and each piece gets a Material Variant with its Blender colour and its mask (KitMaterialsSetup).
//   UV0 = box mapping, 1 UV = 1 m: tileable detail per template (kit_<template>_detail: R variation, G chip field,
//         B loose wear, A rust streaks; from CC0 photos, montar_texturas.py) + normal, and riveted plates (kit_plates_*).
//   UV1 = per-piece atlas: mask R = ambient occlusion, G = convex edges (paint wears), B = cavities (dust gathers).
// Paint wears off the edges and scratches into the material underneath; dust settles in cavities, on top faces and
// runs down the walls. _MarteDust (global, 0..1) adds dust over time / in storms (D21, set from code later).
Shader "Marte/Kit"
{
    Properties
    {
        _BaseColor ("Color (from the FBX)", Color) = (0.8, 0.8, 0.8, 1)
        _Metallic ("Metallic", Range(0, 1)) = 0
        _Smoothness ("Smoothness", Range(0, 1)) = 0.45
        [NoScaleOffset] _MaskMap ("Piece mask (UV1: R AO, G edges, B cavities)", 2D) = "white" {}
        [ToggleUI] _HasMask ("Has mask", Float) = 0
        _AOStrength ("Mask AO strength", Range(0, 1)) = 0.8

        [Header(Detail UV0)]
        [NoScaleOffset] _DetailMap ("Detail (R grime, G chips, B scratches, A streaks)", 2D) = "gray" {}
        [NoScaleOffset][Normal] _DetailNormal ("Detail normal", 2D) = "bump" {}
        _DetailTiling ("Detail repeats per metre", Float) = 1
        _NormalStrength ("Detail normal strength", Range(0, 2)) = 0.4
        _Variation ("Colour variation", Range(0, 1)) = 0.12
        [HideInInspector] _UVScroll ("UV0 scroll in m (robot tracks, set by script)", Vector) = (0, 0, 0, 0)

        [Header(Wear)]
        _WornColor ("Under the paint", Color) = (0.55, 0.56, 0.58, 1)
        [ToggleUI] _WornFromBase ("Under = colour x tint (metals)", Float) = 0
        _WornMetallic ("Under: metallic", Range(0, 1)) = 1
        _WornSmoothness ("Under: smoothness", Range(0, 1)) = 0.55
        _EdgeWear ("Edge wear", Range(0, 1)) = 0.5
        _Scratches ("Scratches", Range(0, 1)) = 0.25

        [Header(Plates and rivets UV0)]
        [NoScaleOffset] _PlateMask ("Plates (R AO, G rivet, B seam)", 2D) = "white" {}
        [NoScaleOffset][Normal] _PlateNormal ("Plates normal", 2D) = "bump" {}
        _Plates ("Plates and rivets", Range(0, 1)) = 0
        _PlateTiling ("Plate tiles per metre", Float) = 1

        [Header(Dust)]
        _DustColor ("Dust", Color) = (0.66, 0.47, 0.33, 1)
        _CavityDust ("In cavities", Range(0, 1)) = 0.6
        _TopDust ("On top faces", Range(0, 1)) = 0.25
        _StreakColor ("Rust streaks", Color) = (0.42, 0.25, 0.15, 1)
        _Streaks ("Streaks down walls", Range(0, 1)) = 0.2

        [HDR] _EmissionColor ("Emission", Color) = (0, 0, 0, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor, _WornColor, _DustColor, _StreakColor, _EmissionColor;
            half _Plates;
            float _PlateTiling;
            half _Metallic, _Smoothness, _HasMask, _AOStrength;
            float _DetailTiling;
            float4 _UVScroll;   // xy added to UV0 (RobotView rolls the tracks with a MaterialPropertyBlock)
            half _NormalStrength, _Variation;
            half _WornFromBase, _WornMetallic, _WornSmoothness, _EdgeWear, _Scratches;
            half _CavityDust, _TopDust, _Streaks;
        CBUFFER_END
        half _MarteDust;   // global, not per material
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
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_MaskMap); SAMPLER(sampler_MaskMap);
            TEXTURE2D(_DetailMap); SAMPLER(sampler_DetailMap);
            TEXTURE2D(_DetailNormal); SAMPLER(sampler_DetailNormal);
            TEXTURE2D(_PlateMask); SAMPLER(sampler_PlateMask);
            TEXTURE2D(_PlateNormal); SAMPLER(sampler_PlateNormal);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 tangentOS : TANGENT;
                float2 uv0 : TEXCOORD0;
                float2 uv1 : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float4 tangentWS : TEXCOORD2;
                float4 uv : TEXCOORD3;          // xy = UV0 (metres), zw = UV1 (mask atlas)
                half fogFactor : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings vert (Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                VertexNormalInputs n = GetVertexNormalInputs(v.normalOS, v.tangentOS);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = n.normalWS;
                o.tangentWS = float4(n.tangentWS, v.tangentOS.w * GetOddNegativeScale());
                o.uv = float4(v.uv0, v.uv1);
                o.fogFactor = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            half4 frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float2 uv0 = i.uv.xy + _UVScroll.xy;
                float2 uvD = uv0 * _DetailTiling;
                half4 d = SAMPLE_TEXTURE2D(_DetailMap, sampler_DetailMap, uvD);
                half big = SAMPLE_TEXTURE2D(_DetailMap, sampler_DetailMap, uv0 * 0.23).r;   // ~4 m blotches
                half4 m = _HasMask > 0.5 ? SAMPLE_TEXTURE2D(_MaskMap, sampler_MaskMap, i.uv.zw) : half4(1, 0, 0, 1);

                float3 geoN = normalize(i.normalWS);
                half3 nTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_DetailNormal, sampler_DetailNormal, uvD), _NormalStrength);

                // Riveted plates (concepts): seams and rivet heads in the normal, AO in the seams.
                float2 uvP = uv0 * _PlateTiling;
                half4 pm = SAMPLE_TEXTURE2D(_PlateMask, sampler_PlateMask, uvP);
                half3 pn = UnpackNormalScale(SAMPLE_TEXTURE2D(_PlateNormal, sampler_PlateNormal, uvP), _Plates);
                nTS = normalize(half3(nTS.xy + pn.xy, nTS.z * pn.z));   // whiteout blend

                // Paint: slight blotchy variation, then worn off the edges (chipped, not a clean line), scratched
                // and off the rivet heads. R also varies the gloss (from the photo's roughness).
                half3 albedo = _BaseColor.rgb * (1.0h + (big - 0.5h) * _Variation) * lerp(1.0h, 0.9h + 0.2h * d.r, _Variation);
                half wear = saturate((m.g * _EdgeWear * 1.8h - (1.0h - d.g)) * 5.0h);
                wear = max(wear, saturate((d.b - (1.0h - _Scratches)) * 4.0h));
                wear = max(wear, pm.g * _Plates * _EdgeWear);
                half3 under = _WornFromBase > 0.5 ? albedo * _WornColor.rgb : _WornColor.rgb;
                albedo = lerp(albedo, under, wear);
                half metallic = lerp(_Metallic, _WornMetallic, wear);
                half smoothness = lerp(_Smoothness, _WornSmoothness, wear) * lerp(1.0h, 0.7h + 0.6h * d.r, saturate(_Variation * 3.0h));

                // Rust streaks running down the walls (photo), patchy by the big blotches.
                half up = saturate(geoN.y);
                half streak = saturate(d.a * d.a * _Streaks * (1.0h - up) * lerp(0.55h, 1.45h, big) * 1.5h);
                albedo = lerp(albedo, _StreakColor.rgb, streak);
                smoothness *= 1.0h - streak * 0.6h;
                metallic *= 1.0h - streak * 0.5h;

                // Dust: cavities, shaded crevices and plate seams, top faces; patchy by the big blotches.
                half dust = (m.b + (1.0h - m.r) * 0.5h + pm.b * _Plates * 0.6h) * (_CavityDust + _MarteDust * 0.5h);
                dust += smoothstep(0.55h, 0.95h, up) * (_TopDust + _MarteDust);
                dust = saturate(dust * lerp(0.55h, 1.45h, big));
                albedo = lerp(albedo, _DustColor.rgb, dust);
                smoothness *= 1.0h - dust * 0.85h;
                metallic *= 1.0h - dust;
                nTS = lerp(nTS, half3(0, 0, 1), dust * 0.7h);   // dust fills the scratches

                float3 bitangent = i.tangentWS.w * cross(geoN, i.tangentWS.xyz);
                float3 nWS = NormalizeNormalPerPixel(TransformTangentToWorld(nTS, half3x3(i.tangentWS.xyz, bitangent, geoN)));

                SurfaceData s = (SurfaceData)0;
                s.albedo = albedo;
                s.metallic = metallic;
                s.smoothness = smoothness;
                s.normalTS = nTS;
                s.occlusion = lerp(1.0h, m.r, _AOStrength) * lerp(1.0h, pm.r, _Plates);
                s.emission = _EmissionColor.rgb;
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
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection, _LightPosition;

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; };

            Varyings vert (Attributes v)
            {
                UNITY_SETUP_INSTANCE_ID(v);
                Varyings o;
                float3 posWS = TransformObjectToWorld(v.positionOS.xyz);
                float3 nWS = TransformObjectToWorldNormal(v.normalOS);
            #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 lightDir = normalize(_LightPosition - posWS);
            #else
                float3 lightDir = _LightDirection;
            #endif
                o.positionCS = TransformWorldToHClip(ApplyShadowBias(posWS, nWS, lightDir));
            #if UNITY_REVERSED_Z
                o.positionCS.z = min(o.positionCS.z, UNITY_NEAR_CLIP_VALUE);
            #else
                o.positionCS.z = max(o.positionCS.z, UNITY_NEAR_CLIP_VALUE);
            #endif
                return o;
            }
            half4 frag (Varyings i) : SV_Target { return 0; }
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
            struct Attributes { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; };
            Varyings vert (Attributes v)
            {
                UNITY_SETUP_INSTANCE_ID(v);
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                return o;
            }
            half frag (Varyings i) : SV_Target { return 0; }
            ENDHLSL
        }

        // Normals for SSAO (the PC renderer's SSAO reads depth + normals).
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            ZWrite On

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; };
            Varyings vert (Attributes v)
            {
                UNITY_SETUP_INSTANCE_ID(v);
                Varyings o;
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                return o;
            }
            half4 frag (Varyings i) : SV_Target { return half4(NormalizeNormalPerPixel(i.normalWS), 0.0); }
            ENDHLSL
        }
    }
    Fallback "Universal Render Pipeline/Lit"
}
