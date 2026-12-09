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
const TDSHUD_ARC_H = 48;
const TDSHUD_ARC_FRAMES = 64;
const TDSHUD_ARC_COLS = 8;
const TDSHUD_ARC_CX = 69;        // stock gem centre inside a frame (the ring's centre is 5 px above it)
const TDSHUD_ARC_CY = 39;
// High-resolution copy (intrface/tdshud_arc_hr.png, TDSHUD_ARC_HR times larger, 4 columns), drawn
// as a scaled transparent overlay so it isn't upscaled with the HUD canvas. 0 = always use the
// normal sheet.
const TDSHUD_USE_HR = 1;
const TDSHUD_ARC_HR = 3;
const TDSHUD_ARC_HR_COLS = 4;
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
	m_hrBm = -1;
	m_item = -1;          // scaled overlay item
	m_itemFrame = -1;     // arc frame currently drawn into it
	m_itemX = -10000;
	m_itemY = -10000;
	m_hrFailed = false;
	m_frame = 0;          // counts HUD frames
	m_tovFrame = -100;    // HUD frame when the scaled overlay was last drawn
	m_lastTovLog = -100000;
	m_refill = 0;         // HUD frames since the item was last filled
	m_ci = 0;
	m_x = 0;
	m_y = 0;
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
		m_frame++;
		m_ci = ci;
		m_x = x;
		m_y = y;
		if (m_frame - m_tovFrame <= 2)
			return;               // drawn sharp by DrawTOverlay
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

	// The game rebuilt its UI (back from a menu or another screen, or the resolution changed):
	// overlay items made before may be gone, so make a new one.
	function ResetOverlay()
	{
		Log("UI re-entered: remaking the scaled overlay (old item " + m_item + ")");
		if (m_item >= 0)
			DarkOverlay.DestroyTOverlayItem(m_item);
		m_item = -1;
		m_itemFrame = -1;
		m_hrFailed = false;
	}

	// Called from the overlay handler's DrawTOverlay: the arc as a scaled transparent overlay item,
	// filled from the high-resolution sheet and shown at its normal canvas size.
	function DrawTOverlay()
	{
		if (!TDSHUD_USE_HR || m_hrFailed || m_frame == 0)
			return;
		if (m_hrBm < 0)
		{
			m_hrBm = DarkOverlay.GetBitmap("tdshud_arc_hr");
			if (m_hrBm < 0)
			{
				m_hrFailed = true;
				Log("no high-res sheet");
				return;
			}
		}
		local W = TDSHUD_ARC_W * TDSHUD_ARC_HR;
		local H = TDSHUD_ARC_H * TDSHUD_ARC_HR;
		if (m_item < 0)
		{
			m_item = DarkOverlay.CreateTOverlayItem(m_x, m_y, W, H, 255, true);
			Log("scaled overlay item " + m_item + " (" + W + "x" + H + " shown as " + TDSHUD_ARC_W + "x" + TDSHUD_ARC_H + ")");
			if (m_item < 0)
			{
				m_hrFailed = true;
				return;
			}
			DarkOverlay.UpdateTOverlaySize(m_item, TDSHUD_ARC_W, TDSHUD_ARC_H);
			m_itemX = m_x;
			m_itemY = m_y;
		}
		if (m_x != m_itemX || m_y != m_itemY)
		{
			DarkOverlay.UpdateTOverlayPosition(m_item, m_x, m_y);
			m_itemX = m_x;
			m_itemY = m_y;
		}
		// refill when the heading changes, and about once a second anyway: the game can drop the
		// item's contents (menus, screen changes)
		if (m_ci != m_itemFrame || ++m_refill >= 60)
		{
			m_refill = 0;
			if (!DarkOverlay.BeginTOverlayUpdate(m_item))
			{
				Log("BeginTOverlayUpdate failed");
				m_hrFailed = true;
				return;
			}
			DarkOverlay.FillTOverlay(0, 0);
			DarkOverlay.DrawSubBitmap(m_hrBm, 0, 0,
				(m_ci % TDSHUD_ARC_HR_COLS) * W, (m_ci / TDSHUD_ARC_HR_COLS) * H, W, H);
			DarkOverlay.EndTOverlayUpdate();
			m_itemFrame = m_ci;
		}
		DarkOverlay.DrawTOverlayItem(m_item);
		m_tovFrame = m_frame;
		if (TDSHUD_DEBUG)
		{
			local t = Engine.SimTime();
			if (t - m_lastTovLog > 3000)
			{
				m_lastTovLog = t;
				Log("scaled overlay drawn at " + m_x + "," + m_y + ", frame " + m_ci + ", hud frames " + m_frame);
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
g_TdsHudTov <- null;

// The Remaster's own overlay handler (ND.PlayerOverlay) doesn't pass DrawTOverlay on, so add a handler
// that extends it: if the engine keeps only one handler per module, ours stands in for it and passes
// its per-frame updates on (only when the core's own handler has stopped).
function TdsHudAddTOverlayHandler()
{
	if (::g_TdsHudTov != null || !("PlayerOverlay" in ::ND))
		return;
	local C = class extends ::ND.PlayerOverlay
	{
		m_lastSeen = -1;
		m_forward = false;
		m_drawn = 0;
		function DrawHUD()
		{
			// the core's handler normally advances g_TdsHud.m_frame; if it didn't since our last call,
			// it isn't being called any more, so do its work
			local f = ::g_TdsHud.m_frame;
			if (m_forward || f == m_lastSeen)
			{
				if (!m_forward)
					print("[TdsHud] core overlay handler replaced; forwarding its HUD updates");
				m_forward = true;
				base.DrawHUD();
			}
			m_lastSeen = ::g_TdsHud.m_frame;
		}
		function OnUIEnterMode()
		{
			::g_TdsHud.ResetOverlay();
		}
		function DrawTOverlay()
		{
			if (m_drawn++ == 0)
				print("[TdsHud] DrawTOverlay is called");
			::g_TdsHud.DrawTOverlay();
		}
	};
	::g_TdsHudTov = C();
	DarkOverlay.AddHandler(::g_TdsHudTov);
	print("[TdsHud] added scaled-overlay handler");
}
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
			if (TDSHUD_USE_HR)
				TdsHudAddTOverlayHandler();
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
