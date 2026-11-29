using System.Collections.Generic;
using UnityEngine;

namespace ViaLimpia.Park
{
    /// <summary>
    /// Choques sencillos del parque (solo en el plano del suelo): círculos que Piru no puede atravesar.
    /// Las posiciones son locales al parque. Lo bajo (setos, rocas) se puede saltar.
    /// </summary>
    public static class ParkObstacles
    {
        public struct Circle
        {
            public float x, z, r, height;
        }

        public const float ParkRadius = 38f;   // el borde del parque, antes de la pista
        private static readonly List<Circle> s_fixed = new List<Circle>();

        public static void Clear() => s_fixed.Clear();

        public static void Add(float x, float z, float r, float height = 10f) =>
            s_fixed.Add(new Circle { x = x, z = z, r = r, height = height });

        /// <summary>Registra el choque de un objeto del parque según su nombre.</summary>
        public static void Register(string name, Vector3 p, Quaternion rot, Vector3 scale)
        {
            float k = Mathf.Max(scale.x, scale.z);
            if (name == "Pileta_Colonial") Add(p.x, p.z, 4.75f);
            else if (name.StartsWith("Farol_Parque")) Add(p.x, p.z, 0.35f);
            else if (name.StartsWith("Banca"))
            {
                var side = rot * Vector3.right * 0.7f;
                for (int i = -1; i <= 1; i++) Add(p.x + side.x * i, p.z + side.z * i, 0.45f, 1f);
            }
            else if (name.StartsWith("Tachos"))
            {
                var side = rot * Vector3.right * 0.7f;
                for (int i = -1; i <= 1; i++) Add(p.x + side.x * i, p.z + side.z * i, 0.45f);
            }
            else if (name.StartsWith("Arco"))
            {
                Add(p.x - 2.45f, p.z, 0.65f);
                Add(p.x + 2.45f, p.z, 0.65f);
            }
            else if (name.StartsWith("Letras"))
            {
                // Las letras forman un arco de radio 32 entre 25° y 65°.
                for (float a = 24f; a <= 66f; a += 1.5f)
                    Add(Mathf.Sin(a * Mathf.Deg2Rad) * 32f, Mathf.Cos(a * Mathf.Deg2Rad) * 32f, 0.75f);
            }
            else if (name.StartsWith("Seto")) Add(p.x, p.z, 0.75f * k, 0.8f);
            else if (name.StartsWith("Roca")) Add(p.x, p.z, 0.7f * k, 0.7f);
            else
            {
                int u = name.LastIndexOf('_');
                if (u > 0 && PlantSpecies.Find(name.Substring(0, u)) != null) Add(p.x, p.z, TreeRadius(name.Substring(0, u), 4) * k);
            }
        }

        public static float TreeRadius(string species, int stage)
        {
            if (stage < 2) return 0f;
            float r = species == "puya" ? 1.2f : 0.6f;
            return stage == 2 ? r * 0.5f : stage == 3 ? r * 0.8f : r;
        }

        /// <summary>Empuja la posición fuera de los obstáculos y la mantiene dentro del parque.</summary>
        public static Vector3 Resolve(Vector3 pos, float radius)
        {
            for (int pass = 0; pass < 2; pass++)
            {
                foreach (var c in s_fixed) Push(ref pos, radius, c.x, c.z, c.r, c.height);
                // Árboles que plantó el jugador (cambian con el tiempo).
                foreach (var t in ParkSave.Trees)
                {
                    float r = TreeRadius(t.species, t.Stage);
                    if (r <= 0f) continue;
                    var p = ParkManager.PlotPosition(t.plot);
                    Push(ref pos, radius, p.x, p.z, r, 10f);
                }
            }
            var flat = new Vector2(pos.x, pos.z);
            if (flat.magnitude > ParkRadius)
            {
                flat = flat.normalized * ParkRadius;
                pos.x = flat.x; pos.z = flat.y;
            }
            return pos;
        }

        private static void Push(ref Vector3 pos, float radius, float x, float z, float r, float height)
        {
            if (pos.y > height) return;
            float dx = pos.x - x, dz = pos.z - z;
            float min = r + radius;
            float d2 = dx * dx + dz * dz;
            if (d2 >= min * min) return;
            float d = Mathf.Sqrt(d2);
            if (d < 0.001f) { dx = 1f; dz = 0f; d = 1f; }
            pos.x = x + dx / d * min;
            pos.z = z + dz / d * min;
        }
    }
}
