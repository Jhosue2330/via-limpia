using System.Collections;
using System.IO;
using SubwaySurfers.Core;
using SubwaySurfers.PowerUps;
using UnityEngine;

namespace ViaLimpia.Testing
{
    /// <summary>
    /// Toma capturas del juego (menú, juego, jetpack, meta) para revisar cómo se ve.
    /// Solo se usa desde el menú del editor "Vía Limpia > Capturas".
    /// </summary>
    public class CaptureDriver : MonoBehaviour
    {
        public static string OutputFolder = "Capturas";

        private IEnumerator Start()
        {
            Directory.CreateDirectory(OutputFolder);
            yield return new WaitForSeconds(1.5f);
            Capture("01_menu");

            var gm = GameManager.Instance;
            var f = typeof(SubwaySurfers.Player.PlayerController).GetField("_godMode",
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            f?.SetValue(SubwaySurfers.Player.PlayerController.Instance, true);

            gm.StartLevel(4);
            yield return new WaitForSeconds(5f);
            Capture("02_juego");
            yield return new WaitForSeconds(4f);
            Capture("03_juego");
            PowerUpManager.Instance.Activate(PowerUpType.Jetpack);
            yield return new WaitForSeconds(3f);
            Capture("04_jetpack");

            float t = 0f;
            while (gm.CurrentState == GameState.Playing && !SubwaySurfers.Level.LevelSpawner.Instance.HasArrived && t < 90f)
            {
                t += Time.deltaTime;
                yield return null;
            }
            yield return new WaitForSeconds(1.2f);
            Capture("05a_meta_llegada");
            yield return new WaitForSeconds(2.6f);
            Capture("05_meta_baile");
            t = 0f;
            while (gm.CurrentState != GameState.LevelComplete && t < 10f) { t += Time.deltaTime; yield return null; }
            yield return new WaitForSecondsRealtime(2f);
            Capture("06_victoria");

            gm.GoToMap();
            yield return new WaitForSecondsRealtime(0.5f);
            SubwaySurfers.UI.UIManager.Instance.OpenMap();
            yield return new WaitForSecondsRealtime(0.5f);
            Capture("07_mapa");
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
