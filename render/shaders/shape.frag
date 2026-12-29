#version 450
#extension GL_GOOGLE_include_directive : require
#include "common.glsl"

#ifdef TEXTURE
layout(set = 0, binding = 0) uniform sampler2D image;
#endif

layout(location = 0) in vec2 uv;
layout(location = 1) in vec2 pixel;
layout(location = 0) out vec4 colour;

// How much of this pixel lies inside a rounded rectangle, smoothed over one pixel.
float inside(vec4 box, float radius) {
	vec2 half_size = box.zw * 0.5;
	float r = min(radius, min(half_size.x, half_size.y));
	vec2 q = abs(pixel - box.xy - half_size) - half_size + r;
	float distance = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
	return clamp(0.5 - distance, 0.0, 1.0);
}

void main() {
#ifdef TEXTURE
	colour = texture(image, uv) * shape.alpha;
#else
	colour = shape.color * shape.alpha;
#endif
	// A width of zero means nothing bounds it.
	if (shape.box.z <= 0.0 || shape.radius <= 0.0 && shape.ring == 0) {
		return;
	}
	float cover = inside(shape.box, shape.radius);
	if (shape.ring != 0) {
		vec4 outer = vec4(shape.box.xy - shape.border, shape.box.zw + 2.0 * shape.border);
		float around = shape.radius > 0.0 ? shape.radius + shape.border : 0.0;
		cover = max(inside(outer, around) - cover, 0.0);
	}
	colour *= cover;
}
