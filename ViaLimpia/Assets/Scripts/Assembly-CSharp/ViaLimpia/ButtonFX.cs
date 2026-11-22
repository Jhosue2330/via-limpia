using UnityEngine;
using UnityEngine.EventSystems;

namespace ViaLimpia
{
    /// <summary>
    /// Animación de los botones: crecen un poco al pasar el mouse, se hunden al presionar
    /// y rebotan al soltar. Usa tiempo real (funciona también en pausa).
    /// </summary>
    public class ButtonFX : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        private float _target = 1f;
        private float _scale = 1f;
        private float _vel;

        private void OnEnable()
        {
            _target = 1f;
            _scale = 1f;
            _vel = 0f;
            transform.localScale = Vector3.one;
        }

        public void OnPointerEnter(PointerEventData e) => _target = 1.07f;
        public void OnPointerExit(PointerEventData e) => _target = 1f;
        public void OnPointerDown(PointerEventData e) => _target = 0.93f;
        public void OnPointerUp(PointerEventData e) { _target = 1.07f; _vel += 3f; }

        private void Update()
        {
            float dt = Time.unscaledDeltaTime;
            const float k = 260f, d = 18f;
            _vel += (k * (_target - _scale) - d * _vel) * dt;
            _scale += _vel * dt;
            transform.localScale = new Vector3(_scale, _scale, 1f);
        }
    }
}
