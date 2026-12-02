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
            if (System.Environment.GetEnvironmentVariable("PARK_SOLO") == "aves")
            {
                yield return BirdTest(pm, cam);
                SubwaySurfers.UI.UIManager.Instance.ClosePark();
                AutoTestDriver.Done = true;
                yield break;
            }
            // Piru en el parque: entrada, Vivero, compra, carga, plantado y riego.
            var piru = pm.Player;
            ParkPlayer.ClearCarried();
            var freePlot = ParkSave.At(6);
            Shot("w01_entrada", cam);
            var stall = ParkStall.Position;
            piru.DebugPlace(stall + new Vector3(2.3f, 0f, 0.3f), 270f, 300f);
            yield return new WaitForSecondsRealtime(1.5f);
            Shot("w02_vivero", cam);
            var flagsUi = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
            var ui = SubwaySurfers.UI.UIManager.Instance;
            ParkSave.Remove(freePlot);   // la tienda solo abre si hay una parcela libre
            pm.RefreshAll(false);
            ui.OpenViveroFromStall();
            yield return new WaitForSecondsRealtime(1f);
            Shot("w03_comprar", cam);
            // La tienda con pocas monedas, para ver los botones bloqueados.
            int saldo = gm.TotalCoins;
            gm.TrySpendCoins(saldo - 200);
            yield return new WaitForSecondsRealtime(1f);
            Shot("w10_tienda_pocas_monedas", cam);
            gm.AddTotalCoins(saldo - 200);
            yield return new WaitForSecondsRealtime(0.7f);
            typeof(SubwaySurfers.UI.UIManager).GetMethod("BuyAndPlant", flagsUi).Invoke(ui, new object[] { 1 });
            yield return new WaitForSecondsRealtime(1f);
            piru.DebugPlace(new Vector3(0f, 0f, -22f), 0f, 25f);
            yield return new WaitForSecondsRealtime(1.5f);
            Shot("w04_cargando", cam);
            // De día, vista de frente: cargando la maceta y agachado.
            var setTime = typeof(ParkManager).GetMethod("SetTime", flagsUi);
            setTime.Invoke(pm, new object[] { ViaLimpia.TimeOfDay.Dia });
            piru.DebugPlace(new Vector3(0f, 0f, -22f), 180f, 20f);
            yield return new WaitForSecondsRealtime(2.5f);
            Shot("w08_frente_cargando", cam);
            piru.DebugPlace(new Vector3(0f, 0f, -22f), 180f, 55f, 1f);
            yield return new WaitForSecondsRealtime(1f);
            Shot("w09_agachado", cam);
            piru.DebugPlace(new Vector3(0f, 0f, -22f), 0f, 0f);
            setTime.Invoke(pm, new object[] { ViaLimpia.TimeOfDay.Noche });
            ParkSave.Remove(freePlot);
            pm.RefreshAll(false);
            var plotPos = ParkManager.PlotPosition(6);
            piru.DebugPlace(plotPos * 1.16f, Mathf.Atan2(-plotPos.x, -plotPos.z) * Mathf.Rad2Deg, Mathf.Atan2(-plotPos.x, -plotPos.z) * Mathf.Rad2Deg + 50f);
            yield return new WaitForSecondsRealtime(1.5f);
            Shot("w05_parcela", cam);
            Debug.Log("[AUTOTEST] accion en parcela: " + piru.Current + " (parcela " + piru.NearPlot + ")");
            typeof(ParkPlayer).GetMethod("Use", flagsUi).Invoke(piru, null);
            yield return new WaitForSecondsRealtime(0.6f);
            Shot("w06_plantando", cam);
            yield return new WaitForSecondsRealtime(2f);
            Shot("w07_plantado", cam);
            Debug.Log("[AUTOTEST] plantado: " + (ParkSave.At(6) != null ? ParkSave.At(6).species : "nada") + " accion: " + piru.Current);
            piru.DebugPlace(Vector3.zero, 0f, 0f);
            Debug.Log("[AUTOTEST] choque pileta, distancia al centro: " + new Vector2(piru.transform.localPosition.x, piru.transform.localPosition.z).magnitude);
            // El resto de capturas usa la vista libre; se repone el árbol de la parcela.
            ParkSave.Remove(ParkSave.At(6));
            var back = ParkSave.Plant(6, all[6]);
            back.bonusSeconds = back.TotalSeconds;
            ParkSave.Save();
            pm.SetWalkMode(false);
            pm.RefreshAll(false);
            yield return new WaitForSecondsRealtime(1.5f);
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

        // Prueba de la máquina de estados de las palomas: Piru corre hacia ellas y se anotan los estados.
        private IEnumerator BirdTest(ParkManager pm, Camera cam)
        {
            var setTime = typeof(ParkManager).GetMethod("SetTime", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            setTime.Invoke(pm, new object[] { ViaLimpia.TimeOfDay.Dia });
            var piru = pm.Player;
            var b = ParkBirds.All[0];
            var seen = new System.Collections.Generic.List<string>();
            piru.DebugPlace(new Vector3(6f, 0f, 8f) + new Vector3(-9f, 0f, -3f), 70f, 70f);
            yield return new WaitForSecondsRealtime(1.2f);
            Shot("a01_paloma_picoteando", cam);
            Debug.Log("[AUTOTEST] paloma estado inicial: " + b.Current);
            ParkPlayer.AutoMove = new Vector2(0f, 1f);
            ParkPlayer.AutoRun = true;
            for (int i = 0; i < 90; i++)
            {
                if (seen.Count == 0 || seen[seen.Count - 1] != b.Current.ToString()) seen.Add(b.Current.ToString());
                if (i == 40) Shot("a02_paloma_huyendo", cam);
                if (i == 60) Shot("a03_paloma_volando", cam);
                yield return new WaitForSecondsRealtime(0.1f);
            }
            ParkPlayer.AutoMove = Vector2.zero; ParkPlayer.AutoRun = false;
            yield return new WaitForSecondsRealtime(6f);
            if (seen[seen.Count - 1] != b.Current.ToString()) seen.Add(b.Current.ToString());
            Debug.Log("[AUTOTEST] paloma estados vistos: " + string.Join(" > ", seen));
        }

        private static void Shot(string name, Camera cam)
        {
            var m = typeof(CaptureDriver).GetMethod("Capture", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static,
                null, new[] { typeof(string), typeof(Camera) }, null);
            m.Invoke(null, new object[] { name, cam });
        }
    }
}
