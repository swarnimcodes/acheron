#version 450
#extension GL_GOOGLE_include_directive : require
#include "common.glsl"

layout(location = 0) out vec2 uv;
layout(location = 1) out vec2 pixel;

void main() {
	// A strip of two triangles.
	vec2 corner = vec2(gl_VertexIndex & 1, gl_VertexIndex >> 1);
	pixel = shape.dst.xy + corner * shape.dst.zw;
	uv = mix(shape.uv.xy, shape.uv.zw, corner);
	gl_Position = vec4(pixel / shape.screen * 2.0 - 1.0, 0.0, 1.0);
}
