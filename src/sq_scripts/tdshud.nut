// TDS HUD for Thief: The Dark Project Remastered
//
// Deadly Shadows layout: the light gem sits in the middle of a compass ring, at the bottom
// centre of the screen. The ring turns as you look around. The gem uses the Remaster's own gem art.
// The game's own gem (obj/UICRY01..16.bin) is moved out of its draw box by
// tools/make_gem_models.py so it doesn't show.
//
// Art (made by tools/make_art.py): intrface/tdshud_gem.png (16 brightness frames, 4x4 grid,
// darkest first), tdshud_cmp_back.png and tdshud_cmp_front.png (64 headings each, 8x8 grid):
// the ring with the marks behind the gem / in front of it.

const TDSHUD_DEBUG = 0;

// frame sizes: must match tools/make_art.py
const TDSHUD_GEM_W = 100;
const TDSHUD_GEM_H = 37;
const TDSHUD_GEM_FRAMES = 16;
const TDSHUD_GEM_COLS = 4;
const TDSHUD_CMP_W = 150;
const TDSHUD_CMP_H = 74;
const TDSHUD_CMP_FRAMES = 64;
const TDSHUD_CMP_COLS = 8;
// ring centre inside a frame (the gem's centre goes here)
const TDSHUD_CMP_CX = 75;
const TDSHUD_CMP_CY = 35;
const TDSHUD_BOTTOM_MARGIN = 2;   // gap between the ring and the bottom of the screen (canvas px)

// Which world direction counts as north. Camera facing is in degrees, 0 = world +X,
// 90 = world +Y (counter-clockwise). 180 = world -X, which matches the stock compass (red point).
// The stock compass also adds the mission's Compass Offset (MAPISRC chunk, not readable from
// script); it's 0 in every mission checked, see tools/compass_offset.py.
const TDSHUD_NORTH_FACING = 180.0;

// AI_Visibility "Level" that counts as fully lit (top gem frame).
const TDSHUD_LEVEL_MAX = 100.0;

// Curve from visibility to gem brightness (>1 keeps the gem darker in dim places).
const TDSHUD_GAMMA = 1.8;

class TdsHud
{
	m_name = "TdsHud";
	m_gemBm = -1;
	m_level = 0.0;        // smoothed 0..1
	m_backBm = -1;
	m_frontBm = -1;
	m_lastLog = -100000;
	m_iw = null;
	m_ih = null;

	constructor()
	{
		m_iw = int_ref();
		m_ih = int_ref();
	}

	function Log(s)
	{
		if (TDSHUD_DEBUG)
			print("[TdsHud] " + s);
	}

	function Player()
	{
		if ("ND" in getroottable() && "g_PlayerCore" in ::ND)
		{
			local p = ::ND.g_PlayerCore.GetPlayer();
			if (p)
				return p;
		}
		return Object.Named("Player");
	}

	// Overlay canvas size in canvas pixels (853x480 at 16:9; the engine stretches it to the screen).
	// Note: the EE helper ND.Graphics.CanvasSize() halves this, which is wrong for DrawBitmap.
	function CanvasSize()
	{
		Engine.GetCanvasSize(m_iw, m_ih);
		return vector(m_iw.tointeger(), m_ih.tointeger(), 0);
	}

	function LoadBitmaps()
	{
		if (m_gemBm < 0)
			m_gemBm = DarkOverlay.GetBitmap("tdshud_gem");
		if (m_backBm < 0)
			m_backBm = DarkOverlay.GetBitmap("tdshud_cmp_back");
		if (m_frontBm < 0)
			m_frontBm = DarkOverlay.GetBitmap("tdshud_cmp_front");
	}

	// Called every frame from the HUD draw (via the Remaster's player core, or our own handler).
	function OnFrameUpdate(deltaTime = 0.0)
	{
		LoadBitmaps();
		if (m_gemBm < 0 || m_backBm < 0 || m_frontBm < 0)
			return;

		// light level -> gem frame, smoothed a little so it doesn't flicker
		local raw = 0.0;
		local player = Player();
		if (player && Object.Exists(player) && Property.Possessed(player, "AI_Visibility"))
		{
			local v = Property.Get(player, "AI_Visibility", "Level");
			if (v != null)
				raw = v.tofloat() / TDSHUD_LEVEL_MAX;
		}
		if (raw < 0.0) raw = 0.0;
		if (raw > 1.0) raw = 1.0;
		m_level += (raw - m_level) * 0.35;
		local gi = (pow(m_level, TDSHUD_GAMMA) * (TDSHUD_GEM_FRAMES - 1) + 0.5).tointeger();

		// facing -> compass frame
		local facing = Camera.GetFacing().z.tofloat();
		local bearing = TDSHUD_NORTH_FACING - facing;
		while (bearing < 0.0) bearing += 360.0;
		while (bearing >= 360.0) bearing -= 360.0;
		local ci = ((bearing / 360.0) * TDSHUD_CMP_FRAMES + 0.5).tointeger() % TDSHUD_CMP_FRAMES;

		// bottom centre; ring, marks behind the gem, gem, marks in front of it
		local canvas = CanvasSize();
		local cw = canvas.x.tointeger();
		local ch = canvas.y.tointeger();
		local x = (cw - TDSHUD_CMP_W) / 2;
		local y = ch - TDSHUD_CMP_H - TDSHUD_BOTTOM_MARGIN;
		local sx = (ci % TDSHUD_CMP_COLS) * TDSHUD_CMP_W;
		local sy = (ci / TDSHUD_CMP_COLS) * TDSHUD_CMP_H;
		DarkOverlay.DrawSubBitmap(m_backBm, x, y, sx, sy, TDSHUD_CMP_W, TDSHUD_CMP_H);
		DarkOverlay.DrawSubBitmap(m_gemBm,
			x + TDSHUD_CMP_CX - TDSHUD_GEM_W / 2, y + TDSHUD_CMP_CY - TDSHUD_GEM_H / 2,
			(gi % TDSHUD_GEM_COLS) * TDSHUD_GEM_W, (gi / TDSHUD_GEM_COLS) * TDSHUD_GEM_H,
			TDSHUD_GEM_W, TDSHUD_GEM_H);
		DarkOverlay.DrawSubBitmap(m_frontBm, x, y, sx, sy, TDSHUD_CMP_W, TDSHUD_CMP_H);

		if (TDSHUD_DEBUG)
		{
			local t = Engine.SimTime();
			if (t - m_lastLog > 3000)
			{
				m_lastLog = t;
				Log("canvas " + cw + "x" + ch + ", level " + raw + ", gem frame " + gi + ", facing " + facing + ", bearing " + bearing);
			}
		}
	}
}

// Fallback when the Remaster's player core isn't there: our own overlay handler.
// (Only one overlay handler per script module can be active, so this is used only then.)
class TdsHudOverlay extends IDarkOverlayHandler
{
	function DrawHUD()
	{
		::g_TdsHud.OnFrameUpdate();
	}
}

g_TdsHud <- TdsHud();
g_TdsHudOverlay <- null;

function TdsHudRegister()
{
	if ("ND" in getroottable() && "g_PlayerCore" in ::ND)
	{
		if (!("tdshud_registered" in ::ND))
		{
			::ND.tdshud_registered <- true;
			::ND.g_PlayerCore.AddHandler(::g_TdsHud);
			print("[TdsHud] drawing through the player core");
		}
	}
	else if (::g_TdsHudOverlay == null)
	{
		::g_TdsHudOverlay = TdsHudOverlay();
		DarkOverlay.AddHandler(::g_TdsHudOverlay);
		print("[TdsHud] drawing through its own overlay handler");
	}
}

// On the player (added to "Avatar" by dbmods/tdshud.dml). By the time scripts begin, every
// .nut file has been loaded, so the Remaster's player core exists if it's going to.
class TdsHudPlayer extends SqRootScript
{
	function OnBeginScript()
	{
		TdsHudRegister();
	}
}
