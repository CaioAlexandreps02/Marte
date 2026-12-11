// Gradient sky in the D12 palette: caramel zenith, dusty horizon (same colour as the fog), bluish sun halo.
// Night (SunCycle, D34): procedural stars, the two moons and the Earth. SunCycle sets every direction from the
// simulation clock: _SunDir, _PhobosDir (irregular dark disc with phases, crosses west → east in a few minutes),
// _DeimosDir (bright star-like point, slow east → west), _EarthDir (bluish "evening star" near the Sun), _Night (0..1).
Shader "Marte/Sky Gradient"
{
    Properties
    {
        _TopColor ("Zenith", Color) = (0.706, 0.533, 0.357, 1)
        _HorizonColor ("Horizon", Color) = (0.890, 0.769, 0.604, 1)
        _GroundColor ("Below horizon", Color) = (0.890, 0.769, 0.604, 1)
        _Exponent ("Horizon falloff", Range(0.2, 4)) = 0.8
        _SunColor ("Sun", Color) = (1, 0.97, 0.9, 1)
        _SunHaloColor ("Sun halo", Color) = (0.663, 0.776, 0.902, 1)
        _SunSize ("Sun size", Range(0.0005, 0.02)) = 0.0025
        _HaloSize ("Halo size", Range(1, 64)) = 10
        _SunDir ("Sun direction", Vector) = (0.5, 0.75, -0.3, 0)
        _Night ("Night (0 day, 1 night)", Range(0, 1)) = 0
        _StarDensity ("Star density", Range(0.9, 0.999)) = 0.982
        _PhobosDir ("Phobos direction", Vector) = (0, -1, 0, 0)
        _PhobosSize ("Phobos angular radius (rad)", Float) = 0.0035   // ~2x real, reads better on screen
        _PhobosColor ("Phobos", Color) = (0.42, 0.38, 0.35, 1)
        _DeimosDir ("Deimos direction", Vector) = (0, -1, 0, 0)
        _EarthDir ("Earth direction", Vector) = (0, -1, 0, 0)
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off ZWrite Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            fixed4 _TopColor, _HorizonColor, _GroundColor, _SunColor, _SunHaloColor, _PhobosColor;
            half _Exponent, _SunSize, _HaloSize, _Night, _StarDensity;
            float _PhobosSize;
            float4 _SunDir, _PhobosDir, _DeimosDir, _EarthDir;

            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };

            v2f vert (appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }

            float hash(float3 p)
            {
                p = frac(p * 0.3183099 + 0.1);
                p *= 17.0;
                return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
            }

            // Point light in the sky (Deimos, Earth): a soft dot of angular radius r.
            float point_body(float3 d, float3 b, float r)
            {
                return smoothstep(cos(r * 2.5), cos(r), dot(d, normalize(b)));
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float above = step(0, d.y);
                float3 col = d.y >= 0
                    ? lerp(_HorizonColor.rgb, _TopColor.rgb, pow(saturate(d.y), _Exponent))
                    : lerp(_HorizonColor.rgb, _GroundColor.rgb, saturate(-d.y * 8));

                // Stars: one per random cell of a 3D grid around the view direction; dust hides them near the horizon.
                float3 p = d * 260.0;
                float3 c = floor(p);
                float h = hash(c);
                float3 f = frac(p) - 0.5 - (float3(hash(c + 11.0), hash(c + 23.0), hash(c + 37.0)) - 0.5) * 0.6;
                float star = step(_StarDensity, h) * smoothstep(0.24, 0.0, length(f)) * (0.35 + 0.65 * hash(c + 5.0));
                col += star * _Night * saturate(d.y * 4.0) * float3(0.95, 0.93, 0.88);

                // Earth (bluish) and Deimos (white): bright points, only against a dark sky.
                float pointsK = _Night * above;
                col += point_body(d, _EarthDir.xyz, 0.0016) * pointsK * float3(0.55, 0.75, 1.3);
                col += point_body(d, _DeimosDir.xyz, 0.0013) * pointsK * float3(1.1, 1.05, 1.0);

                // Sun disc and halo.
                float3 sunDir = normalize(_SunDir.xyz);
                float s = saturate(dot(d, sunDir));
                col = lerp(col, _SunHaloColor.rgb, pow(s, _HaloSize) * 0.6 * above);
                float disc = smoothstep(1 - _SunSize, 1 - _SunSize * 0.5, s);
                col += _SunColor.rgb * disc;

                // Phobos: small irregular ("potato") disc lit by the Sun — phases come out of the lighting. Drawn after
                // the Sun, so crossing it makes a dark partial eclipse. Faint by day except in front of the Sun.
                float3 b = normalize(_PhobosDir.xyz);
                if (dot(d, b) > cos(_PhobosSize * 1.6) && b.y > -0.05)
                {
                    float3 up = abs(b.y) < 0.99 ? float3(0, 1, 0) : float3(1, 0, 0);
                    float3 right = normalize(cross(up, b));
                    float3 upv = cross(b, right);
                    float2 q = float2(dot(d, right), dot(d, upv)) / _PhobosSize;
                    q.y *= 1.25;                                   // elongated
                    float a = atan2(q.y, q.x);
                    float rr = 1.0 + 0.09 * sin(3.0 * a + 1.3) + 0.05 * sin(5.0 * a + 0.4);
                    float lq = length(q);
                    float mask = smoothstep(rr, rr * 0.92, lq) * above;
                    float3 n = normalize(right * q.x + upv * q.y - b * sqrt(saturate(1.0 - lq * lq / (rr * rr))));
                    float lit = saturate(dot(n, sunDir));
                    float3 body = _PhobosColor.rgb * (0.04 + 1.2 * lit) * (0.85 + 0.15 * hash(floor(float3(q * 6.0, 1.0))));
                    float opacity = mask * max(max(_Night, disc), 0.3);
                    col = lerp(col, body, opacity);
                }
                return fixed4(col, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
