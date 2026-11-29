using UnityEngine;
using UnityEngine.Rendering;

namespace ViaLimpia.Park
{
    /// <summary>El puesto "Vivero" donde Piru compra las plantas (junto al arco de entrada).</summary>
    public static class ParkStall
    {
        public static readonly Vector3 Position = new Vector3(-4.4f, 0f, -28.6f);

        public static Transform Build(Transform root)
        {
            var stall = new GameObject("PuestoVivero").transform;
            stall.SetParent(root, false);
            stall.localPosition = Position;
            stall.localRotation = Quaternion.Euler(0f, 90f, 0f); // el mostrador mira al camino

            var lit = Resources.Load<Material>("FX/Poste");
            Material M(Color c)
            {
                var m = new Material(lit);
                m.SetColor("_BaseColor", c);
                m.SetFloat("_Smoothness", 0.15f);
                m.SetFloat("_Metallic", 0f);
                return m;
            }
            var wood = M(new Color(0.5f, 0.32f, 0.17f));
            var dark = M(new Color(0.3f, 0.19f, 0.11f));
            var green = M(new Color(0.12f, 0.55f, 0.28f));
            var cream = M(new Color(0.96f, 0.9f, 0.74f));
            var clay = M(new Color(0.75f, 0.36f, 0.2f));

            GameObject Box(string n, Vector3 pos, Vector3 size, Material mat, PrimitiveType type = PrimitiveType.Cube)
            {
                var go = GameObject.CreatePrimitive(type);
                go.name = n;
                Object.Destroy(go.GetComponent<Collider>());
                go.transform.SetParent(stall, false);
                go.transform.localPosition = pos;
                go.transform.localScale = size;
                var r = go.GetComponent<Renderer>();
                r.sharedMaterial = mat;
                r.shadowCastingMode = ShadowCastingMode.On;
                return go;
            }

            // Mostrador (el frente es +Z).
            Box("Mostrador", new Vector3(0f, 0.5f, 0.2f), new Vector3(3f, 1f, 0.8f), wood);
            Box("Tabla", new Vector3(0f, 1.04f, 0.22f), new Vector3(3.25f, 0.1f, 1f), dark);
            // Postes y techo a franjas.
            foreach (float x in new[] { -1.5f, 1.5f })
            {
                Box("PosteF", new Vector3(x, 1.4f, 0.55f), new Vector3(0.12f, 2.8f, 0.12f), dark);
                Box("PosteT", new Vector3(x, 1.55f, -0.8f), new Vector3(0.12f, 3.1f, 0.12f), dark);
            }
            for (int i = 0; i < 8; i++)
            {
                var strip = Box("Toldo", new Vector3(-1.575f + i * 0.45f, 2.98f, -0.1f), new Vector3(0.45f, 0.1f, 1.95f), i % 2 == 0 ? green : cream);
                strip.transform.localRotation = Quaternion.Euler(11f, 0f, 0f);
                Box("Faldon", new Vector3(-1.575f + i * 0.45f, 2.68f, 0.86f), new Vector3(0.43f, 0.22f, 0.05f), i % 2 == 0 ? green : cream);
            }
            // Letrero.
            Box("Letrero", new Vector3(0f, 0.55f, 0.63f), new Vector3(2.2f, 0.55f, 0.05f), cream);
            var text = new GameObject("Texto");
            text.transform.SetParent(stall, false);
            text.transform.localPosition = new Vector3(0f, 0.55f, 0.67f);
            text.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            var tm = text.AddComponent<TextMesh>();
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            tm.font = font;
            text.GetComponent<MeshRenderer>().sharedMaterial = font.material;
            tm.text = "VIVERO";
            tm.fontSize = 96;
            tm.characterSize = 0.045f;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.fontStyle = FontStyle.Bold;
            tm.color = new Color(0.08f, 0.4f, 0.18f);

            // Plantas de muestra sobre el mostrador y a los lados.
            var all = PlantSpecies.All;
            for (int i = 0; i < 4; i++)
                Pot(stall, new Vector3(-1.2f + i * 0.8f, 1.09f, 0.22f), all[(i * 2 + 1) % all.Length], 1, 0.8f, clay);
            Pot(stall, new Vector3(-2.15f, 0f, 0.3f), all[0], 2, 0.75f, clay);
            Pot(stall, new Vector3(2.15f, 0f, 0.3f), all[1], 2, 0.6f, clay);

            // Choques.
            for (int i = -2; i <= 2; i++)
            {
                var p = Position + stall.localRotation * new Vector3(i * 0.7f, 0f, 0f);
                ParkObstacles.Add(p.x, p.z, 0.75f);
            }
            return stall;
        }

        /// <summary>Maceta de barro con una planta (la muestra del puesto o la que carga Piru).</summary>
        public static Transform Pot(Transform parent, Vector3 localPos, PlantSpecies species, int stage, float size, Material clay)
        {
            var pot = new GameObject("Maceta_" + species.Id).transform;
            pot.SetParent(parent, false);
            pot.localPosition = localPos;
            pot.localScale = Vector3.one * size;
            var body = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Object.Destroy(body.GetComponent<Collider>());
            body.transform.SetParent(pot, false);
            body.transform.localPosition = new Vector3(0f, 0.18f, 0f);
            body.transform.localScale = new Vector3(0.42f, 0.18f, 0.42f);
            body.GetComponent<Renderer>().sharedMaterial = clay;

            var plant = TreeBuilder.Build(species, stage, 7);
            var sway = plant.GetComponent<TreeSway>();
            if (sway != null) Object.Destroy(sway);
            plant.transform.SetParent(pot, false);
            plant.transform.localPosition = new Vector3(0f, 0.34f, 0f);
            plant.transform.localScale = Vector3.one * (stage >= 2 ? 0.55f : 0.85f);
            foreach (var t in pot.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = ParkManager.ParkLayer;
            return pot;
        }
    }
}
