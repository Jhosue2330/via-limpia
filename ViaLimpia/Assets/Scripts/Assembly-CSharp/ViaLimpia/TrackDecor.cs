using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace ViaLimpia
{
    /// <summary>
    /// Decoración de cada tramo de vía: banderines de colores cruzando la vía (como en las fiestas
    /// de Huancayo) y faroles sobre los muros que se encienden de noche.
    /// Se agrega a cada LevelChunk y cambia al azar cada vez que el tramo se recicla.
    /// </summary>
    public class TrackDecor : MonoBehaviour
    {
        private static Material s_flagMat, s_bulbMat, s_poleMat;
        private static bool s_night;
        private static readonly Color[] FlagColors =
        {
            new Color(0.92f, 0.2f, 0.25f), new Color(1f, 0.82f, 0.15f), new Color(0.15f, 0.7f, 0.35f),
            new Color(0.2f, 0.5f, 0.95f), new Color(1f, 0.45f, 0.75f), new Color(1f, 0.55f, 0.1f), Color.white
        };

        private GameObject _banner;
        private readonly List<GameObject> _lamps = new List<GameObject>();

        public static void SetNight(bool night)
        {
            s_night = night;
            EnsureMaterials();
            if (s_bulbMat != null)
                s_bulbMat.SetColor("_Color", night ? new Color(3.2f, 2.6f, 1.6f) : new Color(1f, 0.96f, 0.85f));
        }

        private static void EnsureMaterials()
        {
            if (s_flagMat == null)
            {
                var m = Resources.Load<Material>("FX/Bandera");
                if (m != null) s_flagMat = new Material(m);
            }
            if (s_bulbMat == null)
            {
                var m = Resources.Load<Material>("FX/Foco");
                if (m != null) s_bulbMat = new Material(m);
            }
            if (s_poleMat == null) s_poleMat = Resources.Load<Material>("FX/Poste");
        }

        private void Awake()
        {
            EnsureMaterials();
            if (s_flagMat != null) _banner = BuildBanner();
            if (s_poleMat != null && s_bulbMat != null)
            {
                foreach (float side in new[] { -1f, 1f })
                    foreach (float z in new[] { 12f, 37f })
                        _lamps.Add(BuildLamp(side, z));
            }
        }

        public void Randomize()
        {
            if (_banner != null)
            {
                bool on = Random.value < 0.45f;
                _banner.SetActive(on);
                if (on) _banner.transform.localPosition = new Vector3(0f, 0f, Random.Range(6f, 44f));
            }
            bool lamps = Random.value < 0.8f;
            foreach (var l in _lamps) l.SetActive(lamps);
        }

        private GameObject BuildBanner()
        {
            var verts = new List<Vector3>();
            var cols = new List<Color>();
            var tris = new List<int>();
            const float halfSpan = 6.6f, top = 6.4f, sag = 0.9f;
            const int flags = 15;

            // Cuerda (cinta delgada).
            int seg = 24;
            for (int i = 0; i <= seg; i++)
            {
                float k = i / (float)seg;
                float x = Mathf.Lerp(-halfSpan, halfSpan, k);
                float y = top - sag * (1f - Mathf.Pow(2f * k - 1f, 2f));
                verts.Add(new Vector3(x, y + 0.03f, 0f)); cols.Add(new Color(0.25f, 0.2f, 0.18f));
                verts.Add(new Vector3(x, y - 0.03f, 0f)); cols.Add(new Color(0.25f, 0.2f, 0.18f));
                if (i > 0)
                {
                    int b = verts.Count - 4;
                    tris.Add(b); tris.Add(b + 2); tris.Add(b + 1);
                    tris.Add(b + 1); tris.Add(b + 2); tris.Add(b + 3);
                }
            }
            // Banderines triangulares.
            for (int i = 0; i < flags; i++)
            {
                float k = (i + 0.5f) / flags;
                float x = Mathf.Lerp(-halfSpan, halfSpan, k);
                float y = top - sag * (1f - Mathf.Pow(2f * k - 1f, 2f));
                Color c = FlagColors[i % FlagColors.Length];
                int b = verts.Count;
                verts.Add(new Vector3(x - 0.34f, y, 0f));
                verts.Add(new Vector3(x + 0.34f, y, 0f));
                verts.Add(new Vector3(x, y - 0.78f, 0.05f));
                cols.Add(c); cols.Add(c); cols.Add(c * 0.8f);
                tris.Add(b); tris.Add(b + 1); tris.Add(b + 2);
            }

            var mesh = new Mesh { name = "Banderines" };
            mesh.SetVertices(verts);
            mesh.SetColors(cols);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            var go = new GameObject("Banderines", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(transform, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = s_flagMat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            go.SetActive(false);
            return go;
        }

        private GameObject BuildLamp(float side, float z)
        {
            var root = new GameObject("Farol");
            root.transform.SetParent(transform, false);
            root.transform.localPosition = new Vector3(side * 6.5f, 0f, z);

            var pole = Prim(PrimitiveType.Cylinder, root.transform, new Vector3(0f, 3.6f, 0f), new Vector3(0.14f, 2.4f, 0.14f), s_poleMat);
            pole.name = "Poste";
            var arm = Prim(PrimitiveType.Cube, root.transform, new Vector3(-side * 0.7f, 5.95f, 0f), new Vector3(1.5f, 0.1f, 0.1f), s_poleMat);
            arm.name = "Brazo";
            var bulb = Prim(PrimitiveType.Sphere, root.transform, new Vector3(-side * 1.4f, 5.75f, 0f), new Vector3(0.42f, 0.32f, 0.42f), s_bulbMat);
            bulb.name = "Foco";
            return root;
        }

        private static GameObject Prim(PrimitiveType type, Transform parent, Vector3 pos, Vector3 scale, Material mat)
        {
            var go = GameObject.CreatePrimitive(type);
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }
    }
}
