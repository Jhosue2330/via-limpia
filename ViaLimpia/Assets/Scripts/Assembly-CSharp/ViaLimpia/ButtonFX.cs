using UnityEngine;
using UnityEngine.EventSystems;

namespace ViaLimpia
{
    /// <summary>
    /// Animación de los botones: crecen un poco al pasar el mouse y se hunden al presionar.
    /// Usa un suavizado estable (SmoothDamp con tiempo limitado), así nunca se agrandan de más
    /// ni desaparecen aunque el juego vaya lento un instante. Funciona también en pausa.
    /// </summary>
    public class ButtonFX : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        private const float Hover = 1.05f;
        private const float Pressed = 0.95f;

        private float _target = 1f;
        private float _scale = 1f;
        private float _vel;
        private bool _hover;

        private void OnEnable() => ResetScale();
        private void OnDisable() => ResetScale();

        private void ResetScale()
        {
            _target = 1f;
            _scale = 1f;
            _vel = 0f;
            _hover = false;
            transform.localScale = Vector3.one;
        }

        public void OnPointerEnter(PointerEventData e) { _hover = true; _target = Hover; }
        public void OnPointerExit(PointerEventData e) { _hover = false; _target = 1f; }
        public void OnPointerDown(PointerEventData e) => _target = Pressed;
        public void OnPointerUp(PointerEventData e) => _target = _hover ? Hover : 1f;

        private void Update()
        {
            // Tiempo limitado: un "tirón" de rendimiento no puede descontrolar la animación.
            float dt = Mathf.Min(Time.unscaledDeltaTime, 1f / 30f);
            _scale = Mathf.SmoothDamp(_scale, _target, ref _vel, 0.06f, Mathf.Infinity, dt);
            _scale = Mathf.Clamp(_scale, 0.9f, 1.1f);
            if (!float.IsFinite(_scale)) { _scale = 1f; _vel = 0f; }
            transform.localScale = new Vector3(_scale, _scale, 1f);
        }
    }
}
