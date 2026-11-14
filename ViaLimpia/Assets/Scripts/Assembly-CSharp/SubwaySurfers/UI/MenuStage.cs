using UnityEngine;
using UnityEngine.Rendering;

namespace SubwaySurfers.UI
{
    /// <summary>
    /// Escenario 3D escondido (y = -300) donde Piru baila para el menú.
    /// Su cámara dibuja en una RenderTexture que el UIManager muestra en el menú y en la ventana de Piru.
    /// </summary>
    public class MenuStage : MonoBehaviour
    {
        public static MenuStage Instance { get; private set; }

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");

        [SerializeField] private Camera _camera;
        [SerializeField] private Transform _content;
        [SerializeField] private Renderer _floor;
        [SerializeField] private Light[] _lights;
        [SerializeField] private int _textureSize = 768;

        private RenderTexture _texture;
        private MaterialPropertyBlock _mpb;
        private bool _visible = true;

        public Texture Texture => _texture;

        private void Awake()
        {
            Instance = this;
            if (_camera == null) _camera = GetComponentInChildren<Camera>(true);
            if (_content == null) _content = transform.Find("Escenario");

            int layer = gameObject.layer;
            _texture = new RenderTexture(_textureSize, _textureSize, 24, RenderTextureFormat.ARGB32)
            {
                name = "PiruMenuRT",
                antiAliasing = 2
            };
            _texture.Create();

            if (_camera != null)
            {
                _camera.targetTexture = _texture;
                _camera.clearFlags = CameraClearFlags.SolidColor;
                _camera.backgroundColor = new Color(0f, 0f, 0f, 0f);
                _camera.cullingMask = 1 << layer;
                _camera.fieldOfView = 30f;
                var listener = _camera.GetComponent<AudioListener>();
                if (listener != null) Destroy(listener);
            }

            // La cámara principal no debe ver el escenario del menú.
            var main = Camera.main;
            if (main != null) main.cullingMask &= ~(1 << layer);

            if (_lights == null || _lights.Length == 0)
            {
                var lightGo = new GameObject("LuzMenu");
                lightGo.layer = layer;
                lightGo.transform.SetParent(transform, false);
                lightGo.transform.localPosition = new Vector3(-2f, 4f, -4f);
                lightGo.transform.localRotation = Quaternion.Euler(35f, 25f, 0f);
                var l = lightGo.AddComponent<Light>();
                l.type = LightType.Directional;
                l.intensity = 1.1f;
                l.color = new Color(1f, 0.96f, 0.88f);
                l.cullingMask = 1 << layer;
                l.shadows = LightShadows.None;
                _lights = new[] { l };
            }
        }

        private void OnDestroy()
        {
            if (_texture != null) _texture.Release();
        }

        /// <summary>Activa o apaga la cámara del menú (para no gastar GPU mientras se juega).</summary>
        public void SetVisible(bool visible)
        {
            if (_visible == visible) return;
            _visible = visible;
            if (_camera != null) _camera.enabled = visible;
            if (_content != null) _content.gameObject.SetActive(visible);
        }
    }
}
