using UnityEngine;

namespace SubwaySurfers.Player
{
    /// <summary>
    /// Cámara detrás y arriba de Piru. Sigue el carril y la altura con suavidad,
    /// tiembla en los choques y hace un encuadre frontal al llegar al botadero.
    /// </summary>
    public class CameraFollow : MonoBehaviour
    {
        [SerializeField] private Transform _target;
        [SerializeField] private Vector3 _offset = new Vector3(0f, 3.4f, -6.8f);
        [SerializeField] private float _pitch = 14f;
        [SerializeField] private float _xFollowSharpness = 8f;
        [SerializeField] private float _yFollowSharpness = 5f;
        [SerializeField, Range(0f, 1f)] private float _xFollowAmount = 0.75f;

        [Header("Celebración")]
        [SerializeField] private Vector3 _celebrationOffset = new Vector3(0f, 1.9f, -5.2f);
        [SerializeField] private float _lookHeight = 1.1f;
        [SerializeField] private float _cinematicSharpness = 2.5f;

        private bool _cinematic;
        private bool _victoryFraming;
        private Vector3 _cinematicTarget;
        private float _shakeTimer;
        private float _shakeDuration;
        private float _shakeAmplitude;
        private Vector3 _basePos;

        private void Awake()
        {
            if (_target == null)
            {
                var player = FindFirstObjectByType<PlayerController>();
                if (player != null) _target = player.transform;
            }
        }

        private void Start() => ResetCamera();

        public void ResetCamera()
        {
            _orbitTime = 0f;
            _cinematic = false;
            _victoryFraming = false;
            _shakeTimer = 0f;
            Vector3 t = _target != null ? _target.position : Vector3.zero;
            _basePos = new Vector3(t.x * _xFollowAmount, t.y + _offset.y, t.z + _offset.z);
            ApplyTransform(Vector3.zero);
        }

        public void Shake(float duration, float amplitude)
        {
            _shakeDuration = Mathf.Max(0.01f, duration);
            _shakeTimer = _shakeDuration;
            _shakeAmplitude = amplitude;
        }

        public void SetVictoryFraming(bool on)
        {
            _victoryFraming = on;
            _cinematic = on;
        }

        public void PlayCelebration()
        {
            _cinematic = true;
            _victoryFraming = true;
        }

        private void LateUpdate()
        {
            if (_target == null) return;
            float dt = Time.deltaTime;

            if (_cinematic) UpdateCinematic(dt);
            else
            {
                Vector3 t = _target.position;
                float tx = t.x * _xFollowAmount;
                float ty = t.y + _offset.y;
                _basePos.x = Mathf.Lerp(_basePos.x, tx, 1f - Mathf.Exp(-_xFollowSharpness * dt));
                _basePos.y = Mathf.Lerp(_basePos.y, ty, 1f - Mathf.Exp(-_yFollowSharpness * dt));
                _basePos.z = t.z + _offset.z;
            }

            Vector3 shake = Vector3.zero;
            if (_shakeTimer > 0f)
            {
                _shakeTimer -= dt;
                float k = _shakeTimer / _shakeDuration;
                shake = Random.insideUnitSphere * _shakeAmplitude * k;
            }
            ApplyTransform(shake);
        }

        private float _orbitTime;

        private void UpdateCinematic(float dt)
        {
            Vector3 t = _target.position;
            // Órbita suave alrededor de Piru mientras baila.
            _orbitTime += Time.unscaledDeltaTime;
            float angle = Mathf.Sin(_orbitTime * 0.4f) * 32f;
            _cinematicTarget = t + Quaternion.Euler(0f, angle, 0f) * _celebrationOffset;
            _basePos = Vector3.Lerp(_basePos, _cinematicTarget, 1f - Mathf.Exp(-_cinematicSharpness * dt));
        }

        private void ApplyTransform(Vector3 shake)
        {
            transform.position = _basePos + shake;
            if (_victoryFraming && _target != null)
            {
                Vector3 look = _target.position + Vector3.up * _lookHeight - transform.position;
                if (look.sqrMagnitude > 0.001f)
                    transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(look), 1f - Mathf.Exp(-_cinematicSharpness * Time.deltaTime));
            }
            else
            {
                transform.rotation = Quaternion.Euler(_pitch, 0f, 0f);
            }
        }
    }
}
