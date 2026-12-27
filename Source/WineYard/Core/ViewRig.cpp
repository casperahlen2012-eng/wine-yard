#include "ViewRig.h"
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
	if (swing > 0) wantYaw = limit(wantYaw, -swing, swing);
	wantTilt = limit(wantTilt + tiltDegrees, -22.f, 28.f);
}
void ViewRig::turnStep(int direction)
{
	if (swing > 0) { orbit((float)direction * swing, 0); return; }
	const float at = wantYaw / 60.f;
	wantYaw = 60.f * (direction > 0 ? std::floor(at + 1.01f) : std::ceil(at - 1.01f));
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
}

float ViewRig::distance() const { return std::exp(logNow); }
float ViewRig::height01() const
{
	const float a = std::log(limits.nearest), b = std::log(limits.farthest);
	return limit((logNow - a) / (b - a), 0, 1);
}
float ViewRig::pitch() const
{
	// Lower close to a tile, steeper from high up.
	const float t = height01(), s = t * t * (3 - 2 * t);
	return limit(33.f + 17.f * s + tiltNow, 15.f, 80.f);
}

Vec3 ViewRig::camera() const
{
	const float d = distance(), p = pitch() * Deg, a = yawNow * Deg;
	Vec3 c{x - std::cos(a) * std::cos(p) * d, y - std::sin(a) * std::cos(p) * d, std::sin(p) * d + 0.8f};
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

bool hitGround(const Ray& ray, Vec3& hit, float reach)
{
	if (ray.dir.z > -1e-4f || ray.from.z <= 0) return false;
	const float t = -ray.from.z / ray.dir.z;
	if (t > reach) return false;
	hit = {ray.from.x + ray.dir.x * t, ray.from.y + ray.dir.y * t, 0};
	return true;
}
}
