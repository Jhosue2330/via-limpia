using SubwaySurfers.Core;
using SubwaySurfers.Pickups;
using UnityEngine;

namespace ViaLimpia
{
    /// <summary>
    /// Combos de limpieza: recoger basura seguida (sin dejar pasar 1.4 s) sube el combo.
    /// Cada basura del combo da puntos extra, el sonido sube de tono y cada 5 aparece "¡COMBO xN!".
    /// </summary>
    public class ComboSystem : MonoBehaviour
    {
        public static ComboSystem Instance { get; private set; }

        [SerializeField] private float _window = 1.4f;

        private int _combo;
        private float _lastTime = -10f;

        public int Combo => _combo;
        public int BestCombo { get; private set; }
        public float WindowLeft => Mathf.Clamp01(1f - (Time.time - _lastTime) / _window);

        private void Awake() => Instance = this;

        private void OnEnable() => Coin.Collected += OnCollected;
        private void OnDisable() => Coin.Collected -= OnCollected;

        private void Update()
        {
            var gm = GameManager.Instance;
            if (_combo > 0 && (Time.time - _lastTime > _window || gm == null || gm.CurrentState != GameState.Playing))
            {
                if (gm != null && gm.CurrentState == GameState.Playing && _combo >= 5)
                    SubwaySurfers.UI.UIManager.Instance?.ShowCombo(0);
                _combo = 0;
            }
            if (gm != null && gm.CurrentState == GameState.MainMenu) BestCombo = 0;
        }

        public void ResetLevel()
        {
            _combo = 0;
            BestCombo = 0;
        }

        private void OnCollected(Coin coin, bool trash)
        {
            var audio = AudioManager.Instance;
            if (!trash)
            {
                audio?.Play(SfxType.Coin, 0.5f, Random.Range(0.97f, 1.06f));
                return;
            }

            _combo = Time.time - _lastTime <= _window ? _combo + 1 : 1;
            _lastTime = Time.time;
            if (_combo > BestCombo) BestCombo = _combo;

            float pitch = 1f + Mathf.Min(_combo - 1, 14) * 0.045f;
            audio?.Play(SfxType.Trash, 0.5f, pitch);

            int bonus = _combo >= 3 ? Mathf.Min(_combo, 30) * 2 : 0;
            GameManager.Instance?.AddBonusScore(bonus);

            var fx = FXManager.Instance;
            if (fx != null && coin != null && _combo >= 3)
                fx.Popup(coin.transform.position, "+" + (25 + bonus), new Color(0.6f, 1f, 0.5f), 0.8f);

            if (_combo % 5 == 0)
            {
                audio?.Play(SfxType.Combo, 0.6f, 1f + Mathf.Min(_combo / 5, 6) * 0.06f);
                SubwaySurfers.UI.UIManager.Instance?.ShowCombo(_combo);
            }
        }
    }
}
