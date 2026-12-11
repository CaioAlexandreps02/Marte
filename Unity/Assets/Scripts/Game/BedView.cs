using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Marte.Game
{
    // Bunk bed (D21): "dormir pula a noite". At night, next to the bed: [E] sleeps until sunrise — the screen fades to
    // black, the simulation runs fast to the morning (SimulationHost.SkipToSunrise; machines keep working) and fades
    // back. By day it only says it is not night yet. Uses the hud-airlock line like the garage (never both at once).
    public class BedView : MonoBehaviour
    {
        const float Range = 2.5f, FadeSeconds = 0.8f;

        SimulationHost host;
        Label hud;
        string hudText = "";
        VisualElement fade;
        float fadeT = -1f;   // < 0 idle; 0..1 fading out; 1..2 fading back in
        bool slept;

        void Start()
        {
            host = FindFirstObjectByType<SimulationHost>();
            var doc = FindFirstObjectByType<UIDocument>();
            if (doc == null || host == null) { enabled = false; return; }
            hud = doc.rootVisualElement.Q<Label>("hud-airlock");
            fade = new VisualElement { pickingMode = PickingMode.Ignore };
            fade.style.position = Position.Absolute;
            fade.style.left = fade.style.top = fade.style.right = fade.style.bottom = 0;
            fade.style.backgroundColor = Color.black;
            fade.style.opacity = 0f;
            fade.style.display = DisplayStyle.None;
            doc.rootVisualElement.Add(fade);
        }

        void Update()
        {
            if (fadeT >= 0f) { StepFade(); return; }
            var cam = Camera.main;
            bool near = cam != null && Vector3.Distance(cam.transform.position, transform.position) < Range + 1f;
            if (!near) { SetHud(""); return; }
            if (!host.World.IsNight) { SetHud("Cama — só dá para dormir à noite"); return; }
            SetHud("[E] Dormir até o amanhecer");
            var kb = Keyboard.current;
            if (kb != null && kb.eKey.wasPressedThisFrame)
            {
                fadeT = 0f;
                slept = false;
                fade.style.display = DisplayStyle.Flex;
                SetHud("");
            }
        }

        void StepFade()
        {
            fadeT += Time.deltaTime / FadeSeconds;
            if (fadeT >= 1f && !slept) { slept = true; host.SkipToSunrise(); }
            fade.style.opacity = fadeT < 1f ? fadeT : Mathf.Clamp01(2f - fadeT);
            if (fadeT >= 2f) { fadeT = -1f; fade.style.display = DisplayStyle.None; }
        }

        void SetHud(string text)
        {
            if (hud == null || text == hudText) return;
            if (text != "" || hud.text == hudText) hud.text = text;   // don't wipe the airlock's or garage's line
            hudText = text;
        }

        void OnDestroy()
        {
            if (hud != null && hud.text == hudText) hud.text = "";
            fade?.RemoveFromHierarchy();
        }
    }
}
