using UnityEngine;

namespace ViaLimpia
{
    public enum TimeOfDay
    {
        Amanecer,
        Dia,
        Tarde,
        Atardecer,
        Noche
    }

    /// <summary>Datos de un nivel: lugar de Huancayo, hora del día y dato educativo.</summary>
    public struct LevelTheme
    {
        public string Place;
        public TimeOfDay Time;
        public string Fact;

        public LevelTheme(string place, TimeOfDay time, string fact)
        {
            Place = place;
            Time = time;
            Fact = fact;
        }
    }

    /// <summary>
    /// Los 19 niveles recorren lugares del valle del Mantaro, del amanecer a la noche.
    /// Los datos "¿Sabías que...?" se muestran al empezar y al terminar cada nivel.
    /// </summary>
    public static class LevelThemes
    {
        private static readonly LevelTheme[] Themes =
        {
            new LevelTheme("Estación de Chilca", TimeOfDay.Amanecer,
                "Del barrio de Chilca sale el tren a Huancavelica, conocido como el «Tren Macho»."),
            new LevelTheme("Calle Real", TimeOfDay.Amanecer,
                "Separar la basura en casa (orgánica, plástico, papel, vidrio) facilita el reciclaje."),
            new LevelTheme("Plaza Constitución", TimeOfDay.Dia,
                "El ODS 11 busca ciudades inclusivas, seguras, resilientes y sostenibles."),
            new LevelTheme("Feria Dominical", TimeOfDay.Dia,
                "Llevar tu propia bolsa a la feria reduce el uso de bolsas plásticas."),
            new LevelTheme("Barrio San Carlos", TimeOfDay.Dia,
                "Una botella de plástico puede tardar cientos de años en degradarse."),
            new LevelTheme("Parque de la Identidad Wanka", TimeOfDay.Dia,
                "Los restos de comida pueden convertirse en compost para las plantas."),
            new LevelTheme("Cerrito de la Libertad", TimeOfDay.Dia,
                "Tirar basura en la calle obstruye los desagües y causa inundaciones en lluvias."),
            new LevelTheme("El Tambo", TimeOfDay.Tarde,
                "Las latas de aluminio se pueden reciclar una y otra vez."),
            new LevelTheme("Torre Torre", TimeOfDay.Tarde,
                "Los espacios naturales limpios son hogar de aves e insectos polinizadores."),
            new LevelTheme("Puente Breña", TimeOfDay.Tarde,
                "La basura que cae a los ríos termina contaminando el agua de muchos pueblos."),
            new LevelTheme("Río Mantaro", TimeOfDay.Tarde,
                "El río Mantaro riega los campos del valle: mantenerlo limpio es cuidar nuestra comida."),
            new LevelTheme("Pilcomayo", TimeOfDay.Tarde,
                "El vidrio se puede reciclar sin perder calidad."),
            new LevelTheme("Sapallanga", TimeOfDay.Atardecer,
                "Reutilizar envases es tan importante como reciclarlos."),
            new LevelTheme("Convento de Ocopa", TimeOfDay.Atardecer,
                "El papel y el cartón reciclados ahorran árboles, agua y energía."),
            new LevelTheme("Concepción", TimeOfDay.Atardecer,
                "Las pilas usadas no van a la basura común: deben llevarse a puntos de acopio."),
            new LevelTheme("Laguna de Paca", TimeOfDay.Atardecer,
                "Las lagunas limpias atraen turismo y cuidan a los peces y aves."),
            new LevelTheme("Jauja", TimeOfDay.Noche,
                "Apagar luces que no usas también ayuda a una ciudad sostenible."),
            new LevelTheme("Valle del Mantaro", TimeOfDay.Noche,
                "Una ciudad limpia es más sana: menos basura, menos plagas y enfermedades."),
            new LevelTheme("Nevado Huaytapallana", TimeOfDay.Noche,
                "Los glaciares como el Huaytapallana son fuente de agua: cuidarlos es cuidar el futuro.")
        };

        public static int Count => Themes.Length;

        public static LevelTheme Get(int level)
        {
            int i = Mathf.Clamp(level - 1, 0, Themes.Length - 1);
            return Themes[i];
        }

        public static string TimeLabel(TimeOfDay t)
        {
            switch (t)
            {
                case TimeOfDay.Amanecer: return "Amanecer";
                case TimeOfDay.Dia: return "Mañana";
                case TimeOfDay.Tarde: return "Tarde";
                case TimeOfDay.Atardecer: return "Atardecer";
                default: return "Noche";
            }
        }
    }
}
