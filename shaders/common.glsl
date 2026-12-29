// What both stages are told about one shape. Lengths are in buffer pixels.
layout(push_constant) uniform Shape {
	vec4 dst;     // x, y, width, height of the quad
	vec4 uv;      // left, top, right, bottom of the image shown on it
	vec4 color;   // premultiplied, for solid shapes
	vec4 box;     // the rounded rectangle that bounds it: x, y, width, height
	vec2 screen;  // size of the buffer drawn into
	float radius; // of that rectangle's corners
	float border; // width of the ring around it, for rings
	float alpha;
	int ring;
} shape;
