#include "Kit.h"
#include <algorithm>
#include <cmath>
#include <cstdio>

namespace wy::ui
{
static constexpr float Turn = 6.2831853f;

std::string num(float v, int decimals)
{
	char raw[48];
	std::snprintf(raw, sizeof raw, "%.*f", decimals, (double)std::fabs(v));
	std::string s = raw, out;
	size_t dot = s.find('.');
	if (dot == std::string::npos) dot = s.size();
	for (size_t i = 0; i < dot; i++)
	{
		if (i && (dot - i) % 3 == 0) out += '.';
		out += s[i];
	}
	if (dot < s.size()) out += "," + s.substr(dot + 1);
	const bool zero = s.find_first_not_of("0.") == std::string::npos;
	return (v < 0 && !zero ? "−" : "") + out;
}
std::string euro(float v, int decimals)
{
	const std::string s = num(std::fabs(v), decimals);
	return (v < 0 && num(v, decimals) != s ? "−€" : "€") + s;
}

uint32_t Kit::id(const char* name, int n)
{
	uint32_t h = 2166136261u;
	for (; *name; name++) h = (h ^ (uint8_t)*name) * 16777619u;
	h = (h ^ (uint32_t)(n + 1)) * 16777619u;
	return h ? h : 1u;
}

void Kit::begin(Painter& painter, const Input& input, float w, float h, float seconds)
{
	p = &painter; in = input; W = w; H = h; dt = seconds; time += seconds;
	fade = 1; shiftY = 0; live = true;
	over = std::any_of(solids.begin(), solids.end(), [&](const Rect& r) { return r.has(in.x, in.y); });
	solids.clear(); clips.clear(); cues.clear();
	tip.clear();
	focusEnter = false;
	for (size_t i = 0; i < in.keys.size(); i++)
	{
		const int k = in.keys[i];
		int dx = 0, dy = 0;
		if (k == KeyUp) dy = -1; else if (k == KeyDown) dy = 1; else if (k == KeyLeft) dx = -1; else if (k == KeyRight) dx = 1;
		else if (k == KeyEnter && focus) { focusEnter = true; continue; }
		else continue;
		moveFocus(dx, dy);
	}
	if (in.pressed) showFocus = false;
	spots.clear();
}

void Kit::moveFocus(int dx, int dy)
{
	showFocus = true;
	const Spot* now = nullptr;
	for (const Spot& s : spots) if (s.id == focus) now = &s;
	if (!now) { if (!spots.empty()) focus = spots[0].id; return; }
	float best = 1e9f;
	uint32_t to = focus;
	for (const Spot& s : spots)
	{
		const float ax = s.r.cx() - now->r.cx(), ay = s.r.cy() - now->r.cy();
		const float along = ax * (float)dx + ay * (float)dy, side = std::fabs(ax * (float)dy) + std::fabs(ay * (float)dx);
		if (along < 4 || s.id == focus) continue;
		const float score = along + side * 2.2f;
		if (score < best) { best = score; to = s.id; }
	}
	if (to != focus) cues.push_back("ui_hover");
	focus = to;
}

void Kit::end()
{
	if (!in.down) active = 0;
	tipTime = tip.empty() || tip != lastTip ? 0.f : tipTime + dt;
	lastTip = tip;
	if (tipTime <= 0.35f) return;
	fade = std::fmin(1.f, (tipTime - 0.35f) * 8.f); shiftY = 0;
	const Style st = sized(type::Body, 15);
	const float w = std::fmin(width(tip, st), 340.f) + 1, h = para(0, 0, w, tip, st, 1.4f, false);
	const float x = std::fmin(std::fmax(in.x + 18, 10.f), W - w - 38), y = in.y + 26 + h + 20 > H ? in.y - h - 30 : in.y + 26;
	box({x - 3, y + 1, w + 34, h + 28}, hex(0x3A2412, 0.16f), 11);
	box({x, y, w + 28, h + 20}, look::Glass, 9, look::White, 3);
	para(x + 14, y + 10, w, tip, st);
}

bool Kit::key(int k)
{
	if (!live) return false;
	const auto at = std::find(in.keys.begin(), in.keys.end(), k);
	if (at == in.keys.end()) return false;
	in.keys.erase(at);
	return true;
}

float Kit::ease(uint32_t i, float target, float speed)
{
	const auto found = values.find(i);
	if (found == values.end()) { values[i] = target; return target; }
	found->second += (target - found->second) * (1.f - std::exp(-dt * speed));
	return found->second;
}

// ---------------------------------------------------------------- drawing

void Kit::box(Rect r, Color fill, float radius, Color line, float w) { if (r.w > 0 && r.h > 0) p->box(fx(r), fx(fill), std::fmin(radius >= 6 && radius < 15 ? radius * look::Round : radius, std::fmin(r.w, r.h) * 0.5f), fx(line), line.a > 0 ? w : 0.f); }
void Kit::panel(Rect r, float radius, float opacity)
{
	const float round = std::fmin(radius * look::Round, r.h * 0.5f);
	for (int i = 4; i > 0; i--)
	{
		const float d = (float)(i * i) * 1.1f;
		box({r.x - d, r.y - d + 6, r.w + 2 * d, r.h + 2 * d}, hex(0x3A2412, 0.05f), round + d + 15);
	}
	box({r.x, r.y + 4, r.w, r.h}, hex(0xC9A877, opacity), std::fmax(round, 15.f));      // the thickness of the board
	box(r, look::Glass.alpha(opacity), std::fmax(round, 15.f), look::White, 3);
	solid(r);
}
void Kit::line(const std::vector<Point>& pts, float w, Color c)
{
	std::vector<Point> q = pts;
	for (Point& a : q) a.y += shiftY;
	p->line(q, w, fx(c));
}
void Kit::arc(float x, float y, float r, float from, float to, float w, Color c)
{
	const int n = std::max(2, (int)(std::fabs(to - from) * 72));
	std::vector<Point> q;
	for (int i = 0; i <= n; i++)
	{
		const float a = (from + (to - from) * (float)i / (float)n) * Turn;
		q.push_back({x + r * std::sin(a), y - r * std::cos(a)});
	}
	line(q, w, c);
}
void Kit::icon(const char* name, float cx, float cy, float size, Color c) { p->icon(name, fx(Rect{cx - size * 0.5f, cy - size * 0.5f, size, size}), fx(c)); }
bool Kit::picture(const std::string& name, Rect r, float a) { return p->picture(name, fx(r), a * fade); }
void Kit::gradient(Rect r, Color a, Color b, bool vertical) { p->gradient(fx(r), fx(a), fx(b), vertical); }
void Kit::quad(const Point q[4], Color c) { p->quad(q, fx(c)); }

float Kit::text(float x, float cy, const std::string& s, Style st, float align, float maxW)
{
	std::string shown = s;
	float w = width(s, st);
	if (maxW > 0 && w > maxW)
	{
		while (!shown.empty() && width(shown + "…", st) > maxW)
		{
			do shown.pop_back(); while (!shown.empty() && ((uint8_t)shown.back() & 0xC0) == 0x80);
			// Never leave half of a character behind.
			while (!shown.empty() && ((uint8_t)shown.back() & 0xC0) == 0xC0) shown.pop_back();
		}
		while (!shown.empty() && shown.back() == ' ') shown.pop_back();
		shown += "…";
		w = width(shown, st);
	}
	p->text(x - w * align, cy + shiftY + st.size * 0.345f, shown, st.face, st.size, fx(st.color));
	return w;
}
float Kit::para(float x, float y, float w, const std::string& s, Style st, float lead, bool draw)
{
	const float step = st.size * lead, space = width(" ", st);
	float cy = y + step * 0.5f, at = 0;
	std::string row;
	auto flush = [&] { if (draw && !row.empty()) text(x, cy, row, st); cy += step; row.clear(); at = 0; };
	for (size_t i = 0; i <= s.size();)
	{
		const size_t e = std::min(s.find_first_of(" \n", i), s.size());
		const std::string word = s.substr(i, e - i);
		const float ww = width(word, st);
		if (at > 0 && at + space + ww > w) flush();
		if (at > 0) { row += ' '; at += space; }
		row += word; at += ww;
		if (e < s.size() && s[e] == '\n') flush();
		i = e + 1;
	}
	if (!row.empty()) flush();
	return cy - step * 0.5f - y;
}
void Kit::bar(Rect r, float value, Color c, float mark)
{
	value = std::fmin(std::fmax(value, 0.f), 1.f);
	box(r, look::Ink.alpha(0.12f), r.h * 0.5f);
	if (value > 0.005f) box({r.x, r.y, std::fmax(r.h, r.w * value), r.h}, c, r.h * 0.5f);
	if (mark >= 0) box({r.x + r.w * mark - 1, r.y - 3, 2, r.h + 6}, look::Ink);
}

// ---------------------------------------------------------------- controls

Touch Kit::touch(uint32_t i, Rect r, bool enabled, bool focusable)
{
	Touch t;
	if (!live) return t;
	t.hover = r.has(in.x, in.y) && (clips.empty() || clips.back().has(in.x, in.y)) && (!active || active == i);
	if (enabled && focusable && (clips.empty() || (r.cy() > clips.back().y && r.cy() < clips.back().bottom()))) spots.push_back({i, r});
	if (!enabled) return t;
	if (t.hover && in.pressed) { active = i; focus = i; }
	t.held = active == i && in.down;
	if (active == i && in.released && t.hover) { t.clicked = true; }
	if (focus == i && focusEnter) { t.clicked = true; focusEnter = false; }
	if (focus == i && showFocus) { t.hover = true; box(Rect{r.x - 4, r.y - 4, r.w + 8, r.h + 8}, {0, 0, 0, 0}, 11, look::Sun, 4); }
	bool& was = hovered[i];
	if (t.hover && !was) cues.push_back("ui_hover");
	was = t.hover;
	return t;
}
bool Kit::button(uint32_t i, Rect r, const std::string& label, Look kind, bool enabled, const char* ic)
{
	const Touch t = touch(i, r, enabled);
	const float h = ease(i, t.held ? 1.4f : t.hover ? 1.f : 0.f, 18);
	Color fill = kind == Look::Main ? mix(look::Leaf, look::LeafHot, std::fmin(h, 1.f)) : kind == Look::Danger ? look::Bad : kind == Look::Plain ? mix(look::White, hex(0xFFF1CF), h) : look::Ink.alpha(0.07f * h);
	Color edge = kind == Look::Main ? look::LeafEdge : kind == Look::Danger ? hex(0x9C3319) : hex(0xD9BF90);
	Color ink = kind == Look::Main || kind == Look::Danger ? look::White : kind == Look::Quiet ? mix(look::Soft, look::Ink, std::fmin(h, 1.f)) : look::Ink;
	if (!enabled) { fill = look::Sunk; edge = hex(0xD8C294); ink = hex(0x9A846B); }
	if (kind != Look::Quiet)
	{
		// A thick key that sinks when you press it.
		box({r.x, r.y + 4, r.w, r.h - 2}, edge, 9);
		r.h -= 3; r.y += t.held ? 3.f : 0.f;
	}
	box(r, fill, 9);
	if (kind == Look::Main && enabled) box({r.x + 6, r.y + 4, r.w - 12, r.h * 0.36f}, look::White.alpha(0.16f), 7);
	const Style st{Face::Bold, std::fmin(18.f, r.h * 0.40f), ink};
	const float room = r.w - 24 - (ic ? st.size + 16 : 0), w = std::fmin(width(label, st), room), gap = ic && !label.empty() ? 9.f : 0.f, is = ic ? st.size + 5 : 0.f;
	const float x = r.cx() - (w + gap + is) * 0.5f;
	if (ic) icon(ic, x + is * 0.5f, r.cy(), is, ink);
	text(x + is + gap, r.cy(), label, st, 0, room);
	if (t.clicked) cues.push_back("ui_click");
	return t.clicked;
}
bool Kit::iconButton(uint32_t i, Rect r, const char* ic, const std::string& what, bool on, bool enabled)
{
	const Touch t = touch(i, r, enabled);
	const float h = ease(i, t.hover ? 1.f : 0.f, 18), o = ease(i ^ 0x5555u, on ? 1.f : 0.f, 18);
	box(r, mix(look::Ink.alpha(0.10f * h), look::Shutter.alpha(0.95f), o), 7);
	if (*ic) icon(ic, r.cx(), r.cy(), std::fmin(r.w, r.h) * 0.56f, !enabled ? look::Faint : mix(mix(look::Soft, look::Ink, h), look::Glass, o));
	if (t.hover && !what.empty()) hint(what);
	if (t.clicked) cues.push_back("ui_click");
	return t.clicked;
}
int Kit::tabs(uint32_t base, float x, float y, const std::vector<std::string>& names, int current)
{
	for (int n = 0; n < (int)names.size(); n++)
	{
		const float w = width(names[(size_t)n], sized(type::Bold, 18)) + 36;
		const uint32_t i = base + (uint32_t)n * 7919u;
		const Touch t = touch(i, {x, y, w, 44});
		const float o = ease(i, n == current ? 1.f : t.hover ? 0.45f : 0.f);
		text(x + w * 0.5f, y + 21, names[(size_t)n], {Face::Bold, 18, mix(look::Soft, look::Ink, o)}, 0.5f);
		if (o > 0.02f) box({x + 18, y + 41, (w - 36) * std::fmin(1.f, o), 3}, n == current ? look::Shutter : look::Shutter.alpha(0.5f), 1.5f);
		if (t.clicked && n != current) { current = n; cues.push_back("ui_click"); }
		x += w;
	}
	return current;
}
int Kit::choice(uint32_t base, Rect r, const std::vector<std::string>& names, int current)
{
	box(r, look::Sunk, 7, look::Line);
	const float w = r.w / (float)names.size();
	const float at = ease(base, (float)current, 20);
	box(Rect{r.x + at * w, r.y, w, r.h}.inset(3), look::Shutter, 5);
	for (int n = 0; n < (int)names.size(); n++)
	{
		const Rect c{r.x + (float)n * w, r.y, w, r.h};
		const Touch t = touch(base + (uint32_t)(n + 1) * 7919u, c);
		text(c.cx(), c.cy(), names[(size_t)n], {Face::Bold, 15, n == current ? look::Glass : t.hover ? look::Ink : look::Soft}, 0.5f, w - 10);
		if (t.clicked && n != current) { current = n; cues.push_back("ui_click"); }
	}
	return current;
}
bool Kit::toggle(uint32_t i, float right, float cy, bool on)
{
	const Rect r{right - 56, cy - 15, 56, 30};
	const Touch t = touch(i, r);
	const float o = ease(i, on ? 1.f : 0.f, 18);
	box(r, mix(look::Sunk, look::Shutter, o), 15, t.hover ? look::LineStrong : look::Line);
	box({r.x + 4 + 26 * o, r.y + 4, 22, 22}, look::White, 11);
	if (t.clicked) { on = !on; cues.push_back("ui_click"); }
	return on;
}
float Kit::slider(uint32_t i, Rect r, float value)
{
	const Touch t = touch(i, {r.x - 10, r.y, r.w + 20, r.h});
	if (t.held) value = std::fmin(1.f, std::fmax(0.f, (in.x - r.x) / r.w));
	const float h = ease(i, t.hover || t.held ? 1.f : 0.f, 18);
	bar({r.x, r.cy() - 5, r.w, 10}, value, look::Shutter);
	const float s = 12 + 2 * h;
	box({r.x + r.w * value - s, r.cy() - s, 2 * s, 2 * s}, look::White, s, look::Shutter, 4);
	return value;
}
void Kit::scrollBegin(uint32_t i, Rect r, float contentH, float& y)
{
	float& at = scrolls[i];
	const float most = std::fmax(0.f, contentH - r.h);
	if (live && r.has(in.x, in.y) && in.wheel != 0) at -= in.wheel * 90;
	at = std::fmin(std::fmax(at, 0.f), most);
	const float shown = ease(i, at, 18);
	y = r.y - std::round(shown);
	if (most > 0)
	{
		const float len = std::fmax(40.f, r.h * r.h / contentH), top = r.y + (r.h - len) * (shown / most);
		const Rect track{r.right() + 6, r.y, 12, r.h};
		const Touch t = touch(i ^ 0xABCDu, track, true, false);
		if (t.held) at = std::fmin(1.f, std::fmax(0.f, (in.y - r.y - len * 0.5f) / (r.h - len))) * most;
		box({track.x + 3, top, 5, len}, look::Ink.alpha(t.hover || t.held ? 0.45f : 0.22f), 2.5f);
	}
	clips.push_back(r);
	p->pushClip(fx(r));
}
void Kit::scrollEnd() { clips.pop_back(); p->popClip(); }
}
