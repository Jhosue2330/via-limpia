using System.Collections.Generic;
using SubwaySurfers.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ViaLimpia
{
    /// <summary>
    /// Ambiente de cada nivel: cielo, sol, niebla, luz ambiental, montañas andinas con nevado,
    /// nubes, estrellas de noche y post-procesado (bloom, viñeta, color).
    /// Cambia según la hora del día del nivel (LevelThemes).
    /// </summary>
    public class Atmosphere : MonoBehaviour
    {
        /// <summary>Multiplica la distancia de la niebla (Mi Parque Wanka la aleja para que se vea la Catedral).</summary>
        public static float FogScale = 1f;

        public static Atmosphere Instance { get; private set; }

        private struct Preset
        {
            public float SunPitch, SunYaw, SunIntensity;
            public Color Sun, SkyTop, SkyHorizon, Ground, Fog, AmbSky, AmbEquator, AmbGround, SunDisc;
            public Color FarMountain, MidMountain, NearHill, Cloud;
            public float SunSize, SunGlow, FogStart, FogEnd, Bloom, Stars, Saturation;
        }

        private Light _sun;
        private Camera _cam;
        private Material _sky;
        private Material _mountainMat, _cloudMat, _starMat;
        private readonly List<Renderer> _mountainLayers = new List<Renderer>();
        private readonly List<Transform> _clouds = new List<Transform>();
        private Renderer _stars;
        private Volume _volume;
        private Bloom _bloom;
        private Vignette _vignette;
        private ColorAdjustments _color;
        private Preset _from, _to, _now;
        private float _blend = 1f;
        private bool _subscribed;

        public TimeOfDay Current { get; private set; } = TimeOfDay.Dia;
        public bool IsNight => Current == TimeOfDay.Noche;

        private void Awake()
        {
            Instance = this;
            _cam = Camera.main;
            foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.type == LightType.Directional && (l.cullingMask & 1) != 0) { _sun = l; break; }

            _sky = LoadInstance("FX/Cielo");
            _mountainMat = Resources.Load<Material>("FX/Montana");
            _cloudMat = Resources.Load<Material>("FX/Nube");
            _starMat = Resources.Load<Material>("FX/Estrella");

            if (_sky != null)
            {
                RenderSettings.skybox = _sky;
                if (_cam != null) _cam.clearFlags = CameraClearFlags.Skybox;
            }
            if (_sun != null) RenderSettings.sun = _sun;
            if (_cam != null) _cam.farClipPlane = 1200f;

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.ambientMode = AmbientMode.Trilight;

            BuildMountains();
            BuildClouds();
            BuildStars();
            BuildVolume();

            _now = _to = _from = GetPreset(TimeOfDay.Dia);
            ApplyPreset(_now);
            ApplyQuality();
            GameSettings.OnChanged += ApplyQuality;
        }

        private void OnDestroy() => GameSettings.OnChanged -= ApplyQuality;

        private void Start()
        {
            var gm = GameManager.Instance;
            if (gm != null && !_subscribed)
            {
                gm.OnGameStateChanged += OnState;
                _subscribed = true;
            }
        }

        private void OnState(GameState state)
        {
            var gm = GameManager.Instance;
            if (state == GameState.Playing && gm != null && gm.StateChangedFrame == Time.frameCount)
                SetTime(LevelThemes.Get(gm.CurrentLevel).Time, true);
        }

        private static Material LoadInstance(string path)
        {
            var m = Resources.Load<Material>(path);
            return m != null ? new Material(m) : null;
        }

        // ------------------------------------------------------------------
        public void SetTime(TimeOfDay time, bool instant)
        {
            Current = time;
            TrackDecor.SetNight(time == TimeOfDay.Noche || time == TimeOfDay.Atardecer);
            _from = _now;
            _to = GetPreset(time);
            _blend = instant ? 1f : 0f;
            if (instant) { _now = _to; ApplyPreset(_now); }
        }

        private void Update()
        {
            if (_blend < 1f)
            {
                _blend = Mathf.MoveTowards(_blend, 1f, Time.unscaledDeltaTime * 0.6f);
                _now = Lerp(_from, _to, Mathf.SmoothStep(0f, 1f, _blend));
                ApplyPreset(_now);
            }

            // Nubes: se desplazan muy despacio.
            float t = Time.time;
            for (int i = 0; i < _clouds.Count; i++)
            {
                var c = _clouds[i];
                var p = c.localPosition;
                p.x += (1.5f + (i % 3)) * Time.deltaTime;
                if (p.x > 700f) p.x = -700f;
                c.localPosition = p;
            }

            if (_stars != null && _stars.enabled)
            {
                float tw = 0.85f + Mathf.Sin(t * 1.7f) * 0.15f;
                _stars.sharedMaterial.SetColor("_Color", new Color(1f, 1f, 1f, _now.Stars * tw));
            }
        }

        public void ApplyQuality()
        {
            bool high = GameSettings.HighQuality;
            if (_cam != null)
            {
                var data = _cam.GetComponent<UniversalAdditionalCameraData>();
                if (data == null) data = _cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
                data.renderPostProcessing = high;
                data.antialiasing = high ? AntialiasingMode.FastApproximateAntialiasing : AntialiasingMode.None;
            }
            if (_sun != null)
            {
                _sun.shadows = high ? LightShadows.Soft : LightShadows.Hard;
                _sun.shadowStrength = 0.75f;
            }
            foreach (var c in _clouds) c.gameObject.SetActive(high || _clouds.IndexOf(c) % 2 == 0);
        }

        // ------------------------------------------------------------------
        private static Preset GetPreset(TimeOfDay t)
        {
            var p = new Preset();
            switch (t)
            {
                case TimeOfDay.Amanecer:
                    p.SunPitch = 12f; p.SunYaw = -35f; p.SunIntensity = 1.05f;
                    p.Sun = new Color(1f, 0.74f, 0.52f);
                    p.SkyTop = new Color(0.32f, 0.42f, 0.75f); p.SkyHorizon = new Color(1f, 0.72f, 0.56f); p.SunDisc = new Color(1f, 0.82f, 0.55f); p.Ground = new Color(0.45f, 0.36f, 0.34f);
                    p.Fog = new Color(0.93f, 0.76f, 0.68f);
                    p.AmbSky = new Color(0.78f, 0.68f, 0.78f); p.AmbEquator = new Color(0.85f, 0.66f, 0.56f); p.AmbGround = new Color(0.32f, 0.26f, 0.26f);
                    p.FarMountain = new Color(0.62f, 0.52f, 0.68f); p.MidMountain = new Color(0.48f, 0.4f, 0.52f); p.NearHill = new Color(0.42f, 0.38f, 0.34f);
                    p.Cloud = new Color(1f, 0.8f, 0.72f, 0.85f);
                    p.SunSize = 0.05f; p.SunGlow = 0.7f; p.FogStart = 70f; p.FogEnd = 260f; p.Bloom = 0.7f; p.Stars = 0.1f; p.Saturation = 12f;
                    break;
                case TimeOfDay.Tarde:
                    p.SunPitch = 32f; p.SunYaw = 25f; p.SunIntensity = 1.2f;
                    p.Sun = new Color(1f, 0.9f, 0.74f);
                    p.SkyTop = new Color(0.26f, 0.48f, 0.86f); p.SkyHorizon = new Color(0.9f, 0.86f, 0.78f); p.SunDisc = new Color(1f, 0.92f, 0.75f); p.Ground = new Color(0.42f, 0.38f, 0.33f);
                    p.Fog = new Color(0.84f, 0.84f, 0.84f);
                    p.AmbSky = new Color(0.72f, 0.78f, 0.95f); p.AmbEquator = new Color(0.8f, 0.76f, 0.68f); p.AmbGround = new Color(0.34f, 0.3f, 0.27f);
                    p.FarMountain = new Color(0.56f, 0.62f, 0.78f); p.MidMountain = new Color(0.46f, 0.5f, 0.58f); p.NearHill = new Color(0.42f, 0.46f, 0.32f);
                    p.Cloud = new Color(1f, 0.96f, 0.9f, 0.9f);
                    p.SunSize = 0.04f; p.SunGlow = 0.45f; p.FogStart = 80f; p.FogEnd = 280f; p.Bloom = 0.6f; p.Stars = 0f; p.Saturation = 14f;
                    break;
                case TimeOfDay.Atardecer:
                    p.SunPitch = 7f; p.SunYaw = 18f; p.SunIntensity = 1.15f;
                    p.Sun = new Color(1f, 0.55f, 0.3f);
                    p.SkyTop = new Color(0.26f, 0.2f, 0.5f); p.SkyHorizon = new Color(1f, 0.55f, 0.36f); p.SunDisc = new Color(1f, 0.6f, 0.28f); p.Ground = new Color(0.4f, 0.26f, 0.24f);
                    p.Fog = new Color(0.95f, 0.6f, 0.45f);
                    p.AmbSky = new Color(0.7f, 0.5f, 0.62f); p.AmbEquator = new Color(0.9f, 0.56f, 0.4f); p.AmbGround = new Color(0.28f, 0.2f, 0.2f);
                    p.FarMountain = new Color(0.5f, 0.32f, 0.48f); p.MidMountain = new Color(0.38f, 0.24f, 0.36f); p.NearHill = new Color(0.32f, 0.22f, 0.24f);
                    p.Cloud = new Color(1f, 0.62f, 0.5f, 0.9f);
                    p.SunSize = 0.07f; p.SunGlow = 1.0f; p.FogStart = 70f; p.FogEnd = 250f; p.Bloom = 0.9f; p.Stars = 0.15f; p.Saturation = 18f;
                    break;
                case TimeOfDay.Noche:
                    p.SunPitch = 38f; p.SunYaw = -20f; p.SunIntensity = 0.42f;
                    p.Sun = new Color(0.6f, 0.7f, 1f);
                    p.SkyTop = new Color(0.015f, 0.025f, 0.09f); p.SkyHorizon = new Color(0.1f, 0.13f, 0.27f); p.SunDisc = new Color(0.85f, 0.9f, 1f); p.Ground = new Color(0.05f, 0.05f, 0.09f);
                    p.Fog = new Color(0.09f, 0.11f, 0.22f);
                    p.AmbSky = new Color(0.25f, 0.3f, 0.55f); p.AmbEquator = new Color(0.2f, 0.22f, 0.38f); p.AmbGround = new Color(0.08f, 0.08f, 0.12f);
                    p.FarMountain = new Color(0.16f, 0.18f, 0.34f); p.MidMountain = new Color(0.1f, 0.11f, 0.22f); p.NearHill = new Color(0.07f, 0.08f, 0.14f);
                    p.Cloud = new Color(0.35f, 0.4f, 0.6f, 0.55f);
                    p.SunSize = 0.03f; p.SunGlow = 0.25f; p.FogStart = 50f; p.FogEnd = 230f; p.Bloom = 1.6f; p.Stars = 1f; p.Saturation = 10f;
                    break;
                default: // Día
                    p.SunPitch = 50f; p.SunYaw = -25f; p.SunIntensity = 1.3f;
                    p.Sun = new Color(1f, 0.97f, 0.9f);
                    p.SkyTop = new Color(0.2f, 0.46f, 0.92f); p.SkyHorizon = new Color(0.72f, 0.84f, 0.97f); p.SunDisc = new Color(1f, 0.97f, 0.88f); p.Ground = new Color(0.38f, 0.36f, 0.33f);
                    p.Fog = new Color(0.72f, 0.83f, 0.95f);
                    p.AmbSky = new Color(0.68f, 0.8f, 1f); p.AmbEquator = new Color(0.76f, 0.8f, 0.84f); p.AmbGround = new Color(0.34f, 0.32f, 0.3f);
                    p.FarMountain = new Color(0.56f, 0.68f, 0.86f); p.MidMountain = new Color(0.42f, 0.54f, 0.62f); p.NearHill = new Color(0.36f, 0.5f, 0.3f);
                    p.Cloud = new Color(1f, 1f, 1f, 0.92f);
                    p.SunSize = 0.04f; p.SunGlow = 0.35f; p.FogStart = 90f; p.FogEnd = 300f; p.Bloom = 0.5f; p.Stars = 0f; p.Saturation = 14f;
                    break;
            }
            return p;
        }

        private static Preset Lerp(Preset a, Preset b, float k)
        {
            return new Preset
            {
                SunPitch = Mathf.Lerp(a.SunPitch, b.SunPitch, k), SunYaw = Mathf.Lerp(a.SunYaw, b.SunYaw, k),
                SunIntensity = Mathf.Lerp(a.SunIntensity, b.SunIntensity, k),
                Sun = Color.Lerp(a.Sun, b.Sun, k), SkyTop = Color.Lerp(a.SkyTop, b.SkyTop, k), SkyHorizon = Color.Lerp(a.SkyHorizon, b.SkyHorizon, k), SunDisc = Color.Lerp(a.SunDisc, b.SunDisc, k), Ground = Color.Lerp(a.Ground, b.Ground, k),
                Fog = Color.Lerp(a.Fog, b.Fog, k), AmbSky = Color.Lerp(a.AmbSky, b.AmbSky, k),
                AmbEquator = Color.Lerp(a.AmbEquator, b.AmbEquator, k), AmbGround = Color.Lerp(a.AmbGround, b.AmbGround, k),
                FarMountain = Color.Lerp(a.FarMountain, b.FarMountain, k), MidMountain = Color.Lerp(a.MidMountain, b.MidMountain, k),
                NearHill = Color.Lerp(a.NearHill, b.NearHill, k), Cloud = Color.Lerp(a.Cloud, b.Cloud, k),
                SunSize = Mathf.Lerp(a.SunSize, b.SunSize, k), SunGlow = Mathf.Lerp(a.SunGlow, b.SunGlow, k),
                FogStart = Mathf.Lerp(a.FogStart, b.FogStart, k), FogEnd = Mathf.Lerp(a.FogEnd, b.FogEnd, k),
                Bloom = Mathf.Lerp(a.Bloom, b.Bloom, k), Stars = Mathf.Lerp(a.Stars, b.Stars, k),
                Saturation = Mathf.Lerp(a.Saturation, b.Saturation, k)
            };
        }

        private void ApplyPreset(Preset p)
        {
            if (_sun != null)
            {
                _sun.transform.rotation = Quaternion.Euler(p.SunPitch, p.SunYaw + 180f, 0f);
                _sun.color = p.Sun;
                _sun.intensity = p.SunIntensity;
            }
            if (_sky != null)
            {
                _sky.SetColor("_TopColor", p.SkyTop);
                _sky.SetColor("_HorizonColor", p.SkyHorizon);
                _sky.SetColor("_BottomColor", p.Ground);
                _sky.SetColor("_SunColor", p.SunDisc);
                _sky.SetFloat("_SunSize", p.SunSize);
                _sky.SetFloat("_SunGlow", p.SunGlow);
                if (_sun != null) _sky.SetVector("_SunDir", -_sun.transform.forward);
            }
            RenderSettings.fogColor = Color.Lerp(p.Fog, p.SkyHorizon, 0.55f);
            RenderSettings.fogStartDistance = p.FogStart * FogScale;
            RenderSettings.fogEndDistance = p.FogEnd * FogScale;
            RenderSettings.ambientSkyColor = p.AmbSky;
            RenderSettings.ambientEquatorColor = p.AmbEquator;
            RenderSettings.ambientGroundColor = p.AmbGround;

            if (_mountainLayers.Count >= 3)
            {
                _mountainLayers[0].sharedMaterial.SetColor("_Color", p.FarMountain);
                _mountainLayers[1].sharedMaterial.SetColor("_Color", p.MidMountain);
                _mountainLayers[2].sharedMaterial.SetColor("_Color", p.NearHill);
            }
            if (_cloudMat != null && _clouds.Count > 0)
                _clouds[0].GetComponent<Renderer>().sharedMaterial.SetColor("_Color", p.Cloud);
            if (_stars != null) _stars.enabled = p.Stars > 0.02f;

            if (_bloom != null) _bloom.intensity.value = p.Bloom;
            if (_color != null) _color.saturation.value = p.Saturation;
        }

        // ------------------------------------------------------------------
        // Montañas: tres capas (cordillera con nevado al fondo, cerros, colinas del valle).
        private void BuildMountains()
        {
            if (_mountainMat == null) return;
            var root = new GameObject("Montanas").transform;
            root.SetParent(transform, false);
            _mountainLayers.Add(BuildRidge(root, "Cordillera", 640f, 45f, 125f, 1234, true));
            _mountainLayers.Add(BuildRidge(root, "Cerros", 540f, 24f, 62f, 99, false));
            _mountainLayers.Add(BuildRidge(root, "Colinas", 450f, 10f, 30f, 7, false));
        }

        private Renderer BuildRidge(Transform parent, string name, float z, float minH, float maxH, int seed, bool snow)
        {
            const int segments = 220;
            const float width = 2200f;
            var verts = new List<Vector3>();
            var cols = new List<Color>();
            var tris = new List<int>();
            var rnd = new System.Random(seed);
            float o1 = (float)rnd.NextDouble() * 100f, o2 = (float)rnd.NextDouble() * 100f, o3 = (float)rnd.NextDouble() * 100f;

            for (int i = 0; i <= segments; i++)
            {
                float k = i / (float)segments;
                float x = (k - 0.5f) * width;
                float n = Mathf.PerlinNoise(o1 + k * 6f, 0.3f) * 0.6f
                        + Mathf.PerlinNoise(o2 + k * 18f, 0.7f) * 0.3f
                        + Mathf.PerlinNoise(o3 + k * 55f, 0.1f) * 0.1f;
                // El nevado Huaytapallana: un macizo alto un poco a la derecha.
                if (snow) n += Mathf.Exp(-Mathf.Pow((k - 0.62f) * 9f, 2f)) * 0.55f;
                float h = Mathf.Lerp(minH, maxH, n);
                float top = h;

                verts.Add(new Vector3(x, -20f, z));
                cols.Add(new Color(0.75f, 0.75f, 0.8f));
                verts.Add(new Vector3(x, top, z));
                float snowK = snow ? Mathf.InverseLerp(maxH * 0.72f, maxH * 0.9f, top) : 0f;
                cols.Add(Color.Lerp(Color.white, new Color(2.2f, 2.2f, 2.3f), snowK));
            }
            for (int i = 0; i < segments; i++)
            {
                int a = i * 2, b = a + 1, c = a + 2, d = a + 3;
                tris.Add(a); tris.Add(b); tris.Add(c);
                tris.Add(c); tris.Add(b); tris.Add(d);
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(verts);
            mesh.SetColors(cols);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();

            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = new Material(_mountainMat);
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            return r;
        }

        private void BuildClouds()
        {
            if (_cloudMat == null) return;
            var mat = new Material(_cloudMat);
            var root = new GameObject("Nubes").transform;
            root.SetParent(transform, false);
            var rnd = new System.Random(42);
            for (int i = 0; i < 22; i++)
            {
                var q = GameObject.CreatePrimitive(PrimitiveType.Quad);
                Destroy(q.GetComponent<Collider>());
                q.name = "Nube" + i;
                q.transform.SetParent(root, false);
                float z = 580f + (float)rnd.NextDouble() * 120f;
                q.transform.localPosition = new Vector3(((float)rnd.NextDouble() - 0.5f) * 1300f, 70f + (float)rnd.NextDouble() * 90f, z);
                float s = 45f + (float)rnd.NextDouble() * 55f;
                q.transform.localScale = new Vector3(s * 2.2f, s, 1f);
                var r = q.GetComponent<Renderer>();
                r.sharedMaterial = mat;
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.receiveShadows = false;
                _clouds.Add(q.transform);
            }
        }

        private void BuildStars()
        {
            if (_starMat == null) return;
            var verts = new List<Vector3>();
            var uvs = new List<Vector2>();
            var cols = new List<Color>();
            var tris = new List<int>();
            var rnd = new System.Random(7);
            for (int i = 0; i < 420; i++)
            {
                float x = ((float)rnd.NextDouble() - 0.5f) * 2400f;
                float y = 40f + (float)rnd.NextDouble() * 320f;
                float z = 700f + (float)rnd.NextDouble() * 60f;
                float s = 1.2f + (float)rnd.NextDouble() * 3.2f;
                int b = verts.Count;
                verts.Add(new Vector3(x - s, y - s, z)); verts.Add(new Vector3(x + s, y - s, z));
                verts.Add(new Vector3(x - s, y + s, z)); verts.Add(new Vector3(x + s, y + s, z));
                uvs.Add(new Vector2(0, 0)); uvs.Add(new Vector2(1, 0)); uvs.Add(new Vector2(0, 1)); uvs.Add(new Vector2(1, 1));
                float c = 0.6f + (float)rnd.NextDouble() * 0.9f;
                var col = new Color(c, c, c * 1.05f, 1f);
                cols.Add(col); cols.Add(col); cols.Add(col); cols.Add(col);
                tris.Add(b); tris.Add(b + 2); tris.Add(b + 1);
                tris.Add(b + 1); tris.Add(b + 2); tris.Add(b + 3);
            }
            var mesh = new Mesh { name = "Estrellas" };
            mesh.SetVertices(verts); mesh.SetUVs(0, uvs); mesh.SetColors(cols); mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            var go = new GameObject("Estrellas", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(transform, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            _stars = go.GetComponent<MeshRenderer>();
            _stars.sharedMaterial = new Material(_starMat);
            _stars.shadowCastingMode = ShadowCastingMode.Off;
            _stars.enabled = false;
        }

        private void BuildVolume()
        {
            var go = new GameObject("PostProcesado");
            go.transform.SetParent(transform, false);
            _volume = go.AddComponent<Volume>();
            _volume.isGlobal = true;
            _volume.priority = 10f;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            _bloom = profile.Add<Bloom>(true);
            _bloom.threshold.Override(0.95f);
            _bloom.intensity.Override(0.6f);
            _bloom.scatter.Override(0.65f);
            _vignette = profile.Add<Vignette>(true);
            _vignette.intensity.Override(0.26f);
            _vignette.smoothness.Override(0.45f);
            _color = profile.Add<ColorAdjustments>(true);
            _color.saturation.Override(14f);
            _color.contrast.Override(8f);
            var tone = profile.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.Neutral);
            _volume.profile = profile;
        }

        /// <summary>Destello de viñeta (choques, power-ups).</summary>
        public void PulseVignette(Color color, float intensity)
        {
            if (_vignette == null) return;
            StopAllCoroutines();
            StartCoroutine(VignetteRoutine(color, intensity));
        }

        private System.Collections.IEnumerator VignetteRoutine(Color color, float intensity)
        {
            float t = 0f;
            while (t < 0.6f)
            {
                t += Time.unscaledDeltaTime;
                float k = 1f - t / 0.6f;
                _vignette.color.Override(Color.Lerp(Color.black, color, k));
                _vignette.intensity.Override(Mathf.Lerp(0.26f, intensity, k));
                yield return null;
            }
            _vignette.color.Override(Color.black);
            _vignette.intensity.Override(0.26f);
        }
    }
}
