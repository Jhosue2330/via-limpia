using System;
using System.Collections.Generic;
using SubwaySurfers.Core;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ViaLimpia.Park
{
    /// <summary>
    /// "Mi Parque Wanka": un parque 3D (lejos del mundo del juego, en su propia capa) con 12 parcelas
    /// donde se plantan árboles nativos que crecen con el tiempo real. Tiene plaza con pileta, caminos,
    /// bancas, faroles, banderines, flores, mariposas o luciérnagas, montañas y cámara orbital.
    /// </summary>
    public class ParkManager : MonoBehaviour
    {
        public static ParkManager Instance { get; private set; }

        public const int ParkLayer = 14;
        private static readonly Vector3 Origin = new Vector3(5000f, 0f, 0f);
        private const float PlotRadius = 13.5f;

        public event Action<int> OnPlotSelected;
        public event Action<PlantedTree> OnTreeGrewUp;

        private Transform _root;
        private Camera _cam;
        private bool _built;
        private bool _open;

        private readonly Transform[] _plots = new Transform[ParkSave.PlotCount];
        private readonly GameObject[] _markers = new GameObject[ParkSave.PlotCount];
        private readonly GameObject[] _trees = new GameObject[ParkSave.PlotCount];
        private readonly int[] _treeStage = new int[ParkSave.PlotCount];
        private GameObject _selectRing;
        private readonly List<Renderer> _mountains = new List<Renderer>();
        private ParticleSystem _fountain, _butterflies, _fireflies, _petals, _growBurst;
        private Material _bulb;
        private readonly List<Light> _lampLights = new List<Light>();
        private Renderer _stars;

        // Cámara orbital
        private float _yaw = 20f, _pitch = 22f, _dist = 36f;
        private float _yawT = 20f, _pitchT = 22f, _distT = 36f;
        private Vector3 _focus, _focusT;
        private float _idle;
        private bool _dragging;
        private Vector2 _pressPos;
        private float _checkTimer;

        public bool IsOpen => _open;

        /// <summary>true: se controla a Piru; false: vista libre alrededor del parque (tecla Tab).</summary>
        public bool WalkMode { get; private set; }
        public ParkPlayer Player { get; private set; }

        /// <summary>Posición de una parcela, local al parque.</summary>
        public static Vector3 PlotPosition(int index)
        {
            float a = (15f + index * 30f) * Mathf.Deg2Rad;
            return new Vector3(Mathf.Sin(a) * PlotRadius, 0f, Mathf.Cos(a) * PlotRadius);
        }

        public Vector3 PlotWorld(int index) => _plots[index].position;

        /// <summary>Salpicadura al regar.</summary>
        public void Splash(int plot)
        {
            if (_growBurst == null) return;
            _growBurst.transform.position = _plots[plot].position + Vector3.up * 0.8f;
            _growBurst.Emit(25);
        }

        public void SetWalkMode(bool walk)
        {
            WalkMode = walk && Player != null && Player.Ready;
            if (Player != null) Player.gameObject.SetActive(WalkMode);
            SelectPlot(-1);
            if (!WalkMode) { _focus = _focusT = Origin; _yaw = _yawT = 20f; _pitch = _pitchT = 22f; _dist = _distT = 36f; }
            _idle = 0f;
            _dragging = false;
            _cam.fieldOfView = WalkMode ? 58f : 50f;
        }
        public int SelectedPlot { get; private set; } = -1;

        private void Awake() => Instance = this;

        // ------------------------------------------------------------------
        public void Enter()
        {
            if (!_built) Build();
            _open = true;
            _root.gameObject.SetActive(true);
            _cam.enabled = true;
            SubwaySurfers.UI.MenuStage.Instance?.SetVisible(false);
            Atmosphere.FogScale = 1.45f;   // niebla más lejana: la Catedral se ve nítida al fondo
            ApplyRealTime();
            RefreshAll(false);
            _focus = _focusT = Origin;
            _yaw = _yawT = 20f; _pitch = _pitchT = 22f; _dist = _distT = 36f;
            SelectedPlot = -1;
            if (_selectRing != null) _selectRing.SetActive(false);
            if (Player != null) { Player.gameObject.SetActive(true); Player.ResetPosition(); }
            SetWalkMode(true);
            var data = _cam.GetComponent<UniversalAdditionalCameraData>();
            if (data != null) data.renderPostProcessing = GameSettings.HighQuality;
        }

        public void Exit()
        {
            _open = false;
            Atmosphere.FogScale = 1f;
            if (_cam != null) _cam.enabled = false;
            if (_root != null) _root.gameObject.SetActive(false);
            SubwaySurfers.UI.MenuStage.Instance?.SetVisible(true);
        }

        /// <summary>Muestra el parque con la hora real o forzada (para la presentación).</summary>
        public TimeOfDay ShownTime { get; private set; }
        public bool ForcedTime { get; private set; }

        public static TimeOfDay RealTimeOfDay()
        {
            int h = DateTime.Now.Hour;
            if (h >= 5 && h < 7) return TimeOfDay.Amanecer;
            if (h >= 7 && h < 13) return TimeOfDay.Dia;
            if (h >= 13 && h < 17) return TimeOfDay.Tarde;
            if (h >= 17 && h < 19) return TimeOfDay.Atardecer;
            return TimeOfDay.Noche;
        }

        public void ApplyRealTime()
        {
            ForcedTime = false;
            SetTime(RealTimeOfDay());
        }

        public void CycleTime()
        {
            if (!ForcedTime) { ForcedTime = true; SetTime(TimeOfDay.Dia); return; }
            if (ShownTime == TimeOfDay.Noche) { ApplyRealTime(); return; }
            SetTime(ShownTime == TimeOfDay.Dia ? TimeOfDay.Atardecer : TimeOfDay.Noche);
        }

        private void SetTime(TimeOfDay t)
        {
            ShownTime = t;
            Atmosphere.Instance?.SetTime(t, true);
            bool night = t == TimeOfDay.Noche;
            if (_bulb != null) _bulb.SetColor("_Color", night || t == TimeOfDay.Atardecer ? new Color(3.4f, 2.7f, 1.6f) : new Color(1f, 0.96f, 0.85f));
            bool lampsOn = night || t == TimeOfDay.Atardecer;
            foreach (var l in _lampLights) if (l != null) l.enabled = lampsOn;
            if (_stars != null) _stars.enabled = night;
            ParkCity.SetNight(lampsOn);
            ParkModel.SetTime(t);
            if (Player != null) Player.SetNight(lampsOn);
            if (_butterflies != null) { var e = _butterflies.emission; e.rateOverTime = night ? 0f : 3f; }
            if (_fireflies != null) { var e = _fireflies.emission; e.rateOverTime = night ? 18f : 0f; }
            Color far, near;
            switch (t)
            {
                case TimeOfDay.Amanecer: far = new Color(0.62f, 0.52f, 0.68f); near = new Color(0.45f, 0.42f, 0.4f); break;
                case TimeOfDay.Tarde: far = new Color(0.56f, 0.62f, 0.78f); near = new Color(0.42f, 0.5f, 0.36f); break;
                case TimeOfDay.Atardecer: far = new Color(0.5f, 0.32f, 0.48f); near = new Color(0.34f, 0.24f, 0.28f); break;
                case TimeOfDay.Noche: far = new Color(0.16f, 0.18f, 0.34f); near = new Color(0.08f, 0.09f, 0.16f); break;
                default: far = new Color(0.56f, 0.68f, 0.86f); near = new Color(0.36f, 0.52f, 0.32f); break;
            }
            if (_mountains.Count >= 2)
            {
                _mountains[0].sharedMaterial.SetColor("_Color", far);
                _mountains[1].sharedMaterial.SetColor("_Color", near);
            }
        }

        // ------------------------------------------------------------------
        private void Update()
        {
            if (!_open || _cam == null) return;
            float dt = Time.captureFramerate > 0 ? Time.deltaTime : Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (Input.GetKeyDown(KeyCode.Tab)) SetWalkMode(!WalkMode);
            ParkBirds.Tick(dt, WalkMode ? Player.transform.localPosition : (Vector3?)null, WalkMode && Player.IsRunning);
            if (WalkMode)
            {
                Player.Tick(dt);
                // La ficha muestra la parcela que Piru tiene cerca.
                if (Player.NearPlot != SelectedPlot) SelectPlot(Player.NearPlot);
            }
            else
            {
                HandleInput(dt);
                UpdateCamera(dt);
            }

            _checkTimer -= Time.unscaledDeltaTime;
            if (_checkTimer <= 0f)
            {
                _checkTimer = 1f;
                RefreshAll(true);
            }
            // Atajo para la presentación: F8 adelanta 1 hora el crecimiento.
            if (Input.GetKeyDown(KeyCode.F8)) { ParkSave.DebugAdvance(1f); RefreshAll(true); }

            if (_selectRing != null && _selectRing.activeSelf)
            {
                float s = 1f + Mathf.Sin(Time.unscaledTime * 4f) * 0.05f;
                _selectRing.transform.localScale = new Vector3(s, 1f, s);
            }
            for (int i = 0; i < _markers.Length; i++)
            {
                if (_markers[i] == null || !_markers[i].activeSelf) continue;
                _markers[i].transform.localPosition = new Vector3(0f, 1.3f + Mathf.Sin(Time.unscaledTime * 2.5f + i) * 0.15f, 0f);
                _markers[i].transform.rotation = Quaternion.LookRotation(_markers[i].transform.position - _cam.transform.position);
            }
        }

        private void HandleInput(float dt)
        {
            bool overUI = EventSystem.current != null && EventSystem.current.IsPointerOverGameObject();
            if (Input.GetMouseButtonDown(0) && !overUI)
            {
                _dragging = true;
                _pressPos = Input.mousePosition;
            }
            if (_dragging && Input.GetMouseButton(0))
            {
                float dx = Input.GetAxisRaw("Mouse X");
                float dy = Input.GetAxisRaw("Mouse Y");
                if (Mathf.Abs(dx) + Mathf.Abs(dy) > 0.001f)
                {
                    _yawT += dx * 4f;
                    _pitchT = Mathf.Clamp(_pitchT - dy * 3f, 10f, 70f);
                    _idle = 0f;
                }
            }
            if (_dragging && Input.GetMouseButtonUp(0))
            {
                _dragging = false;
                if (((Vector2)Input.mousePosition - _pressPos).magnitude < 8f && !overUI) TryPick(Input.mousePosition);
            }
            float wheel = Input.mouseScrollDelta.y;
            if (Mathf.Abs(wheel) > 0.01f && !overUI)
            {
                _distT = Mathf.Clamp(_distT - wheel * 2.5f, 8f, 46f);
                _idle = 0f;
            }
            // Teclado: A/D o flechas para girar.
            float k = (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow) ? 1f : 0f) - (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow) ? 1f : 0f);
            if (Mathf.Abs(k) > 0f) { _yawT += k * 70f * dt; _idle = 0f; }

            _idle += dt;
            if (_idle > 6f && SelectedPlot < 0) _yawT += 4f * dt; // giro lento automático
        }

        private void UpdateCamera(float dt)
        {
            float s = 1f - Mathf.Exp(-6f * dt);
            _yaw = Mathf.Lerp(_yaw, _yawT, s);
            _pitch = Mathf.Lerp(_pitch, _pitchT, s);
            _dist = Mathf.Lerp(_dist, _distT, s);
            _focus = Vector3.Lerp(_focus, _focusT, 1f - Mathf.Exp(-3f * dt));
            var rot = Quaternion.Euler(_pitch, _yaw, 0f);
            _cam.transform.position = _focus + rot * new Vector3(0f, 0f, -_dist) + Vector3.up * 1.5f;
            _cam.transform.rotation = Quaternion.LookRotation(_focus + Vector3.up * 1.5f - _cam.transform.position);
        }

        private void TryPick(Vector2 screen)
        {
            var ray = _cam.ScreenPointToRay(screen);
            if (Physics.Raycast(ray, out var hit, 200f, 1 << ParkLayer))
            {
                var plot = hit.collider.GetComponentInParent<PlotTag>();
                if (plot != null) { SelectPlot(plot.Index); return; }
            }
            SelectPlot(-1);
        }

        public void SelectPlot(int index)
        {
            SelectedPlot = index;
            if (index >= 0 && index < _plots.Length)
            {
                _focusT = _plots[index].position;
                _distT = 13f;
                _pitchT = 20f;
                // La cámara se ubica del lado de la plaza, mirando hacia afuera (sin árboles delante).
                Vector3 outward = _plots[index].position - Origin;
                float targetYaw = Mathf.Atan2(outward.x, outward.z) * Mathf.Rad2Deg;
                _yawT = _yaw + Mathf.DeltaAngle(_yaw, targetYaw);
                _selectRing.SetActive(true);
                _selectRing.transform.SetParent(_plots[index], false);
                _selectRing.transform.localPosition = new Vector3(0f, 0.06f, 0f);
                if (!WalkMode) AudioManager.Instance?.Play(SfxType.Button, 0.5f);
            }
            else
            {
                _focusT = Origin;
                _distT = 36f;
                _pitchT = 22f;
                _selectRing.SetActive(false);
            }
            OnPlotSelected?.Invoke(index);
        }

        public int FirstEmptyPlot()
        {
            for (int i = 0; i < ParkSave.PlotCount; i++) if (ParkSave.At(i) == null) return i;
            return -1;
        }

        // ------------------------------------------------------------------
        /// <summary>Actualiza los árboles según el tiempo real; anima los que cambian de etapa.</summary>
        public void RefreshAll(bool animate)
        {
            if (!_built) return;
            for (int i = 0; i < ParkSave.PlotCount; i++)
            {
                var t = ParkSave.At(i);
                int stage = t != null ? t.Stage : -1;
                if (_markers[i] != null) _markers[i].SetActive(t == null);
                if (stage == _treeStage[i] && (_trees[i] != null || stage < 0)) continue;

                bool grew = animate && stage > _treeStage[i] && _treeStage[i] >= 0;
                if (_trees[i] != null) Destroy(_trees[i]);
                _trees[i] = null;
                _treeStage[i] = stage;
                if (t == null || t.Species == null) continue;

                var go = TreeBuilder.Build(t.Species, stage, i * 97 + t.species.GetHashCode());
                go.transform.SetParent(_plots[i], false);
                go.transform.localPosition = Vector3.up * 0.12f;
                go.transform.localRotation = Quaternion.Euler(0f, i * 47f, 0f);
                _trees[i] = go;
                if (grew || animate) StartCoroutine(GrowPop(go.transform, grew));

                if (stage >= 4 && !t.rewarded)
                {
                    t.rewarded = true;
                    ParkSave.Save();
                    OnTreeGrewUp?.Invoke(t);
                }
            }
        }

        private System.Collections.IEnumerator GrowPop(Transform tr, bool big)
        {
            if (big && _growBurst != null)
            {
                _growBurst.transform.position = tr.position + Vector3.up * 1.5f;
                _growBurst.Emit(40);
                AudioManager.Instance?.Play(SfxType.Star, 0.7f, 1.1f);
            }
            float t = 0f;
            while (t < 0.6f && tr != null)
            {
                t += Time.captureFramerate > 0 ? Time.deltaTime : Time.unscaledDeltaTime;
                float k = t / 0.6f;
                float s = Mathf.Lerp(0.2f, 1f, Mathf.SmoothStep(0f, 1f, k)) * (1f + Mathf.Sin(k * Mathf.PI) * 0.12f);
                tr.localScale = Vector3.one * s;
                yield return null;
            }
            if (tr != null) tr.localScale = Vector3.one;
        }

        // ------------------------------------------------------------------
        // Construcción del parque
        // ------------------------------------------------------------------
        private void Build()
        {
            _built = true;
            _root = new GameObject("[Mi Parque Wanka]").transform;
            _root.position = Origin;
            TreeBuilder.Layer = ParkLayer;

            var camGo = new GameObject("CamaraParque");
            camGo.transform.SetParent(transform, false);
            _cam = camGo.AddComponent<Camera>();
            _cam.cullingMask = 1 << ParkLayer;
            _cam.clearFlags = CameraClearFlags.Skybox;
            _cam.depth = 5;
            _cam.fieldOfView = 50f;
            _cam.nearClipPlane = 0.3f;
            _cam.farClipPlane = 900f;
            var data = camGo.AddComponent<UniversalAdditionalCameraData>();
            data.renderPostProcessing = GameSettings.HighQuality;
            data.antialiasing = AntialiasingMode.FastApproximateAntialiasing;
            _cam.enabled = false;

            var lit = Resources.Load<Material>("FX/Poste");
            Material M(Color c, float smooth = 0.1f)
            {
                var m = new Material(lit);
                m.SetColor("_BaseColor", c);
                m.SetFloat("_Smoothness", smooth);
                m.SetFloat("_Metallic", 0f);
                return m;
            }
            var grass = M(new Color(0.32f, 0.58f, 0.26f));
            var meadow = M(new Color(0.42f, 0.6f, 0.3f));
            var stone = M(new Color(0.72f, 0.7f, 0.66f), 0.2f);
            var stoneDark = M(new Color(0.55f, 0.53f, 0.5f), 0.2f);
            var soil = M(new Color(0.33f, 0.22f, 0.14f));
            var wood = M(new Color(0.48f, 0.32f, 0.18f), 0.25f);
            var water = M(new Color(0.35f, 0.62f, 0.85f), 0.95f);
            var metal = Resources.Load<Material>("FX/Poste");
            var bulbBase = Resources.Load<Material>("FX/Foco");
            _bulb = bulbBase != null ? new Material(bulbBase) : M(Color.white);

            // Parque y ciudad modelados en Blender (Resources/Parque). Si no están, se arma la versión procedural.
            bool model = ParkModel.Build(_root);
            if (!model)
                BuildProceduralGround(grass, meadow, stone, stoneDark, water);

            // Parcelas.
            for (int i = 0; i < ParkSave.PlotCount; i++)
            {
                var plot = new GameObject("Parcela" + (i + 1)).transform;
                plot.SetParent(_root, false);
                plot.localPosition = PlotPosition(i);
                plot.gameObject.layer = ParkLayer;
                var tag = plot.gameObject.AddComponent<PlotTag>();
                tag.Index = i;
                var col = plot.gameObject.AddComponent<BoxCollider>();
                col.center = new Vector3(0f, 1.5f, 0f);
                col.size = new Vector3(3.4f, 3f, 3.4f);

                if (!model) // el modelo de Blender ya trae la tierra y el borde de madera de cada parcela
                {
                    var mound = Prim(PrimitiveType.Cylinder, "Tierra", Vector3.zero, new Vector3(3f, 0.1f, 3f), soil, false, plot);
                    mound.transform.localPosition = new Vector3(0f, 0.08f, 0f);
                    Ring("Borde", 1.6f, 0.22f, 0.12f, wood, plot);
                }

                // Marcador "+" para parcelas libres.
                var marker = new GameObject("Marcador");
                marker.transform.SetParent(plot, false);
                var tm = marker.AddComponent<TextMesh>();
                var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                tm.font = font;
                marker.GetComponent<MeshRenderer>().sharedMaterial = font.material;
                tm.text = "+";
                tm.fontSize = 80;
                tm.characterSize = 0.07f;
                tm.anchor = TextAnchor.MiddleCenter;
                tm.color = new Color(1f, 0.92f, 0.4f);
                tm.fontStyle = FontStyle.Bold;
                marker.layer = ParkLayer;
                _markers[i] = marker;
                _plots[i] = plot;
                _treeStage[i] = -2;
            }

            // Anillo de selección.
            _selectRing = Ring("Seleccion", 1.95f, 0.18f, 0.06f, _bulb);
            _selectRing.SetActive(false);

            if (model)
            {
                // Luces de los faroles del parque, en los focos del modelo.
                foreach (var p in ParkModel.ParkLamps) LampLight(_root, p);
                Mountains(false);
                ParkCity.BuildCathedralOnly(_root);
            }
            else
            {
                BuildProceduralProps(wood, metal, stoneDark);
                Mountains(true);
                ParkCity.Build(_root);
            }
            Particles();
            ParkStall.Build(_root);
            ParkBirds.Build(_root);

            SetLayerRecursive(_root.gameObject, ParkLayer);
            Player = ParkPlayer.Create(this, _root, _cam);
            _root.gameObject.SetActive(false);
        }

        /// <summary>Suelo, plaza, pileta y caminos hechos con primitivas (si no está el modelo de Blender).</summary>
        private void BuildProceduralGround(Material grass, Material meadow, Material stone, Material stoneDark, Material water)
        {
            // Suelo: pradera grande + césped del parque.
            Disc("Pradera", 160f, 40, -0.05f, meadow, 0f);
            Disc("Cesped", 24f, 36, 0f, grass, 0f);

            // Plaza central con pileta.
            Prim(PrimitiveType.Cylinder, "Plaza", new Vector3(0f, 0.03f, 0f), new Vector3(9f, 0.03f, 9f), stone, false);
            Prim(PrimitiveType.Cylinder, "BordePileta", new Vector3(0f, 0.35f, 0f), new Vector3(4.6f, 0.35f, 4.6f), stoneDark, true);
            Prim(PrimitiveType.Cylinder, "Agua", new Vector3(0f, 0.62f, 0f), new Vector3(4.1f, 0.05f, 4.1f), water, false);
            Prim(PrimitiveType.Cylinder, "Columna", new Vector3(0f, 1.3f, 0f), new Vector3(0.6f, 0.8f, 0.6f), stoneDark, true);
            Prim(PrimitiveType.Cylinder, "Copa", new Vector3(0f, 2.15f, 0f), new Vector3(1.8f, 0.12f, 1.8f), stone, true);

            // Caminos de piedra hacia los 4 lados.
            for (int i = 0; i < 4; i++)
            {
                var rot = Quaternion.Euler(0f, i * 90f, 0f);
                var path = Prim(PrimitiveType.Cube, "Camino" + i, rot * new Vector3(0f, 0.02f, 21.5f), new Vector3(2.6f, 0.04f, 34f), stone, false);
                path.transform.localRotation = rot;
            }
            // Anillo de camino alrededor de las parcelas.
            Ring("AnilloCamino", PlotRadius + 3.4f, 1.4f, 0.025f, stone);
        }

        /// <summary>Bancas, faroles, banderines, flores, rocas y bosque de fondo hechos con primitivas.</summary>
        private void BuildProceduralProps(Material wood, Material metal, Material stoneDark)
        {
            for (int i = 0; i < 4; i++)
            {
                float a = (45f + i * 90f) * Mathf.Deg2Rad;
                var pos = new Vector3(Mathf.Sin(a) * 6.5f, 0f, Mathf.Cos(a) * 6.5f);
                Bench(pos, Quaternion.Euler(0f, 45f + i * 90f + 180f, 0f), wood, metal);
            }
            var lampPositions = new List<Vector3>();
            for (int i = 0; i < 8; i++)
            {
                float a = (i * 45f + 22.5f) * Mathf.Deg2Rad;
                var pos = new Vector3(Mathf.Sin(a) * (PlotRadius + 5.2f), 0f, Mathf.Cos(a) * (PlotRadius + 5.2f));
                Lamp(pos, metal);
                lampPositions.Add(pos + Vector3.up * 4.6f);
            }
            for (int i = 0; i < lampPositions.Count; i++)
                Bunting(lampPositions[i], lampPositions[(i + 1) % lampPositions.Count], i);
            Flowerbeds();
            Rocks(stoneDark);
            DistantTrees();
        }

        private static void SetLayerRecursive(GameObject go, int layer)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }

        private GameObject Prim(PrimitiveType type, string name, Vector3 pos, Vector3 scale, Material mat, bool shadows, Transform parent = null)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent != null ? parent : _root, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = shadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            return go;
        }

        private GameObject Disc(string name, float radius, int segments, float y, Material mat, float bumps)
        {
            var verts = new List<Vector3> { new Vector3(0f, y, 0f) };
            var tris = new List<int>();
            var rnd = new System.Random(name.Length);
            int rings = 4;
            for (int r = 1; r <= rings; r++)
                for (int i = 0; i < segments; i++)
                {
                    float a = i * Mathf.PI * 2f / segments;
                    float rr = radius * r / rings;
                    float h = y + (r == rings ? 0f : (float)rnd.NextDouble() * bumps * r / rings);
                    verts.Add(new Vector3(Mathf.Cos(a) * rr, h, Mathf.Sin(a) * rr));
                }
            for (int i = 0; i < segments; i++)
            {
                int a = 1 + i, b = 1 + (i + 1) % segments;
                tris.AddRange(new[] { 0, b, a });
            }
            for (int r = 0; r < rings - 1; r++)
                for (int i = 0; i < segments; i++)
                {
                    int a = 1 + r * segments + i, b = 1 + r * segments + (i + 1) % segments;
                    int c = a + segments, d = b + segments;
                    tris.AddRange(new[] { a, b, c, b, d, c });
                }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(verts);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateNormals();
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(_root, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var rend = go.GetComponent<MeshRenderer>();
            rend.sharedMaterial = mat;
            rend.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        private GameObject Ring(string name, float radius, float width, float height, Material mat, Transform parent = null)
        {
            const int seg = 40;
            var verts = new List<Vector3>();
            var tris = new List<int>();
            for (int i = 0; i <= seg; i++)
            {
                float a = i * Mathf.PI * 2f / seg;
                var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                verts.Add(d * (radius - width * 0.5f) + Vector3.up * height);
                verts.Add(d * (radius + width * 0.5f) + Vector3.up * height);
                if (i > 0)
                {
                    int b = verts.Count - 4;
                    tris.AddRange(new[] { b, b + 2, b + 1, b + 1, b + 2, b + 3 });
                }
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(verts);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateNormals();
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent != null ? parent : _root, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        private void Bench(Vector3 pos, Quaternion rot, Material wood, Material metal)
        {
            var b = new GameObject("Banca").transform;
            b.SetParent(_root, false);
            b.localPosition = pos;
            b.localRotation = rot;
            Prim(PrimitiveType.Cube, "Asiento", new Vector3(0f, 0.5f, 0f), new Vector3(2f, 0.1f, 0.6f), wood, true, b);
            Prim(PrimitiveType.Cube, "Respaldo", new Vector3(0f, 0.95f, -0.27f), new Vector3(2f, 0.5f, 0.08f), wood, true, b);
            Prim(PrimitiveType.Cube, "PataI", new Vector3(-0.85f, 0.25f, 0f), new Vector3(0.08f, 0.5f, 0.55f), metal, true, b);
            Prim(PrimitiveType.Cube, "PataD", new Vector3(0.85f, 0.25f, 0f), new Vector3(0.08f, 0.5f, 0.55f), metal, true, b);
        }

        private void Lamp(Vector3 pos, Material metal)
        {
            var l = new GameObject("Farol").transform;
            l.SetParent(_root, false);
            l.localPosition = pos;
            Prim(PrimitiveType.Cylinder, "Poste", new Vector3(0f, 2.3f, 0f), new Vector3(0.14f, 2.3f, 0.14f), metal, true, l);
            Prim(PrimitiveType.Sphere, "Foco", new Vector3(0f, 4.75f, 0f), new Vector3(0.55f, 0.55f, 0.55f), _bulb, false, l);
            Prim(PrimitiveType.Cylinder, "Sombrero", new Vector3(0f, 5.05f, 0f), new Vector3(0.7f, 0.05f, 0.7f), metal, false, l);
            LampLight(l, new Vector3(0f, 4.4f, 0f));
        }

        /// <summary>Luz puntual cálida de un farol (se enciende al atardecer y de noche).</summary>
        private void LampLight(Transform parent, Vector3 localPos)
        {
            var lightGo = new GameObject("Luz");
            lightGo.transform.SetParent(parent, false);
            lightGo.transform.localPosition = localPos;
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.range = 13f;
            light.intensity = 14f;
            light.color = new Color(1f, 0.78f, 0.45f);
            light.shadows = LightShadows.None;
            light.cullingMask = 1 << ParkLayer;
            light.enabled = false;
            _lampLights.Add(light);
        }

        private void Bunting(Vector3 a, Vector3 b, int seed)
        {
            var mat = Resources.Load<Material>("FX/Bandera");
            if (mat == null) return;
            Color[] colors =
            {
                new Color(0.92f, 0.2f, 0.25f), new Color(1f, 0.82f, 0.15f), new Color(0.15f, 0.7f, 0.35f),
                new Color(0.2f, 0.5f, 0.95f), new Color(1f, 0.45f, 0.75f), Color.white
            };
            var verts = new List<Vector3>();
            var cols = new List<Color>();
            var tris = new List<int>();
            const int flags = 9;
            for (int i = 0; i < flags; i++)
            {
                float k = (i + 0.5f) / flags;
                var p = Vector3.Lerp(a, b, k) + Vector3.down * Mathf.Sin(k * Mathf.PI) * 0.9f;
                var side = (b - a).normalized * 0.28f;
                int s = verts.Count;
                verts.Add(p - side); verts.Add(p + side); verts.Add(p + Vector3.down * 0.65f);
                var c = colors[(i + seed) % colors.Length];
                cols.Add(c); cols.Add(c); cols.Add(c * 0.8f);
                tris.AddRange(new[] { s, s + 1, s + 2 });
            }
            var mesh = new Mesh { name = "Banderines" };
            mesh.SetVertices(verts); mesh.SetColors(cols); mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            var go = new GameObject("Banderines", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(_root, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
        }

        private void Flowerbeds()
        {
            var rnd = new System.Random(11);
            Color[] flower = { new Color(0.95f, 0.15f, 0.3f), new Color(1f, 0.85f, 0.2f), new Color(0.75f, 0.4f, 0.95f), Color.white, new Color(1f, 0.5f, 0.15f) };
            var lit = Resources.Load<Material>("FX/Poste");
            var mats = new Material[flower.Length];
            for (int i = 0; i < flower.Length; i++)
            {
                mats[i] = new Material(lit);
                mats[i].SetColor("_BaseColor", flower[i]);
                mats[i].SetFloat("_Smoothness", 0.3f);
                mats[i].enableInstancing = true;
            }
            for (int i = 0; i < 150; i++)
            {
                float a = (float)rnd.NextDouble() * Mathf.PI * 2f;
                float r = 6f + (float)rnd.NextDouble() * 16f;
                var p = new Vector3(Mathf.Sin(a) * r, 0.15f, Mathf.Cos(a) * r);
                // No sobre caminos ni parcelas.
                bool onPath = Mathf.Abs(p.x) < 1.8f || Mathf.Abs(p.z) < 1.8f;
                bool onPlot = Mathf.Abs(r - PlotRadius) < 2.2f || Mathf.Abs(r - (PlotRadius + 3.4f)) < 1f;
                if (onPath || onPlot) continue;
                var f = Prim(PrimitiveType.Sphere, "Flor", p, Vector3.one * (0.16f + (float)rnd.NextDouble() * 0.12f), mats[rnd.Next(mats.Length)], false);
                f.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
            }
        }

        private void Rocks(Material mat)
        {
            var rnd = new System.Random(3);
            for (int i = 0; i < 18; i++)
            {
                float a = (float)rnd.NextDouble() * Mathf.PI * 2f;
                float r = 28f + (float)rnd.NextDouble() * 8f;
                var go = Prim(PrimitiveType.Sphere, "Roca", new Vector3(Mathf.Sin(a) * r, 0.1f, Mathf.Cos(a) * r),
                    new Vector3(1f + (float)rnd.NextDouble() * 2f, 0.6f + (float)rnd.NextDouble(), 1f + (float)rnd.NextDouble() * 1.5f), mat, true);
                go.transform.localRotation = Quaternion.Euler(0f, (float)rnd.NextDouble() * 360f, 0f);
            }
        }

        /// <summary>Bosque de fondo (árboles adultos de varias especies alrededor del parque).</summary>
        private void DistantTrees()
        {
            var rnd = new System.Random(21);
            for (int i = 0; i < 26; i++)
            {
                float a = i * Mathf.PI * 2f / 26f + (float)rnd.NextDouble() * 0.15f;
                float r = 29f + (float)rnd.NextDouble() * 7f;
                var sp = PlantSpecies.All[1 + rnd.Next(PlantSpecies.All.Length - 2)];
                // No sobre los caminos que van hacia las avenidas (0°, 90°, 180°, 270°).
                float deg = a * Mathf.Rad2Deg;
                if (Mathf.Abs(Mathf.DeltaAngle(deg, Mathf.Round(deg / 90f) * 90f)) < 7f) continue;
                var tree = TreeBuilder.Build(sp, 4, 1000 + i);
                tree.transform.SetParent(_root, false);
                tree.transform.localPosition = new Vector3(Mathf.Sin(a) * r, 0f, Mathf.Cos(a) * r);
                tree.transform.localScale = Vector3.one * (1.1f + (float)rnd.NextDouble() * 0.5f);
            }
        }

        private void Mountains(bool procedural)
        {
            var baseMat = Resources.Load<Material>("FX/Montana");
            if (procedural && baseMat != null)
            {
                _mountains.Add(RingMountains("Cordillera", 280f, 32f, 100f, 77, new Material(baseMat), true));
                _mountains.Add(RingMountains("Cerros", 175f, 9f, 28f, 31, new Material(baseMat), false));
            }
            Stars();
        }

        private void Stars()
        {
            var mat = Resources.Load<Material>("FX/Estrella");
            if (mat == null) return;
            var verts = new List<Vector3>();
            var uvs = new List<Vector2>();
            var cols = new List<Color>();
            var tris = new List<int>();
            var rnd = new System.Random(9);
            for (int i = 0; i < 500; i++)
            {
                // Puntos en la cúpula del cielo, por encima de las montañas.
                float a = (float)rnd.NextDouble() * Mathf.PI * 2f;
                float el = Mathf.Lerp(0.12f, 1.3f, (float)rnd.NextDouble());
                var d = new Vector3(Mathf.Sin(a) * Mathf.Cos(el), Mathf.Sin(el), Mathf.Cos(a) * Mathf.Cos(el));
                var c = d * 600f;
                var right = Vector3.Cross(Vector3.up, d).normalized;
                if (right.sqrMagnitude < 0.01f) right = Vector3.right;
                var up = Vector3.Cross(d, right).normalized;
                float s = 1.5f + (float)rnd.NextDouble() * 3f;
                int b = verts.Count;
                verts.Add(c - right * s - up * s); verts.Add(c + right * s - up * s);
                verts.Add(c - right * s + up * s); verts.Add(c + right * s + up * s);
                uvs.Add(new Vector2(0, 0)); uvs.Add(new Vector2(1, 0)); uvs.Add(new Vector2(0, 1)); uvs.Add(new Vector2(1, 1));
                float br = 0.6f + (float)rnd.NextDouble() * 0.9f;
                var col = new Color(br, br, br * 1.05f, 1f);
                cols.Add(col); cols.Add(col); cols.Add(col); cols.Add(col);
                tris.AddRange(new[] { b, b + 2, b + 1, b + 1, b + 2, b + 3 });
            }
            var mesh = new Mesh { name = "EstrellasParque" };
            mesh.SetVertices(verts); mesh.SetUVs(0, uvs); mesh.SetColors(cols); mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            var go = new GameObject("Estrellas", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(_root, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            _stars = go.GetComponent<MeshRenderer>();
            _stars.sharedMaterial = mat;
            _stars.shadowCastingMode = ShadowCastingMode.Off;
            _stars.enabled = false;
        }

        private Renderer RingMountains(string name, float radius, float minH, float maxH, int seed, Material mat, bool snow)
        {
            const int seg = 160;
            var verts = new List<Vector3>();
            var cols = new List<Color>();
            var tris = new List<int>();
            var rnd = new System.Random(seed);
            float o1 = (float)rnd.NextDouble() * 50f, o2 = (float)rnd.NextDouble() * 50f;
            for (int i = 0; i <= seg; i++)
            {
                float k = i / (float)seg;
                float a = k * Mathf.PI * 2f;
                float n = Mathf.PerlinNoise(o1 + k * 9f, 0.4f) * 0.65f + Mathf.PerlinNoise(o2 + k * 30f, 0.8f) * 0.35f;
                if (snow) n += Mathf.Exp(-Mathf.Pow((k - 0.1f) * 14f, 2f)) * 0.6f;
                float h = Mathf.Lerp(minH, maxH, n);
                var d = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a));
                verts.Add(d * radius + Vector3.down * 20f);
                cols.Add(new Color(0.75f, 0.75f, 0.8f));
                verts.Add(d * radius + Vector3.up * h);
                float sk = snow ? Mathf.InverseLerp(maxH * 0.7f, maxH * 0.92f, h) : 0f;
                cols.Add(Color.Lerp(Color.white, new Color(2.2f, 2.2f, 2.3f), sk));
                if (i > 0)
                {
                    int b = verts.Count - 4;
                    tris.AddRange(new[] { b, b + 1, b + 2, b + 2, b + 1, b + 3 });
                }
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(verts); mesh.SetColors(cols); mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(_root, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return r;
        }

        private void Particles()
        {
            var add = Resources.Load<Material>("FX/Particula");
            var alpha = Resources.Load<Material>("FX/ParticulaAlpha");
            if (add == null || alpha == null) return;

            _fountain = MakePS("Pileta", alpha, new Vector3(0f, ParkModel.Loaded ? ParkModel.FountainTop : 2.3f, 0f), 1.2f, 4.5f, 0.18f, 1.3f, 60f);
            var fm = _fountain.main; fm.startColor = new Color(0.75f, 0.9f, 1f, 0.75f);
            var fs = _fountain.shape; fs.shapeType = ParticleSystemShapeType.Cone; fs.angle = 22f; fs.radius = 0.15f;
            _fountain.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);

            _butterflies = MakePS("Mariposas", add, new Vector3(0f, 1.5f, 0f), 7f, 0.6f, 0.22f, 0f, 3f);
            var bm = _butterflies.main;
            bm.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.85f, 0.2f), new Color(1f, 0.45f, 0.8f)) { mode = ParticleSystemGradientMode.TwoColors };
            var bs = _butterflies.shape; bs.shapeType = ParticleSystemShapeType.Box; bs.scale = new Vector3(40f, 2f, 40f);
            var bn = _butterflies.noise; bn.enabled = true; bn.strength = 1.5f; bn.frequency = 0.5f;

            _fireflies = MakePS("Luciernagas", add, new Vector3(0f, 1.2f, 0f), 6f, 0.3f, 0.16f, 0f, 0f);
            var ffm = _fireflies.main; ffm.startColor = new Color(0.8f, 1f, 0.45f, 1f);
            var ffs = _fireflies.shape; ffs.shapeType = ParticleSystemShapeType.Box; ffs.scale = new Vector3(44f, 3f, 44f);
            var ffn = _fireflies.noise; ffn.enabled = true; ffn.strength = 0.8f; ffn.frequency = 0.4f;

            _petals = MakePS("Petalos", alpha, new Vector3(0f, 9f, 0f), 7f, 0.4f, 0.12f, 0.05f, 4f);
            var pm = _petals.main; pm.startColor = new Color(1f, 0.6f, 0.75f, 0.9f);
            var ps = _petals.shape; ps.shapeType = ParticleSystemShapeType.Box; ps.scale = new Vector3(40f, 1f, 40f);
            var pn = _petals.noise; pn.enabled = true; pn.strength = 1f; pn.frequency = 0.3f;

            _growBurst = MakePS("Crecimiento", add, Vector3.zero, 1.2f, 4f, 0.25f, 0.2f, 0f);
            var gm = _growBurst.main;
            gm.startColor = new ParticleSystem.MinMaxGradient(new Color(0.6f, 1f, 0.4f), new Color(1f, 0.9f, 0.3f)) { mode = ParticleSystemGradientMode.TwoColors };
        }

        private ParticleSystem MakePS(string name, Material mat, Vector3 localPos, float life, float speed, float size, float gravity, float rate)
        {
            var go = new GameObject("FX_" + name);
            go.transform.SetParent(_root, false);
            go.transform.localPosition = localPos;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.loop = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(life * 0.6f, life);
            main.startSpeed = new ParticleSystem.MinMaxCurve(speed * 0.6f, speed);
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.6f, size);
            main.gravityModifier = gravity;
            main.maxParticles = 400;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.useUnscaledTime = true;
            var e = ps.emission; e.rateOverTime = rate;
            var col = ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.15f), new GradientAlphaKey(1f, 0.7f), new GradientAlphaKey(0f, 1f) });
            col.color = g;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            ps.Play();
            return ps;
        }
    }

    /// <summary>Marca una parcela para detectarla al hacer clic.</summary>
    public class PlotTag : MonoBehaviour
    {
        public int Index;
    }
}
