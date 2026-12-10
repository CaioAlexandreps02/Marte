using UnityEngine;
using UnityEngine.UIElements;

namespace Marte.Game
{
    // Destination marked on the tablet map (D18): an icon on the HUD over the spot, with the distance, clamped to the
    // screen edge when it is off-screen or behind. Personal navigation aid, so it lives in the presentation, not in
    // the simulation. Positions are "true" map coordinates (FloatingOrigin-independent).
    [RequireComponent(typeof(UIDocument))]
    public class Waypoint : MonoBehaviour
    {
        [SerializeField] Transform player;
        [SerializeField] Marte.World.JezeroWorldInfo world;
        [Tooltip("The marker clears itself once the player is this close (m, horizontal).")]
        [SerializeField] float arriveDistance = 10f;

        VisualElement marker;
        Label text;
        Vector3 target;

        public bool HasTarget { get; private set; }
        public Vector3 Target => target;

        void OnEnable()
        {
            var root = GetComponent<UIDocument>().rootVisualElement;
            marker = root.Q("hud-waypoint");
            text = root.Q<Label>("hud-waypoint-text");
        }

        /// <summary>Marks a destination (true position; y is taken from the terrain).</summary>
        public void Set(Vector3 truePosition)
        {
            target = truePosition;
            target.y = world != null ? world.SampleHeight(truePosition) + 1.5f : truePosition.y;
            HasTarget = true;
        }

        public void Clear() => HasTarget = false;

        void LateUpdate()
        {
            var cam = Camera.main;
            bool show = HasTarget && cam != null && player != null && marker != null && marker.panel != null;
            if (show)
            {
                Vector3 playerTrue = Marte.World.FloatingOrigin.ToTrueWorld(player.position);
                float distance = new Vector2(target.x - playerTrue.x, target.z - playerTrue.z).magnitude;
                if (distance < arriveDistance) { HasTarget = false; show = false; }
                else Place(cam, distance);
            }
            marker?.EnableInClassList("hud-waypoint--on", show);
        }

        void Place(Camera cam, float distance)
        {
            Vector3 local = target - new Vector3((float)Marte.World.FloatingOrigin.OffsetX, 0f, (float)Marte.World.FloatingOrigin.OffsetZ);
            Vector3 screen = cam.WorldToScreenPoint(local);
            bool behind = screen.z < 0f;
            if (behind) screen = new Vector3(Screen.width - screen.x, Screen.height - screen.y, 0f);
            // Keep it inside the screen; when it is behind, push it to the nearest edge.
            const float margin = 40f;
            var centre = new Vector2(Screen.width / 2f, Screen.height / 2f);
            var dir = new Vector2(screen.x, screen.y) - centre;
            var half = centre - new Vector2(margin, margin);
            if (behind || Mathf.Abs(dir.x) > half.x || Mathf.Abs(dir.y) > half.y)
            {
                if (dir.sqrMagnitude < 1f) dir = Vector2.down;
                float scale = Mathf.Min(half.x / Mathf.Max(Mathf.Abs(dir.x), 0.001f), half.y / Mathf.Max(Mathf.Abs(dir.y), 0.001f));
                dir *= scale;
            }
            Vector2 onScreen = centre + dir;
            Vector2 panelPos = RuntimePanelUtils.ScreenToPanel(marker.panel, new Vector2(onScreen.x, Screen.height - onScreen.y));
            marker.style.left = panelPos.x;
            marker.style.top = panelPos.y;
            text.text = distance >= 1000f ? $"{distance / 1000f:0.0} km" : $"{distance:0} m";
        }
    }
}
