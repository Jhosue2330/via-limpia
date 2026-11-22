using System.Collections;
using System.Collections.Generic;
using SubwaySurfers.Core;
using SubwaySurfers.Level;
using SubwaySurfers.PowerUps;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SubwaySurfers.Player
{
    public enum JetpackPhase
    {
        None,
        Flying,
        Landing
    }

    /// <summary>
    /// Control de Piru: 3 carriles, salto, rodar, jetpack, choques y celebración en la meta.
    /// Usa física propia (sin Rigidbody): el jugador se queda en Z = 0 y el mundo se mueve hacia él.
    /// </summary>
    public class PlayerController : MonoBehaviour
    {
        public static PlayerController Instance { get; private set; }

        // Eventos para efectos visuales y de sonido (ViaLimpia.FXManager, CameraJuice).
        public static event System.Action<Vector3> Jumped;
        public static event System.Action<Vector3> Landed;
        public static event System.Action<int> LaneChanged;
        public static event System.Action<Vector3> Crashed;

        [Header("Sensación del salto")]
        [SerializeField] private float _coyoteTime = 0.12f;
        [SerializeField] private float _jumpBufferTime = 0.16f;
        [SerializeField] private float _shortJumpGravity = 1.7f;
        [SerializeField] private float _laneSmoothTime = 0.065f;
        private float _coyoteTimer;
        private float _jumpBufferTimer;
        private bool _jumpFromKey;
        private float _laneVelocity;

        [Header("Carriles")]
        [SerializeField] private float[] _lanes = { -3f, 0f, 3f };
        [SerializeField] private float _laneChangeSpeed = 22f;

        [Header("Salto y gravedad")]
        [SerializeField] private float _jumpForce = 17f;
        [SerializeField] private float _superJumpForce = 24f;
        [SerializeField] private float _gravity = 55f;
        [SerializeField] private float _fastDropForce = 30f;
        [SerializeField] private float _rollDuration = 0.75f;

        [Header("Cuerpo")]
        [SerializeField] private float _standingHeight = 1.8f;
        [SerializeField] private float _rollingHeight = 0.8f;
        [SerializeField] private float _halfWidth = 0.35f;
        [SerializeField] private float _halfDepth = 0.35f;
        [SerializeField] private float _stepTolerance = 0.35f;
        [SerializeField] private float _rampSnapLimit = 1.2f;

        [Header("Jetpack")]
        [SerializeField] private float _jetpackAscendSpeed = 9f;
        [SerializeField] private float _jetpackDescendSpeed = 7f;
        [SerializeField] private float _landingInvincibility = 1.5f;

        [Header("Táctil")]
        [SerializeField] private float _minSwipeDistance = 50f;
        [SerializeField] private float _doubleTapMaxDelay = 0.3f;

        [Header("Choques")]
        [SerializeField] private float _stumbleDuration = 2.5f;
        [SerializeField] private float _shieldInvincibility = 1.2f;
        [SerializeField] private bool _godMode;

        [Header("Referencias")]
        [SerializeField] private Animator _animator;
        [SerializeField] private CameraFollow _cameraFollow;
        [SerializeField] private Transform _modelRoot;
        [SerializeField] private PlayerVisualFX _visualFX;

        [Header("Animación y meta")]
        [SerializeField] private float _jumpClipSeconds = 0.9f;
        [SerializeField] private float _arrivalDanceSeconds = 4.5f;
        [SerializeField] private float _turnDuration = 0.6f;

        private static readonly int HashIsRunning = Animator.StringToHash("IsRunning");
        private static readonly int HashJump = Animator.StringToHash("Jump");
        private static readonly int HashRoll = Animator.StringToHash("Roll");
        private static readonly int HashStumble = Animator.StringToHash("Stumble");
        private static readonly int HashIsDead = Animator.StringToHash("IsDead");
        private static readonly int HashGrounded = Animator.StringToHash("Grounded");
        private static readonly int HashRunSpeed = Animator.StringToHash("RunSpeed");
        private static readonly int HashJumpSpeed = Animator.StringToHash("JumpSpeed");
        private static readonly int HashFlying = Animator.StringToHash("Flying");
        private static readonly int HashDance = Animator.StringToHash("Dance");

        private bool _hasRunSpeed, _hasJumpSpeed, _hasFlying, _hasDance;
        private bool _celebrating;
        private CapsuleCollider _capsule;
        private float _originalColliderHeight;
        private Vector3 _originalColliderCenter;
        private Renderer[] _modelRenderers;

        private int _currentLaneIndex = 1;
        private int _previousLaneIndex = 1;
        private float _verticalVelocity;
        private bool _grounded = true;
        private bool _isRolling;
        private float _rollTimer;
        private bool _rollOnLanding;
        private JetpackPhase _jetpackPhase = JetpackPhase.None;
        private float _flightHeight;
        private bool _isDead;
        private float _invincibleTimer;
        private float _stumbleTimer;
        private float _blinkTimer;
        private bool _blinkVisible = true;
        private float _prevX;

        private bool _trackingPointer;
        private bool _swipeConsumed;
        private Vector2 _touchStartPos;
        private float _lastTapTime = -1f;
        private Vector2 _lastTapPos;
        private PointerEventData _pointerData;
        private readonly List<RaycastResult> _raycastResults = new List<RaycastResult>();

        // ---------------- Propiedades ----------------
        public bool IsDead => _isDead;
        public bool IsInvincible => _invincibleTimer > 0f || _godMode || _jetpackPhase != JetpackPhase.None;
        public bool IsGrounded => _grounded;
        public bool IsRolling => _isRolling;
        public bool HasLanded { get; private set; }
        public int CurrentLane => _currentLaneIndex;
        public float CurrentHeight => transform.position.y;
        public JetpackPhase JetpackState => _jetpackPhase;
        public float ArrivalDanceSeconds => _arrivalDanceSeconds;
        public Transform ModelRoot => _modelRoot;
        public float[] Lanes => _lanes;

        // ---------------- Ciclo de vida ----------------
        private void Awake()
        {
            Instance = this;
            _capsule = GetComponent<CapsuleCollider>();
            if (_capsule != null)
            {
                _originalColliderHeight = _capsule.height;
                _originalColliderCenter = _capsule.center;
            }
            if (_modelRoot == null) _modelRoot = transform.Find("Model");
            if (_animator == null) _animator = GetComponentInChildren<Animator>(true);
            if (_visualFX == null && _modelRoot != null) _visualFX = _modelRoot.GetComponent<PlayerVisualFX>();
            if (_cameraFollow == null) _cameraFollow = FindFirstObjectByType<CameraFollow>();
            _modelRenderers = _modelRoot != null ? _modelRoot.GetComponentsInChildren<Renderer>(true) : new Renderer[0];

            if (_animator != null)
            {
                _animator.applyRootMotion = false;
                foreach (var p in _animator.parameters)
                {
                    if (p.nameHash == HashRunSpeed) _hasRunSpeed = true;
                    else if (p.nameHash == HashJumpSpeed) _hasJumpSpeed = true;
                    else if (p.nameHash == HashFlying) _hasFlying = true;
                    else if (p.nameHash == HashDance) _hasDance = true;
                }
            }
        }

        public void ResetPlayer()
        {
            StopAllCoroutines();
            _currentLaneIndex = 1;
            _previousLaneIndex = 1;
            _verticalVelocity = 0f;
            _grounded = true;
            _isRolling = false;
            _rollTimer = 0f;
            _rollOnLanding = false;
            _jetpackPhase = JetpackPhase.None;
            _isDead = false;
            _invincibleTimer = 0f;
            _stumbleTimer = 0f;
            _celebrating = false;
            HasLanded = false;
            _laneVelocity = 0f;
            _jumpBufferTimer = 0f;
            _coyoteTimer = 0f;
            _jumpFromKey = false;
            transform.position = new Vector3(_lanes[1], 0f, 0f);
            _prevX = transform.position.x;
            SetColliderRolling(false);
            SetModelVisible(true);
            SetYaw(0f);
            if (_visualFX != null) _visualFX.ResetFX();
            if (_animator != null)
            {
                _animator.Rebind();
                _animator.Update(0f);
            }
            if (_cameraFollow != null) _cameraFollow.ResetCamera();
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            if (gm == null) return;

            bool playing = gm.CurrentState == GameState.Playing;
            var spawner = LevelSpawner.Instance;

            if (playing && !_isDead && !_celebrating)
            {
                if (spawner != null && spawner.HasArrived)
                {
                    StartCoroutine(CelebrationRoutine());
                }
                else if (spawner == null || !spawner.IsBraking)
                {
                    HandleInput();
                    HandlePointerGestures();
                }
            }

            if (playing && !_isDead)
            {
                Simulate(Time.deltaTime);
                if (!_celebrating && (spawner == null || !spawner.HasArrived)) CheckObstacleCollisions();
                UpdateTimers(Time.deltaTime);
            }

            UpdateAnimator(gm);
        }

        // ---------------- Entrada ----------------
        private void HandleInput()
        {
            if (Input.GetKeyDown(KeyCode.A) || Input.GetKeyDown(KeyCode.LeftArrow)) ChangeLane(-1);
            if (Input.GetKeyDown(KeyCode.D) || Input.GetKeyDown(KeyCode.RightArrow)) ChangeLane(1);
            if (Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.UpArrow))
            {
                // Buffer: si aún está en el aire, el salto se hace al tocar el suelo.
                _jumpBufferTimer = _jumpBufferTime;
                _jumpFromKey = true;
                TryBufferedJump();
            }
            if (Input.GetKeyDown(KeyCode.S) || Input.GetKeyDown(KeyCode.DownArrow)) Roll();
            if (Input.GetKeyDown(KeyCode.E)) PowerUpManager.Instance?.TryActivateHoverboard();
        }

        private void HandlePointerGestures()
        {
            if (Input.GetMouseButtonDown(0))
            {
                if (IsPointerOverUI(Input.mousePosition)) return;
                _trackingPointer = true;
                _swipeConsumed = false;
                _touchStartPos = Input.mousePosition;

                // Doble toque = tabla.
                if (Time.unscaledTime - _lastTapTime < _doubleTapMaxDelay &&
                    Vector2.Distance(_lastTapPos, _touchStartPos) < _minSwipeDistance)
                {
                    PowerUpManager.Instance?.TryActivateHoverboard();
                    _lastTapTime = -1f;
                }
                else
                {
                    _lastTapTime = Time.unscaledTime;
                    _lastTapPos = _touchStartPos;
                }
            }

            if (_trackingPointer && Input.GetMouseButton(0) && !_swipeConsumed)
            {
                Vector2 delta = (Vector2)Input.mousePosition - _touchStartPos;
                if (delta.magnitude >= _minSwipeDistance)
                {
                    _swipeConsumed = true;
                    if (Mathf.Abs(delta.x) > Mathf.Abs(delta.y)) ChangeLane(delta.x > 0 ? 1 : -1);
                    else if (delta.y > 0) Jump();
                    else Roll();
                }
            }

            if (Input.GetMouseButtonUp(0)) _trackingPointer = false;
        }

        private bool IsPointerOverUI(Vector2 screenPos)
        {
            var es = EventSystem.current;
            if (es == null) return false;
            if (_pointerData == null) _pointerData = new PointerEventData(es);
            _pointerData.position = screenPos;
            _raycastResults.Clear();
            es.RaycastAll(_pointerData, _raycastResults);
            return _raycastResults.Count > 0;
        }

        // ---------------- Acciones ----------------
        public void ChangeLane(int direction)
        {
            int target = Mathf.Clamp(_currentLaneIndex + direction, 0, _lanes.Length - 1);
            if (target == _currentLaneIndex) return;
            _previousLaneIndex = _currentLaneIndex;
            _currentLaneIndex = target;
            AudioManager.Instance?.Play(SfxType.LaneChange, 0.6f);
            if (_visualFX != null) _visualFX.PlayLean(direction);
            LaneChanged?.Invoke(direction);
            LevelSpawner.Instance?.NotifyPlayerAction(TutorialStep.Lane);
        }

        /// <summary>Salto inmediato (táctil, tutorial y pruebas). Cuenta como salto completo.</summary>
        public void Jump()
        {
            _jumpFromKey = false;
            DoJump();
        }

        private void TryBufferedJump()
        {
            if (_jumpBufferTimer > 0f && (_grounded || _coyoteTimer > 0f) && _jetpackPhase == JetpackPhase.None)
                DoJump();
        }

        private void DoJump()
        {
            if (_jetpackPhase != JetpackPhase.None) return;
            if (!_grounded && _coyoteTimer <= 0f) return;
            bool super = PowerUpManager.Instance != null && PowerUpManager.Instance.IsSneakersActive;
            _verticalVelocity = super ? _superJumpForce : _jumpForce;
            _grounded = false;
            _coyoteTimer = 0f;
            _jumpBufferTimer = 0f;
            if (_isRolling) EndRoll();
            if (_animator != null) _animator.SetTrigger(HashJump);
            AudioManager.Instance?.Play(SfxType.Jump, 0.6f, super ? 1.25f : 1f);
            if (_visualFX != null) _visualFX.Squash(-1f);
            Jumped?.Invoke(transform.position);
            LevelSpawner.Instance?.NotifyPlayerAction(TutorialStep.Jump);
        }

        public void Roll()
        {
            if (_jetpackPhase != JetpackPhase.None) return;
            LevelSpawner.Instance?.NotifyPlayerAction(TutorialStep.Roll);
            if (!_grounded)
            {
                // En el aire: bajar rápido y rodar al aterrizar.
                _verticalVelocity = -_fastDropForce;
                _rollOnLanding = true;
                return;
            }
            StartRoll();
        }

        private void StartRoll()
        {
            _isRolling = true;
            _rollTimer = _rollDuration;
            SetColliderRolling(true);
            if (_animator != null) _animator.SetTrigger(HashRoll);
            AudioManager.Instance?.Play(SfxType.Roll, 0.5f);
        }

        public void EndRoll()
        {
            _isRolling = false;
            _rollTimer = 0f;
            SetColliderRolling(false);
        }

        private void SetColliderRolling(bool rolling)
        {
            if (_capsule == null) return;
            if (rolling)
            {
                _capsule.height = _rollingHeight;
                _capsule.center = new Vector3(_originalColliderCenter.x, _rollingHeight * 0.5f, _originalColliderCenter.z);
            }
            else
            {
                _capsule.height = _originalColliderHeight;
                _capsule.center = _originalColliderCenter;
            }
        }

        // ---------------- Jetpack ----------------
        public void BeginJetpack(float flightHeight)
        {
            if (_isRolling) EndRoll();
            _flightHeight = flightHeight;
            _jetpackPhase = JetpackPhase.Flying;
            _verticalVelocity = 0f;
            _grounded = false;
        }

        public void EndJetpack()
        {
            if (_jetpackPhase == JetpackPhase.None) return;
            _jetpackPhase = JetpackPhase.Landing;
        }

        // ---------------- Simulación ----------------
        private void Simulate(float dt)
        {
            Vector3 pos = transform.position;
            _prevX = pos.x;
            float targetX = _lanes[_currentLaneIndex];
            // Cambio de carril con suavizado (arranca rápido y frena suave al llegar).
            pos.x = dt > 0f ? Mathf.SmoothDamp(pos.x, targetX, ref _laneVelocity, _laneSmoothTime, _laneChangeSpeed * 2f, dt) : pos.x;
            if (Mathf.Abs(pos.x - targetX) < 0.01f) { pos.x = targetX; _laneVelocity = 0f; }
            pos.z = 0f;
            bool wasGrounded = _grounded;
            pos.y = HandleVerticalMovement(pos.x, pos.y, dt);
            transform.position = pos;

            // Coyote time: un instante para saltar después de salir del borde de un tren.
            if (_grounded) _coyoteTimer = _coyoteTime;
            else if (wasGrounded && _verticalVelocity <= 0f) _coyoteTimer = _coyoteTime;
            else _coyoteTimer -= dt;
            if (_jumpBufferTimer > 0f)
            {
                _jumpBufferTimer -= dt;
                TryBufferedJump();
            }
        }

        private float HandleVerticalMovement(float x, float currentY, float dt)
        {
            if (_jetpackPhase == JetpackPhase.Flying)
            {
                _grounded = false;
                return Mathf.MoveTowards(currentY, _flightHeight, _jetpackAscendSpeed * dt);
            }

            float ground = ComputeGroundHeight(x, currentY);

            if (_jetpackPhase == JetpackPhase.Landing)
            {
                float y = Mathf.MoveTowards(currentY, ground, _jetpackDescendSpeed * dt);
                if (y <= ground + 0.01f)
                {
                    _jetpackPhase = JetpackPhase.None;
                    _grounded = true;
                    _verticalVelocity = 0f;
                    _invincibleTimer = Mathf.Max(_invincibleTimer, _landingInvincibility);
                    return ground;
                }
                return y;
            }

            // Subir por la rampa (o pequeños escalones) sin saltar.
            if (_grounded && ground > currentY && ground - currentY <= _rampSnapLimit)
                return ground;

            // Salto variable: si suelta la tecla mientras sube, el salto es más corto.
            bool held = Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.Space) || Input.GetKey(KeyCode.UpArrow);
            float g = _gravity;
            if (_verticalVelocity > 0f && _jumpFromKey && !held) g *= _shortJumpGravity;
            if (_verticalVelocity < 0f) g *= 1.15f; // caída un poco más rápida = salto más "jugoso"
            _verticalVelocity -= g * dt;
            float newY = currentY + _verticalVelocity * dt;

            if (newY <= ground)
            {
                bool wasAirborne = !_grounded;
                newY = ground;
                _verticalVelocity = 0f;
                _grounded = true;
                if (wasAirborne)
                {
                    HasLanded = true;
                    _jumpFromKey = false;
                    if (_visualFX != null) _visualFX.Squash(1f);
                    Landed?.Invoke(new Vector3(transform.position.x, newY, 0f));
                    if (_rollOnLanding)
                    {
                        _rollOnLanding = false;
                        StartRoll();
                    }
                }
            }
            else if (newY > ground + 0.05f)
            {
                _grounded = false;
            }
            return newY;
        }

        /// <summary>Altura del suelo bajo Piru: 0, el techo de un tren o la rampa.</summary>
        public float ComputeGroundHeight(float x, float currentY)
        {
            float ground = 0f;
            var spawner = LevelSpawner.Instance;
            if (spawner == null) return ground;
            var obstacles = spawner.ActiveObstacles;
            for (int i = 0; i < obstacles.Count; i++)
            {
                var o = obstacles[i];
                if (o == null || !o.isActiveAndEnabled) continue;
                if (Mathf.Abs(o.transform.position.x - x) > o.HalfWidth) continue;
                if (o.TryGetSurface(0f, out float h))
                {
                    if (h <= currentY + _stepTolerance || (o.HasRamp && h <= currentY + _rampSnapLimit))
                        ground = Mathf.Max(ground, h);
                }
            }
            return ground;
        }

        // ---------------- Choques ----------------
        private void CheckObstacleCollisions()
        {
            if (_jetpackPhase != JetpackPhase.None) return;
            var spawner = LevelSpawner.Instance;
            if (spawner == null) return;

            float x = transform.position.x;
            float y = transform.position.y;
            float height = _isRolling ? _rollingHeight : _standingHeight;
            var obstacles = spawner.ActiveObstacles;

            for (int i = obstacles.Count - 1; i >= 0; i--)
            {
                if (i >= obstacles.Count) continue;
                var o = obstacles[i];
                if (o == null || !o.isActiveAndEnabled || o.IsSmashed) continue;

                float ox = o.transform.position.x;
                if (Mathf.Abs(ox - x) >= o.HalfWidth + _halfWidth) continue;
                if (!o.IntersectsSolid(y + _stepTolerance, y + height, -_halfDepth, _halfDepth)) continue;

                // ¿Está parado encima (techo del tren)?
                if (o.Type == ObstacleType.Train && y >= o.TopHeight - _stepTolerance) continue;

                bool wasInSameLane = Mathf.Abs(ox - _prevX) < o.HalfWidth + _halfWidth - 0.05f;
                bool frontal = wasInSameLane || o.NearZ > -0.2f;

                if (!frontal && !IsInvincible)
                {
                    HandleSideStumble();
                    return;
                }
                if (frontal) HandleFrontalCrash(o);
                return;
            }
        }

        private bool WouldHitWhenStanding(Obstacle o)
        {
            float y = transform.position.y;
            return o.IntersectsSolid(y + _stepTolerance, y + _standingHeight, -_halfDepth, _halfDepth);
        }

        private void HandleFrontalCrash(Obstacle o)
        {
            if (_invincibleTimer > 0f || _godMode) return;

            var power = PowerUpManager.Instance;
            if (power != null && power.HasShield)
            {
                power.ConsumeShield();
                o.Smash();
                AudioManager.Instance?.Play(SfxType.Smash);
                _cameraFollow?.Shake(0.25f, 0.25f);
                StartCoroutine(TemporaryInvincibility(_shieldInvincibility));
                return;
            }
            TriggerGameOver();
        }

        private void HandleSideStumble()
        {
            // Rebota al carril anterior. Si ya estaba tropezando, se cae.
            int back = _previousLaneIndex;
            _previousLaneIndex = _currentLaneIndex;
            _currentLaneIndex = back;
            Vector3 p = transform.position;
            p.x = _prevX;
            transform.position = p;

            if (_stumbleTimer > 0f && !(PowerUpManager.Instance != null && PowerUpManager.Instance.HasShield))
            {
                TriggerGameOver();
                return;
            }
            _stumbleTimer = _stumbleDuration;
            if (_animator != null) _animator.SetTrigger(HashStumble);
            if (_visualFX != null) _visualFX.PlayStumble();
            _cameraFollow?.Shake(0.2f, 0.15f);
            AudioManager.Instance?.Play(SfxType.Stumble);
        }

        private IEnumerator TemporaryInvincibility(float seconds)
        {
            _invincibleTimer = Mathf.Max(_invincibleTimer, seconds);
            yield return null;
        }

        public void TriggerGameOver()
        {
            if (_isDead) return;
            _isDead = true;
            if (_isRolling) EndRoll();
            if (_animator != null) _animator.SetBool(HashIsDead, true);
            if (_visualFX != null) _visualFX.PlayCrash();
            _cameraFollow?.Shake(0.4f, 0.35f);
            Crashed?.Invoke(transform.position);
            AudioManager.Instance?.Play(SfxType.Crash);
            SetModelVisible(true);
            GameManager.Instance?.TriggerGameOver();
        }

        // ---------------- Temporizadores ----------------
        private void UpdateTimers(float dt)
        {
            if (_isRolling)
            {
                _rollTimer -= dt;
                if (_rollTimer <= 0f)
                {
                    // No se levanta si hay una barrera alta encima.
                    bool blocked = false;
                    var spawner = LevelSpawner.Instance;
                    if (spawner != null)
                    {
                        foreach (var o in spawner.ActiveObstacles)
                        {
                            if (o == null || !o.isActiveAndEnabled) continue;
                            if (Mathf.Abs(o.transform.position.x - transform.position.x) >= o.HalfWidth + _halfWidth) continue;
                            if (WouldHitWhenStanding(o)) { blocked = true; break; }
                        }
                    }
                    if (!blocked) EndRoll();
                }
            }

            if (_stumbleTimer > 0f) _stumbleTimer -= dt;

            if (_invincibleTimer > 0f)
            {
                _invincibleTimer -= dt;
                _blinkTimer -= dt;
                if (_blinkTimer <= 0f)
                {
                    _blinkTimer = 0.1f;
                    _blinkVisible = !_blinkVisible;
                    SetModelVisible(_blinkVisible);
                }
                if (_invincibleTimer <= 0f) SetModelVisible(true);
            }
        }

        public void SetModelVisible(bool visible)
        {
            _blinkVisible = visible;
            foreach (var r in _modelRenderers)
                if (r != null) r.enabled = visible;
        }

        // ---------------- Animación ----------------
        private void UpdateAnimator(GameManager gm)
        {
            if (_animator == null) return;
            bool playing = gm.CurrentState == GameState.Playing || gm.CurrentState == GameState.LevelComplete;
            var spawner = LevelSpawner.Instance;
            bool running = gm.CurrentState == GameState.Playing && !_isDead && !_celebrating &&
                           (spawner == null || !spawner.HasArrived);

            _animator.SetBool(HashIsRunning, running);
            _animator.SetBool(HashGrounded, _grounded);
            _animator.SetBool(HashIsDead, _isDead);
            if (_hasFlying) _animator.SetBool(HashFlying, _jetpackPhase == JetpackPhase.Flying);
            if (_hasRunSpeed)
            {
                float ratio = spawner != null ? spawner.SpeedRatio : 0f;
                _animator.SetFloat(HashRunSpeed, Mathf.Lerp(1f, 1.4f, ratio));
            }
            if (_hasJumpSpeed) _animator.SetFloat(HashJumpSpeed, _jumpClipSeconds > 0f ? 1f / _jumpClipSeconds : 1f);
            if (!playing && !_celebrating && _hasDance) _animator.SetInteger(HashDance, 0);
        }

        // ---------------- Meta ----------------
        /// <summary>Al frenar en el botadero Piru vuelve al carril central.</summary>
        public void SimulateFinish()
        {
            _previousLaneIndex = _currentLaneIndex;
            _currentLaneIndex = 1;
        }

        private IEnumerator CelebrationRoutine()
        {
            _celebrating = true;
            if (_isRolling) EndRoll();
            _jetpackPhase = JetpackPhase.None;
            _currentLaneIndex = 1;

            // Esperar a tocar el suelo.
            float wait = 0f;
            while (!_grounded && wait < 2f) { wait += Time.deltaTime; yield return null; }

            GameManager.Instance?.CompleteLevel();
            AudioManager.Instance?.Play(SfxType.Victory);
            _cameraFollow?.SetVictoryFraming(true);

            // Girar hacia la cámara.
            float t = 0f;
            while (t < _turnDuration)
            {
                t += Time.deltaTime;
                SetYaw(Mathf.Lerp(0f, 180f, Mathf.SmoothStep(0f, 1f, t / _turnDuration)));
                yield return null;
            }
            SetYaw(180f);

            if (_animator != null && _hasDance) _animator.SetInteger(HashDance, Random.Range(1, 4));
            _cameraFollow?.PlayCelebration();
        }

        public void SetYaw(float yaw)
        {
            if (_visualFX != null) _visualFX.Yaw = yaw;
            else if (_modelRoot != null) _modelRoot.localRotation = Quaternion.Euler(0f, yaw, 0f);
        }
    }
}
