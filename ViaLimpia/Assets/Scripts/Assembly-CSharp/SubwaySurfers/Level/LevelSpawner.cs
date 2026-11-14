using System;
using System.Collections.Generic;
using SubwaySurfers.Core;
using SubwaySurfers.Pickups;
using SubwaySurfers.Player;
using UnityEngine;
using Random = UnityEngine.Random;

namespace SubwaySurfers.Level
{
    public enum TutorialStep
    {
        None,
        Lane,
        Jump,
        Roll,
        Done
    }

    [Serializable]
    public struct TutorialHint
    {
        public TutorialStep Step;
        public string Title;
        public string Keys;

        public TutorialHint(TutorialStep step, string title, string keys)
        {
            Step = step;
            Title = title;
            Keys = keys;
        }
    }

    /// <summary>
    /// Arma y mueve el nivel. Piru se queda en Z = 0 y todo lo demás avanza hacia él.
    /// Genera filas de obstáculos dejando siempre un carril seguro, coloca la basura,
    /// los power-ups, la meta (botadero) y frena a Piru al llegar. El nivel 1 es un tutorial.
    /// </summary>
    public class LevelSpawner : MonoBehaviour
    {
        public static LevelSpawner Instance { get; private set; }

        public event Action<TutorialHint> OnTutorialHint;

        [Header("Velocidad")]
        [SerializeField] private float _initialSpeed = GameManager.LevelStartSpeed;
        [SerializeField] private float _accelerationRate = 0.12f;
        [SerializeField] private float _maxSpeed = GameManager.LevelMaxSpeed;
        [SerializeField] private Vector2 _difficultySpeedRange = new Vector2(0f, 5f);

        [Header("Tramos")]
        [SerializeField] private string _chunkPoolTag = "LevelChunk";
        [SerializeField] private int _maxActiveChunks = 6;
        [SerializeField] private float _firstChunkZ = -50f;
        [SerializeField] private float _recycleBehindZ = -60f;

        [Header("Generación")]
        [SerializeField] private float[] _laneX = { -3f, 0f, 3f };
        [SerializeField] private float _spawnHorizon = 160f;
        [SerializeField] private float _firstRowZ = 45f;
        [SerializeField] private float _rowGapEasy = 24f;
        [SerializeField] private float _rowGapHard = 14f;
        [SerializeField] private float _reactionGap = 10f;
        [SerializeField] private float _despawnZ = -25f;
        [SerializeField] private float _powerUpEvery = 170f;

        [Header("Meta")]
        [SerializeField] private FinishZone _finishZone;
        [SerializeField] private float _finishRunway = 70f;
        [SerializeField] private float _brakeDistance = 28f;
        [SerializeField] private float _stopOffset = -4f;
        [SerializeField] private float _noPowerUpDistance = 120f;

        [Header("Etiquetas del pool")]
        [SerializeField] private string _lowBarrierTag = "LowBarrier";
        [SerializeField] private string _highBarrierTag = "HighBarrier";
        [SerializeField] private string _staticTrainTag = "StaticTrain";
        [SerializeField] private string _movingTrainTag = "MovingTrain";
        [SerializeField] private string _trainWagonTag = "TrainWagon";
        [SerializeField] private string _coinTag = "Coin";
        [SerializeField] private string[] _coinTags = new string[0];
        [SerializeField] private string[] _powerUpTags = { "PU_Magnet", "PU_Jetpack", "PU_Sneakers", "PU_Multiplier" };
        [SerializeField] private float[] _powerUpWeights = { 3f, 2f, 2f, 2f };

        [Header("Basura")]
        [SerializeField] private float _coinHeight = 0.8f;
        [SerializeField] private float _coinSpacing = 2.6f;

        [Header("Tutorial")]
        [SerializeField] private float _tutorialSpawnZ = 55f;
        [SerializeField] private float _tutorialLaneTrigger = 16f;
        [SerializeField] private float _tutorialJumpTrigger = 8f;
        [SerializeField] private float _tutorialRollTrigger = 8f;

        private const float StaticTrainLength = 20.8f;

        private readonly List<LevelChunk> _chunks = new List<LevelChunk>();
        private readonly List<Obstacle> _obstacles = new List<Obstacle>();
        private readonly List<TrackObject> _pickups = new List<TrackObject>();
        private readonly float[] _laneBusyUntil = new float[3];
        private readonly float[] _laneTrainUntil = new float[3];
        private readonly float[] _laneReservedUntil = new float[3];
        private readonly List<string> _trashBag = new List<string>();

        private float _currentSpeed;
        private float _nextRowZ;
        private int _safeLane = 1;
        private float _distanceToPowerUp;
        private int _lastTrashIndex;
        private int _level = 1;
        private float _difficulty;
        private float _levelLength = 400f;
        private float _finishZ;
        private bool _finishPlaced;
        private bool _runwayTrashPlaced;
        private bool _braking;
        private bool _arrived;
        private float _brakeStartSpeed;
        private float _brakeStartDistance;
        private int _trashSpawned;
        private bool _trackReady;
        private float _travelled;

        // Tutorial
        private TutorialStep _tutStep = TutorialStep.None;
        private Obstacle _tutObstacle;
        private int _tutLane;
        private bool _tutFrozen;
        private bool _tutAcknowledged;
        private TutorialHint _currentHint;
        private bool _isTutorial;

        // ---------------- Propiedades ----------------
        public float CurrentSpeed => _currentSpeed;
        public float Difficulty => _difficulty;
        public List<Obstacle> ActiveObstacles => _obstacles;
        public List<TrackObject> ActivePickups => _pickups;
        public bool IsTutorialActive => _isTutorial && _tutStep != TutorialStep.Done && _tutStep != TutorialStep.None;
        public TutorialHint CurrentHint => _currentHint;
        public bool IsTutorialFrozen => _tutFrozen;
        public bool IsBraking => _braking;
        public bool HasArrived => _arrived;
        public int TrashSpawned => _trashSpawned;
        public float LevelLength => _levelLength;
        public float LevelProgress => _levelLength <= 0f ? 0f : Mathf.Clamp01(_travelled / _levelLength);
        public float SpeedRatio => Mathf.InverseLerp(_initialSpeed, _maxSpeed, _currentSpeed);

        public float GetLaneX(int lane) => _laneX[Mathf.Clamp(lane, 0, _laneX.Length - 1)];

        // ---------------- Ciclo de vida ----------------
        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            if (_finishZone == null) _finishZone = FindFirstObjectByType<FinishZone>(FindObjectsInactive.Include);
        }

        private void Start()
        {
            if (_coinTags == null || _coinTags.Length == 0)
            {
                // Si el setup no llenó la lista, usar todos los pools que empiecen con "Trash_".
                var pooler = ObjectPooler.Instance;
                if (pooler != null)
                {
                    var list = new List<string>();
                    foreach (var p in pooler.Pools)
                        if (p != null && p.tag != null && p.tag.StartsWith("Trash_")) list.Add(p.tag);
                    _coinTags = list.ToArray();
                }
            }
            InitializeChunks();
            if (_finishZone != null) _finishZone.gameObject.SetActive(false);
        }

        // ---------------- Inicio de nivel ----------------
        public void BeginLevel(int level, bool tutorial)
        {
            ClearTrackObjects();
            RestoreTimeScale();

            _level = level;
            _isTutorial = tutorial;
            _difficulty = Mathf.Clamp01((level - 1) / (float)(GameManager.LevelCount - 1));
            _levelLength = (tutorial ? 420f : 380f) + 45f * (level - 1);
            float extra = Mathf.Lerp(_difficultySpeedRange.x, _difficultySpeedRange.y, _difficulty);
            _currentSpeed = _initialSpeed + extra;

            _travelled = 0f;
            _finishZ = _levelLength;
            _finishPlaced = false;
            _runwayTrashPlaced = false;
            _braking = false;
            _arrived = false;
            _trashSpawned = 0;
            _safeLane = 1;
            _distanceToPowerUp = _powerUpEvery;
            _nextRowZ = _firstRowZ;
            for (int i = 0; i < 3; i++) { _laneBusyUntil[i] = -999f; _laneTrainUntil[i] = -999f; _laneReservedUntil[i] = -999f; }
            RefillTrashBag();

            InitializeChunks();

            if (_finishZone != null)
            {
                _finishZone.gameObject.SetActive(true);
                _finishZone.transform.position = new Vector3(0f, 0f, _finishZ);
                _finishPlaced = true;
            }

            _tutStep = TutorialStep.None;
            _tutObstacle = null;
            if (_isTutorial)
            {
                _tutStep = TutorialStep.Lane;
                StartTutorialStep(_tutStep);
            }
            _trackReady = true;
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            if (gm == null || !_trackReady) return;
            if (gm.CurrentState != GameState.Playing) return;

            float dt = Time.deltaTime;
            if (!_braking && !_arrived) _currentSpeed = Mathf.Min(_maxSpeed, _currentSpeed + _accelerationRate * dt);

            if (_braking) UpdateArrival();

            float step = _currentSpeed * dt;
            MoveWorld(step, dt);

            if (!_braking && !_arrived)
            {
                if (IsTutorialActive) UpdateTutorial();
                else
                {
                    while (_nextRowZ < _spawnHorizon && _nextRowZ < _finishZ - _finishRunway)
                        GenerateRow(_nextRowZ);
                }
                if (!_runwayTrashPlaced && _finishZ - _finishRunway < _spawnHorizon) PlaceRunwayTrash();
                if (_finishZ - _stopOffset <= _brakeDistance) BeginBraking();
            }
        }

        // ---------------- Movimiento del mundo ----------------
        private void MoveWorld(float step, float dt)
        {
            _travelled += step;
            MoveChunks(step);
            MoveTrackObjects(step, dt);
            ShiftTrackers(step);
            if (_finishPlaced && _finishZone != null)
            {
                _finishZ -= step;
                _finishZone.transform.position = new Vector3(0f, 0f, _finishZ);
            }
            else _finishZ -= step;
        }

        private void MoveChunks(float step)
        {
            if (_chunks.Count == 0) return;
            float lastEnd = float.MinValue;
            foreach (var c in _chunks)
            {
                c.transform.position += Vector3.back * step;
                lastEnd = Mathf.Max(lastEnd, c.transform.position.z + c.ChunkLength);
            }
            for (int i = 0; i < _chunks.Count; i++)
            {
                var c = _chunks[i];
                if (c.transform.position.z + c.ChunkLength < _recycleBehindZ)
                {
                    c.transform.position = new Vector3(0f, 0f, lastEnd);
                    lastEnd += c.ChunkLength;
                    c.OnObjectSpawn();
                }
            }
        }

        private void MoveTrackObjects(float step, float dt)
        {
            for (int i = _obstacles.Count - 1; i >= 0; i--)
            {
                var o = _obstacles[i];
                if (o == null) { _obstacles.RemoveAt(i); continue; }
                float extra = 0f;
                var mov = o.GetComponent<MovingObstacle>();
                if (mov != null && !_braking && !_arrived) extra = mov.ExtraSpeed * dt;
                o.transform.position += Vector3.back * (step + extra);
                if (o.FarZ < _despawnZ) Despawn(o);
            }
            for (int i = _pickups.Count - 1; i >= 0; i--)
            {
                var p = _pickups[i];
                if (p == null || !p.gameObject.activeInHierarchy) { _pickups.RemoveAt(i); continue; }
                if (p.FollowsTrack) p.transform.position += Vector3.back * step;
                if (p.transform.position.z < _despawnZ) Despawn(p);
            }
        }

        private void ShiftTrackers(float step)
        {
            _nextRowZ -= step;
            for (int i = 0; i < 3; i++)
            {
                _laneBusyUntil[i] -= step;
                _laneTrainUntil[i] -= step;
                _laneReservedUntil[i] -= step;
            }
        }

        // ---------------- Tramos ----------------
        private void InitializeChunks()
        {
            var pooler = ObjectPooler.Instance;
            if (pooler == null || !pooler.HasPool(_chunkPoolTag)) return;
            foreach (var c in _chunks) if (c != null) pooler.ReturnToPool(c.gameObject);
            _chunks.Clear();
            float z = _firstChunkZ;
            for (int i = 0; i < _maxActiveChunks; i++)
            {
                var chunk = SpawnChunk(z);
                if (chunk == null) break;
                z += chunk.ChunkLength;
            }
        }

        private LevelChunk SpawnChunk(float z)
        {
            var go = ObjectPooler.Instance.SpawnFromPool(_chunkPoolTag, new Vector3(0f, 0f, z), Quaternion.identity);
            if (go == null) return null;
            var chunk = go.GetComponent<LevelChunk>();
            if (chunk == null) chunk = go.AddComponent<LevelChunk>();
            go.transform.SetParent(transform, true);
            _chunks.Add(chunk);
            return chunk;
        }

        // ---------------- Limpieza ----------------
        public void ClearTrackObjects()
        {
            var pooler = ObjectPooler.Instance;
            foreach (var o in _obstacles) if (o != null) ReturnObject(pooler, o.gameObject);
            foreach (var p in _pickups) if (p != null) ReturnObject(pooler, p.gameObject);
            _obstacles.Clear();
            _pickups.Clear();
            _trackReady = false;
            _braking = false;
            _arrived = false;
            RestoreTimeScale();
        }

        private static void ReturnObject(ObjectPooler pooler, GameObject go)
        {
            if (pooler != null) pooler.ReturnToPool(go);
            else go.SetActive(false);
        }

        public void Despawn(TrackObject obj)
        {
            if (obj == null) return;
            if (obj is Obstacle o) _obstacles.Remove(o);
            else _pickups.Remove(obj);
            ReturnObject(ObjectPooler.Instance, obj.gameObject);
        }

        // ---------------- Meta ----------------
        private void PlaceRunwayTrash()
        {
            _runwayTrashPlaced = true;
            float start = _finishZ - _finishRunway + 12f;
            float end = _finishZ - 8f;
            for (int lane = 0; lane < 3; lane++)
            {
                int count = Mathf.Max(3, Mathf.FloorToInt((end - start) / (_coinSpacing * 2f)));
                SpawnCoinLine(lane, start + lane * 1.3f, count, _coinSpacing * 2f, _coinHeight, true);
            }
        }

        private void BeginBraking()
        {
            if (_braking || _arrived) return;
            _braking = true;
            _brakeStartSpeed = Mathf.Max(4f, _currentSpeed);
            _brakeStartDistance = Mathf.Max(1f, _finishZ - _stopOffset);
            RestoreTimeScale();
            GameManager.Instance?.BeginLevelFinish(_trashSpawned);
            PlayerController.Instance?.SimulateFinish();

            // Quitar obstáculos que queden delante en la zona de llegada.
            for (int i = _obstacles.Count - 1; i >= 0; i--)
                if (_obstacles[i] != null && _obstacles[i].NearZ > 0f) Despawn(_obstacles[i]);
        }

        private void UpdateArrival()
        {
            float remaining = _finishZ - _stopOffset;
            if (remaining <= 0.05f)
            {
                _currentSpeed = 0f;
                _braking = false;
                _arrived = true;
                return;
            }
            float k = Mathf.Clamp01(remaining / _brakeStartDistance);
            _currentSpeed = Mathf.Max(1.5f, _brakeStartSpeed * Mathf.Sqrt(k));
            if (_currentSpeed * Time.deltaTime > remaining) _currentSpeed = remaining / Mathf.Max(Time.deltaTime, 0.0001f);
        }

        /// <summary>Lo usa el UI para la barra de progreso hacia el botadero.</summary>
        public void UpdateFinishZone() { }

        // ---------------- Tutorial ----------------
        private void StartTutorialStep(TutorialStep step)
        {
            _tutStep = step;
            _tutAcknowledged = false;
            float z = _tutorialSpawnZ;
            switch (step)
            {
                case TutorialStep.Lane:
                    _tutLane = 1;
                    _tutObstacle = SpawnStaticTrain(1, z, 1, false, false);
                    SpawnCoinLine(0, z - 6f, 6, _coinSpacing, _coinHeight, true);
                    SpawnCoinLine(2, z - 6f, 6, _coinSpacing, _coinHeight, true);
                    SetHint(new TutorialHint(step, "¡Cambia de carril!", "A / D"));
                    break;
                case TutorialStep.Jump:
                    for (int lane = 0; lane < 3; lane++)
                    {
                        var o = SpawnBarrier(_lowBarrierTag, lane, z, false);
                        if (lane == 1) _tutObstacle = o;
                        SpawnCoinArc(lane, z);
                    }
                    SetHint(new TutorialHint(step, "¡Salta la barrera!", "W / ESPACIO"));
                    break;
                case TutorialStep.Roll:
                    for (int lane = 0; lane < 3; lane++)
                    {
                        var o = SpawnBarrier(_highBarrierTag, lane, z, false);
                        if (lane == 1) _tutObstacle = o;
                    }
                    SetHint(new TutorialHint(step, "¡Rueda por debajo!", "S"));
                    break;
            }
            _nextRowZ = z + 30f;
        }

        private void UpdateTutorial()
        {
            if (_tutObstacle == null || !_tutObstacle.isActiveAndEnabled)
            {
                AdvanceTutorial();
                return;
            }
            if (_tutFrozen) return;

            float trigger = _tutStep == TutorialStep.Lane ? _tutorialLaneTrigger
                : _tutStep == TutorialStep.Jump ? _tutorialJumpTrigger : _tutorialRollTrigger;

            float near = _tutObstacle.NearZ;
            var player = PlayerController.Instance;

            if (_tutStep == TutorialStep.Lane && player != null && player.CurrentLane != _tutLane)
            {
                // Ya esquivó por su cuenta.
                if (near < 0f) AdvanceTutorial();
                return;
            }

            if (!_tutAcknowledged && near <= trigger && near > 0f)
            {
                _tutFrozen = true;
                Time.timeScale = 0f;
                OnTutorialHint?.Invoke(_currentHint);
            }
            else if (_tutObstacle.FarZ < -2f)
            {
                AdvanceTutorial();
            }
        }

        /// <summary>El PlayerController avisa qué acción hizo; si es la del tutorial, se continúa.</summary>
        public void NotifyPlayerAction(TutorialStep action)
        {
            if (!IsTutorialActive || !_tutFrozen) return;
            if (action != _tutStep) return;
            RestoreTimeScale();
            _tutFrozen = false;
            _tutAcknowledged = true;
            SetHint(new TutorialHint(TutorialStep.None, "", ""));
            OnTutorialHint?.Invoke(_currentHint);
            if (_tutStep == TutorialStep.Lane) _tutObstacle = null;
        }

        public void AdvanceTutorial()
        {
            RestoreTimeScale();
            _tutFrozen = false;
            _tutObstacle = null;
            var next = _tutStep + 1;
            if (next >= TutorialStep.Done)
            {
                _tutStep = TutorialStep.Done;
                SetHint(new TutorialHint(TutorialStep.Done, "¡Muy bien! Recoge toda la basura", ""));
                OnTutorialHint?.Invoke(_currentHint);
                _nextRowZ = Mathf.Max(_nextRowZ, 40f);
                return;
            }
            StartTutorialStep(next);
        }

        private void RestoreTimeScale()
        {
            _tutFrozen = false;
            var gm = GameManager.Instance;
            if (gm == null || gm.CurrentState != GameState.Paused) Time.timeScale = 1f;
        }

        private void SetHint(TutorialHint hint) => _currentHint = hint;

        // ---------------- Generación de filas ----------------
        private void GenerateRow(float z)
        {
            float diff = Mathf.Clamp01(_difficulty + LevelProgress * 0.25f);
            if (_isTutorial) diff *= 0.4f;

            // Elegir el carril seguro (se mueve como mucho un carril).
            int candidate = Mathf.Clamp(_safeLane + Random.Range(-1, 2), 0, 2);
            if (CanBecomeSafe(candidate, z)) _safeLane = candidate;
            else if (!CanBecomeSafe(_safeLane, z))
            {
                for (int l = 0; l < 3; l++) if (CanBecomeSafe(l, z)) { _safeLane = l; break; }
            }

            for (int lane = 0; lane < 3; lane++)
            {
                if (IsLaneUnavailable(lane, z)) continue;
                if (lane == _safeLane) PlaceSafeLaneContent(lane, z);
                else PlaceOpenLaneContent(lane, z, diff);
            }

            _distanceToPowerUp -= Mathf.Lerp(_rowGapEasy, _rowGapHard, diff);
            _nextRowZ = z + Mathf.Lerp(_rowGapEasy, _rowGapHard, diff) + Random.Range(-2f, 2f);
        }

        private bool IsLaneUnavailable(int lane, float z) =>
            _laneBusyUntil[lane] > z - 1f || _laneReservedUntil[lane] > z;

        private bool CanBecomeSafe(int lane, float z) =>
            _laneBusyUntil[lane] < z - _reactionGap && _laneReservedUntil[lane] < z && _laneTrainUntil[lane] < z;

        private void PlaceSafeLaneContent(int lane, float z)
        {
            bool canPowerUp = !_isTutorial && _distanceToPowerUp <= 0f && _finishZ - z > _noPowerUpDistance;
            if (canPowerUp)
            {
                SpawnPowerUp(lane, z);
                _distanceToPowerUp = _powerUpEvery;
                return;
            }
            if (Random.value < 0.75f)
            {
                int n = Random.Range(3, 6);
                SpawnCoinLine(lane, z, n, _coinSpacing, _coinHeight, true);
                _laneBusyUntil[lane] = Mathf.Max(_laneBusyUntil[lane], z + n * _coinSpacing * 0.5f);
            }
        }

        private void PlaceOpenLaneContent(int lane, float z, float difficulty)
        {
            float r = Random.value;
            float pEmpty = Mathf.Lerp(0.35f, 0.1f, difficulty);
            float pMoving = _isTutorial ? 0f : Mathf.Lerp(0.04f, 0.16f, difficulty);

            if (r < pEmpty)
            {
                if (Random.value < 0.5f) SpawnCoinLine(lane, z, Random.Range(2, 5), _coinSpacing, _coinHeight, true);
                return;
            }
            r -= pEmpty;

            if (r < pMoving && TryPlanMovingTrain(lane, z)) return;
            r -= pMoving;

            float rest = 1f - pEmpty - pMoving;
            float k = rest <= 0f ? 0f : r / rest;
            if (k < 0.3f)
            {
                SpawnBarrier(_lowBarrierTag, lane, z, false);
                SpawnCoinArc(lane, z);
            }
            else if (k < 0.55f)
            {
                SpawnBarrier(_highBarrierTag, lane, z, false);
            }
            else
            {
                int cars = Random.value < Mathf.Lerp(0.2f, 0.6f, difficulty) ? 2 : 1;
                bool withRamp = Random.value < 0.45f;
                bool coinsOnTop = withRamp || Random.value < 0.3f;
                SpawnStaticTrain(lane, z, cars, withRamp, coinsOnTop);
            }
        }

        private bool TryPlanMovingTrain(int lane, float z)
        {
            if (z < 60f) return false;
            // El tren avanza hacia Piru: el carril no debe tener nada delante.
            foreach (var o in _obstacles)
                if (o != null && o.Lane == lane && o.FarZ > 0f && o.NearZ < z + 45f) return false;
            foreach (var p in _pickups)
                if (p != null && p.Lane == lane && p.transform.position.z > 0f && p.transform.position.z < z + 45f) return false;

            var go = SpawnObstacle(_movingTrainTag, lane, z);
            if (go == null) return false;
            go.SetVariant(Random.Range(0, 2));
            _laneBusyUntil[lane] = z + 45f;
            _laneTrainUntil[lane] = z + 45f;
            _laneReservedUntil[lane] = z + 70f;
            return true;
        }

        // ---------------- Spawns ----------------
        private Obstacle SpawnObstacle(string poolTag, int lane, float z)
        {
            var pooler = ObjectPooler.Instance;
            if (pooler == null || !pooler.HasPool(poolTag)) return null;
            var go = pooler.SpawnFromPool(poolTag, new Vector3(GetLaneX(lane), 0f, z), Quaternion.identity);
            if (go == null) return null;
            go.transform.SetParent(transform, true);
            var o = go.GetComponent<Obstacle>();
            if (o == null) o = go.AddComponent<Obstacle>();
            o.Lane = lane;
            _obstacles.Add(o);
            return o;
        }

        private Obstacle SpawnBarrier(string poolTag, int lane, float z, bool withRamp)
        {
            var o = SpawnObstacle(poolTag, lane, z);
            if (o == null) return null;
            o.ApplyRandomTint();
            _laneBusyUntil[lane] = Mathf.Max(_laneBusyUntil[lane], z + 2f);
            return o;
        }

        private Obstacle SpawnStaticTrain(int lane, float startZ, int cars, bool withRamp, bool coinsOnTop)
        {
            var first = SpawnObstacle(_staticTrainTag, lane, startZ);
            if (first == null) return null;
            int variant = Random.Range(0, 2);
            first.SetVariant(variant);
            first.SetRamp(withRamp);
            float length = first.FarZ - startZ;
            if (length <= 0f) length = StaticTrainLength;

            for (int i = 1; i < cars; i++)
            {
                var wagon = SpawnObstacle(_trainWagonTag, lane, startZ + length * i);
                if (wagon != null) wagon.SetVariant(variant);
            }

            float end = startZ + length * cars;
            if (coinsOnTop)
            {
                int n = Mathf.FloorToInt((length * cars - 4f) / _coinSpacing);
                SpawnCoinLine(lane, startZ + 2f, n, _coinSpacing, first.TopHeight + _coinHeight, true);
            }
            _laneBusyUntil[lane] = Mathf.Max(_laneBusyUntil[lane], end + 2f);
            _laneTrainUntil[lane] = Mathf.Max(_laneTrainUntil[lane], end);
            return first;
        }

        public TrackObject SpawnCoin(string poolTag, int lane, Vector3 position, bool countForStars)
        {
            var pooler = ObjectPooler.Instance;
            if (pooler == null || !pooler.HasPool(poolTag)) return null;
            var go = pooler.SpawnFromPool(poolTag, position, Quaternion.identity);
            if (go == null) return null;
            go.transform.SetParent(transform, true);
            var coin = go.GetComponent<Coin>();
            if (coin == null) coin = go.AddComponent<Coin>();
            coin.Lane = lane;
            coin.CountsForStars = countForStars;
            if (countForStars) _trashSpawned++;
            _pickups.Add(coin);
            return coin;
        }

        private void SpawnCoinLine(int lane, float startZ, int count, float spacing, float height, bool trash)
        {
            for (int i = 0; i < count; i++)
            {
                string tag = trash ? NextCollectibleTag() : _coinTag;
                SpawnCoin(tag, lane, new Vector3(GetLaneX(lane), height, startZ + i * spacing), trash);
            }
        }

        /// <summary>Basura en arco sobre una barrera baja (se recoge saltando).</summary>
        private void SpawnCoinArc(int lane, float centerZ)
        {
            const int n = 5;
            for (int i = 0; i < n; i++)
            {
                float k = i / (float)(n - 1);
                float z = centerZ + Mathf.Lerp(-5f, 5f, k);
                float y = _coinHeight + Mathf.Sin(k * Mathf.PI) * 2.0f;
                SpawnCoin(NextCollectibleTag(), lane, new Vector3(GetLaneX(lane), y, z), true);
            }
        }

        private string NextCollectibleTag()
        {
            if (_coinTags == null || _coinTags.Length == 0) return _coinTag;
            if (_trashBag.Count == 0) RefillTrashBag();
            if (_trashBag.Count == 0) return _coinTag;
            _lastTrashIndex = Random.Range(0, _trashBag.Count);
            string tag = _trashBag[_lastTrashIndex];
            _trashBag.RemoveAt(_lastTrashIndex);
            return tag;
        }

        private void RefillTrashBag()
        {
            _trashBag.Clear();
            if (_coinTags != null) _trashBag.AddRange(_coinTags);
        }

        private void SpawnPowerUp(int lane, float z)
        {
            if (_powerUpTags == null || _powerUpTags.Length == 0) return;
            float total = 0f;
            for (int i = 0; i < _powerUpTags.Length; i++) total += i < _powerUpWeights.Length ? _powerUpWeights[i] : 1f;
            float r = Random.value * total;
            int pick = 0;
            for (int i = 0; i < _powerUpTags.Length; i++)
            {
                r -= i < _powerUpWeights.Length ? _powerUpWeights[i] : 1f;
                if (r <= 0f) { pick = i; break; }
            }

            var pooler = ObjectPooler.Instance;
            string tag = _powerUpTags[pick];
            if (pooler == null || !pooler.HasPool(tag)) return;
            var go = pooler.SpawnFromPool(tag, new Vector3(GetLaneX(lane), 1.1f, z), Quaternion.identity);
            if (go == null) return;
            go.transform.SetParent(transform, true);
            var pu = go.GetComponent<PowerUpPickup>();
            if (pu == null) pu = go.AddComponent<PowerUpPickup>();
            pu.Lane = lane;
            _pickups.Add(pu);
        }

        /// <summary>Basura en el aire para recoger con el jetpack.</summary>
        public void SpawnSkyCoins(float flightHeight, float duration)
        {
            float length = Mathf.Min(_currentSpeed * duration, Mathf.Max(0f, _finishZ - 30f));
            int lane = PlayerController.Instance != null ? PlayerController.Instance.CurrentLane : 1;
            float z = 18f;
            while (z < length)
            {
                int n = Random.Range(5, 9);
                for (int i = 0; i < n && z < length; i++, z += _coinSpacing)
                    SpawnCoin(NextCollectibleTag(), lane, new Vector3(GetLaneX(lane), flightHeight + 0.4f, z), true);
                lane = Mathf.Clamp(lane + (Random.value < 0.5f ? -1 : 1), 0, 2);
                z += 4f;
            }
        }
    }
}
