using UnityEngine;

namespace ViaLimpia
{
    /// <summary>
    /// Agrega las mejoras (ambiente, efectos, combos, espectáculo de victoria, cámara dinámica)
    /// al cargar la escena, sin tener que tocar la escena a mano.
    /// </summary>
    public static class WowBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (Object.FindFirstObjectByType<Atmosphere>() != null) return;
            var root = new GameObject("[Vía Limpia - Mejoras]");
            root.AddComponent<Atmosphere>();
            root.AddComponent<FXManager>();
            root.AddComponent<ComboSystem>();
            root.AddComponent<VictoryShow>();

            var cam = Camera.main;
            if (cam != null && cam.GetComponent<CameraJuice>() == null) cam.gameObject.AddComponent<CameraJuice>();
        }
    }
}
