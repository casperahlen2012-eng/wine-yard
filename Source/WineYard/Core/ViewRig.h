// The angled view from above. Plain C++ without Unreal types, tested in Tests/view_test.cpp.
// Axes as in the simulation, in metres, z up. "Right" is +y when the camera looks along +x.
#pragma once

namespace wy
{
struct Vec3 { float x = 0, y = 0, z = 0; };
struct Ray { Vec3 from, dir; };                    // dir has length 1

struct ViewLimits
{
	float minX = -100, minY = -100, maxX = 100, maxY = 100;
	float nearest = 14, farthest = 260;            // metres from the camera to the focus
};

class ViewRig
{
public:
	/// Lens. A long lens makes the world look like a miniature.
	static constexpr float FovDegrees = 30.f;

	void jump(float x, float y, float distance, float yawDegrees);
	void setLimits(const ViewLimits& l);
	/// Moves over the ground: +1 right / forward is one screen width's worth per second at full speed.
	void drive(float right, float forward, float seconds, bool fast);
	/// Moves so that the ground at `from` ends up under the cursor, which is now over `to`.
	void drag(float fromX, float fromY, float toX, float toY);
	/// Positive steps move closer. The ground at the anchor stays under the cursor.
	void zoom(float steps, float anchorX, float anchorY);
	void zoom(float steps);
	void orbit(float yawDegrees, float tiltDegrees);
	/// Keeps the view within so many degrees of yaw 0, for a room that is open on one side. 0 lets it turn freely.
	void setSwing(float degrees) { swing = degrees; }
	/// Turns to the next multiple of 60 degrees.
	void turnStep(int direction);
	/// Glides to a place. A distance of 0 keeps the current one.
	void goTo(float x, float y, float distance = 0);
	void update(float seconds);

	Vec3 focus() const { return {x, y, 0}; }
	Vec3 camera() const;
	float yaw() const { return yawNow; }           // degrees, not wrapped
	float pitch() const;                           // degrees below the horizon
	float distance() const;
	/// 0 is closest and 1 is farthest. Useful for sound, icons and depth of field.
	float height01() const;
	/// Ray through a point on the screen; u and v run from -1 (left, bottom) to 1.
	Ray rayAt(float u, float v, float aspect) const;
	bool settled() const;

private:
	void clampTarget();
	ViewLimits limits;
	float x = 0, y = 0, yawNow = 0, tiltNow = 0, logNow = 4;
	float wantX = 0, wantY = 0, wantYaw = 0, wantTilt = 0, wantLog = 4;
	float speedX = 0, speedY = 0;
	float anchorX = 0, anchorY = 0;
	float swing = 0;
	bool anchored = false;
};

/// Where the ray meets the ground, which is flat at height 0. False when it looks up or away.
bool hitGround(const Ray& ray, Vec3& hit, float reach = 2500.f);
}
