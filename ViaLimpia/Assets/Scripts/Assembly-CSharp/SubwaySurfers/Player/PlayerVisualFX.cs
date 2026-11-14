using UnityEngine;

namespace SubwaySurfers.Player
{
    /// <summary>
    /// Efectos visuales del modelo de Piru: inclinación al cambiar de carril, tropiezo, caída y giro (yaw).
    /// Va en el objeto "Model", hijo del Player.
    /// </summary>
    public class PlayerVisualFX : MonoBehaviour
    {
        [SerializeField] private float _leanAngle = 12f;
        [SerializeField] private float _leanReturnSpeed = 6f;
        [SerializeField] private float _stumbleAngle = 18f;
        [SerializeField] private float _crashAngle = -80f;
        [SerializeField] private float _crashSpeed = 4f;

        private float _lean;
        private float _stumbleT;
        private bool _crashed;
        private float _crashT;

        public float Yaw { get; set; }

        public void ResetFX()
        {
            _lean = 0f;
            _stumbleT = 0f;
            _crashed = false;
            _crashT = 0f;
            Yaw = 0f;
            transform.localRotation = Quaternion.identity;
            transform.localPosition = Vector3.zero;
        }

        public void PlayLean(int direction) => _lean = -direction * _leanAngle;

        public void PlayStumble() => _stumbleT = 1f;

        public void PlayCrash()
        {
            _crashed = true;
            _crashT = 0f;
        }

        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            _lean = Mathf.Lerp(_lean, 0f, _leanReturnSpeed * dt);

            float pitch = 0f;
            if (_stumbleT > 0f)
            {
                _stumbleT = Mathf.Max(0f, _stumbleT - dt * 3f);
                pitch = Mathf.Sin(_stumbleT * Mathf.PI * 3f) * _stumbleAngle * _stumbleT;
            }

            if (_crashed)
            {
                _crashT = Mathf.Min(1f, _crashT + dt * _crashSpeed);
                pitch = Mathf.Lerp(0f, _crashAngle, Mathf.SmoothStep(0f, 1f, _crashT));
                transform.localPosition = new Vector3(0f, 0f, Mathf.Lerp(0f, -0.6f, _crashT));
            }

            transform.localRotation = Quaternion.Euler(pitch, Yaw, _lean);
        }
    }
}
