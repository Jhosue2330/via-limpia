using UnityEngine;

namespace SubwaySurfers.Player
{
    /// <summary>
    /// Efectos visuales del modelo de Piru: inclinación al cambiar de carril, tropiezo, caída,
    /// giro (yaw) y "squash & stretch" (se estira al saltar y se aplasta al aterrizar).
    /// Va en el objeto "Model", hijo del Player.
    /// </summary>
    public class PlayerVisualFX : MonoBehaviour
    {
        [SerializeField] private float _leanAngle = 14f;
        [SerializeField] private float _leanReturnSpeed = 6f;
        [SerializeField] private float _stumbleAngle = 18f;
        [SerializeField] private float _crashAngle = -80f;
        [SerializeField] private float _crashSpeed = 4f;
        [SerializeField] private float _squashAmount = 0.16f;
        [SerializeField] private float _squashSpring = 14f;

        private float _lean;
        private float _stumbleT;
        private bool _crashed;
        private float _crashT;
        private float _squash;      // >0 aplastado, <0 estirado
        private float _squashVel;

        public float Yaw { get; set; }

        public void ResetFX()
        {
            _lean = 0f;
            _stumbleT = 0f;
            _crashed = false;
            _crashT = 0f;
            _squash = 0f;
            _squashVel = 0f;
            Yaw = 0f;
            transform.localRotation = Quaternion.identity;
            transform.localPosition = Vector3.zero;
            transform.localScale = Vector3.one;
        }

        public void PlayLean(int direction) => _lean = -direction * _leanAngle;

        public void PlayStumble() => _stumbleT = 1f;

        public void PlayCrash()
        {
            _crashed = true;
            _crashT = 0f;
        }

        /// <summary>1 = aplastar (aterrizaje), -1 = estirar (salto).</summary>
        public void Squash(float direction) => _squash = Mathf.Clamp(direction, -1f, 1f);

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

            // Resorte amortiguado hacia 0 (rebote elástico).
            float accel = -_squashSpring * _squashSpring * _squash - 2f * 0.55f * _squashSpring * _squashVel;
            _squashVel += accel * dt;
            _squash += _squashVel * dt;
            float s = _squash * _squashAmount;
            transform.localScale = new Vector3(1f + s * 0.7f, 1f - s, 1f + s * 0.7f);

            transform.localRotation = Quaternion.Euler(pitch, Yaw, _lean);
        }
    }
}
