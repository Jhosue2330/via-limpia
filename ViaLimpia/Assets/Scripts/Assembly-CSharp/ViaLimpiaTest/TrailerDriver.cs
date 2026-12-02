using System;
using System.Collections;
using System.IO;
using System.Linq;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Pickups;
using SubwaySurfers.Player;
using SubwaySurfers.PowerUps;
using SubwaySurfers.UI;
using UnityEngine;
using ViaLimpia.Park;

namespace ViaLimpia.Testing
{
    /// <summary>
    /// Graba las tomas del tráiler a 1920x1080 y 30 cuadros por segundo (una carpeta por toma).
    /// Solo se usa en batchmode con ViaLimpiaAutoTest.TrailerBatch; no afecta al juego.
    /// </summary>
    public class TrailerDriver : MonoBehaviour
    {
        private const int Fps = 30;
        private const System.Reflection.BindingFlags Hidden =
            System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;

        private RenderTexture _rt;
        private Texture2D _tex;
        private ParkManager _pm;
        private Camera _cam;
        private static readonly Vector3 Origin = new Vector3(5000f, 0f, 0f);

        // ------------------------------------------------------------------
        private IEnumerator Record(string name, float seconds, Func<Camera> camera, bool ui, Action<float, float> step = null)
        {
            // TRAILER_SOLO="toma,toma" vuelve a grabar solo esas tomas.
            string only = Environment.GetEnvironmentVariable("TRAILER_SOLO");
            bool grab = string.IsNullOrEmpty(only) || only.Split(',').Contains(name);
            string dir = Path.Combine(CaptureDriver.OutputFolder, name);
            if (!grab)
            {
                Time.captureFramerate = Fps;
                for (int f = 0; f < Mathf.RoundToInt(seconds * Fps); f++)
                {
                    step?.Invoke(f / (float)Fps, f / (seconds * Fps));
                    yield return null;
                }
                Time.captureFramerate = 0;
                yield break;
            }
            if (Directory.Exists(dir)) Directory.Delete(dir, true);
            Directory.CreateDirectory(dir);
            int total = Mathf.RoundToInt(seconds * Fps);
            Time.captureFramerate = Fps;
            for (int f = 0; f < total; f++)
            {
                float t = f / (float)Fps;
                step?.Invoke(t, t / seconds);
                yield return null;
                var cam = camera();
                step?.Invoke(t, t / seconds);   // vuelve a fijar la cámara después de los Update
                Grab(cam, ui, Path.Combine(dir, f.ToString("0000") + ".jpg"));
            }
            Time.captureFramerate = 0;
            Debug.Log("[TRAILER] toma " + name + " (" + total + " cuadros)");
        }

        private void Grab(Camera cam, bool ui, string path)
        {
            var canvas = GameObject.Find("UI_Canvas")?.GetComponent<Canvas>();
            int mask = cam.cullingMask;
            if (canvas != null && ui)
            {
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = cam;
                canvas.planeDistance = 1f;
                cam.cullingMask |= 1 << canvas.gameObject.layer;
            }
            if (canvas != null) canvas.enabled = ui;
            var previous = cam.targetTexture;
            cam.targetTexture = _rt;
            Canvas.ForceUpdateCanvases();
            cam.Render();
            cam.cullingMask = mask;
            RenderTexture.active = _rt;
            _tex.ReadPixels(new Rect(0, 0, _rt.width, _rt.height), 0, 0);
            _tex.Apply();
            File.WriteAllBytes(path, _tex.EncodeToJPG(93));
            RenderTexture.active = null;
            cam.targetTexture = previous;
            if (canvas != null) { canvas.renderMode = RenderMode.ScreenSpaceOverlay; canvas.enabled = true; }
        }

        // ------------------------------------------------------------------
        private static void God()
        {
            typeof(PlayerController).GetField("_godMode", Hidden)?.SetValue(PlayerController.Instance, true);
        }

        private float _cooldown;

        /// <summary>Piru juega solo: esquiva obstáculos y busca la basura.</summary>
        private void Bot()
        {
            var sp = LevelSpawner.Instance;
            var p = PlayerController.Instance;
            if (sp == null || p == null || GameManager.Instance.CurrentState != GameState.Playing) return;
            _cooldown -= Time.deltaTime;
            Obstacle Blocking(int lane, float range) => sp.ActiveObstacles
                .Where(o => o != null && o.isActiveAndEnabled && o.Lane == lane && o.FarZ > 0f && o.NearZ < range)
                .OrderBy(o => o.NearZ).FirstOrDefault();
            int lane = p.CurrentLane;
            var ob = Blocking(lane, 20f);
            if (ob != null)
            {
                if (ob.Type == ObstacleType.LowBarrier) { if (ob.NearZ < 6.5f && p.IsGrounded) p.Jump(); }
                else if (ob.Type == ObstacleType.HighBarrier) { if (ob.NearZ < 6f && !p.IsRolling) p.Roll(); }
                else if (!ob.HasRamp && _cooldown <= 0f && p.CurrentHeight < 1f)
                {
                    foreach (int d in new[] { -1, 1 })
                    {
                        int other = lane + d;
                        if (other < 0 || other > 2 || Blocking(other, 20f) != null) continue;
                        p.ChangeLane(d); _cooldown = 0.35f; break;
                    }
                }
                return;
            }
            if (_cooldown > 0f) return;
            var trash = sp.ActivePickups.OfType<Coin>()
                .Where(c => c != null && c.isActiveAndEnabled && c.transform.position.z > 4f && c.transform.position.z < 24f)
                .OrderBy(c => c.transform.position.z).FirstOrDefault();
            if (trash == null || trash.Lane == lane) return;
            int dir = trash.Lane > lane ? 1 : -1;
            if (Blocking(lane + dir, 20f) == null) { p.ChangeLane(dir); _cooldown = 0.45f; }
        }

        private IEnumerator Run(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) { Bot(); yield return null; }
        }

        // ------------------------------------------------------------------
        private void SetTime(TimeOfDay t) =>
            typeof(ParkManager).GetMethod("SetTime", Hidden).Invoke(_pm, new object[] { t });

        /// <summary>Cámara orbital alrededor de un punto del parque.</summary>
        private void Look(Vector3 focus, float yaw, float pitch, float dist, float fov = 50f)
        {
            var f = Origin + focus;
            var rot = Quaternion.Euler(pitch, yaw, 0f);
            _cam.transform.position = f + rot * new Vector3(0f, 0f, -dist);
            _cam.transform.rotation = Quaternion.LookRotation(f - _cam.transform.position);
            _cam.fieldOfView = fov;
        }

        private static float Ease(float k) => Mathf.SmoothStep(0f, 1f, k);

        private IEnumerator Orbit(string name, float seconds, Vector3 f0, Vector3 f1, Vector3 a, Vector3 b, float fov = 50f)
        {
            // a y b: (giro, inclinación, distancia) al inicio y al final.
            yield return Record(name, seconds, () => _cam, false, (t, k) =>
            {
                float e = Mathf.Lerp(k, Ease(k), 0.5f);
                var v = Vector3.Lerp(a, b, e);
                Look(Vector3.Lerp(f0, f1, e), v.x, v.y, v.z, fov);
            });
        }

        private void Fill(float stage)
        {
            ParkSave.ResetAll();
            var all = PlantSpecies.All;
            for (int i = 0; i < ParkSave.PlotCount; i++)
            {
                var tree = ParkSave.Plant(i, all[i % all.Length]);
                tree.bonusSeconds = tree.TotalSeconds * stage;
                tree.rewarded = true;
            }
            ParkSave.Save();
        }

        private static void Grow(int plot, float k)
        {
            var t = ParkSave.At(plot);
            if (t != null) { t.plantedUtc = ParkSave.Now; t.bonusSeconds = t.TotalSeconds * k; t.rewarded = true; }
        }

        // ------------------------------------------------------------------
        private IEnumerator Start()
        {
            _rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            _tex = new Texture2D(1920, 1080, TextureFormat.RGB24, false);
            yield return new WaitForSecondsRealtime(1.5f);
            var gm = GameManager.Instance;
            var ui = UIManager.Instance;
            GameSettings.HighQuality = true;

            // ---------- La carrera ----------
            God();
            gm.StartLevel(3);
            yield return Run(6f);
            // Cámara a ras de las vías: la basura se acerca.
            yield return Record("basura", 4.5f, () => Camera.main, false, (t, k) =>
            {
                Bot();
                var c = Camera.main.transform;
                c.position = new Vector3(Mathf.Lerp(2.2f, -1.6f, k), Mathf.Lerp(1.1f, 1.9f, k), 5f);
                c.rotation = Quaternion.LookRotation(new Vector3(0f, 0.7f, 17f) - c.position);
            });
            yield return Record("corre", 6f, () => Camera.main, true, (t, k) => Bot());

            gm.StartLevel(15);
            yield return Run(6f);
            PowerUpManager.Instance.Activate(PowerUpType.CoinMagnet);
            yield return Run(1f);
            yield return Record("combo", 4f, () => Camera.main, true, (t, k) => Bot());
            PowerUpManager.Instance.Activate(PowerUpType.Jetpack);
            yield return Run(1f);
            yield return Record("jetpack", 5f, () => Camera.main, true, (t, k) => Bot());

            gm.StartLevel(19);
            yield return null;
            Time.timeScale = 4f;
            float guard = 0f;
            while (LevelSpawner.Instance.LevelProgress < 0.9f && guard < 150f) { Bot(); guard += Time.unscaledDeltaTime; yield return null; }
            Time.timeScale = 1f;
            yield return Run(0.2f);
            guard = 0f;
            while (!LevelSpawner.Instance.IsBraking && guard < 60f) { Bot(); guard += Time.deltaTime; yield return null; }
            yield return Record("meta", 10f, () => Camera.main, false, (t, k) => Bot());

            // ---------- Mi Parque Wanka ----------
            gm.GoToMainMenu();
            yield return new WaitForSecondsRealtime(1f);
            gm.AddTotalCoins(6000);
            Fill(1f);
            ParkPlayer.ClearCarried();
            ui.OpenPark();
            yield return new WaitForSecondsRealtime(2f);
            _pm = ParkManager.Instance;
            _cam = _pm.GetComponentInChildren<Camera>();
            _pm.SetWalkMode(false);
            foreach (var ps in FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None))
            {
                var main = ps.main; main.useUnscaledTime = false;
            }

            SetTime(TimeOfDay.Amanecer);
            yield return Orbit("amanecer", 5f, new Vector3(0f, 10f, 70f), new Vector3(0f, 12f, 80f),
                new Vector3(-18f, 22f, 105f), new Vector3(4f, 7f, 62f), 45f);
            SetTime(TimeOfDay.Dia);
            yield return Orbit("parque_aereo", 5f, Vector3.zero, new Vector3(0f, 2f, 0f),
                new Vector3(-50f, 52f, 78f), new Vector3(10f, 24f, 40f));
            yield return Orbit("dia_catedral", 3f, new Vector3(0f, 8f, 45f), new Vector3(0f, 11f, 70f),
                new Vector3(14f, 7f, 55f), new Vector3(-6f, 4f, 48f));
            yield return Orbit("letras", 3f, new Vector3(19f, 1.6f, 26f), new Vector3(27f, 1.6f, 19f),
                new Vector3(36f, 9f, 17f), new Vector3(56f, 12f, 15f));
            SetTime(TimeOfDay.Atardecer);
            yield return Orbit("tarde", 3f, new Vector3(0f, 4f, 10f), new Vector3(0f, 6f, 25f),
                new Vector3(38f, 14f, 44f), new Vector3(8f, 9f, 40f));
            SetTime(TimeOfDay.Noche);
            yield return Orbit("noche", 3.5f, new Vector3(0f, 3f, 0f), new Vector3(0f, 8f, 30f),
                new Vector3(-30f, 20f, 40f), new Vector3(0f, 10f, 42f));
            yield return Orbit("noche_final", 10f, new Vector3(0f, 6f, 15f), new Vector3(0f, 10f, 30f),
                new Vector3(24f, 26f, 62f), new Vector3(-16f, 17f, 55f));

            // Piru baila (presentación).
            SetTime(TimeOfDay.Atardecer);
            _pm.SetWalkMode(true);
            var piru = _pm.Player;
            piru.DebugPlace(new Vector3(0f, 0f, -20f), 180f, 0f);
            var anim = piru.GetComponentInChildren<Animator>();
            anim.updateMode = AnimatorUpdateMode.Normal;
            anim.SetInteger("Dance", 1);
            yield return Record("piru", 6f, () => _cam, false, (t, k) =>
                Look(new Vector3(0f, Mathf.Lerp(1.35f, 1.05f, Ease(k)), -20f),
                    Mathf.Lerp(-32f, 30f, Ease(k)), Mathf.Lerp(2f, 9f, k), Mathf.Lerp(2.6f, 4.6f, Ease(k)), 42f));
            anim.SetInteger("Dance", 0);
            anim.Rebind();

            // Caminar y correr hacia el Vivero.
            SetTime(TimeOfDay.Dia);
            ParkSave.Remove(ParkSave.At(6));
            _pm.RefreshAll(false);
            piru.ResetPosition();
            piru.DebugPlace(new Vector3(0f, 0f, -21f), 180f, 180f);
            bool jumped = false;
            yield return Record("camina", 3.2f, () => _cam, false, (t, k) =>
            {
                ParkPlayer.AutoMove = new Vector2(0f, 1f);
                ParkPlayer.AutoRun = true;
                if (!jumped && t > 1.4f) { ParkPlayer.AutoJump = true; jumped = true; }
            });
            ParkPlayer.AutoMove = Vector2.zero;
            ParkPlayer.AutoRun = false;
            var stall = ParkStall.Position;
            piru.DebugPlace(stall + new Vector3(2.4f, 0f, 0.3f), 270f, 300f);
            yield return Record("vivero", 2.2f, () => _cam, true);
            ui.OpenViveroFromStall();
            yield return Record("tienda", 3f, () => _cam, true);
            typeof(UIManager).GetMethod("BuyAndPlant", Hidden).Invoke(ui, new object[] { 1 });
            foreach (var n in new[] { "Aviso" }) { var a = GameObject.Find(n); if (a != null) a.SetActive(false); }

            // Cargar la maceta hasta la parcela.
            var plot = ParkManager.PlotPosition(6);
            var outward = plot.normalized;
            float toCenter = Mathf.Atan2(-outward.x, -outward.z) * Mathf.Rad2Deg;
            piru.DebugPlace(plot + outward * 6.5f, toCenter, toCenter);
            yield return Record("carga", 2.6f, () => _cam, false, (t, k) =>
            {
                ParkPlayer.AutoMove = t < 1.7f ? new Vector2(0f, 1f) : Vector2.zero;
                if (t > 0.05f) Look(piru.transform.localPosition + Vector3.up * 1.1f, toCenter + Mathf.Lerp(150f, 120f, k), 14f, 4.6f);
            });
            ParkPlayer.AutoMove = Vector2.zero;
            piru.DebugPlace(plot + outward * 1.9f, toCenter, toCenter);
            yield return new WaitForSeconds(0.2f);
            typeof(ParkPlayer).GetMethod("Use", Hidden).Invoke(piru, null);
            yield return Record("planta", 3.2f, () => _cam, false, (t, k) =>
                Look(plot + Vector3.up * 0.7f, toCenter + Mathf.Lerp(75f, 105f, k), 17f, Mathf.Lerp(5.6f, 4.4f, k)));
            // Regar.
            var planted = ParkSave.At(6);
            if (planted != null) planted.lastWaterUtc = 0;
            piru.DebugPlace(plot + outward * 1.9f, toCenter, toCenter);
            yield return null;
            yield return null;
            typeof(ParkPlayer).GetMethod("Use", Hidden).Invoke(piru, null);
            yield return Record("riega", 2f, () => _cam, false, (t, k) =>
                Look(plot + Vector3.up * 0.9f, toCenter + Mathf.Lerp(-80f, -60f, k), 15f, 5f));

            // El árbol crece, etapa por etapa.
            _pm.SetWalkMode(false);
            ParkSave.Remove(ParkSave.At(6));
            _pm.RefreshAll(false);
            ParkSave.Plant(6, PlantSpecies.All[5]);   // tara
            Grow(6, 0.01f);
            _pm.RefreshAll(false);
            float[] stages = { 0.01f, 0.1f, 0.4f, 0.7f, 1f };
            int current = 0;
            var growth = typeof(ParkManager).GetField("_growBurst", Hidden).GetValue(_pm) as ParticleSystem;
            yield return Record("crece", 4.5f, () => _cam, false, (t, k) =>
            {
                int s = Mathf.Min(4, (int)(t / 0.72f));
                if (s != current)
                {
                    current = s;
                    Grow(6, stages[s]);
                    _pm.RefreshAll(true);
                }
                // Desde el lado de la pileta, sin faroles delante.
                Look(plot + Vector3.up * Mathf.Lerp(0.4f, 2.2f, Ease(k)),
                    toCenter + 180f + Mathf.Lerp(-12f, 12f, k), Mathf.Lerp(20f, 6f, k), Mathf.Lerp(3.4f, 8.2f, Ease(k)));
            });
            // Todo el parque florece a la vez.
            Fill(0.01f);
            _pm.RefreshAll(false);
            current = 0;
            yield return Record("florece", 4f, () => _cam, false, (t, k) =>
            {
                int s = Mathf.Min(4, (int)(t / 0.65f));
                if (s != current)
                {
                    current = s;
                    for (int i = 0; i < ParkSave.PlotCount; i++) Grow(i, stages[s]);
                    _pm.RefreshAll(true);
                }
                Look(new Vector3(0f, 1.5f, 0f), Mathf.Lerp(-25f, 25f, k), Mathf.Lerp(40f, 22f, Ease(k)), Mathf.Lerp(42f, 31f, Ease(k)));
            });

            ParkPlayer.ClearCarried();
            ui.ClosePark();
            AutoTestDriver.Done = true;
        }
    }
}
