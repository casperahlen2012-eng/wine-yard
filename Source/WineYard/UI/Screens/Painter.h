// What the interface needs to be drawn. Unreal draws it with Slate (WYSlatePainter),
// the tests draw it with Cairo (Tests/ui), so every screen can be seen without the engine.
#pragma once
#include <string>
#include <vector>

namespace wy::ui
{
struct Color
{
	float r = 1, g = 1, b = 1, a = 1;              // sRGB, not premultiplied
	Color alpha(float f) const { return {r, g, b, a * f}; }
};
constexpr Color hex(unsigned v, float a = 1.f) { return {(float)(v >> 16 & 255) / 255.f, (float)(v >> 8 & 255) / 255.f, (float)(v & 255) / 255.f, a}; }
inline Color mix(Color p, Color q, float t) { return {p.r + (q.r - p.r) * t, p.g + (q.g - p.g) * t, p.b + (q.b - p.b) * t, p.a + (q.a - p.a) * t}; }

struct Point { float x = 0, y = 0; };
struct Rect
{
	float x = 0, y = 0, w = 0, h = 0;
	float right() const { return x + w; }
	float bottom() const { return y + h; }
	float cx() const { return x + w * 0.5f; }
	float cy() const { return y + h * 0.5f; }
	bool has(float px, float py) const { return px >= x && py >= y && px < x + w && py < y + h; }
	Rect inset(float d) const { return {x + d, y + d, w - 2 * d, h - 2 * d}; }
	Rect inset(float dx, float dy) const { return {x + dx, y + dy, w - 2 * dx, h - 2 * dy}; }
};

enum class Face { Title, Body, Bold, Letter };

/// Sizes are in interface units: the screen is always 1080 units high at interface size 100%.
class Painter
{
public:
	virtual ~Painter() = default;
	virtual void box(Rect r, Color fill, float radius, Color line, float lineWidth) = 0;
	virtual void gradient(Rect r, Color from, Color to, bool vertical) = 0;
	virtual void quad(const Point p[4], Color fill) = 0;
	virtual void line(const std::vector<Point>& p, float width, Color c) = 0;
	virtual void text(float x, float baseline, const std::string& s, Face f, float size, Color c) = 0;
	virtual float measure(const std::string& s, Face f, float size) = 0;
	virtual void icon(const char* name, Rect r, Color c) = 0;          // Content/UI/Icons, white, tinted
	virtual bool picture(const std::string& name, Rect r, float a) = 0;  // Content/UI/Pictures; false when missing
	virtual void pushClip(Rect r) = 0;
	virtual void popClip() = 0;
};
}
