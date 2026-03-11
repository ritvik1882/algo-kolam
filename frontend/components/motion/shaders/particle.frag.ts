export const fragmentShader = `
// @author brunoimbrizi / http://brunoimbrizi.com

precision highp float;

uniform sampler2D uTexture;

varying vec2 vPUv;
varying vec2 vUv;

void main() {
	vec4 color = vec4(0.0);
	vec2 uv = vUv;
	vec2 puv = vPUv;

	// pixel color
	vec4 colA = texture2D(uTexture, puv);

	// greyscale
	// float grey = colA.r * 0.21 + colA.g * 0.71 + colA.b * 0.07;
	// vec4 colB = vec4(grey, grey, grey, 1.0);

	// final color
	color = colA; // Use original RGB color
	color.a = colA.a; // Use original alpha to create a solid pixel

	gl_FragColor = color;
}
`;
