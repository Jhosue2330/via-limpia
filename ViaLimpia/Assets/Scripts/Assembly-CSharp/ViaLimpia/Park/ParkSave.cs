using System;
using System.Collections.Generic;
using UnityEngine;

namespace ViaLimpia.Park
{
    /// <summary>Un árbol plantado en una parcela. Crece con el tiempo real (reloj del sistema, UTC).</summary>
    [Serializable]
    public class PlantedTree
    {
        public int plot;
        public string species;
        public long plantedUtc;      // segundos Unix
        public float bonusSeconds;   // adelanto por riego
        public long lastWaterUtc;
        public bool rewarded;        // ya dio su recompensa de árbol adulto

        public PlantSpecies Species => PlantSpecies.Find(species);

        public float TotalSeconds => (Species != null ? Species.GrowHours : 1f) * 3600f;

        public float Progress
        {
            get
            {
                double elapsed = ParkSave.Now - plantedUtc + bonusSeconds;
                return Mathf.Clamp01((float)(elapsed / TotalSeconds));
            }
        }

        /// <summary>0 semilla, 1 brote, 2 arbolito, 3 joven, 4 adulto.</summary>
        public int Stage
        {
            get
            {
                float p = Progress;
                if (p >= 1f) return 4;
                if (p >= 0.6f) return 3;
                if (p >= 0.3f) return 2;
                if (p >= 0.06f) return 1;
                return 0;
            }
        }

        public float SecondsLeft => Mathf.Max(0f, TotalSeconds * (1f - Progress));

        public bool CanWater => ParkSave.Now - lastWaterUtc >= ParkSave.WaterCooldownSeconds && Stage < 4;

        public float WaterCooldownLeft => Mathf.Max(0f, ParkSave.WaterCooldownSeconds - (ParkSave.Now - lastWaterUtc));
    }

    /// <summary>Guardado del parque en PlayerPrefs (JSON).</summary>
    public static class ParkSave
    {
        public const int PlotCount = 12;
        public const float WaterCooldownSeconds = 3600f;
        private const string Key = "VL_Parque";

        [Serializable]
        private class Data
        {
            public List<PlantedTree> trees = new List<PlantedTree>();
        }

        private static Data s_data;

        public static event Action OnChanged;

        public static long Now => DateTimeOffset.UtcNow.ToUnixTimeSeconds();

        public static List<PlantedTree> Trees
        {
            get { Load(); return s_data.trees; }
        }

        private static void Load()
        {
            if (s_data != null) return;
            string json = PlayerPrefs.GetString(Key, "");
            try { s_data = string.IsNullOrEmpty(json) ? new Data() : JsonUtility.FromJson<Data>(json); }
            catch { s_data = new Data(); }
            if (s_data == null) s_data = new Data();
            if (s_data.trees == null) s_data.trees = new List<PlantedTree>();
        }

        public static void Save()
        {
            Load();
            PlayerPrefs.SetString(Key, JsonUtility.ToJson(s_data));
            PlayerPrefs.Save();
            OnChanged?.Invoke();
        }

        public static PlantedTree At(int plot)
        {
            foreach (var t in Trees) if (t.plot == plot) return t;
            return null;
        }

        public static PlantedTree Plant(int plot, PlantSpecies species)
        {
            if (species == null || At(plot) != null) return null;
            var t = new PlantedTree
            {
                plot = plot,
                species = species.Id,
                plantedUtc = Now,
                lastWaterUtc = 0
            };
            Trees.Add(t);
            Save();
            return t;
        }

        /// <summary>Regar: adelanta el crecimiento un 12 % del total (una vez por hora).</summary>
        public static bool Water(PlantedTree t)
        {
            if (t == null || !t.CanWater) return false;
            t.bonusSeconds += t.TotalSeconds * 0.12f;
            t.lastWaterUtc = Now;
            Save();
            return true;
        }

        public static void Remove(PlantedTree t)
        {
            if (t == null) return;
            Trees.Remove(t);
            Save();
        }

        public static int AdultCount
        {
            get
            {
                int n = 0;
                foreach (var t in Trees) if (t.Stage >= 4) n++;
                return n;
            }
        }

        /// <summary>Solo para pruebas/demostración: adelanta el reloj de todos los árboles.</summary>
        public static void DebugAdvance(float hours)
        {
            foreach (var t in Trees) t.bonusSeconds += hours * 3600f;
            Save();
        }

        public static void ResetAll()
        {
            Load();
            s_data.trees.Clear();
            Save();
        }
    }
}
