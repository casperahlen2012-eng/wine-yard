// Building blocks of the interface: colours, text, buttons, sliders, scrolling and keyboard control.
// Immediate mode: a screen is a function that draws itself and handles its input in the same place.
#pragma once
#include "Painter.h"
#include <cstdint>
#include <unordered_map>

namespace wy::ui
{
namespace look
{
	// Warm paper, leaf green for what you can press, brown ink. Bright and friendly, like the world itself.
	constexpr Color Glass = hex(0xFFF8E8), Raised = hex(0xF8EACB), Lifted = hex(0xF1DBAE), Sunk = hex(0xE9D6B0);
	constexpr Color Line = hex(0x7A5230, 0.16f), LineStrong = hex(0x7A5230, 0.38f);
	constexpr Color Ink = hex(0x4B3223), Soft = hex(0x7E6450), Faint = hex(0xAD9780), White = hex(0xFFFFFF);
	constexpr Color Shutter = hex(0x5BA553), Leaf = hex(0x62B04E), LeafHot = hex(0x74C35C), LeafEdge = hex(0x43863A), Must = hex(0xC63D5E);
	constexpr Color Straw = hex(0xC4830C), Sun = hex(0xFFC53D), Good = hex(0x4C9A3C), Bad = hex(0xD3502F), Water = hex(0x3A93CC);
	constexpr Color Paper = hex(0xFFF9EA), PaperInk = hex(0x3B4268), PaperSoft = hex(0x6E6656);
	constexpr float Round = 1.7f;                  // how much rounder than the numbers in the screens
}

enum Key { KeyNone = 0, KeyEscape = 256, KeyEnter, KeyTab, KeyUp, KeyDown, KeyLeft, KeyRight, KeySpace, KeyDelete };  // letters and digits are their own character

struct Input
{
	float x = -1, y = -1;
	bool down = false, pressed = false, released = false, back = false;  // back is the right mouse button
	float wheel = 0;
	std::vector<int> keys;                         // pressed since the last frame
};

struct Style { Face face; float size; Color color; };
namespace type
{
	constexpr Style Huge{Face::Title, 84, look::Ink}, Title{Face::Title, 38, look::Ink}, Head{Face::Title, 25, look::Ink};
	constexpr Style Body{Face::Body, 17, look::Ink}, Soft{Face::Body, 16, look::Soft}, Small{Face::Body, 14, look::Soft};
	constexpr Style Bold{Face::Bold, 17, look::Ink}, Number{Face::Bold, 24, look::Ink};
}
inline Style tinted(Style s, Color c) { s.color = c; return s; }
inline Style sized(Style s, float z) { s.size = z; return s; }

enum class Look { Main, Plain, Quiet, Danger };
struct Touch { bool hover = false, held = false, clicked = false; };

class Kit
{
public:
	Painter* p = nullptr;
	float W = 1920, H = 1080, dt = 0, time = 0;
	Input in;
	float fade = 1, shiftY = 0;                    // while a screen opens
	bool live = true;                              // false for what lies behind a dialog
	std::vector<std::string> cues;                 // sounds to play after this frame

	void begin(Painter& painter, const Input& input, float w, float h, float seconds);
	void end();
	bool key(int k);                               // takes the key, so nothing else reacts to it
	bool overPanel() const { return over; }
	void clearFocus() { focus = 0; }

	static uint32_t id(const char* name, int n = 0);
	float ease(uint32_t id, float target, float speed = 14.f);

	// Drawing
	void box(Rect r, Color fill, float radius = 0, Color line = {0, 0, 0, 0}, float width = 1);
	void panel(Rect r, float radius = 10, float opacity = 0.95f);   // with shadow; stops the mouse from reaching the world
	void solid(Rect r) { solids.push_back(r); }
	void rule(float x, float y, float w) { box({x, y, w, 1}, look::Line); }
	void line(const std::vector<Point>& pts, float width, Color c);
	void arc(float x, float y, float r, float from, float to, float width, Color c);   // in turns, 0 is at the top
	void icon(const char* name, float cx, float cy, float size, Color c);
	bool picture(const std::string& name, Rect r, float a = 1);
	void gradient(Rect r, Color a, Color b, bool vertical);
	void quad(const Point q[4], Color c);
	float width(const std::string& s, Style st) { return p->measure(s, st.face, st.size); }
	/// Text centred on the line cy. align: 0 starts at x, 0.5 is centred on x, 1 ends at x. Cut off with … after maxW.
	float text(float x, float cy, const std::string& s, Style st, float align = 0, float maxW = 0);
	float para(float x, float y, float w, const std::string& s, Style st, float lead = 1.42f, bool draw = true);  // returns the height
	void bar(Rect r, float value, Color c, float mark = -1);

	// Controls
	Touch touch(uint32_t id, Rect r, bool enabled = true, bool focusable = true);
	bool button(uint32_t id, Rect r, const std::string& label, Look look = Look::Plain, bool enabled = true, const char* icon = nullptr);
	bool iconButton(uint32_t id, Rect r, const char* icon, const std::string& hint, bool on = false, bool enabled = true);
	int tabs(uint32_t id, float x, float y, const std::vector<std::string>& names, int current);   // y is the top, 44 high
	int choice(uint32_t id, Rect r, const std::vector<std::string>& names, int current);
	bool toggle(uint32_t id, float right, float cy, bool on);
	float slider(uint32_t id, Rect r, float value);
	void hint(const std::string& s) { tip = s; }
	void scrollBegin(uint32_t id, Rect r, float contentH, float& y);   // y becomes the top of the content
	void scrollEnd();

private:
	struct Spot { uint32_t id; Rect r; };
	Color fx(Color c) const { c.a *= fade; return c; }
	Rect fx(Rect r) const { r.y += shiftY; return r; }
	void moveFocus(int dx, int dy);
	uint32_t active = 0, focus = 0;
	bool showFocus = false, over = false, focusEnter = false;
	std::vector<Rect> solids, clips;
	std::vector<Spot> spots;
	std::unordered_map<uint32_t, float> values, scrolls;
	std::unordered_map<uint32_t, bool> hovered;
	std::string tip, lastTip;
	float tipTime = 0;
};

// Text helpers
std::string num(float v, int decimals = 0);        // Dutch: 1.234,5
std::string euro(float v, int decimals = 0);
inline std::string plural(int n, const char* one, const char* many) { return num((float)n) + " " + (n == 1 ? one : many); }
}
