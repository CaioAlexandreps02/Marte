// In Resources/ so builds include it (FabricatorView uses Shader.Find).
// Piece being printed inside the Fabricator (FabricatorView): only what is below _CutY (world height) exists; the
// newest layers glow hot and cool down to the item's colour; the open top (back faces seen through the cut) is drawn
// as the hot infill, so the piece reads solid. Simple lighting (main light + ambient) — it is a small piece behind
// glass. No shadow caster on purpose (the half-printed shadow would be wrong without the clip).
Shader "Marte/Printing"
{
    Properties
    {
        _BaseMap ("Albedo", 2D) = "white" {}
        _BaseColor ("Color", Color) = (0.56, 0.57, 0.59, 1)
        _CutY ("Cut height (world)", Float) = 0
        _GlowHeight ("Hot band height (m)", Float) = 0.05
        [HDR] _HotColor ("Hot", Color) = (4, 1.3, 0.35, 1)
        [HDR] _InfillColor ("Infill (cut face)", Color) = (2.2, 0.7, 0.2, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _BaseColor, _HotColor, _InfillColor;
            float _CutY, _GlowHeight;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float3 normalWS : TEXCOORD1; float2 uv : TEXCOORD2; };

            Varyings vert (Attributes v)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap);
                return o;
            }

            half4 frag (Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                float below = _CutY - i.positionWS.y;
                clip(below);
                if (!front) return half4(_InfillColor.rgb, 1);   // looking into the open top: hot infill

                half3 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _BaseColor.rgb;
                float3 n = normalize(i.normalWS);
                Light l = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 lit = albedo * (SampleSH(n) + l.color * saturate(dot(n, l.direction)) * l.shadowAttenuation);
                float hot = saturate(1.0 - below / max(_GlowHeight, 1e-4));
                return half4(lit + _HotColor.rgb * hot * hot, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            Cull Off
            ColorMask R

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; };
            Varyings vert (Attributes v)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                return o;
            }
            half frag (Varyings i) : SV_Target { clip(_CutY - i.positionWS.y); return 0; }
            ENDHLSL
        }
    }
    Fallback Off
}
