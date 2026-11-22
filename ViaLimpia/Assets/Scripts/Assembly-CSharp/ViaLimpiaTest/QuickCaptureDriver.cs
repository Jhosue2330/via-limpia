using System.Collections;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using UnityEngine;

namespace ViaLimpia.Testing
{
    /// <summary>Diagnóstico: capturas en los primeros segundos de un nivel.</summary>
    public class QuickCaptureDriver : MonoBehaviour
    {
        private IEnumerator Start()
        {
            yield return new WaitForSecondsRealtime(1f);
            var gm = GameManager.Instance;
            gm.StartLevel(3);
            float[] times = { 0.1f, 0.5f, 1.0f, 2.0f };
            float elapsed = 0f;
            foreach (var t in times)
            {
                yield return new WaitForSecondsRealtime(t - elapsed);
                elapsed = t;
                var fz = FindFirstObjectByType<FinishZone>(FindObjectsInactive.Include);
                Debug.Log("[AUTOTEST] t=" + t + " meta=" + (fz != null ? fz.gameObject.activeInHierarchy + " z=" + fz.transform.position.z : "null") +
                          " fog=" + RenderSettings.fogColor + " amb=" + RenderSettings.ambientSkyColor);
                var cast = typeof(CaptureDriver).GetMethod("Capture", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static, null, new[] { typeof(string) }, null);
                cast.Invoke(null, new object[] { "diag_" + t.ToString("F1") });
            }
            AutoTestDriver.Done = true;
        }
    }
}
