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
            // La Catedral, al final de la avenida principal: de día, al atardecer y de noche.
            var flags = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
            typeof(ParkManager).GetField("_yawT", flags).SetValue(pm, 0f);
            typeof(ParkManager).GetField("_pitchT", flags).SetValue(pm, 10f);
            typeof(ParkManager).GetField("_distT", flags).SetValue(pm, 30f);
            string[] names = { "p13_catedral_dia", "p14_catedral_atardecer", "p15_catedral_noche" };
            foreach (var n in names)
            {
                pm.CycleTime();
                yield return new WaitForSecondsRealtime(2.5f);
                Shot(n, cam);
            }
            typeof(ParkManager).GetField("_pitchT", flags).SetValue(pm, 24f);
            typeof(ParkManager).GetField("_distT", flags).SetValue(pm, 40f);
            yield return new WaitForSecondsRealtime(2.5f);
            Shot("p16_parque_noche", cam);
            // De día: las letras HUANCAYO, el arco de entrada (sur) y una vista aérea.
            typeof(ParkManager).GetMethod("SetTime", flags).Invoke(pm, new object[] { ViaLimpia.TimeOfDay.Dia });
            float[,] views = { { 45f, 12f, 40f }, { 180f, 16f, 44f }, { 20f, 55f, 46f } };
            string[] viewNames = { "p17_letras_huancayo", "p18_arco_sur", "p19_aerea" };
            for (int v = 0; v < viewNames.Length; v++)
            {
                typeof(ParkManager).GetField("_yawT", flags).SetValue(pm, views[v, 0]);
                typeof(ParkManager).GetField("_pitchT", flags).SetValue(pm, views[v, 1]);
                typeof(ParkManager).GetField("_distT", flags).SetValue(pm, views[v, 2]);
                yield return new WaitForSecondsRealtime(2.8f);
                Shot(viewNames[v], cam);
            }
            // Acercamientos: letras HUANCAYO y fachadas de las casas (de día), letras de noche.
            var focus = typeof(ParkManager).GetField("_focusT", flags);
            var origin = new Vector3(5000f, 0f, 0f);
            float[][] close =
            {
                new[] { 22.6f, 22.6f, 45f, 17f, 15f },
                new[] { 13.5f, 50.2f, 15f, 10f, 22f },
                new[] { -50f, -14f, 255f, 10f, 24f },
                new[] { 22.6f, 22.6f, 45f, 17f, 15f },
            };
            string[] closeNames = { "p20_letras_cerca", "p21_casas_norte", "p22_casas_oeste", "p23_letras_noche" };
            for (int v = 0; v < closeNames.Length; v++)
            {
                if (v == 3) typeof(ParkManager).GetMethod("SetTime", flags).Invoke(pm, new object[] { ViaLimpia.TimeOfDay.Noche });
                focus.SetValue(pm, origin + new Vector3(close[v][0], 0f, close[v][1]));
                typeof(ParkManager).GetField("_yawT", flags).SetValue(pm, close[v][2]);
                typeof(ParkManager).GetField("_pitchT", flags).SetValue(pm, close[v][3]);
                typeof(ParkManager).GetField("_distT", flags).SetValue(pm, close[v][4]);
                yield return new WaitForSecondsRealtime(3.5f);
                Shot(closeNames[v], cam);
            }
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
