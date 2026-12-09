// TDS HUD for Thief: The Dark Project Remastered
//
// Deadly Shadows style compass: the far half of a compass ring arcs over the game's own light gem
// at the bottom centre of the screen, its ends coming down beside the gem. The ring turns as you
// look around; the way you face is at the top, under the pointer. The gem itself is the game's own
// 3D gem, untouched (it's drawn under the script HUD, so the arc leaves its box empty).
//
// Art (made by tools/make_art.py): intrface/tdshud_arc.png, 64 headings (8x8 grid).

const TDSHUD_DEBUG = 0;

// frame sizes: must match tools/make_art.py (ARC_W, ARC_H, ACX, ACY)
const TDSHUD_ARC_W = 138;
const TDSHUD_ARC_H = 43;
const TDSHUD_ARC_FRAMES = 64;
const TDSHUD_ARC_COLS = 8;
const TDSHUD_ARC_CX = 69;        // ring centre inside a frame: goes on the stock gem's centre
const TDSHUD_ARC_CY = 34;
// Stock gem centre on the canvas: horizontally centred, this many canvas px above the bottom.
const TDSHUD_GEM_FROM_BOTTOM = 16;
const TDSHUD_GEM_DX = 0;         // fine-tuning (canvas px) if the arc needs nudging onto the gem
const TDSHUD_GEM_DY = 0;

// Which world direction counts as north. Camera facing is in degrees, 0 = world +X,
// 90 = world +Y (counter-clockwise). 180 = world -X, which matches the stock compass (red point).
// The stock compass also adds the mission's Compass Offset (MAPISRC chunk, not readable from
// script); it's 0 in every mission checked, see tools/compass_offset.py.
const TDSHUD_NORTH_FACING = 180.0;

class TdsHud
{
	m_name = "TdsHud";
	m_arcBm = -1;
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

	// Overlay canvas size in canvas pixels (853x480 at 16:9; the engine stretches it to the screen).
	// Note: the EE helper ND.Graphics.CanvasSize() halves this, which is wrong for DrawBitmap.
	function CanvasSize()
	{
		Engine.GetCanvasSize(m_iw, m_ih);
		return vector(m_iw.tointeger(), m_ih.tointeger(), 0);
	}

	function OnFrameUpdate(deltaTime = 0.0)
	{
		if (m_arcBm < 0)
			m_arcBm = DarkOverlay.GetBitmap("tdshud_arc");
		if (m_arcBm < 0)
			return;

		// facing -> arc frame
		local facing = Camera.GetFacing().z.tofloat();
		local bearing = TDSHUD_NORTH_FACING - facing;
		while (bearing < 0.0) bearing += 360.0;
		while (bearing >= 360.0) bearing -= 360.0;
		local ci = ((bearing / 360.0) * TDSHUD_ARC_FRAMES + 0.5).tointeger() % TDSHUD_ARC_FRAMES;

		// ring centre on the stock gem's centre
		local canvas = CanvasSize();
		local cw = canvas.x.tointeger();
		local ch = canvas.y.tointeger();
		local x = cw / 2 + TDSHUD_GEM_DX - TDSHUD_ARC_CX;
		local y = ch - TDSHUD_GEM_FROM_BOTTOM + TDSHUD_GEM_DY - TDSHUD_ARC_CY;
		DarkOverlay.DrawSubBitmap(m_arcBm, x, y,
			(ci % TDSHUD_ARC_COLS) * TDSHUD_ARC_W, (ci / TDSHUD_ARC_COLS) * TDSHUD_ARC_H,
			TDSHUD_ARC_W, TDSHUD_ARC_H);

		if (TDSHUD_DEBUG)
		{
			local t = Engine.SimTime();
			if (t - m_lastLog > 3000)
			{
				m_lastLog = t;
				Log("canvas " + cw + "x" + ch + ", arc at " + x + "," + y + ", frame " + ci + ", bearing " + bearing);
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
