using System;
using SubwaySurfers.Level;
using SubwaySurfers.Player;
using SubwaySurfers.PowerUps;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace SubwaySurfers.Core
{
    public enum GameState
    {
        MainMenu,
        Playing,
        Paused,
        GameOver,
        LevelComplete
    }

    /// <summary>
    /// Cerebro del juego: estados, puntos, monedas, estrellas, niveles, tienda y guardado (PlayerPrefs).
    /// </summary>
    public class GameManager : MonoBehaviour
    {
        public static GameManager Instance { get; private set; }

        // ---------------- Eventos ----------------
        public event Action<GameState> OnGameStateChanged;
        public event Action<int> OnScoreUpdated;
        public event Action<int> OnCoinsUpdated;
        public event Action OnGameOver;
        public event Action OnProfileChanged;
        public event Action OnLevelArrived;
        public event Action OnShowVictory;

        // ---------------- Claves de guardado ----------------
        private const string KeyHighScore = "VL_HighScore";
        private const string KeyTotalCoins = "VL_TotalCoins";
        private const string KeyBaseMultiplier = "VL_BaseMultiplier";
        private const string KeyHoverboards = "VL_Hoverboards";
        private const string KeyNickname = "VL_Nickname";
        private const string KeyMaxLevel = "VL_MaxLevel";
        private const string KeyStarsPrefix = "VL_Stars_";

        /// <summary>Estrellas mínimas en un nivel para desbloquear el siguiente.</summary>
        public const int StarsToAdvance = 2;
        /// <summary>Número de niveles (puestos del mapa).</summary>
        public const int LevelCount = 19;

        public const float LevelStartSpeed = 11f;
        public const float LevelMaxSpeed = 24f;

        // Para recargar la escena y entrar directo a un nivel o al mapa.
        private static bool s_startDirectly;
        private static int s_pendingLevel = 1;
        private static bool s_openMap;

        [Header("Economía")]
        [SerializeField] private int _startingHoverboards = 1;
        [SerializeField] private int _multiplierUpgradeBaseCost = 500;
        [SerializeField] private int _hoverboardCost = 300;
        [SerializeField] private int _pointsPerTrash = 25;


        [Header("Depuración")]
        public bool DebugForceTutorial;

        private GameState _currentGameState = GameState.MainMenu;
        private int _baseMultiplier = 1;
        private int _currentLevel = 1;
        private float _currentScore;
        private int _coinsCollected;
        private float _distance;
        private float _scoreBoost = 1f;
        private int _hoverboards;
        private int _totalCoins;
        private int _highScore;
        private bool _isNewRecord;
        private float _gameOverTime;
        private bool _isTutorial;
        private bool _levelArrived;
        private bool _victoryShown;
        private float _victoryTime;
        private int _lastStars;
        private int _levelTrashTotal;
        private int _trashCollected;
        private bool _unlockedNewLevel;
        private string _nickname = "";

        // ---------------- Propiedades ----------------
        public GameState CurrentState => _currentGameState;
        public int StateChangedFrame { get; private set; }
        public int CurrentScore => Mathf.FloorToInt(_currentScore);
        public int CoinsCollected => _coinsCollected;
        public int TrashCollected => _trashCollected;
        public float Distance => _distance;
        public int BaseMultiplier => _baseMultiplier;
        public int CurrentMultiplier => Mathf.RoundToInt(_baseMultiplier * _scoreBoost);
        public int Hoverboards => _hoverboards;
        public int TotalCoins => _totalCoins;
        public int HighScore => _highScore;
        public bool IsNewRecord => _isNewRecord;
        public int MultiplierUpgradeCost => _multiplierUpgradeBaseCost * _baseMultiplier;
        public int HoverboardCost => _hoverboardCost;
        public bool IsPlaying => _currentGameState == GameState.Playing;
        public int CurrentLevel => _currentLevel;
        public bool IsTutorialLevel => _isTutorial;
        public bool LevelArrived => _levelArrived;
        public bool VictoryShown => _victoryShown;
        public int LastStars => _lastStars;
        public int LevelTrashTotal => _levelTrashTotal;
        public bool UnlockedNewLevel => _unlockedNewLevel;
        public bool CanAdvance => _lastStars >= StarsToAdvance && _currentLevel < LevelCount;
        public int MaxUnlockedLevel => Mathf.Clamp(PlayerPrefs.GetInt(KeyMaxLevel, 1), 1, LevelCount);
        public bool HasProgress => MaxUnlockedLevel > 1 || GetLevelStars(1) > 0;
        /// <summary>% de basura para 2 estrellas en el nivel actual (sube de a poco: 30 % en el nivel 1, 55 % en el 19).</summary>
        public float TwoStarRatio => StarRatioForLevel(_currentLevel, false);
        /// <summary>% de basura para 3 estrellas en el nivel actual (65 % en el nivel 1, 85 % en el 19).</summary>
        public float ThreeStarRatio => StarRatioForLevel(_currentLevel, true);

        /// <summary>
        /// Curva de dificultad gradual: los primeros niveles piden poca basura y el porcentaje
        /// sube poco a poco hasta el último nivel.
        /// </summary>
        public static float StarRatioForLevel(int level, bool threeStars)
        {
            float d = Mathf.Clamp01((level - 1) / (float)(LevelCount - 1));
            return threeStars ? Mathf.Lerp(0.65f, 0.85f, d) : Mathf.Lerp(0.30f, 0.55f, d);
        }

        public string Nickname
        {
            get => _nickname;
            set
            {
                _nickname = string.IsNullOrWhiteSpace(value) ? "" : value.Trim();
                if (_nickname.Length > 16) _nickname = _nickname.Substring(0, 16);
                SavePlayerProfile();
                OnProfileChanged?.Invoke();
            }
        }

        public int TotalStars
        {
            get
            {
                int total = 0;
                for (int i = 1; i <= LevelCount; i++) total += GetLevelStars(i);
                return total;
            }
        }

        // ---------------- Ciclo de vida ----------------
        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            Application.targetFrameRate = 60;
            LoadPlayerProfile();
        }

        private void Start()
        {
            if (s_startDirectly)
            {
                s_startDirectly = false;
                StartLevel(s_pendingLevel);
            }
            else
            {
                SetState(GameState.MainMenu);
            }
        }

        private void Update()
        {
            if (_currentGameState == GameState.Playing && !_levelArrived)
            {
                var spawner = LevelSpawner.Instance;
                if (spawner != null) AddDistanceScore(spawner.CurrentSpeed);
            }

            if (_levelArrived && !_victoryShown && Time.unscaledTime >= _victoryTime)
                ShowVictory();
        }

        /// <summary>Consume la petición de abrir el mapa al volver al menú (una sola vez).</summary>
        public bool ConsumeOpenMapRequest()
        {
            bool r = s_openMap;
            s_openMap = false;
            return r;
        }

        // ---------------- Estados ----------------
        private void SetState(GameState state)
        {
            _currentGameState = state;
            StateChangedFrame = Time.frameCount;
            OnGameStateChanged?.Invoke(state);
        }

        public void StartRun() => StartLevel(MaxUnlockedLevel);

        public void PlayLevelFromMenu(int level)
        {
            if (level < 1 || level > MaxUnlockedLevel) return;
            StartLevel(level);
        }

        public void StartLevel(int level)
        {
            SetLevel(level);
            ResetSession();
            Time.timeScale = 1f;

            var player = PlayerController.Instance;
            if (player != null) player.ResetPlayer();
            var power = PowerUpManager.Instance;
            if (power != null) power.ResetAll();
            var spawner = LevelSpawner.Instance;
            if (spawner != null) spawner.BeginLevel(_currentLevel, _isTutorial);

            SetState(GameState.Playing);
        }

        public void SetLevel(int level)
        {
            _currentLevel = Mathf.Clamp(level, 1, LevelCount);
            _isTutorial = _currentLevel == 1 || DebugForceTutorial;
        }

        public void RestartRun() => StartLevel(_currentLevel);

        public void StartNextLevel()
        {
            if (!CanAdvance) { RestartRun(); return; }
            StartLevel(_currentLevel + 1);
        }

        public void PauseGame()
        {
            if (_currentGameState != GameState.Playing) return;
            Time.timeScale = 0f;
            SetState(GameState.Paused);
        }

        public void ResumeGame()
        {
            if (_currentGameState != GameState.Paused) return;
            Time.timeScale = 1f;
            SetState(GameState.Playing);
        }

        public void GoToMainMenu()
        {
            Time.timeScale = 1f;
            var spawner = LevelSpawner.Instance;
            if (spawner != null) spawner.ClearTrackObjects();
            var power = PowerUpManager.Instance;
            if (power != null) power.ResetAll();
            var player = PlayerController.Instance;
            if (player != null) player.ResetPlayer();
            SetState(GameState.MainMenu);
        }

        public void GoToMap()
        {
            s_openMap = true;
            GoToMainMenu();
        }

        /// <summary>Recarga la escena completa (alternativa si algo queda en mal estado).</summary>
        public void ReloadScene(bool startDirectly, int level)
        {
            s_startDirectly = startDirectly;
            s_pendingLevel = level;
            Time.timeScale = 1f;
            SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
        }

        public void ResetSession()
        {
            _currentScore = 0f;
            _coinsCollected = 0;
            _trashCollected = 0;
            _distance = 0f;
            _scoreBoost = 1f;
            _isNewRecord = false;
            _levelArrived = false;
            _victoryShown = false;
            _lastStars = 0;
            _levelTrashTotal = 0;
            _unlockedNewLevel = false;
            OnScoreUpdated?.Invoke(CurrentScore);
            OnCoinsUpdated?.Invoke(_coinsCollected);
        }

        // ---------------- Fin de nivel ----------------
        /// <summary>Lo llama el LevelSpawner cuando Piru empieza a frenar frente al botadero.</summary>
        public void BeginLevelFinish(int trashTotal)
        {
            _levelTrashTotal = Mathf.Max(trashTotal, 1);
        }

        /// <summary>Piru llegó al botadero: se calcula el resultado y luego baila.</summary>
        public void CompleteLevel()
        {
            if (_levelArrived) return;
            _levelArrived = true;
            if (_levelTrashTotal <= 0 && LevelSpawner.Instance != null)
                _levelTrashTotal = Mathf.Max(1, LevelSpawner.Instance.TrashSpawned);

            _lastStars = CalculateStars(_trashCollected, _levelTrashTotal);
            int previous = GetLevelStars(_currentLevel);
            if (_lastStars > previous) PlayerPrefs.SetInt(KeyStarsPrefix + _currentLevel, _lastStars);

            if (_lastStars >= StarsToAdvance && _currentLevel < LevelCount && _currentLevel + 1 > MaxUnlockedLevel)
            {
                PlayerPrefs.SetInt(KeyMaxLevel, _currentLevel + 1);
                _unlockedNewLevel = true;
            }

            CommitRunResults();
            var power = PowerUpManager.Instance;
            if (power != null) power.StopForLevelEnd();

            var player = PlayerController.Instance;
            float dance = player != null ? player.ArrivalDanceSeconds : 3f;
            _victoryTime = Time.unscaledTime + dance;
            OnLevelArrived?.Invoke();
        }

        public void ShowVictory()
        {
            if (_victoryShown) return;
            _victoryShown = true;
            SetState(GameState.LevelComplete);
            OnShowVictory?.Invoke();
        }

        public int CalculateStars(int collected, int total)
        {
            if (total <= 0) return 1;
            float ratio = collected / (float)total;
            if (ratio >= ThreeStarRatio) return 3;
            if (ratio >= TwoStarRatio) return 2;
            return 1;
        }

        public int GetLevelStars(int level) => Mathf.Clamp(PlayerPrefs.GetInt(KeyStarsPrefix + level, 0), 0, 3);

        public void TriggerGameOver()
        {
            if (_currentGameState != GameState.Playing) return;
            _gameOverTime = Time.unscaledTime;
            CommitRunResults();
            var power = PowerUpManager.Instance;
            if (power != null) power.StopForLevelEnd();
            SetState(GameState.GameOver);
            OnGameOver?.Invoke();
        }

        private void CommitRunResults()
        {
            _totalCoins += _coinsCollected;
            if (CurrentScore > _highScore)
            {
                _highScore = CurrentScore;
                _isNewRecord = true;
            }
            SavePlayerProfile();
            OnProfileChanged?.Invoke();
        }

        public void ResetProgress()
        {
            PlayerPrefs.SetInt(KeyMaxLevel, 1);
            for (int i = 1; i <= LevelCount; i++) PlayerPrefs.DeleteKey(KeyStarsPrefix + i);
            PlayerPrefs.Save();
            OnProfileChanged?.Invoke();
        }

        // ---------------- Puntos y monedas ----------------
        public void AddDistanceScore(float currentSpeed)
        {
            float meters = currentSpeed * Time.deltaTime;
            _distance += meters;
            _currentScore += meters * CurrentMultiplier;
            OnScoreUpdated?.Invoke(CurrentScore);
        }

        /// <summary>Suma monedas. Si es basura, también cuenta para las estrellas.</summary>
        public void AddCoins(int amount, bool isTrash = false)
        {
            _coinsCollected += amount;
            if (isTrash)
            {
                _trashCollected++;
                _currentScore += _pointsPerTrash * CurrentMultiplier;
                OnScoreUpdated?.Invoke(CurrentScore);
            }
            OnCoinsUpdated?.Invoke(_coinsCollected);
        }

        /// <summary>Puntos extra (combos).</summary>
        public void AddBonusScore(int points)
        {
            if (_currentGameState != GameState.Playing || points <= 0) return;
            _currentScore += points * CurrentMultiplier;
            OnScoreUpdated?.Invoke(CurrentScore);
        }

        public void SetScoreBoost(float boost)
        {
            _scoreBoost = Mathf.Max(1f, boost);
            OnScoreUpdated?.Invoke(CurrentScore);
        }

        // ---------------- Tienda ----------------
        public bool TryConsumeHoverboard()
        {
            if (_hoverboards <= 0) return false;
            _hoverboards--;
            SavePlayerProfile();
            OnProfileChanged?.Invoke();
            return true;
        }

        public bool TryUpgradeMultiplier()
        {
            int cost = MultiplierUpgradeCost;
            if (_baseMultiplier >= 10 || _totalCoins < cost) return false;
            _totalCoins -= cost;
            _baseMultiplier++;
            SavePlayerProfile();
            OnProfileChanged?.Invoke();
            return true;
        }

        /// <summary>Gasta monedas guardadas (vivero del parque). Devuelve false si no alcanzan.</summary>
        public bool TrySpendCoins(int amount)
        {
            if (amount <= 0) return true;
            if (_totalCoins < amount) return false;
            _totalCoins -= amount;
            SavePlayerProfile();
            OnProfileChanged?.Invoke();
            return true;
        }

        /// <summary>Suma monedas guardadas (recompensas del parque).</summary>
        public void AddTotalCoins(int amount)
        {
            if (amount <= 0) return;
            _totalCoins += amount;
            SavePlayerProfile();
            OnProfileChanged?.Invoke();
        }

        public bool TryBuyHoverboard()
        {
            if (_totalCoins < _hoverboardCost) return false;
            _totalCoins -= _hoverboardCost;
            _hoverboards++;
            SavePlayerProfile();
            OnProfileChanged?.Invoke();
            return true;
        }

        // ---------------- Guardado ----------------
        public void LoadPlayerProfile()
        {
            _highScore = PlayerPrefs.GetInt(KeyHighScore, 0);
            _totalCoins = PlayerPrefs.GetInt(KeyTotalCoins, 0);
            _baseMultiplier = Mathf.Max(1, PlayerPrefs.GetInt(KeyBaseMultiplier, 1));
            _hoverboards = PlayerPrefs.GetInt(KeyHoverboards, _startingHoverboards);
            _nickname = PlayerPrefs.GetString(KeyNickname, "");
        }

        public void SavePlayerProfile()
        {
            PlayerPrefs.SetInt(KeyHighScore, _highScore);
            PlayerPrefs.SetInt(KeyTotalCoins, _totalCoins);
            PlayerPrefs.SetInt(KeyBaseMultiplier, _baseMultiplier);
            PlayerPrefs.SetInt(KeyHoverboards, _hoverboards);
            PlayerPrefs.SetString(KeyNickname, _nickname);
            PlayerPrefs.Save();
        }
    }
}
