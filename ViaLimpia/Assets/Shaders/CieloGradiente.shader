// Cielo con degradado (cénit, horizonte, suelo) y sol/luna con halo. Controlado por ViaLimpia.Atmosphere.
Shader "ViaLimpia/CieloGradiente"
{
    Properties
    {
        _TopColor ("Cénit", Color) = (0.22, 0.48, 0.92, 1)
        _HorizonColor ("Horizonte", Color) = (0.72, 0.84, 0.97, 1)
        _BottomColor ("Suelo", Color) = (0.38, 0.36, 0.33, 1)
        _SunColor ("Sol", Color) = (1, 0.97, 0.85, 1)
        _SunDir ("Dirección del sol", Vector) = (0, 0.5, 1, 0)
        _SunSize ("Tamaño del sol", Range(0.005, 0.2)) = 0.04
        _SunGlow ("Halo", Range(0, 2)) = 0.4
        _Exponent ("Curva del degradado", Range(0.1, 3)) = 0.6
    }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            half4 _TopColor, _HorizonColor, _BottomColor, _SunColor;
            float4 _SunDir;
            float _SunSize, _SunGlow, _Exponent;

            struct appdata { float4 vertex : POSITION; };
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };

            v2f vert (appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }

            half4 frag (v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float h = d.y;
                half3 col;
                if (h >= 0)
                    col = lerp(_HorizonColor.rgb, _TopColor.rgb, pow(saturate(h), _Exponent));
                else
                    col = lerp(_HorizonColor.rgb, _BottomColor.rgb, pow(saturate(-h * 4.0), 0.6));

                float3 s = normalize(_SunDir.xyz);
                float c = dot(d, s);
                float disc = smoothstep(cos(_SunSize), cos(_SunSize * 0.75), c);
                float glow = pow(saturate(c), 24.0) * _SunGlow + pow(saturate(c), 4.0) * _SunGlow * 0.25;
                col += _SunColor.rgb * (disc * 2.5 + glow);
                return half4(col, 1);
            }
            ENDCG
        }
    }
}
