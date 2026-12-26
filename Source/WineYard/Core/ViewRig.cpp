#include "ViewRig.h"
#include "WineSim.h"
#include <cmath>

namespace wy
{
static constexpr float Deg = 3.14159265f / 180.f;
static float limit(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }
/// Part of the way to go this frame. The same at every frame rate.
static float ease(float rate, float seconds) { return 1.f - std::exp(-rate * seconds); }

void ViewRig::jump(float toX, float toY, float distance, float yawDegrees)
{
	x = wantX = toX; y = wantY = toY;
	logNow = wantLog = std::log(limit(distance, limits.nearest, limits.farthest));
	yawNow = wantYaw = yawDegrees;
	tiltNow = wantTilt = 0;
	speedX = speedY = 0;
	anchored = false;
	clampTarget();
	x = wantX; y = wantY;
	z = terrainHeight(x, y);
}

void ViewRig::setLimits(const ViewLimits& l)
{
	limits = l;
	wantLog = limit(wantLog, std::log(l.nearest), std::log(l.farthest));
	clampTarget();
}

void ViewRig::clampTarget()
{
	wantX = limit(wantX, limits.minX, limits.maxX);
	wantY = limit(wantY, limits.minY, limits.maxY);
}

void ViewRig::drive(float right, float forward, float seconds, bool fast)
{
	const float length = std::sqrt(right * right + forward * forward);
	if (length > 1) { right /= length; forward /= length; }
	if (length > 0.001f) anchored = false;
	const float top = distance() * (fast ? 1.5f : 0.65f), c = std::cos(yawNow * Deg), s = std::sin(yawNow * Deg);
	const float k = ease(length > 0.001f ? 9.f : 7.f, seconds);
	speedX += ((forward * c - right * s) * top - speedX) * k;
	speedY += ((forward * s + right * c) * top - speedY) * k;
	const float dx = speedX * seconds, dy = speedY * seconds;
	// The speed is smooth already, so the view follows it directly.
	const float oldX = wantX, oldY = wantY;
	wantX += dx; wantY += dy;
	clampTarget();
	x += wantX - oldX; y += wantY - oldY;
}

void ViewRig::drag(float fromX, float fromY, float toX, float toY)
{
	anchored = false;
	speedX = speedY = 0;
	const float oldX = wantX, oldY = wantY;
	wantX += fromX - toX; wantY += fromY - toY;
	clampTarget();
	x += wantX - oldX; y += wantY - oldY;
}

void ViewRig::zoom(float steps)
{
	wantLog = limit(wantLog - steps * 0.17f, std::log(limits.nearest), std::log(limits.farthest));
}
void ViewRig::zoom(float steps, float ax, float ay)
{
	zoom(steps);
	anchored = true; anchorX = ax; anchorY = ay;
}

void ViewRig::orbit(float yawDegrees, float tiltDegrees)
{
	wantYaw += yawDegrees;
	wantTilt = limit(wantTilt + tiltDegrees, -22.f, 28.f);
}
void ViewRig::turnStep(int direction)
{
	const float at = wantYaw / 45.f;
	wantYaw = 45.f * (direction > 0 ? std::floor(at + 1.01f) : std::ceil(at - 1.01f));
}

void ViewRig::goTo(float toX, float toY, float distance)
{
	anchored = false;
	speedX = speedY = 0;
	wantX = toX; wantY = toY;
	if (distance > 0) wantLog = std::log(limit(distance, limits.nearest, limits.farthest));
	clampTarget();
}

void ViewRig::update(float seconds)
{
	const float before = distance();
	logNow += (wantLog - logNow) * ease(9.f, seconds);
	if (anchored)
	{
		// Scaling the view around the anchor keeps that spot in place on the screen.
		const float part = 1.f - distance() / before;
		const float oldX = wantX, oldY = wantY;
		wantX += (anchorX - x) * part; wantY += (anchorY - y) * part;
		clampTarget();
		x += wantX - oldX; y += wantY - oldY;
		if (std::fabs(wantLog - logNow) < 0.002f) anchored = false;
	}
	const float k = ease(7.f, seconds);
	x += (wantX - x) * k; y += (wantY - y) * k;
	yawNow += (wantYaw - yawNow) * ease(10.f, seconds);
	tiltNow += (wantTilt - tiltNow) * ease(10.f, seconds);
	z += (terrainHeight(x, y) - z) * ease(6.f, seconds);
}

float ViewRig::distance() const { return std::exp(logNow); }
float ViewRig::height01() const
{
	const float a = std::log(limits.nearest), b = std::log(limits.farthest);
	return limit((logNow - a) / (b - a), 0, 1);
}
float ViewRig::pitch() const
{
	// Low and close to the vines, steeper from high up.
	const float t = height01(), s = t * t * (3 - 2 * t);
	return limit(27.f + 29.f * s + tiltNow, 12.f, 80.f);
}

Vec3 ViewRig::camera() const
{
	const float d = distance(), p = pitch() * Deg, a = yawNow * Deg;
	Vec3 c{x - std::cos(a) * std::cos(p) * d, y - std::sin(a) * std::cos(p) * d, z + std::sin(p) * d + 1.f};
	c.z = std::fmax(c.z, terrainHeight(c.x, c.y) + 2.5f);
	return c;
}

Ray ViewRig::rayAt(float u, float v, float aspect) const
{
	const float w = std::tan(FovDegrees * 0.5f * Deg), h = w / aspect;
	const float p = pitch() * Deg, a = yawNow * Deg, cp = std::cos(p), sp = std::sin(p), ca = std::cos(a), sa = std::sin(a);
	Vec3 d{ca * cp + ca * sp * v * h - sa * u * w, sa * cp + sa * sp * v * h + ca * u * w, -sp + cp * v * h};
	const float n = std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z);
	return {camera(), {d.x / n, d.y / n, d.z / n}};
}

bool ViewRig::settled() const
{
	return std::fabs(wantX - x) + std::fabs(wantY - y) < 0.05f && std::fabs(wantLog - logNow) < 0.002f
		&& std::fabs(wantYaw - yawNow) + std::fabs(wantTilt - tiltNow) < 0.05f && std::fabs(speedX) + std::fabs(speedY) < 0.05f;
}

bool hitTerrain(const Ray& ray, Vec3& hit, float reach)
{
	auto above = [&](float t) { return ray.from.z + ray.dir.z * t - terrainHeight(ray.from.x + ray.dir.x * t, ray.from.y + ray.dir.y * t); };
	float near = 0, gap = above(0);
	if (gap < 0) return false;
	while (near < reach)
	{
		// The hills are never steeper than about 1 in 10, so a step of 0.6 times the gap cannot skip one.
		const float far = near + std::fmax(gap * 0.6f, 0.25f), next = above(far);
		if (next <= 0)
		{
			float lo = near, hi = far;
			for (int i = 0; i < 24; i++) { const float mid = (lo + hi) * 0.5f; (above(mid) > 0 ? lo : hi) = mid; }
			hit = {ray.from.x + ray.dir.x * hi, ray.from.y + ray.dir.y * hi, 0};
			hit.z = terrainHeight(hit.x, hit.y);
			return true;
		}
		near = far; gap = next;
	}
	return false;
}
}
