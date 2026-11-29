using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace ViaLimpia.Park
{
    /// <summary>
    /// Construye por código los árboles del parque en estilo "low-poly" (facetas planas):
    /// cada especie tiene su silueta y crece en 5 etapas (semilla, brote, arbolito, joven, adulto).
    /// </summary>
    public static class TreeBuilder
    {
        private static Material s_base;
        private static readonly Dictionary<Color, Material> s_mats = new Dictionary<Color, Material>();
        private static Mesh s_blob;
        private static Mesh s_cyl, s_tip;

        public static int Layer = 14;

        // ------------------------------------------------------------------
        public static GameObject Build(PlantSpecies sp, int stage, int seed)
        {
            var model = BuildFromModel(sp, stage, seed);
            if (model != null) return model;

            var root = new GameObject(sp.Name + "_etapa" + stage);
            var rnd = new System.Random(seed * 31 + stage);
            if (stage == 0)
            {
                Seedling(root.transform, sp, rnd, 0.35f, false);
            }
            else if (stage == 1)
            {
                Seedling(root.transform, sp, rnd, 0.7f, true);
            }
            else
            {
                float size = stage == 2 ? 0.38f : stage == 3 ? 0.7f : 1f;
                bool flowers = stage == 4;
                var tree = new GameObject("Arbol").transform;
                tree.SetParent(root.transform, false);
                BuildShape(tree, sp, rnd, flowers);
                tree.localScale = Vector3.one * size;
                var sway = root.AddComponent<TreeSway>();
                sway.Target = tree;
                sway.Amount = sp.Shape == TreeShape.Roseta ? 0.6f : 1.6f;
                sway.Phase = (float)rnd.NextDouble() * 6f;
            }
            SetLayer(root, Layer);
            return root;
        }

        // ------------------------------------------------------------------
        // Modelos hechos en Blender (Resources/Arboles/<id>.fbx con hijos <id>_0 ... <id>_4).
        // Si falta el modelo, se usa el árbol procedural de abajo.
        private static readonly Dictionary<string, GameObject> s_models = new Dictionary<string, GameObject>();
        private static readonly Dictionary<Material, Material> s_remap = new Dictionary<Material, Material>();

        private static GameObject BuildFromModel(PlantSpecies sp, int stage, int seed)
        {
            if (!s_models.TryGetValue(sp.Id, out var prefab))
            {
                prefab = Resources.Load<GameObject>("Arboles/" + sp.Id);
                s_models[sp.Id] = prefab;
            }
            if (prefab == null) return null;
            var part = prefab.transform.Find(sp.Id + "_" + stage);
            if (part == null) return null;

            var rnd = new System.Random(seed * 31 + stage);
            var root = new GameObject(sp.Name + "_etapa" + stage);
            var tree = new GameObject("Arbol").transform;
            tree.SetParent(root.transform, false);
            var inst = Object.Instantiate(part.gameObject, tree, false);
            inst.name = part.name;
            inst.transform.localPosition = Vector3.zero;

            foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++) mats[i] = Remap(mats[i]);
                r.sharedMaterials = mats;
                r.shadowCastingMode = ShadowCastingMode.On;
            }
            // Pequeña variación para que dos árboles de la misma especie no sean idénticos.
            float s = 0.92f + (float)rnd.NextDouble() * 0.16f;
            tree.localScale = new Vector3(s, s * (0.95f + (float)rnd.NextDouble() * 0.1f), s);

            if (stage >= 2)
            {
                var sway = root.AddComponent<TreeSway>();
                sway.Target = tree;
                sway.Amount = sp.Shape == TreeShape.Roseta ? 0.5f : 1.3f;
                sway.Phase = (float)rnd.NextDouble() * 6f;
            }
            SetLayer(root, Layer);
            return root;
        }

        /// <summary>Los materiales del FBX se llaman Parte_RRGGBB: se cambian por el material Lit del juego con ese color.</summary>
        private static Material Remap(Material src)
        {
            if (src == null) return Mat(Color.gray);
            if (s_remap.TryGetValue(src, out var m) && m != null) return m;
            // Árboles del parque de Blender: textura horneada del atlas de vegetación.
            if (src.name.StartsWith("PQ_"))
            {
                m = ParkModel.Mat(src.name);
                s_remap[src] = m;
                return m;
            }
            Color c = src.HasProperty("_BaseColor") ? src.GetColor("_BaseColor") : Color.gray;
            string n = src.name.Replace(" (Instance)", "");
            int u = n.LastIndexOf('_');
            if (u >= 0 && n.Length - u - 1 >= 6 && ColorUtility.TryParseHtmlString("#" + n.Substring(u + 1, 6), out var parsed))
                c = parsed;
            m = Mat(c);
            s_remap[src] = m;
            return m;
        }

        private static void SetLayer(GameObject go, int layer)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }

        // ------------------------------------------------------------------
        // Semilla y brote
        private static void Seedling(Transform root, PlantSpecies sp, System.Random rnd, float h, bool more)
        {
            Blob(root, new Vector3(0f, 0.02f, 0f), new Vector3(0.7f, 0.18f, 0.7f), new Color(0.32f, 0.22f, 0.14f), rnd, 0.05f);
            Cyl(root, new Vector3(0f, h * 0.5f, 0f), new Vector3(0.04f, h * 0.5f, 0.04f), new Color(0.3f, 0.55f, 0.22f), Quaternion.identity);
            int leaves = more ? 5 : 2;
            for (int i = 0; i < leaves; i++)
            {
                float a = i * Mathf.PI * 2f / leaves + (float)rnd.NextDouble() * 0.4f;
                float y = h * (more ? 0.45f + 0.5f * i / leaves : 0.9f);
                var p = new Vector3(Mathf.Cos(a) * 0.13f, y, Mathf.Sin(a) * 0.13f);
                Blob(root, p, new Vector3(0.22f, 0.06f, 0.12f) * (more ? 1.3f : 1f), sp.Leaves * 1.15f, rnd, 0.02f,
                     Quaternion.Euler(0f, -a * Mathf.Rad2Deg, 20f));
            }
        }

        // ------------------------------------------------------------------
        private static void BuildShape(Transform t, PlantSpecies sp, System.Random rnd, bool flowers)
        {
            float H = sp.Height;
            switch (sp.Shape)
            {
                case TreeShape.Arbusto:
                {
                    for (int i = 0; i < 7; i++)
                    {
                        float a = i * 0.9f;
                        float r = i == 0 ? 0f : 0.45f;
                        var p = new Vector3(Mathf.Cos(a) * r, 0.55f + (i == 0 ? 0.45f : 0f) + (float)rnd.NextDouble() * 0.2f, Mathf.Sin(a) * r);
                        Blob(t, p, Vector3.one * (0.65f + (float)rnd.NextDouble() * 0.25f), Vary(sp.Leaves, rnd), rnd, 0.08f);
                    }
                    if (flowers) Flowers(t, sp, rnd, new Vector3(0f, 0.8f, 0f), 0.75f, 0.55f, 34, 0.13f, true);
                    break;
                }
                case TreeShape.Lloron:
                {
                    Trunk(t, sp, H * 0.45f, 0.18f, rnd, 2, 8f);
                    Blob(t, new Vector3(0f, H * 0.62f, 0f), new Vector3(2.6f, 1.4f, 2.6f), Vary(sp.Leaves, rnd), rnd, 0.1f);
                    for (int i = 0; i < 10; i++)
                    {
                        float a = i * Mathf.PI * 2f / 10f;
                        var p = new Vector3(Mathf.Cos(a) * 1.25f, H * 0.45f, Mathf.Sin(a) * 1.25f);
                        Blob(t, p, new Vector3(0.55f, 1.6f, 0.55f), Vary(sp.Leaves * 0.92f, rnd), rnd, 0.08f);
                    }
                    if (flowers) Flowers(t, sp, rnd, new Vector3(0f, H * 0.5f, 0f), 1.4f, 0.8f, 40, 0.09f, false);
                    break;
                }
                case TreeShape.Esbelto:
                {
                    Trunk(t, sp, H * 0.55f, 0.16f, rnd, 1, 2f);
                    for (int i = 0; i < 4; i++)
                    {
                        float k = i / 3f;
                        float w = Mathf.Lerp(1.7f, 0.7f, k);
                        Blob(t, new Vector3(0f, H * (0.4f + 0.17f * i), 0f), new Vector3(w, 1.25f, w), Vary(sp.Leaves, rnd), rnd, 0.08f);
                    }
                    if (flowers) Flowers(t, sp, rnd, new Vector3(0f, H * 0.6f, 0f), 0.9f, 1.4f, 16, 0.1f, false);
                    break;
                }
                case TreeShape.Redondo:
                {
                    Trunk(t, sp, H * 0.5f, 0.2f, rnd, 1, 4f);
                    Blob(t, new Vector3(0f, H * 0.68f, 0f), new Vector3(2.6f, 2.2f, 2.6f), Vary(sp.Leaves, rnd), rnd, 0.12f);
                    Blob(t, new Vector3(0.9f, H * 0.58f, 0.3f), new Vector3(1.4f, 1.2f, 1.4f), Vary(sp.Leaves, rnd), rnd, 0.1f);
                    Blob(t, new Vector3(-0.8f, H * 0.6f, -0.4f), new Vector3(1.3f, 1.1f, 1.3f), Vary(sp.Leaves, rnd), rnd, 0.1f);
                    if (flowers) Flowers(t, sp, rnd, new Vector3(0f, H * 0.68f, 0f), 1.3f, 1.1f, 30, 0.16f, false);
                    break;
                }
                case TreeShape.Denso:
                {
                    Trunk(t, sp, H * 0.35f, 0.2f, rnd, 1, 3f);
                    for (int i = 0; i < 9; i++)
                    {
                        var p = new Vector3(((float)rnd.NextDouble() - 0.5f) * 1.8f, H * (0.45f + (float)rnd.NextDouble() * 0.4f), ((float)rnd.NextDouble() - 0.5f) * 1.8f);
                        Blob(t, p, Vector3.one * (1.1f + (float)rnd.NextDouble() * 0.5f), Vary(sp.Leaves, rnd), rnd, 0.1f);
                    }
                    if (flowers) Flowers(t, sp, rnd, new Vector3(0f, H * 0.65f, 0f), 1.4f, 1.1f, 46, 0.09f, false);
                    break;
                }
                case TreeShape.Paraguas:
                {
                    Trunk(t, sp, H * 0.45f, 0.17f, rnd, 1, 3f);
                    for (int i = 0; i < 3; i++)
                    {
                        float a = i * 2.1f;
                        var dir = new Vector3(Mathf.Cos(a), 1.3f, Mathf.Sin(a)).normalized;
                        Cyl(t, new Vector3(0f, H * 0.45f, 0f) + dir * 0.6f, new Vector3(0.09f, 0.6f, 0.09f), sp.Trunk, Quaternion.FromToRotation(Vector3.up, dir));
                    }
                    Blob(t, new Vector3(0f, H * 0.72f, 0f), new Vector3(3.4f, 0.8f, 3.4f), Vary(sp.Leaves, rnd), rnd, 0.08f);
                    Blob(t, new Vector3(0.4f, H * 0.82f, -0.2f), new Vector3(2.2f, 0.6f, 2.2f), Vary(sp.Leaves * 1.08f, rnd), rnd, 0.08f);
                    if (flowers)
                    {
                        Flowers(t, sp, rnd, new Vector3(0f, H * 0.8f, 0f), 1.6f, 0.35f, 30, 0.12f, false);
                        var pods = new PlantSpecies { Flower = new Color(0.8f, 0.18f, 0.15f) };
                        Flowers(t, pods, rnd, new Vector3(0f, H * 0.66f, 0f), 1.5f, 0.2f, 18, 0.1f, true);
                    }
                    break;
                }
                case TreeShape.Retorcido:
                {
                    // Tronco retorcido de corteza rojiza que se descascara.
                    Vector3 p = Vector3.zero;
                    Vector3 dir = Vector3.up;
                    var tips = new List<Vector3>();
                    for (int i = 0; i < 4; i++)
                    {
                        dir = (dir + new Vector3(((float)rnd.NextDouble() - 0.5f) * 0.9f, 0.6f, ((float)rnd.NextDouble() - 0.5f) * 0.9f)).normalized;
                        float len = 0.8f;
                        Cyl(t, p + dir * len * 0.5f, new Vector3(0.22f - i * 0.03f, len * 0.5f, 0.22f - i * 0.03f), Vary(sp.Trunk, rnd), Quaternion.FromToRotation(Vector3.up, dir));
                        p += dir * len;
                        if (i >= 1)
                        {
                            var side = Vector3.Cross(dir, Vector3.up).normalized * (i % 2 == 0 ? 1f : -1f);
                            var bd = (dir + side * 0.9f).normalized;
                            Cyl(t, p + bd * 0.4f, new Vector3(0.08f, 0.4f, 0.08f), sp.Trunk, Quaternion.FromToRotation(Vector3.up, bd));
                            tips.Add(p + bd * 0.8f);
                        }
                    }
                    tips.Add(p);
                    foreach (var tip in tips) Blob(t, tip + Vector3.up * 0.2f, new Vector3(1.1f, 0.75f, 1.1f), Vary(sp.Leaves, rnd), rnd, 0.1f);
                    if (flowers) foreach (var tip in tips) Flowers(t, sp, rnd, tip + Vector3.up * 0.2f, 0.5f, 0.35f, 6, 0.08f, false);
                    break;
                }
                case TreeShape.Roseta:
                {
                    // Puya Raimondii: roseta de hojas en punta y, de adulta, la gran espiga floral.
                    for (int i = 0; i < 46; i++)
                    {
                        float a = i * 2.39996f;
                        float up = 15f + (float)rnd.NextDouble() * 55f;
                        var rot = Quaternion.Euler(0f, a * Mathf.Rad2Deg, 0f) * Quaternion.Euler(90f - up, 0f, 0f);
                        var piece = Cone(t, Vector3.zero, new Vector3(0.12f, 1.5f + (float)rnd.NextDouble() * 0.5f, 0.05f), Vary(sp.Leaves, rnd), rot);
                        piece.transform.localPosition = rot * Vector3.up * 0.7f + Vector3.up * 0.4f;
                    }
                    Blob(t, new Vector3(0f, 0.6f, 0f), new Vector3(1.2f, 1f, 1.2f), Vary(sp.Leaves * 0.85f, rnd), rnd, 0.05f);
                    if (flowers)
                    {
                        Cyl(t, new Vector3(0f, 2.2f, 0f), new Vector3(0.18f, 1.6f, 0.18f), new Color(0.4f, 0.45f, 0.3f), Quaternion.identity);
                        Blob(t, new Vector3(0f, 4.6f, 0f), new Vector3(1.1f, 4.6f, 1.1f), sp.Flower, rnd, 0.12f);
                        Flowers(t, sp, rnd, new Vector3(0f, 4.6f, 0f), 0.62f, 2.3f, 70, 0.12f, false);
                    }
                    break;
                }
            }
        }

        // ------------------------------------------------------------------
        private static void Trunk(Transform t, PlantSpecies sp, float h, float r, System.Random rnd, int segments, float bend)
        {
            Vector3 p = Vector3.zero;
            float seg = h / segments;
            for (int i = 0; i < segments; i++)
            {
                var rot = Quaternion.Euler(((float)rnd.NextDouble() - 0.5f) * bend, 0f, ((float)rnd.NextDouble() - 0.5f) * bend);
                Vector3 dir = rot * Vector3.up;
                float rr = r * (1f - i * 0.15f);
                Cyl(t, p + dir * seg * 0.5f, new Vector3(rr * 2f, seg * 0.5f, rr * 2f), sp.Trunk, rot);
                p += dir * seg;
            }
            // Raíces que asoman.
            for (int i = 0; i < 3; i++)
            {
                float a = i * 2.1f;
                var d = new Vector3(Mathf.Cos(a), 0.35f, Mathf.Sin(a)).normalized;
                Cyl(t, d * r * 1.6f + Vector3.up * 0.05f, new Vector3(r * 0.8f, r * 1.4f, r * 0.8f), sp.Trunk * 0.9f, Quaternion.FromToRotation(Vector3.up, d));
            }
        }

        private static void Flowers(Transform t, PlantSpecies sp, System.Random rnd, Vector3 center, float radius, float height, int count, float size, bool hanging)
        {
            for (int i = 0; i < count; i++)
            {
                var dir = Random3(rnd);
                dir.y *= height / Mathf.Max(radius, 0.01f);
                var p = center + Vector3.Scale(dir, new Vector3(radius, radius, radius));
                var s = hanging ? new Vector3(size * 0.8f, size * 1.6f, size * 0.8f) : Vector3.one * size;
                var f = Blob(t, p, s, Vary(sp.Flower, rnd, 0.06f), rnd, 0f);
                f.name = "Flor";
            }
        }

        private static Vector3 Random3(System.Random rnd)
        {
            float u = (float)rnd.NextDouble() * 2f - 1f;
            float a = (float)rnd.NextDouble() * Mathf.PI * 2f;
            float s = Mathf.Sqrt(1f - u * u);
            return new Vector3(Mathf.Cos(a) * s, u, Mathf.Sin(a) * s);
        }

        private static Color Vary(Color c, System.Random rnd, float amount = 0.08f)
        {
            float k = 1f + ((float)rnd.NextDouble() - 0.5f) * 2f * amount;
            return new Color(Mathf.Clamp01(c.r * k), Mathf.Clamp01(c.g * k), Mathf.Clamp01(c.b * k));
        }

        // ------------------------------------------------------------------
        // Piezas
        private static GameObject Piece(Transform parent, Mesh mesh, Vector3 pos, Vector3 scale, Color color, Quaternion rot)
        {
            var go = new GameObject("Pieza", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = rot;
            go.transform.localScale = scale;
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = Mat(color);
            r.shadowCastingMode = ShadowCastingMode.On;
            return go;
        }

        private static GameObject Blob(Transform parent, Vector3 pos, Vector3 scale, Color color, System.Random rnd, float jitter)
            => Blob(parent, pos, scale, color, rnd, jitter, Quaternion.Euler(0f, (float)rnd.NextDouble() * 360f, 0f));

        private static GameObject Blob(Transform parent, Vector3 pos, Vector3 scale, Color color, System.Random rnd, float jitter, Quaternion rot)
        {
            return Piece(parent, BlobMesh(), pos, scale, color, rot);
        }

        private static GameObject Cyl(Transform parent, Vector3 pos, Vector3 scale, Color color, Quaternion rot)
            => Piece(parent, ConeMesh(1f), pos, scale, color, rot);

        private static GameObject Cone(Transform parent, Vector3 pos, Vector3 scale, Color color, Quaternion rot)
            => Piece(parent, ConeMesh(0f), pos, scale, color, rot);

        private static Material Mat(Color c)
        {
            c.a = 1f;
            if (s_mats.TryGetValue(c, out var m) && m != null) return m;
            if (s_base == null) s_base = Resources.Load<Material>("FX/Poste");
            m = new Material(s_base);
            m.SetColor("_BaseColor", c);
            m.SetFloat("_Smoothness", 0.15f);
            m.SetFloat("_Metallic", 0f);
            m.enableInstancing = true;
            s_mats[c] = m;
            return m;
        }

        /// <summary>Icosfera de facetas planas (estilo low-poly) con pequeñas irregularidades.</summary>
        private static Mesh BlobMesh()
        {
            if (s_blob != null) return s_blob;
            float t = (1f + Mathf.Sqrt(5f)) / 2f;
            var v = new List<Vector3>
            {
                new Vector3(-1, t, 0), new Vector3(1, t, 0), new Vector3(-1, -t, 0), new Vector3(1, -t, 0),
                new Vector3(0, -1, t), new Vector3(0, 1, t), new Vector3(0, -1, -t), new Vector3(0, 1, -t),
                new Vector3(t, 0, -1), new Vector3(t, 0, 1), new Vector3(-t, 0, -1), new Vector3(-t, 0, 1)
            };
            int[] f =
            {
                0,11,5, 0,5,1, 0,1,7, 0,7,10, 0,10,11, 1,5,9, 5,11,4, 11,10,2, 10,7,6, 7,1,8,
                3,9,4, 3,4,2, 3,2,6, 3,6,8, 3,8,9, 4,9,5, 2,4,11, 6,2,10, 8,6,7, 9,8,1
            };
            // Una subdivisión para que sea redondeada pero aún facetada.
            var tris = new List<int>(f);
            var cache = new Dictionary<long, int>();
            int Mid(int a, int b)
            {
                long key = a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;
                if (cache.TryGetValue(key, out int i)) return i;
                v.Add((v[a] + v[b]) * 0.5f);
                cache[key] = v.Count - 1;
                return v.Count - 1;
            }
            var sub = new List<int>();
            for (int i = 0; i < tris.Count; i += 3)
            {
                int a = tris[i], b = tris[i + 1], c = tris[i + 2];
                int ab = Mid(a, b), bc = Mid(b, c), ca = Mid(c, a);
                sub.AddRange(new[] { a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca });
            }
            var rnd = new System.Random(5);
            for (int i = 0; i < v.Count; i++)
                v[i] = v[i].normalized * (0.5f * (0.9f + (float)rnd.NextDouble() * 0.2f));

            // Vértices separados por cara = sombreado plano.
            var fv = new Vector3[sub.Count];
            var ft = new int[sub.Count];
            for (int i = 0; i < sub.Count; i += 3)
            {
                Vector3 a = v[sub[i]], b = v[sub[i + 1]], c = v[sub[i + 2]];
                // Asegurar que cada cara mire hacia afuera.
                if (Vector3.Dot(Vector3.Cross(b - a, c - a), a + b + c) < 0f) { var tmp = b; b = c; c = tmp; }
                fv[i] = a; fv[i + 1] = b; fv[i + 2] = c;
                ft[i] = i; ft[i + 1] = i + 1; ft[i + 2] = i + 2;
            }
            s_blob = new Mesh { name = "BlobLowPoly", vertices = fv, triangles = ft };
            s_blob.RecalculateNormals();
            s_blob.RecalculateBounds();
            return s_blob;
        }

        /// <summary>Cilindro (top=1) o cono (top=0) de 8 lados, alto 2 y radio 0.5 (como el cilindro de Unity).</summary>
        private static Mesh ConeMesh(float top)
        {
            if (top > 0.5f && s_cyl != null) return s_cyl;
            if (top <= 0.5f && s_tip != null) return s_tip;
            const int sides = 8;
            var verts = new List<Vector3>();
            var tris = new List<int>();
            for (int i = 0; i < sides; i++)
            {
                float a0 = i * Mathf.PI * 2f / sides, a1 = (i + 1) * Mathf.PI * 2f / sides;
                var b0 = new Vector3(Mathf.Cos(a0) * 0.5f, -1f, Mathf.Sin(a0) * 0.5f);
                var b1 = new Vector3(Mathf.Cos(a1) * 0.5f, -1f, Mathf.Sin(a1) * 0.5f);
                var t0 = new Vector3(b0.x * top, 1f, b0.z * top);
                var t1 = new Vector3(b1.x * top, 1f, b1.z * top);
                int k = verts.Count;
                verts.AddRange(new[] { b0, t0, t1, b1 });
                tris.AddRange(new[] { k, k + 1, k + 2, k, k + 2, k + 3 });
                if (top > 0f)
                {
                    int c = verts.Count;
                    verts.AddRange(new[] { new Vector3(0f, 1f, 0f), t1, t0 });
                    tris.AddRange(new[] { c, c + 1, c + 2 });
                }
            }
            var mesh = new Mesh { name = top > 0.5f ? "Cil" : "Cono" };
            mesh.SetVertices(verts);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            if (top > 0.5f) s_cyl = mesh; else s_tip = mesh;
            return mesh;
        }
    }

    /// <summary>Balanceo suave por el viento.</summary>
    public class TreeSway : MonoBehaviour
    {
        public Transform Target;
        public float Amount = 1.5f;
        public float Phase;

        private void Update()
        {
            if (Target == null) return;
            float t = Time.unscaledTime + Phase;
            Target.localRotation = Quaternion.Euler(Mathf.Sin(t * 0.9f) * Amount, 0f, Mathf.Sin(t * 0.7f + 1.3f) * Amount);
        }
    }
}
