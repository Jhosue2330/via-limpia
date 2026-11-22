using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.Player;
using UnityEngine;

namespace ViaLimpia
{
    /// <summary>
    /// Cámara con más vida: el campo de visión se abre con la velocidad y en el jetpack,
    /// da un pequeño golpe al saltar y se inclina un poco al cambiar de carril.
    /// Trabaja junto a CameraFollow (que mueve la posición).
    /// </summary>
    [RequireComponent(typeof(Camera))]
    [DefaultExecutionOrder(200)]
    public class CameraJuice : MonoBehaviour
    {
        [SerializeField] private float _baseFov = 60f;
        [SerializeField] private float _maxSpeedFov = 70f;
        [SerializeField] private float _jetpackFov = 74f;

        private Camera _cam;
        private float _kick;
        private float _roll;

        private void Awake()
        {
            _cam = GetComponent<Camera>();
            _baseFov = _cam.fieldOfView;
            _maxSpeedFov = _baseFov + 9f;
            _jetpackFov = _baseFov + 14f;
        }

        private void OnEnable()
        {
            PlayerController.Jumped += OnJump;
            PlayerController.Landed += OnLand;
            PlayerController.LaneChanged += OnLane;
        }

        private void OnDisable()
        {
            PlayerController.Jumped -= OnJump;
            PlayerController.Landed -= OnLand;
            PlayerController.LaneChanged -= OnLane;
        }

        private void OnJump(Vector3 _) => _kick = 2.5f;
        private void OnLand(Vector3 _) => _kick = -1.5f;
        private void OnLane(int dir) => _roll = -dir * 1.6f;

        private void LateUpdate()
        {
            var gm = GameManager.Instance;
            var spawner = LevelSpawner.Instance;
            var player = PlayerController.Instance;
            float target = _baseFov;
            if (gm != null && gm.CurrentState == GameState.Playing && spawner != null && !spawner.HasArrived)
            {
                target = Mathf.Lerp(_baseFov, _maxSpeedFov, spawner.SpeedRatio);
                if (player != null && player.JetpackState == JetpackPhase.Flying) target = _jetpackFov;
            }
            if (spawner != null && spawner.HasArrived) target = _baseFov - 6f;

            float dt = Time.unscaledDeltaTime;
            _kick = Mathf.Lerp(_kick, 0f, 8f * dt);
            _roll = Mathf.Lerp(_roll, 0f, 6f * dt);
            _cam.fieldOfView = Mathf.Lerp(_cam.fieldOfView, target + _kick, 1f - Mathf.Exp(-4f * dt));

            // Inclinación (roll) suave encima de la rotación que pone CameraFollow.
            if (Mathf.Abs(_roll) > 0.01f) transform.rotation *= Quaternion.Euler(0f, 0f, _roll);
        }
    }
}
