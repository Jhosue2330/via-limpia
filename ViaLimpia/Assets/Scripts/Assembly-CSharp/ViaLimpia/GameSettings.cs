using System;
using UnityEngine;

namespace ViaLimpia
{
    /// <summary>
    /// Ajustes del jugador guardados en PlayerPrefs: volumen de música, volumen de efectos y calidad gráfica.
    /// </summary>
    public static class GameSettings
    {
        private const string KeyMusic = "VL_VolMusica";
        private const string KeySfx = "VL_VolEfectos";
        private const string KeyQuality = "VL_CalidadAlta";

        public static event Action OnChanged;

        public static float MusicVolume
        {
            get => PlayerPrefs.GetFloat(KeyMusic, 0.7f);
            set { PlayerPrefs.SetFloat(KeyMusic, Mathf.Clamp01(value)); PlayerPrefs.Save(); OnChanged?.Invoke(); }
        }

        public static float SfxVolume
        {
            get => PlayerPrefs.GetFloat(KeySfx, 0.85f);
            set { PlayerPrefs.SetFloat(KeySfx, Mathf.Clamp01(value)); PlayerPrefs.Save(); OnChanged?.Invoke(); }
        }

        /// <summary>Alta = post-procesado, sombras suaves y más partículas. Baja = más fluido en PCs lentas.</summary>
        public static bool HighQuality
        {
            get => PlayerPrefs.GetInt(KeyQuality, 1) == 1;
            set { PlayerPrefs.SetInt(KeyQuality, value ? 1 : 0); PlayerPrefs.Save(); OnChanged?.Invoke(); }
        }
    }
}
