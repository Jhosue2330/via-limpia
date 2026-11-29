using System.Collections.Generic;
using SubwaySurfers.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace ViaLimpia.Park
{
    /// <summary>
    /// La ciudad que rodea a Mi Parque Wanka (solo de fondo, no se recorre):
    ///  - Avenida circular con veredas y farolas.
    ///  - Anillo 1: las mismas casas de ladrillo del juego (las de las vías).
    ///  - Anillo 2: casas andinas de colores con techos de tejas a dos aguas.
    ///  - Anillo 3: edificios más altos de varios pisos.
    ///  - La Catedral de Huancayo al final de la avenida principal.
    /// De noche las ventanas se encienden al azar.
    /// </summary>
    public static class ParkCity
    {
        // Avenidas radiales que se dejan libres (grados) para dar profundidad.
        private static readonly float[] Avenues = { 0f, 90f, 180f, 270f };
        private const float AvenueHalfWidth = 7f;

        private static Material s_lit;
        private static readonly Dictionary<Color, Material> s_mats = new Dictionary<Color, Material>();

        public static Material WindowsLit;   // ventanas que se encienden de noche
        public static Material StreetBulbs;  // focos de las farolas de la avenida

        private static readonly Color[] Pastel =
        {
            new Color(0.95f, 0.82f, 0.45f), new Color(0.55f, 0.75f, 0.92f), new Color(0.95f, 0.62f, 0.55f),
            new Color(0.62f, 0.85f, 0.62f), new Color(0.98f, 0.95f, 0.88f), new Color(0.85f, 0.6f, 0.85f),
            new Color(0.98f, 0.72f, 0.35f), new Color(0.78f, 0.86f, 0.9f), new Color(0.9f, 0.45f, 0.35f)
        };

        public static void Build(Transform root)
        {
            s_lit = Resources.Load<Material>("FX/Poste");
            var fondo = Resources.Load<Material>("FX/Foco");
            WindowsLit = fondo != null ? new Material(fondo) : Mat(new Color(0.2f, 0.25f, 0.35f));
            StreetBulbs = fondo != null ? new Material(fondo) : Mat(Color.white);
            SetNight(false);

            var city = new GameObject("Ciudad").transform;
            city.SetParent(root, false);

            Streets(city);
            var rnd = new System.Random(2026);
            BrickHouses(city, rnd, 52f);
            AndeanHouses(city, rnd, 70f);
            TallBuildings(city, rnd, 98f);
            Cathedral(city, 98f);
        }

        /// <summary>Solo la Catedral (cuando la ciudad viene del modelo de Blender de Resources/Parque).</summary>
        public static void BuildCathedralOnly(Transform root)
        {
            s_lit = Resources.Load<Material>("FX/Poste");
            var city = new GameObject("Ciudad").transform;
            city.SetParent(root, false);
            Cathedral(city, 98f);
            SetNight(false);
        }

        /// <summary>De noche: ventanas encendidas y farolas brillantes.</summary>
        public static void SetNight(bool night)
        {
            if (WindowsLit != null) WindowsLit.SetColor("_Color", night ? new Color(1.45f, 1.05f, 0.5f) : new Color(0.16f, 0.22f, 0.32f));
            if (StreetBulbs != null) StreetBulbs.SetColor("_Color", night ? new Color(3.2f, 2.6f, 1.6f) : new Color(1f, 0.96f, 0.85f));
            // Catedral iluminada de noche (fachada cálida y vitrales encendidos).
            if (s_cathedralBody != null) s_cathedralBody.SetColor("_EmissionColor", night ? new Color(0.42f, 0.33f, 0.2f) : Color.black);
            if (s_cathedralGlass != null) s_cathedralGlass.SetColor("_EmissionColor", night ? new Color(1.5f, 1.0f, 0.45f) : Color.black);
        }

        // ------------------------------------------------------------------
        private static Material Mat(Color c, float smooth = 0.12f)
        {
            c.a = 1f;
            if (s_mats.TryGetValue(c, out var m) && m != null) return m;
            if (s_lit == null) s_lit = Resources.Load<Material>("FX/Poste");
            m = new Material(s_lit);
            m.SetColor("_BaseColor", c);
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_Metallic", 0f);
            m.enableInstancing = true;
            s_mats[c] = m;
            return m;
        }

        private static bool OnAvenue(float deg, float radius, float halfWidthMeters)
        {
            foreach (var a in Avenues)
            {
                float d = Mathf.Abs(Mathf.DeltaAngle(deg, a));
                float meters = d * Mathf.Deg2Rad * radius;
                if (meters < AvenueHalfWidth + halfWidthMeters) return true;
            }
            return false;
        }

        private static Transform Slot(Transform parent, string name, float deg, float radius)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent, false);
            var outDir = new Vector3(Mathf.Sin(deg * Mathf.Deg2Rad), 0f, Mathf.Cos(deg * Mathf.Deg2Rad));
            t.localPosition = outDir * radius;
            t.localRotation = Quaternion.LookRotation(-outDir); // la fachada (+Z) mira al parque
            return t;
        }

        private static GameObject Prim(PrimitiveType type, Transform parent, Vector3 pos, Vector3 scale, Material mat, Quaternion? rot = null)
        {
            var go = GameObject.CreatePrimitive(type);
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            if (rot.HasValue) go.transform.localRotation = rot.Value;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        // ------------------------------------------------------------------
        // Calles
        private static void Streets(Transform city)
        {
            RingMesh(city, "Avenida", 40f, 47f, 0.02f, Mat(new Color(0.22f, 0.22f, 0.24f), 0.35f));
            RingMesh(city, "LineaCentral", 43.35f, 43.65f, 0.03f, Mat(new Color(0.95f, 0.85f, 0.3f)));
            RingMesh(city, "VeredaInterior", 38.5f, 40f, 0.05f, Mat(new Color(0.7f, 0.68f, 0.64f)));
            RingMesh(city, "VeredaExterior", 47f, 49f, 0.05f, Mat(new Color(0.7f, 0.68f, 0.64f)));
            RingMesh(city, "SueloCiudad", 49f, 135f, 0.015f, Mat(new Color(0.55f, 0.53f, 0.5f)));

            // Avenidas radiales.
            foreach (var a in Avenues)
            {
                var rot = Quaternion.Euler(0f, a, 0f);
                var road = Prim(PrimitiveType.Cube, city, rot * new Vector3(0f, 0.025f, 86.75f), new Vector3(AvenueHalfWidth * 1.4f, 0.04f, 96.5f),
                    Mat(new Color(0.22f, 0.22f, 0.24f), 0.35f), rot);
                road.name = "AvenidaRadial";
            }

            // Farolas en la vereda exterior.
            var pole = Mat(new Color(0.18f, 0.19f, 0.22f), 0.4f);
            for (int i = 0; i < 24; i++)
            {
                float deg = i * 15f + 7.5f;
                var s = Slot(city, "Farola", deg, 48.2f);
                Prim(PrimitiveType.Cylinder, s, new Vector3(0f, 2.6f, 0f), new Vector3(0.12f, 2.6f, 0.12f), pole);
                Prim(PrimitiveType.Cube, s, new Vector3(0f, 5.15f, 0.6f), new Vector3(0.08f, 0.08f, 1.2f), pole);
                Prim(PrimitiveType.Sphere, s, new Vector3(0f, 5.0f, 1.15f), new Vector3(0.36f, 0.26f, 0.36f), StreetBulbs);
            }
        }

        private static void RingMesh(Transform parent, string name, float r0, float r1, float y, Material mat)
        {
            const int seg = 96;
            var verts = new List<Vector3>();
            var tris = new List<int>();
            for (int i = 0; i <= seg; i++)
            {
                float a = i * Mathf.PI * 2f / seg;
                var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                verts.Add(d * r0 + Vector3.up * y);
                verts.Add(d * r1 + Vector3.up * y);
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
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
        }

        // ------------------------------------------------------------------
        // Anillo 1: casas de ladrillo del juego.
        private static void BrickHouses(Transform city, System.Random rnd, float radius)
        {
            var templates = HouseTemplates();
            if (templates.Count == 0) { AndeanHouses(city, rnd, radius); return; }

            // Medir cada modelo (ancho y profundidad de la fachada).
            var widths = new float[templates.Count];
            var fronts = new float[templates.Count];
            for (int i = 0; i < templates.Count; i++)
            {
                var probe = Object.Instantiate(templates[i]);
                probe.transform.position = new Vector3(0f, -500f, 0f);
                probe.transform.rotation = Quaternion.identity;
                var b = Bounds(probe);
                widths[i] = Mathf.Max(3f, b.size.x);
                fronts[i] = b.max.z;
                Object.Destroy(probe);
            }

            float deg = 0f;
            while (deg < 360f)
            {
                int k = rnd.Next(templates.Count);
                float stepDeg = (widths[k] + 0.2f) / radius * Mathf.Rad2Deg;
                float center = deg + stepDeg * 0.5f;
                if (!OnAvenue(center, radius, widths[k] * 0.5f) && rnd.NextDouble() < 0.4)
                {
                    float w = Mathf.Min(widths[k], 9f);
                    AndeanHouse(city, rnd, center, radius, w, 2 + rnd.Next(2));
                }
                else if (!OnAvenue(center, radius, widths[k] * 0.5f))
                {
                    var slot = Slot(city, "CasaLadrillo", center, radius - fronts[k]);
                    // Ajuste: la fachada queda exactamente en el radio.
                    slot.localPosition = slot.localPosition.normalized * (radius + fronts[k]);
                    var house = Object.Instantiate(templates[k], slot);
                    house.transform.localPosition = Vector3.zero;
                    house.transform.localRotation = Quaternion.identity;
                    house.transform.localScale = Vector3.one;
                    house.SetActive(true);
                    foreach (var r in house.GetComponentsInChildren<Renderer>(true)) r.shadowCastingMode = ShadowCastingMode.Off;
                }
                deg += stepDeg;
            }
        }

        private static List<GameObject> HouseTemplates()
        {
            var list = new List<GameObject>();
            var names = new HashSet<string>();
            var prefab = ObjectPooler.Instance != null ? ObjectPooler.Instance.GetPrefab("LevelChunk") : null;
            if (prefab == null) return list;
            foreach (Transform slot in prefab.transform)
            {
                if (!slot.name.StartsWith("Casa_")) continue;
                foreach (Transform variant in slot)
                {
                    if (names.Contains(variant.name) || variant.GetComponentInChildren<Renderer>(true) == null) continue;
                    names.Add(variant.name);
                    list.Add(variant.gameObject);
                }
            }
            return list;
        }

        private static Bounds Bounds(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>(true);
            var b = new Bounds(go.transform.position, Vector3.zero);
            bool first = true;
            foreach (var r in rs)
            {
                if (first) { b = r.bounds; first = false; }
                else b.Encapsulate(r.bounds);
            }
            b.center -= go.transform.position;
            return b;
        }

        // ------------------------------------------------------------------
        // Anillo 2: casas andinas de colores con techo de tejas.
        private static void AndeanHouses(Transform city, System.Random rnd, float radius)
        {
            float deg = 2f;
            while (deg < 360f)
            {
                float w = 6f + (float)rnd.NextDouble() * 4f;
                float stepDeg = (w + 0.6f) / radius * Mathf.Rad2Deg;
                float center = deg + stepDeg * 0.5f;
                if (!OnAvenue(center, radius, w * 0.5f))
                    AndeanHouse(city, rnd, center, radius, w, 3 + rnd.Next(2));
                deg += stepDeg;
            }
        }

        private static void AndeanHouse(Transform city, System.Random rnd, float center, float radius, float w, int floors)
        {
            var roofColors = new[] { new Color(0.68f, 0.26f, 0.16f), new Color(0.6f, 0.22f, 0.14f), new Color(0.75f, 0.34f, 0.2f) };
                {
                    float h = floors * 3f;
                    float d = 7f;
                    var s = Slot(city, "CasaAndina", center, radius + d * 0.5f);
                    var wall = Pastel[rnd.Next(Pastel.Length)];
                    Prim(PrimitiveType.Cube, s, new Vector3(0f, h * 0.5f, 0f), new Vector3(w, h, d), Mat(wall));
                    // Zócalo y cornisa.
                    Prim(PrimitiveType.Cube, s, new Vector3(0f, 0.4f, d * 0.5f + 0.02f), new Vector3(w, 0.8f, 0.06f), Mat(wall * 0.7f));
                    Prim(PrimitiveType.Cube, s, new Vector3(0f, h + 0.1f, 0f), new Vector3(w + 0.3f, 0.2f, d + 0.3f), Mat(new Color(0.95f, 0.93f, 0.88f)));
                    // Techo de tejas a dos aguas (cumbrera paralela a la fachada).
                    var roof = GabledRoof(s, w + 0.8f, d + 1f, 1.8f + (float)rnd.NextDouble() * 0.8f, Mat(roofColors[rnd.Next(roofColors.Length)], 0.2f));
                    roof.transform.localPosition = new Vector3(0f, h + 0.2f, 0f);
                    // Ventanas y puerta en la fachada (z = d/2), con balcón a veces.
                    Windows(s, w, h, d * 0.5f + 0.03f, floors, rnd, true);
                    if (rnd.NextDouble() < 0.5)
                        Prim(PrimitiveType.Cube, s, new Vector3(0f, 3.2f, d * 0.5f + 0.5f), new Vector3(Mathf.Min(3f, w - 1f), 0.12f, 1f), Mat(new Color(0.42f, 0.28f, 0.16f)));
                }
        }

        // ------------------------------------------------------------------
        // Anillo 3: edificios altos.
        private static void TallBuildings(Transform city, System.Random rnd, float radius)
        {
            float deg = 5f;
            var tones = new[]
            {
                new Color(0.88f, 0.86f, 0.8f), new Color(0.75f, 0.78f, 0.82f), new Color(0.92f, 0.8f, 0.62f),
                new Color(0.7f, 0.62f, 0.55f), new Color(0.82f, 0.88f, 0.9f), new Color(0.95f, 0.9f, 0.78f)
            };
            while (deg < 360f)
            {
                float w = 9f + (float)rnd.NextDouble() * 7f;
                float stepDeg = (w + 2f) / radius * Mathf.Rad2Deg;
                float center = deg + stepDeg * 0.5f;
                bool nearCathedral = Mathf.Abs(Mathf.DeltaAngle(center, 0f)) < 22f;
                if (!OnAvenue(center, radius, w * 0.5f) && !nearCathedral)
                {
                    int floors = 4 + rnd.Next(5);
                    float h = floors * 3.1f;
                    float d = 10f;
                    var s = Slot(city, "Edificio", center, radius + d * 0.5f);
                    var tone = tones[rnd.Next(tones.Length)];
                    Prim(PrimitiveType.Cube, s, new Vector3(0f, h * 0.5f, 0f), new Vector3(w, h, d), Mat(tone));
                    Prim(PrimitiveType.Cube, s, new Vector3(0f, h + 0.25f, 0f), new Vector3(w + 0.4f, 0.5f, d + 0.4f), Mat(tone * 0.85f));
                    // Tanque de agua en la azotea (típico).
                    if (rnd.NextDouble() < 0.6)
                        Prim(PrimitiveType.Cylinder, s, new Vector3(w * 0.2f, h + 1.4f, 0f), new Vector3(1.6f, 0.9f, 1.6f), Mat(new Color(0.15f, 0.3f, 0.55f)));
                    Windows(s, w, h, d * 0.5f + 0.03f, floors, rnd, false);
                }
                deg += stepDeg;
            }
        }

        // ------------------------------------------------------------------
        // Catedral de Huancayo modelada en Blender (Resources/Catedral): escala real,
        // materiales horneados en una textura. Si no está, se usa la versión estilizada de abajo.
        private static Material s_cathedralBody, s_cathedralGlass;

        private static bool CathedralModel(Transform city, float radius)
        {
            var prefab = Resources.Load<GameObject>("Catedral/catedral");
            var tex = Resources.Load<Texture2D>("Catedral/catedral_color");
            if (prefab == null || tex == null || s_lit == null) return false;

            var s = Slot(city, "CatedralHuancayo", 0f, radius);
            var go = Object.Instantiate(prefab, s, false);
            go.name = "CatedralBlender";
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;

            // Material Lit con emisión (FX/Emisivo) para que la variante con _EMISSION se incluya en el build.
            var emisivo = Resources.Load<Material>("FX/Emisivo");
            s_cathedralBody = new Material(emisivo != null ? emisivo : s_lit) { name = "CatedralHorneada" };
            s_cathedralBody.SetTexture("_BaseMap", tex);
            s_cathedralBody.SetColor("_BaseColor", Color.white);
            s_cathedralBody.SetFloat("_Smoothness", 0.12f);
            s_cathedralBody.SetFloat("_Metallic", 0f);
            s_cathedralBody.SetTexture("_EmissionMap", tex);
            s_cathedralBody.EnableKeyword("_EMISSION");
            s_cathedralGlass = new Material(s_cathedralBody) { name = "CatedralVitrales" };
            s_cathedralGlass.SetFloat("_Smoothness", 0.7f);
            s_cathedralGlass.SetTexture("_EmissionMap", Texture2D.whiteTexture);

            var bounds = new Bounds();
            bool first = true;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                    mats[i] = mats[i] != null && mats[i].name.StartsWith("Vidrio") ? s_cathedralGlass : s_cathedralBody;
                r.sharedMaterials = mats;
                r.shadowCastingMode = ShadowCastingMode.Off; // como el resto de la ciudad de fondo
                if (first) { bounds = r.bounds; first = false; } else bounds.Encapsulate(r.bounds);
            }
            // La fachada está en el origen del modelo: la nave debe quedar detrás, lejos del parque.
            if (s.InverseTransformPoint(bounds.center).z > 0f)
                go.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            return true;
        }

        // Catedral de Huancayo (estilizada): nave, dos torres con cúpula y cruces.
        private static void Cathedral(Transform city, float radius)
        {
            if (CathedralModel(city, radius)) return;
            var s = Slot(city, "CatedralHuancayo", 0f, radius + 14f);
            var cream = Mat(new Color(0.93f, 0.87f, 0.74f));
            var trim = Mat(new Color(0.98f, 0.96f, 0.9f));
            var dome = Mat(new Color(0.55f, 0.62f, 0.68f), 0.4f);
            var dark = Mat(new Color(0.25f, 0.18f, 0.14f));

            // Nave principal.
            Prim(PrimitiveType.Cube, s, new Vector3(0f, 8f, -2f), new Vector3(18f, 16f, 28f), cream);
            var nave = GabledRoof(s, 18.6f, 28.6f, 4f, Mat(new Color(0.62f, 0.3f, 0.2f), 0.2f));
            nave.transform.localPosition = new Vector3(0f, 16f, -2f);
            nave.transform.localRotation = Quaternion.Euler(0f, 90f, 0f);
            // Frontis con frontón triangular y puerta.
            Prim(PrimitiveType.Cube, s, new Vector3(0f, 9f, 12.3f), new Vector3(12f, 18f, 1.2f), trim);
            var pediment = GabledRoof(s, 12.4f, 1.2f, 3.5f, trim);
            pediment.transform.localPosition = new Vector3(0f, 18f, 12.3f);
            Prim(PrimitiveType.Cube, s, new Vector3(0f, 3.2f, 12.95f), new Vector3(3.4f, 6.4f, 0.1f), dark);
            Prim(PrimitiveType.Cylinder, s, new Vector3(0f, 12.5f, 12.95f), new Vector3(2.2f, 0.05f, 2.2f), dark, Quaternion.Euler(90f, 0f, 0f));

            // Dos torres con campanario, cúpula y cruz.
            foreach (float x in new[] { -8.5f, 8.5f })
            {
                Prim(PrimitiveType.Cube, s, new Vector3(x, 12f, 11f), new Vector3(5.2f, 24f, 5.2f), cream);
                Prim(PrimitiveType.Cube, s, new Vector3(x, 24.4f, 11f), new Vector3(5.8f, 0.8f, 5.8f), trim);
                Prim(PrimitiveType.Cube, s, new Vector3(x, 27f, 11f), new Vector3(4.2f, 4.4f, 4.2f), cream);
                Prim(PrimitiveType.Cube, s, new Vector3(x, 27f, 13.12f), new Vector3(1.6f, 2.6f, 0.1f), dark); // ventana del campanario
                Prim(PrimitiveType.Sphere, s, new Vector3(x, 29.6f, 11f), new Vector3(4.2f, 3.4f, 4.2f), dome);
                Prim(PrimitiveType.Cube, s, new Vector3(x, 32.6f, 11f), new Vector3(0.25f, 2f, 0.25f), trim);
                Prim(PrimitiveType.Cube, s, new Vector3(x, 33f, 11f), new Vector3(1.1f, 0.25f, 0.25f), trim);
                Windows(s, 5.2f, 22f, 13.62f, 5, new System.Random((int)(x * 10)), false, x, 0.6f);
            }
            // Cúpula central.
            Prim(PrimitiveType.Cylinder, s, new Vector3(0f, 21f, -6f), new Vector3(6f, 2.5f, 6f), cream);
            Prim(PrimitiveType.Sphere, s, new Vector3(0f, 24f, -6f), new Vector3(6f, 5f, 6f), dome);
            Prim(PrimitiveType.Cube, s, new Vector3(0f, 27.4f, -6f), new Vector3(0.25f, 2f, 0.25f), trim);
            Prim(PrimitiveType.Cube, s, new Vector3(0f, 27.8f, -6f), new Vector3(1.1f, 0.25f, 0.25f), trim);
            // Atrio con escalinata.
            Prim(PrimitiveType.Cube, s, new Vector3(0f, 0.3f, 16f), new Vector3(22f, 0.6f, 6f), Mat(new Color(0.72f, 0.7f, 0.66f)));
        }

        // ------------------------------------------------------------------
        /// <summary>Techo a dos aguas (prisma triangular). Cumbrera a lo largo del eje X.</summary>
        private static GameObject GabledRoof(Transform parent, float width, float depth, float height, Material mat)
        {
            float hw = width * 0.5f, hd = depth * 0.5f;
            var v = new[]
            {
                // Faldón delantero
                new Vector3(-hw, 0f, hd), new Vector3(hw, 0f, hd), new Vector3(hw, height, 0f), new Vector3(-hw, height, 0f),
                // Faldón trasero
                new Vector3(hw, 0f, -hd), new Vector3(-hw, 0f, -hd), new Vector3(-hw, height, 0f), new Vector3(hw, height, 0f),
                // Hastiales
                new Vector3(-hw, 0f, -hd), new Vector3(-hw, 0f, hd), new Vector3(-hw, height, 0f),
                new Vector3(hw, 0f, hd), new Vector3(hw, 0f, -hd), new Vector3(hw, height, 0f)
            };
            var t = new[] { 0, 2, 1, 0, 3, 2, 4, 6, 5, 4, 7, 6, 8, 10, 9, 11, 13, 12 };
            // Vértices separados = sombreado plano.
            var fv = new Vector3[t.Length];
            var ft = new int[t.Length];
            for (int i = 0; i < t.Length; i++) { fv[i] = v[t[i]]; ft[i] = i; }
            var mesh = new Mesh { name = "TechoDosAguas", vertices = fv, triangles = ft };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            var go = new GameObject("Techo", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        /// <summary>
        /// Ventanas de la fachada en una sola malla. Algunas usan el material que se enciende de noche;
        /// las demás quedan apagadas (así la ciudad se ve viva y no uniforme).
        /// </summary>
        private static void Windows(Transform parent, float w, float h, float z, int floors, System.Random rnd, bool door,
                                    float offsetX = 0f, float scale = 1f)
        {
            var lit = new List<Vector3>();
            var off = new List<Vector3>();
            int cols = Mathf.Max(1, Mathf.FloorToInt(w / 2.2f));
            float colW = w / cols;
            float floorH = h / floors;
            for (int f = 0; f < floors; f++)
            {
                for (int c = 0; c < cols; c++)
                {
                    if (door && f == 0 && c == cols / 2) continue;
                    float cx = offsetX - w * 0.5f + colW * (c + 0.5f);
                    float cy = floorH * (f + 0.55f);
                    float ww = colW * 0.26f * scale, wh = floorH * 0.3f * scale;
                    var target = rnd.NextDouble() < 0.4 ? lit : off;
                    target.Add(new Vector3(cx - ww, cy - wh, z)); target.Add(new Vector3(cx + ww, cy - wh, z));
                    target.Add(new Vector3(cx - ww, cy + wh, z)); target.Add(new Vector3(cx + ww, cy + wh, z));
                }
            }
            if (lit.Count > 0) QuadMesh(parent, "VentanasLuz", lit, WindowsLit);
            if (off.Count > 0) QuadMesh(parent, "Ventanas", off, Mat(new Color(0.14f, 0.18f, 0.26f), 0.7f));
            if (door) QuadMesh(parent, "Puerta", new List<Vector3>
            {
                new Vector3(offsetX - 0.8f, 0f, z), new Vector3(offsetX + 0.8f, 0f, z),
                new Vector3(offsetX - 0.8f, 2.4f, z), new Vector3(offsetX + 0.8f, 2.4f, z)
            }, Mat(new Color(0.36f, 0.22f, 0.12f)));
        }

        private static void QuadMesh(Transform parent, string name, List<Vector3> corners, Material mat)
        {
            var tris = new List<int>();
            var uvs = new List<Vector2>();
            for (int i = 0; i < corners.Count; i += 4)
            {
                tris.AddRange(new[] { i, i + 1, i + 2, i + 1, i + 3, i + 2 }); // cara hacia +Z (el parque)
                uvs.Add(new Vector2(0, 0)); uvs.Add(new Vector2(1, 0)); uvs.Add(new Vector2(0, 1)); uvs.Add(new Vector2(1, 1));
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(corners);
            mesh.SetUVs(0, uvs);
            var cols = new Color[corners.Count];
            for (int i = 0; i < cols.Length; i++) cols[i] = Color.white;
            mesh.colors = cols;
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
        }
    }
}
