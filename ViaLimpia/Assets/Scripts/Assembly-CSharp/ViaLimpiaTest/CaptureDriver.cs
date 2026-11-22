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
            AutoTestDriver.Done = true;
        }

        private static void Capture(string name)
        {
            var cam = Camera.main;
            var canvas = GameObject.Find("UI_Canvas")?.GetComponent<Canvas>();
            if (cam == null) return;
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32);
            if (canvas != null)
            {
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = cam;
                canvas.planeDistance = 1f;
            }
            cam.targetTexture = rt;
            Canvas.ForceUpdateCanvases();
            cam.Render();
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
