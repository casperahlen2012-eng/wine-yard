// Draws the interface into a picture with Cairo, with the same fonts, icons and pictures as the game.
#pragma once
#include "../../Source/WineYard/UI/Screens/Painter.h"
#include <cairo-ft.h>
#include <cairo.h>
#include <cmath>
#include <map>
#include FT_FREETYPE_H

class CairoPainter : public wy::ui::Painter
{
public:
	cairo_surface_t* surface;
	cairo_t* c;
	std::string root;
	int missingIcons = 0;
	bool ink = true;                               // false skips the drawing, for tests that only click
	std::map<std::string, cairo_surface_t*> images;
	cairo_font_face_t* faces[4];
	FT_Library ft;

	CairoPainter(int w, int h, float scale, const std::string& content) : root(content)
	{
		surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, w, h);
		c = cairo_create(surface);
		cairo_scale(c, scale, scale);
		FT_Init_FreeType(&ft);
		const char* names[] = {"Title", "Body", "Bold", "Letter"};
		for (int i = 0; i < 4; i++)
		{
			FT_Face f;
			if (FT_New_Face(ft, (root + "/Fonts/" + names[i] + ".ttf").c_str(), 0, &f)) { std::fprintf(stderr, "font %s\n", names[i]); std::exit(1); }
			faces[i] = cairo_ft_font_face_create_for_ft_face(f, 0);
		}
	}
	void set(wy::ui::Color k) { cairo_set_source_rgba(c, k.r, k.g, k.b, k.a); }
	void path(wy::ui::Rect r, double q)
	{
		cairo_new_sub_path(c);
		cairo_arc(c, r.x + r.w - q, r.y + q, q, -M_PI / 2, 0);
		cairo_arc(c, r.x + r.w - q, r.y + r.h - q, q, 0, M_PI / 2);
		cairo_arc(c, r.x + q, r.y + r.h - q, q, M_PI / 2, M_PI);
		cairo_arc(c, r.x + q, r.y + q, q, M_PI, 1.5 * M_PI);
		cairo_close_path(c);
	}
	void box(wy::ui::Rect r, wy::ui::Color f, float q, wy::ui::Color l, float w) override
	{
		if (!ink) return;
		if (f.a > 0) { path(r, q); set(f); cairo_fill(c); }
		if (w > 0) { path(r.inset(w / 2), std::fmax(0.f, q - w / 2)); set(l); cairo_set_line_width(c, w); cairo_stroke(c); }
	}
	void gradient(wy::ui::Rect r, wy::ui::Color a, wy::ui::Color b, bool v) override
	{
		if (!ink) return;
		cairo_pattern_t* g = v ? cairo_pattern_create_linear(0, r.y, 0, r.y + r.h) : cairo_pattern_create_linear(r.x, 0, r.x + r.w, 0);
		cairo_pattern_add_color_stop_rgba(g, 0, a.r, a.g, a.b, a.a);
		cairo_pattern_add_color_stop_rgba(g, 1, b.r, b.g, b.b, b.a);
		cairo_rectangle(c, r.x, r.y, r.w, r.h);
		cairo_set_source(c, g); cairo_fill(c); cairo_pattern_destroy(g);
	}
	void quad(const wy::ui::Point p[4], wy::ui::Color f) override
	{
		if (!ink) return;
		cairo_move_to(c, p[0].x, p[0].y);
		for (int i = 1; i < 4; i++) cairo_line_to(c, p[i].x, p[i].y);
		cairo_close_path(c); set(f); cairo_fill(c);
	}
	void line(const std::vector<wy::ui::Point>& p, float w, wy::ui::Color k) override
	{
		if (p.empty() || !ink) return;
		cairo_move_to(c, p[0].x, p[0].y);
		for (size_t i = 1; i < p.size(); i++) cairo_line_to(c, p[i].x, p[i].y);
		cairo_set_line_join(c, CAIRO_LINE_JOIN_ROUND);
		set(k); cairo_set_line_width(c, w); cairo_stroke(c);
	}
	void font(wy::ui::Face f, float s) { cairo_set_font_face(c, faces[(int)f]); cairo_set_font_size(c, s); }
	void text(float x, float y, const std::string& s, wy::ui::Face f, float z, wy::ui::Color k) override { if (!ink) return; font(f, z); set(k); cairo_move_to(c, x, y); cairo_show_text(c, s.c_str()); }
	float measure(const std::string& s, wy::ui::Face f, float z) override
	{
		font(f, z);
		cairo_text_extents_t e;
		cairo_text_extents(c, s.c_str(), &e);
		return (float)e.x_advance;
	}
	cairo_surface_t* image(const std::string& path)
	{
		auto at = images.find(path);
		if (at != images.end()) return at->second;
		cairo_surface_t* s = cairo_image_surface_create_from_png((root + "/" + path + ".png").c_str());
		if (cairo_surface_status(s) != CAIRO_STATUS_SUCCESS) s = nullptr;
		return images[path] = s;
	}
	void place(cairo_surface_t* s, wy::ui::Rect r)
	{
		cairo_translate(c, r.x, r.y);
		cairo_scale(c, r.w / cairo_image_surface_get_width(s), r.h / cairo_image_surface_get_height(s));
	}
	void icon(const char* n, wy::ui::Rect r, wy::ui::Color k) override
	{
		cairo_surface_t* s = image(std::string("Icons/") + n);
		if (!s) { missingIcons++; std::fprintf(stderr, "missing icon %s\n", n); return; }
		if (!ink) return;
		cairo_save(c); place(s, r); set(k); cairo_mask_surface(c, s, 0, 0); cairo_restore(c);
	}
	bool picture(const std::string& n, wy::ui::Rect r, float a) override
	{
		cairo_surface_t* s = image("Pictures/" + n);
		if (!s) return false;
		if (!ink) return true;
		cairo_save(c); place(s, r); cairo_set_source_surface(c, s, 0, 0); cairo_pattern_set_filter(cairo_get_source(c), CAIRO_FILTER_GOOD); cairo_paint_with_alpha(c, a); cairo_restore(c);
		return true;
	}
	void pushClip(wy::ui::Rect r) override { cairo_save(c); cairo_rectangle(c, r.x, r.y, r.w, r.h); cairo_clip(c); }
	void popClip() override { cairo_restore(c); }
};
