using System.Collections;
using System.IO;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Player;
using SubwaySurfers.PowerUps;
using UnityEngine;

namespace ViaLimpia.Testing
{
    /// <summary>
    /// Toma capturas del juego (menú, niveles de día / atardecer / noche, jetpack, meta, victoria, pausa, mapa).
    /// Solo se usa desde el menú del editor "Vía Limpia > Capturas".
    /// </summary>
    public class CaptureDriver : MonoBehaviour
    {
        public static string OutputFolder = "Capturas";

        private static void God(bool on)
        {
            var f = typeof(PlayerController).GetField("_godMode",
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            f?.SetValue(PlayerController.Instance, on);
        }

        private IEnumerator Start()
        {
            Directory.CreateDirectory(OutputFolder);
            yield return new WaitForSecondsRealtime(1.5f);
            Capture("01_menu");

            var gm = GameManager.Instance;
            God(true);

            // Mañana (nivel 3): presentación y juego.
            gm.StartLevel(3);
            yield return new WaitForSecondsRealtime(1.2f);
            Capture("02_presentacion_nivel");
            yield return new WaitForSeconds(5f);
            Capture("03_dia");
            PowerUpManager.Instance.Activate(PowerUpType.CoinMagnet);
            yield return new WaitForSeconds(2.5f);
            Capture("04_dia_iman_combo");

            // Atardecer (nivel 15).
            gm.StartLevel(15);
            yield return new WaitForSeconds(6f);
            Capture("05_atardecer");
            PowerUpManager.Instance.Activate(PowerUpType.Jetpack);
            yield return new WaitForSeconds(2.5f);
            Capture("06_atardecer_jetpack");

            // Noche (nivel 19), hasta el nevado y los fuegos artificiales.
            gm.StartLevel(19);
            yield return new WaitForSeconds(6f);
            Capture("07_noche");
            gm.PauseGame();
            yield return new WaitForSecondsRealtime(0.4f);
            Capture("08_pausa_volumen");
            gm.ResumeGame();

            float t = 0f;
            while (gm.CurrentState == GameState.Playing && !LevelSpawner.Instance.HasArrived && t < 120f)
            {
                t += Time.unscaledDeltaTime;
                yield return null;
            }
            yield return new WaitForSecondsRealtime(1.0f);
            Capture("09_meta_camara_lenta");
            yield return new WaitForSecondsRealtime(2.2f);
            Capture("10_meta_fuegos_baile");
            t = 0f;
            while (gm.CurrentState != GameState.LevelComplete && t < 10f) { t += Time.unscaledDeltaTime; yield return null; }
            yield return new WaitForSecondsRealtime(2f);
            Capture("11_victoria");

            gm.GoToMap();
            yield return new WaitForSecondsRealtime(0.6f);
            Capture("12_menu_vuelta");
            SubwaySurfers.UI.UIManager.Instance.OpenMap();
            yield return new WaitForSecondsRealtime(0.5f);
            Capture("13_mapa");
            SubwaySurfers.UI.UIManager.Instance.CloseMap();

            // Mi Parque Wanka: plantar varias especies en distintas etapas.
            gm.AddTotalCoins(5000);
            ViaLimpia.Park.ParkSave.ResetAll();
            var all = ViaLimpia.Park.PlantSpecies.All;
            for (int i = 0; i < 12; i++)
            {
                var planted = ViaLimpia.Park.ParkSave.Plant(i, all[i % all.Length]);
                // Etapas variadas para mostrar el crecimiento.
                float k = (i % 5) / 4f;
                planted.bonusSeconds = planted.TotalSeconds * Mathf.Min(1f, k + 0.02f);
            }
            ViaLimpia.Park.ParkSave.Save();
            SubwaySurfers.UI.UIManager.Instance.OpenPark();
            yield return new WaitForSecondsRealtime(2.5f);
            CaptureCam("14_parque", ViaLimpia.Park.ParkManager.Instance);
            // Vista hacia la Catedral, al final de la avenida principal.
            var pm = ViaLimpia.Park.ParkManager.Instance;
            var flags = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
            typeof(ViaLimpia.Park.ParkManager).GetField("_yawT", flags).SetValue(pm, 0f);
            typeof(ViaLimpia.Park.ParkManager).GetField("_pitchT", flags).SetValue(pm, 12f);
            typeof(ViaLimpia.Park.ParkManager).GetField("_distT", flags).SetValue(pm, 30f);
            yield return new WaitForSecondsRealtime(2.5f);
            CaptureCam("14b_parque_catedral", pm);
            typeof(ViaLimpia.Park.ParkManager).GetField("_yawT", flags).SetValue(pm, 200f);
            typeof(ViaLimpia.Park.ParkManager).GetField("_pitchT", flags).SetValue(pm, 14f);
            yield return new WaitForSecondsRealtime(2.5f);
            CaptureCam("14c_parque_ciudad", pm);
            ViaLimpia.Park.ParkManager.Instance.SelectPlot(3);
            yield return new WaitForSecondsRealtime(2.5f);
            CaptureCam("15_parque_ficha", ViaLimpia.Park.ParkManager.Instance);
            ViaLimpia.Park.ParkManager.Instance.SelectPlot(7);
            yield return new WaitForSecondsRealtime(2.5f);
            CaptureCam("16_parque_puya", ViaLimpia.Park.ParkManager.Instance);
            ViaLimpia.Park.ParkManager.Instance.SelectPlot(-1);
            ViaLimpia.Park.ParkManager.Instance.CycleTime();   // día
            ViaLimpia.Park.ParkManager.Instance.CycleTime();   // atardecer
            yield return new WaitForSecondsRealtime(2f);
            CaptureCam("17_parque_atardecer", ViaLimpia.Park.ParkManager.Instance);
            ViaLimpia.Park.ParkManager.Instance.CycleTime();   // noche
            yield return new WaitForSecondsRealtime(2f);
            CaptureCam("18_parque_noche", ViaLimpia.Park.ParkManager.Instance);
            var openVivero = typeof(SubwaySurfers.UI.UIManager).GetMethod("OpenVivero", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            ViaLimpia.Park.ParkSave.Remove(ViaLimpia.Park.ParkSave.At(11));
            ViaLimpia.Park.ParkManager.Instance.RefreshAll(false);
            ViaLimpia.Park.ParkManager.Instance.SelectPlot(11);
            openVivero.Invoke(SubwaySurfers.UI.UIManager.Instance, null);
            yield return new WaitForSecondsRealtime(1f);
            CaptureCam("19_vivero", ViaLimpia.Park.ParkManager.Instance);
            SubwaySurfers.UI.UIManager.Instance.ClosePark();
            AutoTestDriver.Done = true;
        }

        private static void CaptureCam(string name, ViaLimpia.Park.ParkManager park)
        {
            var cam = park != null ? park.GetComponentInChildren<Camera>() : null;
            Capture(name, cam);
        }

        private static void Capture(string name) => Capture(name, null);

        private static void Capture(string name, Camera overrideCam)
        {
            var cam = overrideCam != null ? overrideCam : Camera.main;
            var canvas = GameObject.Find("UI_Canvas")?.GetComponent<Canvas>();
            if (cam == null) return;
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32);
            if (canvas != null)
            {
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = cam;
                canvas.planeDistance = 1f;
            }
            // En el menú la cámara no dibuja el mundo; para la captura debe ver la capa de la interfaz.
            int mask = cam.cullingMask;
            if (canvas != null) cam.cullingMask |= 1 << canvas.gameObject.layer;
            cam.targetTexture = rt;
            Canvas.ForceUpdateCanvases();
            cam.Render();
            cam.cullingMask = mask;
            RenderTexture.active = rt;
            var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            tex.Apply();
            File.WriteAllBytes(Path.Combine(OutputFolder, name + ".png"), tex.EncodeToPNG());
            RenderTexture.active = null;
            cam.targetTexture = null;
            if (canvas != null) canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            Destroy(tex);
            rt.Release();
            Debug.Log("[AUTOTEST] Captura " + name);
        }
    }
}
