using UnityEngine;

namespace SubwaySurfers.Level
{
    /// <summary>
    /// La meta: arco "¡META! BOTADERO DE HUANCAYO" con camión recolector y balizas que parpadean.
    /// El LevelSpawner la coloca al final del nivel y la mueve con el mundo.
    /// </summary>
    public class FinishZone : MonoBehaviour
    {
        [SerializeField] private Transform _bannerAnchor;
        [SerializeField] private string _bannerText = "¡META!  BOTADERO DE HUANCAYO";
        [SerializeField] private Color _bannerTextColor = new Color(0.1f, 0.25f, 0.1f);
        [SerializeField] private Renderer[] _blinkers;

        private TextMesh _text;
        private MaterialPropertyBlock _mpb;
        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");

        private void Awake()
        {
            if (_bannerAnchor == null) _bannerAnchor = FindDeep(transform, "TextoCartel");
            if (_blinkers == null || _blinkers.Length == 0)
            {
                var b1 = FindDeep(transform, "Baliza1");
                var b2 = FindDeep(transform, "Baliza2");
                var list = new System.Collections.Generic.List<Renderer>();
                if (b1 != null && b1.GetComponent<Renderer>() != null) list.Add(b1.GetComponent<Renderer>());
                if (b2 != null && b2.GetComponent<Renderer>() != null) list.Add(b2.GetComponent<Renderer>());
                _blinkers = list.ToArray();
            }
            CreateBannerText();
        }

        private void CreateBannerText()
        {
            if (_bannerAnchor == null) return;
            _text = _bannerAnchor.GetComponent<TextMesh>();
            if (_text == null) _text = _bannerAnchor.gameObject.AddComponent<TextMesh>();
            _text.text = _bannerText;
            _text.anchor = TextAnchor.MiddleCenter;
            _text.alignment = TextAlignment.Center;
            _text.fontSize = 64;
            _text.characterSize = 0.075f;
            _text.fontStyle = FontStyle.Bold;
            _text.color = _bannerTextColor;
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (font != null)
            {
                _text.font = font;
                var mr = _bannerAnchor.GetComponent<MeshRenderer>();
                if (mr != null) mr.sharedMaterial = font.material;
            }
            // El cartel mira hacia el jugador (que llega desde -Z).
            _bannerAnchor.localRotation = Quaternion.identity;
        }

        private void Update()
        {
            if (_blinkers == null || _blinkers.Length == 0) return;
            if (_mpb == null) _mpb = new MaterialPropertyBlock();
            bool on = Mathf.Repeat(Time.time * 2f, 1f) < 0.5f;
            for (int i = 0; i < _blinkers.Length; i++)
            {
                var r = _blinkers[i];
                if (r == null) continue;
                bool lit = (i % 2 == 0) ? on : !on;
                Color c = lit ? new Color(1f, 0.6f, 0.05f) : new Color(0.35f, 0.18f, 0.02f);
                r.GetPropertyBlock(_mpb);
                _mpb.SetColor(BaseColorId, c);
                _mpb.SetColor(EmissionId, lit ? c * 2f : Color.black);
                r.SetPropertyBlock(_mpb);
            }
        }

        private static Transform FindDeep(Transform root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                if (t.name == name) return t;
            return null;
        }
    }
}
