// What both stages are told about one shape, in six vectors. Lengths are in buffer pixels:
// 0 x, y, width, height of the quad; 1 the part of the image shown on it; 2 the colour of a
// solid shape; 3 the rounded rectangle that bounds it; 4 the buffer's size, that rectangle's
// corner radius and the width of a ring; 5 opacity, whether it is a ring, whether the image's
// alpha is ignored, whether it shows an image at all.
precision highp float;
uniform vec4 shape[6];
attribute vec2 position;
varying vec2 uv;
varying vec2 pixel;

void main() {
	pixel = position;
	uv = mix(shape[1].xy, shape[1].zw, (position - shape[0].xy) / shape[0].zw);
	gl_Position = vec4(pixel / shape[4].xy * 2.0 - 1.0, 0.0, 1.0);
}
