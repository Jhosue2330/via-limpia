using UnityEngine;

namespace ViaLimpia.Park
{
    public enum TreeShape
    {
        Arbusto,     // Cantuta
        Lloron,      // Molle
        Esbelto,     // Aliso
        Redondo,     // Quishuar
        Denso,       // Chachacomo
        Paraguas,    // Tara
        Retorcido,   // Queñua
        Roseta       // Puya Raimondii
    }

    /// <summary>Árbol o planta nativa del Perú que se puede cultivar en Mi Parque Wanka.</summary>
    public class PlantSpecies
    {
        public string Id;
        public string Name;
        public string Scientific;
        public string Fact;
        public int Price;
        public float GrowHours;
        public TreeShape Shape;
        public Color Trunk;
        public Color Leaves;
        public Color Flower;
        public float Height;

        public static readonly PlantSpecies[] All =
        {
            new PlantSpecies
            {
                Id = "cantuta", Name = "Cantuta", Scientific = "Cantua buxifolia",
                Fact = "Es la flor nacional del Perú. Los incas la llamaban «flor sagrada».",
                Price = 60, GrowHours = 1f, Shape = TreeShape.Arbusto,
                Trunk = new Color(0.36f, 0.25f, 0.16f), Leaves = new Color(0.22f, 0.5f, 0.2f), Flower = new Color(0.95f, 0.12f, 0.3f), Height = 1.6f
            },
            new PlantSpecies
            {
                Id = "molle", Name = "Molle", Scientific = "Schinus molle",
                Fact = "Conocido como el «árbol de la pimienta peruana»; resiste la sequía.",
                Price = 120, GrowHours = 3f, Shape = TreeShape.Lloron,
                Trunk = new Color(0.4f, 0.3f, 0.22f), Leaves = new Color(0.45f, 0.66f, 0.3f), Flower = new Color(0.85f, 0.15f, 0.2f), Height = 5f
            },
            new PlantSpecies
            {
                Id = "aliso", Name = "Aliso", Scientific = "Alnus acuminata",
                Fact = "Crece junto a ríos como el Mantaro y protege sus orillas de la erosión.",
                Price = 160, GrowHours = 4f, Shape = TreeShape.Esbelto,
                Trunk = new Color(0.55f, 0.52f, 0.48f), Leaves = new Color(0.15f, 0.42f, 0.2f), Flower = new Color(0.6f, 0.5f, 0.3f), Height = 7f
            },
            new PlantSpecies
            {
                Id = "quishuar", Name = "Quishuar", Scientific = "Buddleja incana",
                Fact = "Árbol sagrado para los incas; su madera se usaba para tallar ofrendas.",
                Price = 220, GrowHours = 6f, Shape = TreeShape.Redondo,
                Trunk = new Color(0.38f, 0.3f, 0.24f), Leaves = new Color(0.45f, 0.55f, 0.45f), Flower = new Color(1f, 0.6f, 0.12f), Height = 5.5f
            },
            new PlantSpecies
            {
                Id = "chachacomo", Name = "Chachacomo", Scientific = "Escallonia resinosa",
                Fact = "Árbol andino de flores blancas; su madera dura se usa en construcción.",
                Price = 260, GrowHours = 6f, Shape = TreeShape.Denso,
                Trunk = new Color(0.33f, 0.24f, 0.18f), Leaves = new Color(0.12f, 0.36f, 0.18f), Flower = new Color(0.98f, 0.98f, 0.95f), Height = 5f
            },
            new PlantSpecies
            {
                Id = "tara", Name = "Tara", Scientific = "Caesalpinia spinosa",
                Fact = "Sus vainas rojas se usan como tinte natural y para curtir cuero.",
                Price = 320, GrowHours = 8f, Shape = TreeShape.Paraguas,
                Trunk = new Color(0.35f, 0.28f, 0.2f), Leaves = new Color(0.3f, 0.55f, 0.22f), Flower = new Color(1f, 0.85f, 0.15f), Height = 4.5f
            },
            new PlantSpecies
            {
                Id = "quenua", Name = "Queñua", Scientific = "Polylepis",
                Fact = "Crece a más altura que casi cualquier otro árbol del mundo; su corteza parece papel.",
                Price = 450, GrowHours = 12f, Shape = TreeShape.Retorcido,
                Trunk = new Color(0.62f, 0.32f, 0.2f), Leaves = new Color(0.2f, 0.4f, 0.25f), Flower = new Color(0.55f, 0.35f, 0.25f), Height = 4.5f
            },
            new PlantSpecies
            {
                Id = "puya", Name = "Puya Raimondii", Scientific = "Puya raimondii",
                Fact = "La «reina de los Andes»: su espiga de flores es una de las más grandes del mundo.",
                Price = 800, GrowHours = 24f, Shape = TreeShape.Roseta,
                Trunk = new Color(0.3f, 0.36f, 0.3f), Leaves = new Color(0.45f, 0.6f, 0.5f), Flower = new Color(0.9f, 0.92f, 0.7f), Height = 8f
            }
        };

        public static PlantSpecies Find(string id)
        {
            foreach (var s in All) if (s.Id == id) return s;
            return null;
        }

        public static string FormatHours(float hours)
        {
            if (hours >= 1f) return Mathf.RoundToInt(hours) + (Mathf.RoundToInt(hours) == 1 ? " hora" : " horas");
            return Mathf.Max(1, Mathf.RoundToInt(hours * 60f)) + " min";
        }
    }
}
