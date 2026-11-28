using System.Collections;
using SubwaySurfers.Core;
using UnityEngine;
using ViaLimpia.Park;

namespace ViaLimpia.Testing
{
    /// <summary>
    /// Capturas solo de Mi Parque Wanka: las 8 especies adultas de cerca y las etapas de crecimiento.
    /// Se usa desde "Vía Limpia > Capturas del parque" o en batchmode con ViaLimpiaAutoTest.ParqueBatch.
    /// </summary>
    public class ParkCaptureDriver : MonoBehaviour
    {
        private IEnumerator Start()
        {
            yield return new WaitForSecondsRealtime(1.2f);
            var gm = GameManager.Instance;
            gm.AddTotalCoins(5000);
            ParkSave.ResetAll();
            var all = PlantSpecies.All;
            // Parcelas 0-7: cada especie adulta. Parcelas 8-11: etapas 0 a 3 del molle y la puya.
            for (int i = 0; i < ParkSave.PlotCount; i++)
            {
                var sp = i < all.Length ? all[i] : all[i % 2 == 0 ? 1 : 7];
                var planted = ParkSave.Plant(i, sp);
                float k = i < all.Length ? 1f : new[] { 0.01f, 0.1f, 0.4f, 0.7f }[i - all.Length];
                planted.bonusSeconds = planted.TotalSeconds * k;
            }
            ParkSave.Save();
            SubwaySurfers.UI.UIManager.Instance.OpenPark();
            yield return new WaitForSecondsRealtime(2.5f);
            var pm = ParkManager.Instance;
            var cam = pm.GetComponentInChildren<Camera>();
            Shot("p00_parque", cam);
            for (int i = 0; i < ParkSave.PlotCount; i++)
            {
                pm.SelectPlot(i);
                yield return new WaitForSecondsRealtime(2.2f);
                var t = ParkSave.At(i);
                Shot("p" + (i + 1).ToString("00") + "_" + t.Species.Id + "_etapa" + t.Stage, cam);
            }
            pm.SelectPlot(-1);
            pm.CycleTime();
            pm.CycleTime();
            yield return new WaitForSecondsRealtime(2f);
            Shot("p13_atardecer", cam);
            pm.CycleTime();
            yield return new WaitForSecondsRealtime(2f);
            Shot("p14_noche", cam);
            SubwaySurfers.UI.UIManager.Instance.ClosePark();
            AutoTestDriver.Done = true;
        }

        private static void Shot(string name, Camera cam)
        {
            var m = typeof(CaptureDriver).GetMethod("Capture", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static,
                null, new[] { typeof(string), typeof(Camera) }, null);
            m.Invoke(null, new object[] { name, cam });
        }
    }
}
