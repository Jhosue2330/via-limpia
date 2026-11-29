using System.Collections.Generic;
using SubwaySurfers.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace ViaLimpia.Park
{
    /// <summary>
    /// Mi Parque Wanka modelado en Blender (Resources/Parque, generado con Tools/parque_a_unity.py):
    /// suelo, plaza, pileta, letras HUANCAYO, mobiliario, vegetación, calles, casas, edificios,
    /// vehículos y fondo andino. Cada malla viene una sola vez en el FBX de su atlas y
    /// parque_layout.json dice dónde va cada copia. Los materiales están horneados en texturas;
    /// las ventanas, focos y letras se encienden de noche.
    /// </summary>
    public static class ParkModel
    {
        [System.Serializable] private class Inst { public string m; public float[] p, f, u, s; }
        [System.Serializable] private class Grupo { public string atlas; public bool sombras; public Inst[] inst; }
        [System.Serializable] private class Luz { public string n; public float[] p; }
        [System.Serializable] private class Layout { public Grupo[] grupos; public Luz[] luces; }

        private static readonly Dictionary<string, Material> s_mats = new Dictionary<string, Material>();

        /// <summary>Posiciones (locales al parque) de los focos de los faroles del parque y de la avenida.</summary>
        public static readonly List<Vector3> ParkLamps = new List<Vector3>();
        public static readonly List<Vector3> StreetLamps = new List<Vector3>();
        /// <summary>Altura de la boca de la pileta (para el chorro de agua).</summary>
        public static float FountainTop = 2.3f;
        public static bool Loaded { get; private set; }

        public static bool Build(Transform root)
        {
            var txt = Resources.Load<TextAsset>("Parque/parque_layout");
            if (txt == null) return false;
            var layout = JsonUtility.FromJson<Layout>(txt.text);
            if (layout == null || layout.grupos == null) return false;

            ParkObstacles.Clear();
            var container = new GameObject("ParqueBlender").transform;
            container.SetParent(root, false);
            int count = 0;
            foreach (var g in layout.grupos)
            {
                var prefab = Resources.Load<GameObject>("Parque/" + g.atlas);
                if (prefab == null || g.inst == null) continue;
                var protos = new Dictionary<string, GameObject>();
                foreach (Transform t in prefab.transform) protos[t.name] = t.gameObject;
                var parent = new GameObject(g.atlas).transform;
                parent.SetParent(container, false);
                foreach (var i in g.inst)
                {
                    GameObject proto;
                    if (!protos.TryGetValue(i.m, out proto))
                    {
                        if (prefab.transform.childCount > 0) continue;
                        proto = prefab; // FBX con una sola malla: la raíz es la malla
                    }
                    var holder = new GameObject(i.m).transform;
                    holder.SetParent(parent, false);
                    holder.localPosition = V(i.p);
                    holder.localRotation = Quaternion.LookRotation(V(i.f), V(i.u));
                    holder.localScale = V(i.s);
                    var go = Object.Instantiate(proto, holder, false);
                    go.name = i.m;
                    // El importador ya convierte los ejes: la malla queda como en Blender (fachada hacia -Z).
                    go.transform.localPosition = Vector3.zero;
                    go.transform.localRotation = Quaternion.identity;
                    go.transform.localScale = Vector3.one;
                    foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        var mats = r.sharedMaterials;
                        for (int k = 0; k < mats.Length; k++) mats[k] = Mat(mats[k] != null ? mats[k].name : "PQ_" + g.atlas);
                        r.sharedMaterials = mats;
                        r.shadowCastingMode = g.sombras ? ShadowCastingMode.On : ShadowCastingMode.Off;
                        r.receiveShadows = true;
                    }
                    if (i.m == "Pileta_Colonial")
                    {
                        var b = go.GetComponentInChildren<MeshRenderer>().bounds;
                        FountainTop = b.max.y - root.position.y - 0.15f;
                    }
                    if (g.atlas == "mobiliario" || g.atlas == "vegetacion")
                        ParkObstacles.Register(i.m, holder.localPosition, holder.localRotation, holder.localScale);
                    count++;
                }
            }

            ParkLamps.Clear();
            StreetLamps.Clear();
            if (layout.luces != null)
                foreach (var l in layout.luces)
                {
                    if (l.n.StartsWith("Luz_Farol_Parque")) ParkLamps.Add(V(l.p));
                    else if (l.n.StartsWith("Luz_Farola_Avenida")) StreetLamps.Add(V(l.p));
                }
            Loaded = count > 0;
            SetTime(TimeOfDay.Dia);
            return Loaded;
        }

        private static Vector3 V(float[] a) => a != null && a.Length >= 3 ? new Vector3(a[0], a[1], a[2]) : Vector3.one;

        /// <summary>
        /// Material del juego para un material del FBX: "PQ_&lt;atlas&gt;" o "PQ_&lt;atlas&gt;__&lt;tipo&gt;"
        /// (tipo: Vidrio, Foco, Letras o Agua). Todos usan la textura horneada del atlas.
        /// </summary>
        public static Material Mat(string fbxName)
        {
            string n = fbxName.Replace(" (Instance)", "");
            if (s_mats.TryGetValue(n, out var m) && m != null) return m;
            string atlas = n.StartsWith("PQ_") ? n.Substring(3) : n;
            string kind = "";
            int k = atlas.IndexOf("__", System.StringComparison.Ordinal);
            if (k >= 0) { kind = atlas.Substring(k + 2); atlas = atlas.Substring(0, k); }

            bool emissive = kind == "Vidrio" || kind == "Foco" || kind == "Letras";
            var baseMat = Resources.Load<Material>(emissive ? "FX/Emisivo" : "FX/Poste");
            var tex = Resources.Load<Texture2D>("Parque/" + atlas);
            m = new Material(baseMat) { name = n };
            if (tex != null) m.SetTexture("_BaseMap", tex);
            m.SetColor("_BaseColor", Color.white);
            m.SetFloat("_Metallic", 0f);
            m.SetFloat("_Smoothness", kind == "Vidrio" ? 0.8f : kind == "Agua" ? 0.93f : kind == "Foco" ? 0.5f : 0.06f);
            if (emissive)
            {
                m.EnableKeyword("_EMISSION");
                m.SetTexture("_EmissionMap", kind == "Vidrio" ? Texture2D.whiteTexture : tex);
                m.SetColor("_EmissionColor", Color.black);
            }
            m.enableInstancing = true;
            s_mats[n] = m;
            return m;
        }

        /// <summary>Luces según la hora: ventanas y letras encendidas al atardecer y de noche; el fondo se tiñe.</summary>
        public static void SetTime(TimeOfDay t)
        {
            bool night = t == TimeOfDay.Noche;
            bool dusk = t == TimeOfDay.Atardecer || t == TimeOfDay.Amanecer;
            foreach (var kv in s_mats)
            {
                var m = kv.Value;
                if (m == null) continue;
                string n = kv.Key;
                if (n.EndsWith("__Vidrio"))
                    m.SetColor("_EmissionColor", night ? new Color(1.25f, 0.88f, 0.45f) : dusk ? new Color(0.55f, 0.38f, 0.18f) : Color.black);
                else if (n.EndsWith("__Foco"))
                    m.SetColor("_EmissionColor", night || dusk ? new Color(3.4f, 2.7f, 1.6f) : new Color(0.35f, 0.33f, 0.3f));
                else if (n.EndsWith("__Letras"))
                    m.SetColor("_EmissionColor", night ? new Color(1.6f, 1.45f, 1.1f) : dusk ? new Color(0.8f, 0.7f, 0.5f) : new Color(0.12f, 0.11f, 0.09f));
                else if (n == "PQ_fondo")
                {
                    Color c;
                    switch (t)
                    {
                        case TimeOfDay.Amanecer: c = new Color(0.95f, 0.85f, 0.92f); break;
                        case TimeOfDay.Atardecer: c = new Color(1f, 0.78f, 0.7f); break;
                        case TimeOfDay.Noche: c = new Color(0.45f, 0.5f, 0.7f); break;
                        default: c = Color.white; break;
                    }
                    m.SetColor("_BaseColor", c);
                }
            }
        }
    }
}
