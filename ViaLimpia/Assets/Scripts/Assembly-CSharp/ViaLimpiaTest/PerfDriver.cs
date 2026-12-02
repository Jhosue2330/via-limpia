using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Pickups;
using SubwaySurfers.Player;
using UnityEngine;
using ViaLimpia.Park;

namespace ViaLimpia.Testing
{
    /// <summary>
    /// Medición de rendimiento para el anexo del GDD: FPS, tiempo de frame, memoria, recolección de basura
    /// y llamadas de dibujo en la carrera (día y noche) y en el parque. Se lanza con ViaLimpiaAutoTest.PerfBatch.
    /// </summary>
    public class PerfDriver : MonoBehaviour
    {
        private float _cooldown;
        private static readonly BindingFlags Hidden = BindingFlags.NonPublic | BindingFlags.Instance;

        private IEnumerator Start()
        {
            yield return new WaitForSecondsRealtime(1.5f);
            var gm = GameManager.Instance;
            PlayerPrefs.DeleteAll();
            gm.LoadPlayerProfile();
            gm.AddTotalCoins(5000);
            Debug.Log("[PERF] GPU: " + SystemInfo.graphicsDeviceName + " | CPU: " + SystemInfo.processorType + " x" + SystemInfo.processorCount + " | RAM: " + SystemInfo.systemMemorySize + " MB | Pantalla: " + Screen.width + "x" + Screen.height);

            foreach (int level in new[] { 3, 15 })
            {
                typeof(PlayerController).GetField("_godMode", Hidden)?.SetValue(PlayerController.Instance, true);
                gm.StartLevel(level);
                yield return RunBot(3f);
                yield return Measure("carrera_nivel_" + level, 20f, true);
                gm.GoToMainMenu();
                yield return new WaitForSecondsRealtime(1f);
            }

            SubwaySurfers.UI.UIManager.Instance.OpenPark();
            yield return new WaitForSecondsRealtime(2.5f);
            var pm = ParkManager.Instance;
            pm.SetWalkMode(true);
            yield return new WaitForSecondsRealtime(1f);
            ParkPlayer.AutoMove = new Vector2(0f, 1f);
            ParkPlayer.AutoRun = true;
            yield return Measure("parque_caminando", 15f, false);
            ParkPlayer.AutoMove = Vector2.zero; ParkPlayer.AutoRun = false;
            pm.SetWalkMode(false);
            yield return Measure("parque_vista_libre", 10f, false);
            SubwaySurfers.UI.UIManager.Instance.ClosePark();
            AutoTestDriver.Done = true;
        }

        private IEnumerator RunBot(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) { Bot(); yield return null; }
        }

        private IEnumerator Measure(string name, float seconds, bool bot)
        {
            var times = new List<float>();
            long gc0 = System.GC.CollectionCount(0);
            float t = 0f, maxDraw = 0, sumDraw = 0, maxBatch = 0, maxTri = 0, maxSet = 0; int n = 0;
            while (t < seconds)
            {
                if (bot) Bot();
                yield return null;
                float dt = Time.unscaledDeltaTime;
                t += dt;
                times.Add(dt * 1000f);
                float dc = Stat("drawCalls"), ba = Stat("batches"), tr = Stat("triangles"), sp = Stat("setPassCalls");
                sumDraw += dc; n++;
                maxDraw = Mathf.Max(maxDraw, dc); maxBatch = Mathf.Max(maxBatch, ba); maxTri = Mathf.Max(maxTri, tr); maxSet = Mathf.Max(maxSet, sp);
            }
            times.Sort();
            float avg = times.Average();
            float p95 = times[Mathf.Min(times.Count - 1, (int)(times.Count * 0.95f))];
            float p99 = times[Mathf.Min(times.Count - 1, (int)(times.Count * 0.99f))];
            Debug.Log("[PERF] " + name
                + " | frames=" + times.Count
                + " | FPS_prom=" + (1000f / avg).ToString("F1")
                + " | FPS_min=" + (1000f / times[times.Count - 1]).ToString("F1")
                + " | ms_prom=" + avg.ToString("F2") + " ms_p95=" + p95.ToString("F2") + " ms_p99=" + p99.ToString("F2") + " ms_max=" + times[times.Count - 1].ToString("F2")
                + " | drawcalls_prom=" + (sumDraw / n).ToString("F0") + " max=" + maxDraw
                + " | batches_max=" + maxBatch + " | setpass_max=" + maxSet + " | triangulos_max=" + (maxTri / 1000f).ToString("F0") + "k"
                + " | mem_total=" + (UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576L) + "MB"
                + " mono=" + (UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong() / 1048576L) + "MB"
                + " | GC_gen0=" + (System.GC.CollectionCount(0) - gc0));
        }

        private static float Stat(string prop)
        {
            var t = System.Type.GetType("UnityEditor.UnityStats, UnityEditor");
            var p = t?.GetProperty(prop, BindingFlags.Public | BindingFlags.Static);
            return p != null ? System.Convert.ToSingle(p.GetValue(null)) : 0f;
        }

        // El mismo bot que usa el tráiler: esquiva obstáculos y busca basura.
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
    }
}
