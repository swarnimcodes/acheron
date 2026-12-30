precision highp float;
uniform vec4 shape[6];
varying vec2 uv;
varying vec2 pixel;
#if defined(EXTERNAL)
uniform samplerExternalOES image;
#else
uniform sampler2D image;
#endif

// How much of this pixel lies inside a rounded rectangle, smoothed over one pixel.
float inside(vec4 box, float radius) {
	vec2 half_size = box.zw * 0.5;
	float r = min(radius, min(half_size.x, half_size.y));
	vec2 q = abs(pixel - box.xy - half_size) - half_size + r;
	float distance = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
	return clamp(0.5 - distance, 0.0, 1.0);
}

// One program draws every kind of shape: switching programs costs more than the branches.
void main() {
	vec4 colour = shape[2];
	if (shape[5].w != 0.0) {
		colour = texture2D(image, uv);
		if (shape[5].z != 0.0) {
			colour.a = 1.0;
		}
	}
	colour *= shape[5].x;
	vec4 box = shape[3];
	float radius = shape[4].z;
	float border = shape[4].w;
	// A width of zero means nothing bounds it.
	if (box.z > 0.0 && (radius > 0.0 || shape[5].y != 0.0)) {
		float cover = inside(box, radius);
		if (shape[5].y != 0.0) {
			vec4 outer = vec4(box.xy - border, box.zw + 2.0 * border);
			float around = radius > 0.0 ? radius + border : 0.0;
			cover = max(inside(outer, around) - cover, 0.0);
		}
		colour *= cover;
	}
	gl_FragColor = colour;
}
